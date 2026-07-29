from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse

from bpmn_assistant.api.requests import LoginRequest
from bpmn_assistant.core import handle_exceptions
from bpmn_assistant.core.enums import Role
from bpmn_assistant.core.permissions import get_current_user, require_min_role
from bpmn_assistant.core.security import create_access_token, verify_password
from bpmn_assistant.services import UserStorageService

router = APIRouter(prefix="/auth", tags=["auth"])
user_storage_service = UserStorageService()


def _user_public(user: dict) -> dict:
    return {
        "id": user["id"],
        "email": user["email"],
        "username": user["username"],
        "name": user["name"],
        "role": user["role"],
    }


@router.post("/login")
@handle_exceptions
async def login(request: LoginRequest) -> JSONResponse:
    """
    Authenticate with email or username + password, returning a bearer access token
    """
    user = user_storage_service.get_by_identifier(request.identifier)

    if user is None or not user["is_active"] or not verify_password(
        request.password, user["password_hash"]
    ):
        raise HTTPException(status_code=401, detail="Incorrect email/username or password")

    token = create_access_token(user["id"], user["role"])

    return JSONResponse(
        content={
            "access_token": token,
            "token_type": "bearer",
            "user": _user_public(user),
        }
    )


@router.get("/me")
@handle_exceptions
async def me(
    current_user: dict = Depends(require_min_role(Role.VIEWER)),
) -> JSONResponse:
    """
    Return the currently authenticated user
    """
    return JSONResponse(content=_user_public(current_user))
