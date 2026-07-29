/**
 * Utility functions for reading/writing the server-persisted active AI model
 */

import { bpmnAssistantUrl } from '../config';
import { authFetch } from './http';

export async function getActiveModel() {
  const response = await authFetch(`${bpmnAssistantUrl}/ai_model`);

  if (!response.ok) {
    throw new Error('Failed to load the active AI model');
  }

  const data = await response.json();
  return data.model;
}

export async function setActiveModel(model) {
  const response = await authFetch(`${bpmnAssistantUrl}/ai_model`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ model }),
  });

  if (!response.ok) {
    let message = 'Failed to update the AI model';
    try {
      const payload = await response.json();
      if (payload?.detail) {
        message = payload.detail;
      }
    } catch (e) {
      // ignore parse failure, use default message
    }
    throw new Error(message);
  }

  const data = await response.json();
  return data.model;
}
