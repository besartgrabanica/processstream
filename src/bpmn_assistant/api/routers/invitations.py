import os
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.responses import JSONResponse

from bpmn_assistant.api.requests import AcceptInviteRequest, InviteRequest
from bpmn_assistant.core import handle_exceptions
from bpmn_assistant.core.enums import ROLE_LEVEL, Role
from bpmn_assistant.core.permissions import assignable_roles, require_min_role
from bpmn_assistant.core.security import hash_password
from bpmn_assistant.services import InvitationStorageService, UserStorageService
from bpmn_assistant.utils.email import send_email

router = APIRouter(prefix="/invitations", tags=["invitations"])
invitation_storage_service = InvitationStorageService()
user_storage_service = UserStorageService()

INVITE_VALIDITY_DAYS = 7


def _invite_email_html(role: Role, invite_url: str) -> str:
    return f"""
    <div style="font-family: sans-serif;">
      <h2>You've been invited to ProcessStream</h2>
      <p>You've been invited to join as <strong>{role.value}</strong>.</p>
      <p><a href="{invite_url}" style="display:inline-block;padding:10px 20px;
         background:#1d4ed8;color:#ffffff;border-radius:6px;text-decoration:none;">
         Accept invitation</a></p>
      <p>Or copy this link: {invite_url}</p>
      <p>This invitation expires in {INVITE_VALIDITY_DAYS} days.</p>
    </div>
    """


@router.post("")
@handle_exceptions
async def send_invite(
    request: InviteRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(require_min_role(Role.ADMIN)),
) -> JSONResponse:
    """
    Invite a new user by email, assigning them a role
    """
    actor_role = Role(current_user["role"])

    if request.role not in assignable_roles(actor_role):
        raise HTTPException(
            status_code=403,
            detail="You are not allowed to assign this role",
        )

    if user_storage_service.get_by_email(request.email) is not None:
        raise HTTPException(
            status_code=400, detail="A user with this email already exists"
        )

    if invitation_storage_service.get_active_by_email(request.email) is not None:
        raise HTTPException(
            status_code=400, detail="An active invitation already exists for this email"
        )

    expires_at = (
        datetime.now(timezone.utc) + timedelta(days=INVITE_VALIDITY_DAYS)
    ).isoformat()

    token = invitation_storage_service.create_invitation(
        request.email, request.role.value, current_user["id"], expires_at
    )

    load_dotenv(override=True)
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:8080")
    invite_url = f"{frontend_url}/invite/{token}"

    background_tasks.add_task(
        send_email,
        request.email,
        "You've been invited to ProcessStream",
        _invite_email_html(request.role, invite_url),
        f"You've been invited as {request.role.value}. Accept here: {invite_url}",
    )

    email_configured = bool(os.getenv("SMTP_HOST") and os.getenv("SMTP_USER"))

    return JSONResponse(
        content={
            "message": "Invitation sent",
            "invite_url": invite_url,
            "expires_at": expires_at,
            "email_configured": email_configured,
        }
    )


@router.get("")
@handle_exceptions
async def list_pending_invitations(
    current_user: dict = Depends(require_min_role(Role.ADMIN)),
) -> JSONResponse:
    """
    List pending (not yet accepted, not expired) invitations
    """
    invitations = invitation_storage_service.list_pending()
    return JSONResponse(
        content=[
            {
                "id": invitation["id"],
                "email": invitation["email"],
                "role": invitation["role"],
                "expires_at": invitation["expires_at"],
                "created_at": invitation["created_at"],
            }
            for invitation in invitations
        ]
    )


@router.delete("/{invitation_id}")
@handle_exceptions
async def revoke_invitation(
    invitation_id: int,
    current_user: dict = Depends(require_min_role(Role.ADMIN)),
) -> JSONResponse:
    """
    Revoke a pending invitation
    """
    invitation = invitation_storage_service.get_by_id(invitation_id)

    if invitation is None:
        raise HTTPException(status_code=404, detail="Invitation not found")

    actor_role = Role(current_user["role"])
    if (
        actor_role == Role.ADMIN
        and ROLE_LEVEL[Role(invitation["role"])] >= ROLE_LEVEL[Role.ADMIN]
    ):
        raise HTTPException(
            status_code=403, detail="You are not allowed to revoke this invitation"
        )

    deleted = invitation_storage_service.delete_by_id(invitation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Invitation not found")

    return JSONResponse(content={"id": invitation_id})


@router.get("/{token}")
@handle_exceptions
async def get_invitation(token: str) -> JSONResponse:
    """
    Get invitation details (public, used to prefill the accept-invite page)
    """
    invitation = invitation_storage_service.get_by_token(token)

    if invitation is None:
        raise HTTPException(status_code=404, detail="Invitation not found")

    if invitation["accepted_at"] is not None:
        raise HTTPException(status_code=410, detail="Invitation already accepted")

    if invitation["expires_at"] < datetime.now(timezone.utc).isoformat():
        raise HTTPException(status_code=410, detail="Invitation has expired")

    return JSONResponse(
        content={
            "email": invitation["email"],
            "role": invitation["role"],
            "expires_at": invitation["expires_at"],
        }
    )


@router.post("/{token}/accept")
@handle_exceptions
async def accept_invitation(token: str, request: AcceptInviteRequest) -> JSONResponse:
    """
    Accept an invitation, creating the user account (public)
    """
    invitation = invitation_storage_service.get_by_token(token)

    if invitation is None:
        raise HTTPException(status_code=404, detail="Invitation not found")

    if invitation["accepted_at"] is not None:
        raise HTTPException(status_code=410, detail="Invitation already accepted")

    if invitation["expires_at"] < datetime.now(timezone.utc).isoformat():
        raise HTTPException(status_code=410, detail="Invitation has expired")

    if user_storage_service.get_by_email(invitation["email"]) is not None:
        raise HTTPException(
            status_code=400, detail="A user with this email already exists"
        )

    user_id = user_storage_service.create_user(
        invitation["email"],
        request.name,
        hash_password(request.password),
        invitation["role"],
    )
    invitation_storage_service.mark_accepted(token)

    return JSONResponse(content={"id": user_id})
