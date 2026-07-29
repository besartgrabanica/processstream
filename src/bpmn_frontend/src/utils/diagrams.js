/**
 * Utility functions for saving, listing, fetching, and deleting BPMN diagrams
 */

import { bpmnAssistantUrl } from '../config';
import { authFetch } from './http';

async function extractErrorMessage(response, fallback) {
  try {
    const payload = await response.json();
    if (payload?.detail) {
      return typeof payload.detail === 'string'
        ? payload.detail
        : JSON.stringify(payload.detail);
    }
  } catch (e) {
    // Response body wasn't JSON; fall through to the fallback message
  }
  return fallback;
}

/**
 * Save a BPMN diagram along with the chat transcript that produced it,
 * optionally also pushing it to Nexus as a document
 * @returns {Promise<{id: number, nexus_document_id: string|null, nexus_sync_error: string|null}>}
 */
export async function saveDiagram(name, bpmnXml, bpmnJson, messageHistory, saveToNexus = false) {
  const response = await authFetch(`${bpmnAssistantUrl}/diagrams`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      name,
      bpmn_xml: bpmnXml,
      bpmn_json: bpmnJson,
      message_history: messageHistory,
      save_to_nexus: saveToNexus,
    }),
  });

  if (!response.ok) {
    throw new Error(
      await extractErrorMessage(response, 'Failed to save the diagram')
    );
  }

  return response.json();
}

/**
 * List all saved diagrams (id, name, created_at only)
 * @returns {Promise<Array<{id: number, name: string, created_at: string}>>}
 */
export async function listDiagrams() {
  const response = await authFetch(`${bpmnAssistantUrl}/diagrams`);

  if (!response.ok) {
    throw new Error(
      await extractErrorMessage(response, 'Failed to load saved diagrams')
    );
  }

  return response.json();
}

/**
 * Get a saved diagram, including its XML, JSON, and chat transcript
 * @returns {Promise<Object>}
 */
export async function getDiagram(id) {
  const response = await authFetch(`${bpmnAssistantUrl}/diagrams/${id}`);

  if (!response.ok) {
    throw new Error(
      await extractErrorMessage(response, 'Failed to load the saved diagram')
    );
  }

  return response.json();
}

/**
 * Delete a saved diagram
 * @returns {Promise<{id: number}>}
 */
export async function deleteDiagram(id) {
  const response = await authFetch(`${bpmnAssistantUrl}/diagrams/${id}`, {
    method: 'DELETE',
  });

  if (!response.ok) {
    throw new Error(
      await extractErrorMessage(response, 'Failed to delete the saved diagram')
    );
  }

  return response.json();
}
