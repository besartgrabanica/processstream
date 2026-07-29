import os

from dotenv import load_dotenv

from bpmn_assistant.config import logger
from bpmn_assistant.core.enums import AnthropicModels, OpenAIModels, Role
from bpmn_assistant.core.security import hash_password
from bpmn_assistant.services.app_settings_storage_service import AppSettingsStorageService
from bpmn_assistant.services.user_storage_service import UserStorageService


def bootstrap_initial_superadmin() -> None:
    """
    Create the very first superadmin account from env vars, if no users
    exist yet. Without this, nobody could ever log in to send the first
    invite (invites require an existing admin/superadmin).
    """
    load_dotenv(override=True)

    user_storage_service = UserStorageService()

    if user_storage_service.count_users() > 0:
        return

    email = os.getenv("INITIAL_SUPERADMIN_EMAIL")
    name = os.getenv("INITIAL_SUPERADMIN_NAME")
    password = os.getenv("INITIAL_SUPERADMIN_PASSWORD")

    if not (email and name and password):
        logger.warning(
            "No users exist and INITIAL_SUPERADMIN_EMAIL/NAME/PASSWORD are not "
            "fully set - no account can log in yet. Set them in .env and restart."
        )
        return

    user_storage_service.create_user(
        email, name, hash_password(password), Role.SUPERADMIN.value
    )
    logger.info(f"Bootstrapped initial superadmin account: {email}")


def bootstrap_default_ai_model() -> None:
    """
    Pick a default AI model on first boot, based on which provider API key
    is configured server-side. Mirrors the preference order the old
    client-side ModelPicker used (OpenAI first, then Anthropic).
    """
    load_dotenv(override=True)

    app_settings_storage_service = AppSettingsStorageService()

    if app_settings_storage_service.get_active_model():
        return

    if os.getenv("OPENAI_API_KEY"):
        app_settings_storage_service.set_active_model(OpenAIModels.GPT_5_6_SOL.value)
    elif os.getenv("ANTHROPIC_API_KEY"):
        app_settings_storage_service.set_active_model(AnthropicModels.OPUS_4_8.value)
    else:
        logger.warning(
            "No LLM API key configured - no default AI model was set. "
            "A superadmin must configure one under AI Model settings."
        )
