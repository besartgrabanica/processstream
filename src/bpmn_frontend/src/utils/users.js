/**
 * Utility functions for user management and invitations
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

export async function listUsers() {
  const response = await authFetch(`${bpmnAssistantUrl}/users`);

  if (!response.ok) {
    throw new Error(await extractErrorMessage(response, 'Failed to load users'));
  }

  return response.json();
}

export async function getAssignableRoles() {
  const response = await authFetch(`${bpmnAssistantUrl}/users/assignable-roles`);

  if (!response.ok) {
    throw new Error(
      await extractErrorMessage(response, 'Failed to load assignable roles')
    );
  }

  return response.json();
}

export async function updateUser(userId, { role, isActive } = {}) {
  const body = {};
  if (role !== undefined) body.role = role;
  if (isActive !== undefined) body.is_active = isActive;

  const response = await authFetch(`${bpmnAssistantUrl}/users/${userId}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });

  if (!response.ok) {
    throw new Error(await extractErrorMessage(response, 'Failed to update user'));
  }

  return response.json();
}

export async function deleteUser(userId) {
  const response = await authFetch(`${bpmnAssistantUrl}/users/${userId}`, {
    method: 'DELETE',
  });

  if (!response.ok) {
    throw new Error(await extractErrorMessage(response, 'Failed to delete user'));
  }

  return response.json();
}

export async function sendInvite(email, role) {
  const response = await authFetch(`${bpmnAssistantUrl}/invitations`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, role }),
  });

  if (!response.ok) {
    throw new Error(await extractErrorMessage(response, 'Failed to send invite'));
  }

  return response.json();
}

export async function listPendingInvitations() {
  const response = await authFetch(`${bpmnAssistantUrl}/invitations`);

  if (!response.ok) {
    throw new Error(
      await extractErrorMessage(response, 'Failed to load pending invitations')
    );
  }

  return response.json();
}

export async function revokeInvitation(invitationId) {
  const response = await authFetch(`${bpmnAssistantUrl}/invitations/${invitationId}`, {
    method: 'DELETE',
  });

  if (!response.ok) {
    throw new Error(await extractErrorMessage(response, 'Failed to revoke invitation'));
  }

  return response.json();
}
