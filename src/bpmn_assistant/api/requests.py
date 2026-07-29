from typing import Any

from pydantic import BaseModel, EmailStr, model_validator

from bpmn_assistant.core import MessageItem
from bpmn_assistant.core.enums import Role


class AvailableProvidersRequest(BaseModel):
    api_keys: dict[str, str] | None = None  # Optional API keys from user


class BpmnToJsonRequest(BaseModel):
    bpmn_xml: str  # The BPMN XML to be converted to JSON
    api_keys: dict[str, str] | None = None  # Optional API keys from user


class DetermineIntentRequest(BaseModel):
    message_history: list[MessageItem]  # The message history
    api_keys: dict[str, str] | None = None  # Optional API keys from user


class ModifyBpmnRequest(BaseModel):
    message_history: list[MessageItem]  # The message history
    process: list[dict[str, Any]] | None  # The process to be updated (if it exists)
    api_keys: dict[str, str] | None = None  # Optional API keys from user


class SaveDiagramRequest(BaseModel):
    name: str  # User-provided name for the saved diagram
    bpmn_xml: str  # The BPMN XML of the diagram
    bpmn_json: list[dict[str, Any]]  # The BPMN JSON representation of the diagram
    message_history: list[MessageItem]  # The chat transcript that produced the diagram
    save_to_nexus: bool = False  # Also push the diagram to Nexus as a document


class ConversationalRequest(BaseModel):
    message_history: list[MessageItem]  # The message history
    process: list[dict[str, Any]] | None  # The current process (if it exists)
    needs_to_be_final_comment: bool  # Whether the response needs to be a comment after the process is created/edited
    api_keys: dict[str, str] | None = None  # Optional API keys from user

    @model_validator(mode="before")
    @classmethod
    def ensure_bpmn_json_presence(cls, data: dict[str, Any]) -> dict[str, Any]:
        if data.get("needs_to_be_final_comment") and not data.get("process"):
            raise ValueError(
                "Process must be present when needs_to_be_final_comment is True"
            )
        return data


class LoginRequest(BaseModel):
    identifier: str  # Email or username
    password: str


class InviteRequest(BaseModel):
    email: EmailStr
    role: Role


class AcceptInviteRequest(BaseModel):
    name: str
    password: str
    password_confirm: str

    @model_validator(mode="after")
    def passwords_match(self) -> "AcceptInviteRequest":
        if self.password != self.password_confirm:
            raise ValueError("Passwords do not match")
        if len(self.password) < 8:
            raise ValueError("Password must be at least 8 characters long")
        return self


class UpdateUserRequest(BaseModel):
    role: Role | None = None
    is_active: bool | None = None


class SetActiveModelRequest(BaseModel):
    model: str
