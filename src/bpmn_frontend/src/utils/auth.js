/**
 * Shared auth state (reactive singleton, same style as modelSelection.js).
 *
 * The token is persisted in localStorage so a page refresh doesn't log the
 * user out. Login/logout and role checks all flow through this module.
 */

import { reactive } from 'vue';
import { bpmnAssistantUrl } from '../config';

const TOKEN_STORAGE_KEY = 'bpmn_auth_token';

export const ROLE_LEVEL = {
  viewer: 1,
  editor: 2,
  admin: 3,
  superadmin: 4,
};

export const authState = reactive({
  user: null,
  token: localStorage.getItem(TOKEN_STORAGE_KEY) || null,
});

export function hasMinRole(minRole) {
  if (!authState.user) {
    return false;
  }
  return (ROLE_LEVEL[authState.user.role] || 0) >= (ROLE_LEVEL[minRole] || 0);
}

export async function login(identifier, password) {
  const response = await fetch(`${bpmnAssistantUrl}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ identifier, password }),
  });

  if (!response.ok) {
    let message = 'Incorrect email/username or password';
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
  authState.token = data.access_token;
  authState.user = data.user;
  localStorage.setItem(TOKEN_STORAGE_KEY, data.access_token);
  return data.user;
}

export function logout() {
  authState.token = null;
  authState.user = null;
  localStorage.removeItem(TOKEN_STORAGE_KEY);
}

let authReadyPromise = null;

/**
 * Ensures the current token (if any) has been validated against /auth/me
 * and authState.user is populated. Memoized so it only round-trips once per
 * page load, regardless of how many router guards/components call it.
 */
export function ensureAuthInitialized() {
  if (!authReadyPromise) {
    authReadyPromise = (async () => {
      if (!authState.token) {
        return;
      }

      try {
        const response = await fetch(`${bpmnAssistantUrl}/auth/me`, {
          headers: { Authorization: `Bearer ${authState.token}` },
        });

        if (!response.ok) {
          logout();
          return;
        }

        authState.user = await response.json();
      } catch (e) {
        logout();
      }
    })();
  }

  return authReadyPromise;
}
