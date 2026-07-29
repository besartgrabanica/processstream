from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse
from starlette.middleware.cors import CORSMiddleware

from bpmn_assistant.api.requests import (
    AvailableProvidersRequest,
    BpmnToJsonRequest,
    ConversationalRequest,
    DetermineIntentRequest,
    ModifyBpmnRequest,
    SaveDiagramRequest,
)
from bpmn_assistant.api.routers.ai_settings import router as ai_settings_router
from bpmn_assistant.api.routers.auth import router as auth_router
from bpmn_assistant.api.routers.invitations import router as invitations_router
from bpmn_assistant.api.routers.users import router as users_router
from bpmn_assistant.core import handle_exceptions
from bpmn_assistant.core.enums import OutputMode, Role
from bpmn_assistant.core.permissions import require_min_role
from bpmn_assistant.services import (
    AppSettingsStorageService,
    BpmnJsonGenerator,
    BpmnModelingService,
    BpmnXmlGenerator,
    ConversationalService,
    DiagramStorageService,
    determine_intent,
    nexus_client,
)
from bpmn_assistant.services.bootstrap import (
    bootstrap_default_ai_model,
    bootstrap_initial_superadmin,
)
from bpmn_assistant.utils import (
    extract_images_from_message_history,
    get_available_providers,
    get_llm_facade,
)

ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
    "https://bpmn-frontend.onrender.com",
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    bootstrap_initial_superadmin()
    bootstrap_default_ai_model()
    yield


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(invitations_router)
app.include_router(users_router)
app.include_router(ai_settings_router)

bpmn_modeling_service = BpmnModelingService()
bpmn_xml_generator = BpmnXmlGenerator()
diagram_storage_service = DiagramStorageService()
app_settings_storage_service = AppSettingsStorageService()


def _get_active_model() -> str:
    """
    Resolve the AI model to use from the server-persisted app setting. The
    client is never trusted to supply a model string for these endpoints -
    only a superadmin can change the active model, via PUT /ai_model.
    """
    active_model = app_settings_storage_service.get_active_model()
    if not active_model:
        raise HTTPException(
            status_code=409,
            detail="No AI model is configured. Ask a superadmin to set one in AI Model settings.",
        )
    return active_model


@app.get("/")
async def health_check():
    return {"status": "ok"}


@app.post("/bpmn_to_json")
@handle_exceptions
async def _bpmn_to_json(
    request: BpmnToJsonRequest,
    current_user: dict = Depends(require_min_role(Role.EDITOR)),
) -> JSONResponse:
    """
    Convert the BPMN XML to its JSON representation
    """
    bpmn_json_generator = BpmnJsonGenerator()
    result = bpmn_json_generator.create_bpmn_json(request.bpmn_xml)
    return JSONResponse(content=result)


@app.post("/available_providers")
@handle_exceptions
async def _available_providers(
    request: AvailableProvidersRequest,
    current_user: dict = Depends(require_min_role(Role.SUPERADMIN)),
) -> JSONResponse:
    """
    Get the available LLM providers (superadmin only - the only caller is the
    AI Model settings page)
    """
    providers = get_available_providers(api_keys=request.api_keys)
    return JSONResponse(content=providers)


@app.post("/determine_intent")
@handle_exceptions
async def _determine_intent(
    request: DetermineIntentRequest,
    current_user: dict = Depends(require_min_role(Role.EDITOR)),
) -> JSONResponse:
    """
    Determine the intent of the user query
    """
    active_model = _get_active_model()
    llm_facade = get_llm_facade(active_model, api_keys=request.api_keys)
    images = extract_images_from_message_history(request.message_history)
    intent = determine_intent(llm_facade, request.message_history, images=images)
    return JSONResponse(content=intent)


@app.post("/modify")
@handle_exceptions
async def _modify(
    request: ModifyBpmnRequest,
    current_user: dict = Depends(require_min_role(Role.EDITOR)),
) -> JSONResponse:
    """
    Modify the BPMN process based on the user query. If the request does not contain a BPMN JSON,
    then create a new BPMN process. Otherwise, edit the existing BPMN process.
    """
    active_model = _get_active_model()
    llm_facade = get_llm_facade(active_model, api_keys=request.api_keys)
    text_llm_facade = get_llm_facade(
        active_model, OutputMode.TEXT, api_keys=request.api_keys
    )
    images = extract_images_from_message_history(request.message_history)

    if request.process:
        process = bpmn_modeling_service.edit_bpmn(
            llm_facade,
            text_llm_facade,
            request.process,
            request.message_history,
            images=images,
        )
    else:
        process = bpmn_modeling_service.create_bpmn(
            llm_facade,
            request.message_history,
            images=images,
        )

    bpmn_xml_string = bpmn_xml_generator.create_bpmn_xml(process)
    return JSONResponse(content={"bpmn_xml": bpmn_xml_string, "bpmn_json": process})


@app.post("/talk")
@handle_exceptions
async def _talk(
    request: ConversationalRequest,
    current_user: dict = Depends(require_min_role(Role.EDITOR)),
) -> StreamingResponse:
    active_model = _get_active_model()
    conversational_service = ConversationalService(active_model, api_keys=request.api_keys)
    images = extract_images_from_message_history(request.message_history)

    if request.needs_to_be_final_comment:
        response_generator = conversational_service.make_final_comment(
            request.message_history, request.process, images=images
        )
    else:
        response_generator = conversational_service.respond_to_query(
            request.message_history, request.process, images=images
        )

    return StreamingResponse(response_generator)


@app.post("/diagrams")
@handle_exceptions
async def _save_diagram(
    request: SaveDiagramRequest,
    current_user: dict = Depends(require_min_role(Role.EDITOR)),
) -> JSONResponse:
    """
    Save a generated BPMN diagram, along with the chat transcript that produced it.
    Optionally also push it to Nexus as a document — best-effort: a Nexus
    failure is reported back via nexus_sync_error but never fails the local
    save (@handle_exceptions would otherwise turn any raised exception here
    into a 500 for the whole request).
    """
    nexus_document_id = None
    nexus_sync_error = None
    if request.save_to_nexus:
        try:
            nexus_document = await nexus_client.upload_diagram(
                request.name, request.bpmn_xml, current_user["email"]
            )
            nexus_document_id = nexus_document["id"]
        except nexus_client.NexusSyncError as e:
            nexus_sync_error = str(e)

    diagram_id = diagram_storage_service.save_diagram(
        request.name,
        request.bpmn_xml,
        request.bpmn_json,
        [message.model_dump() for message in request.message_history],
        nexus_document_id=nexus_document_id,
    )
    return JSONResponse(
        content={
            "id": diagram_id,
            "nexus_document_id": nexus_document_id,
            "nexus_sync_error": nexus_sync_error,
        }
    )


@app.get("/diagrams")
@handle_exceptions
async def _list_diagrams(
    current_user: dict = Depends(require_min_role(Role.VIEWER)),
) -> JSONResponse:
    """
    List all saved BPMN diagrams (id, name, created_at only)
    """
    diagrams = diagram_storage_service.list_diagrams()
    return JSONResponse(content=diagrams)


@app.get("/diagrams/{diagram_id}")
@handle_exceptions
async def _get_diagram(
    diagram_id: int,
    current_user: dict = Depends(require_min_role(Role.VIEWER)),
) -> JSONResponse:
    """
    Get a saved BPMN diagram, including its XML, JSON, and chat transcript
    """
    diagram = diagram_storage_service.get_diagram(diagram_id)
    if diagram is None:
        raise HTTPException(status_code=404, detail="Diagram not found")
    return JSONResponse(content=diagram)


@app.delete("/diagrams/{diagram_id}")
@handle_exceptions
async def _delete_diagram(
    diagram_id: int,
    current_user: dict = Depends(require_min_role(Role.EDITOR)),
) -> JSONResponse:
    """
    Delete a saved BPMN diagram
    """
    deleted = diagram_storage_service.delete_diagram(diagram_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Diagram not found")
    return JSONResponse(content={"id": diagram_id})
