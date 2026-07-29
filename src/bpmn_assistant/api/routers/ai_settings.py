from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse

from bpmn_assistant.api.requests import SetActiveModelRequest
from bpmn_assistant.core import handle_exceptions
from bpmn_assistant.core.enums import Role
from bpmn_assistant.core.permissions import require_min_role
from bpmn_assistant.services import AppSettingsStorageService
from bpmn_assistant.utils import get_available_providers, is_anthropic_model, is_openai_model

router = APIRouter(prefix="/ai_model", tags=["ai_settings"])
app_settings_storage_service = AppSettingsStorageService()


@router.get("")
@handle_exceptions
async def get_active_model(
    current_user: dict = Depends(require_min_role(Role.VIEWER)),
) -> JSONResponse:
    """
    Get the currently configured AI model (any authenticated user may read this)
    """
    return JSONResponse(content={"model": app_settings_storage_service.get_active_model()})


@router.put("")
@handle_exceptions
async def set_active_model(
    request: SetActiveModelRequest,
    current_user: dict = Depends(require_min_role(Role.SUPERADMIN)),
) -> JSONResponse:
    """
    Set the AI model used by the whole app (superadmin only)
    """
    if not is_openai_model(request.model) and not is_anthropic_model(request.model):
        raise HTTPException(status_code=400, detail="Unknown model")

    providers = get_available_providers()

    if is_openai_model(request.model) and not providers.get("openai"):
        raise HTTPException(
            status_code=400, detail="No OpenAI API key is configured on the server"
        )

    if is_anthropic_model(request.model) and not providers.get("anthropic"):
        raise HTTPException(
            status_code=400, detail="No Anthropic API key is configured on the server"
        )

    app_settings_storage_service.set_active_model(request.model)

    return JSONResponse(content={"model": request.model})
