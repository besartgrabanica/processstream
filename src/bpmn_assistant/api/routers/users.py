from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse

from bpmn_assistant.api.requests import UpdateUserRequest
from bpmn_assistant.core import handle_exceptions
from bpmn_assistant.core.enums import ROLE_LEVEL, Role
from bpmn_assistant.core.permissions import assignable_roles, require_min_role
from bpmn_assistant.services import UserStorageService

router = APIRouter(prefix="/users", tags=["users"])
user_storage_service = UserStorageService()


def _user_public(user: dict) -> dict:
    return {
        "id": user["id"],
        "email": user["email"],
        "username": user["username"],
        "name": user["name"],
        "role": user["role"],
        "is_active": bool(user["is_active"]),
        "created_at": user["created_at"],
    }


def _can_manage_role(actor: dict, target: dict, new_role: Role | None = None) -> None:
    if actor["id"] == target["id"]:
        raise HTTPException(
            status_code=403, detail="You cannot change your own role or status"
        )

    if Role(target["role"]) == Role.SUPERADMIN:
        raise HTTPException(
            status_code=403, detail="Superadmin accounts cannot be modified"
        )

    actor_role = Role(actor["role"])

    if actor_role == Role.ADMIN and ROLE_LEVEL[Role(target["role"])] >= ROLE_LEVEL[Role.ADMIN]:
        raise HTTPException(
            status_code=403, detail="Admins can only manage viewers and editors"
        )

    if new_role is not None and actor_role == Role.ADMIN and ROLE_LEVEL[new_role] >= ROLE_LEVEL[Role.ADMIN]:
        raise HTTPException(
            status_code=403, detail="Admins cannot assign admin or superadmin roles"
        )


@router.get("")
@handle_exceptions
async def list_users(
    current_user: dict = Depends(require_min_role(Role.ADMIN)),
) -> JSONResponse:
    """
    List all user accounts
    """
    users = user_storage_service.list_users()
    return JSONResponse(content=[_user_public(user) for user in users])


@router.get("/assignable-roles")
@handle_exceptions
async def get_assignable_roles(
    current_user: dict = Depends(require_min_role(Role.ADMIN)),
) -> JSONResponse:
    """
    Roles the current user is allowed to assign to someone else
    """
    roles = assignable_roles(Role(current_user["role"]))
    return JSONResponse(content=[role.value for role in roles])


@router.patch("/{user_id}")
@handle_exceptions
async def update_user(
    user_id: int,
    request: UpdateUserRequest,
    current_user: dict = Depends(require_min_role(Role.ADMIN)),
) -> JSONResponse:
    """
    Change a user's role and/or active status
    """
    target = user_storage_service.get_by_id(user_id)

    if target is None:
        raise HTTPException(status_code=404, detail="User not found")

    _can_manage_role(current_user, target, request.role)

    updated = user_storage_service.update_user(
        user_id, role=request.role.value if request.role else None,
        is_active=request.is_active,
    )

    if not updated:
        raise HTTPException(status_code=400, detail="No changes provided")

    return JSONResponse(content=_user_public(user_storage_service.get_by_id(user_id)))


@router.delete("/{user_id}")
@handle_exceptions
async def delete_user(
    user_id: int,
    current_user: dict = Depends(require_min_role(Role.ADMIN)),
) -> JSONResponse:
    """
    Permanently delete a user account
    """
    target = user_storage_service.get_by_id(user_id)

    if target is None:
        raise HTTPException(status_code=404, detail="User not found")

    _can_manage_role(current_user, target)

    deleted = user_storage_service.delete_user(user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="User not found")

    return JSONResponse(content={"id": user_id})
