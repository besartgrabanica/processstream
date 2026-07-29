/**
 * Drop-in `fetch` replacement that attaches the auth bearer token and
 * handles 401s by logging out and redirecting to /login. Callers keep
 * setting their own headers/body/signal exactly as with `fetch` - only the
 * function name changes at each call site.
 */

import { authState, logout } from './auth';

let unauthorizedHandler = null;

/**
 * Registered once (in main.js) to avoid a static import cycle between this
 * module and the router.
 */
export function setUnauthorizedHandler(fn) {
  unauthorizedHandler = fn;
}

export async function authFetch(url, options = {}) {
  const headers = { ...(options.headers || {}) };

  if (authState.token) {
    headers.Authorization = `Bearer ${authState.token}`;
  }

  const response = await fetch(url, { ...options, headers });

  if (response.status === 401) {
    logout();
    unauthorizedHandler?.();
  }

  return response;
}
