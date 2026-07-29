from typing import Callable

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from bpmn_assistant.core.enums import ROLE_LEVEL, Role
from bpmn_assistant.core.security import decode_access_token
from bpmn_assistant.services.user_storage_service import UserStorageService

bearer_scheme = HTTPBearer(auto_error=False)
user_storage_service = UserStorageService()


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Not authenticated")

    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user = user_storage_service.get_by_id(int(payload["sub"]))

    if user is None or not user["is_active"]:
        raise HTTPException(status_code=401, detail="Account not found or inactive")

    return user


def require_roles(*roles: Role) -> Callable:
    def dependency(current_user: dict = Depends(get_current_user)) -> dict:
        if Role(current_user["role"]) not in roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return current_user

    return dependency


def require_min_role(min_role: Role) -> Callable:
    def dependency(current_user: dict = Depends(get_current_user)) -> dict:
        current_level = ROLE_LEVEL.get(Role(current_user["role"]), 0)
        if current_level < ROLE_LEVEL[min_role]:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return current_user

    return dependency


def assignable_roles(actor_role: Role) -> list[Role]:
    """
    Roles the given role is allowed to assign to someone else (via invite or
    role change). Superadmin may assign any role (including superadmin);
    everyone else may only assign roles strictly below their own level.
    """
    if actor_role == Role.SUPERADMIN:
        return list(Role)

    actor_level = ROLE_LEVEL[actor_role]
    return [role for role, level in ROLE_LEVEL.items() if level < actor_level]
