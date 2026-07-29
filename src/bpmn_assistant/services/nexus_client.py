import json
import os

import httpx
from dotenv import load_dotenv

from bpmn_assistant.config import logger

_TIMEOUT_SECONDS = 15.0
_VALID_SCOPE_TYPES = ("department", "project", "division")


class NexusSyncError(Exception):
    """Raised when pushing a diagram to Nexus fails. Always caught by the
    caller (app.py's _save_diagram) — a Nexus outage must never fail the
    local save, so this must never escape as an unhandled exception."""


async def upload_diagram(name: str, bpmn_xml: str, acting_user_email: str) -> dict:
    """
    Push a BPMN diagram to Nexus as a new document. Always creates a new
    Nexus document — ProcessStream has no "update a saved diagram" action of
    its own yet to hook Nexus's versioning to (see nexus_document_id on the
    diagrams table, which just links to whatever was created here).
    """
    load_dotenv(override=True)

    api_url = os.getenv("NEXUS_API_URL")
    api_key = os.getenv("NEXUS_API_KEY")
    scope_type = os.getenv("NEXUS_TARGET_SCOPE_TYPE")
    scope_id = os.getenv("NEXUS_TARGET_SCOPE_ID")

    if not api_url or not api_key or not scope_type or not scope_id:
        raise NexusSyncError("Nexus integration is not configured on this server")
    if scope_type not in _VALID_SCOPE_TYPES:
        raise NexusSyncError(f"Invalid NEXUS_TARGET_SCOPE_TYPE: {scope_type!r}")

    metadata = {
        "title": name,
        "doc_type": "bpmn_diagram",
        "tags": ["processstream"],
        "acting_user": acting_user_email,
        f"{scope_type}_id": scope_id,
    }
    files = {"file": (f"{name}.bpmn", bpmn_xml.encode("utf-8"), "application/xml")}

    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT_SECONDS) as client:
            response = await client.post(
                f"{api_url.rstrip('/')}/api/documents",
                headers={"Authorization": f"Bearer {api_key}"},
                data={"metadata": json.dumps(metadata)},
                files=files,
            )
    except httpx.RequestError as e:
        logger.error(f"Nexus sync failed for diagram {name!r}: {e}")
        raise NexusSyncError(f"Could not reach Nexus: {e}") from e

    if response.status_code >= 400:
        logger.error(f"Nexus sync failed for diagram {name!r}: {response.status_code} {response.text}")
        raise NexusSyncError(f"Nexus rejected the upload ({response.status_code}): {response.text[:200]}")

    return response.json()
