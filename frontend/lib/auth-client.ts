"use client";

/**
 * Minimal client-side token storage. Tokens live in localStorage (not an
 * httpOnly cookie) for this MVP — acceptable for a bearer-token API where
 * the frontend and backend are on separate origins/deployments. A
 * hardened production deployment should move to httpOnly cookies set by a
 * backend-for-frontend route; tracked in docs/KNOWN_LIMITATIONS.md.
 */
const ACCESS_KEY = "sanatan_raksha_access_token";
const REFRESH_KEY = "sanatan_raksha_refresh_token";

export function storeTokens(access: string, refresh: string) {
  try {
    localStorage.setItem(ACCESS_KEY, access);
    localStorage.setItem(REFRESH_KEY, refresh);
  } catch {
    /* localStorage unavailable (private browsing, etc.) — session simply won't persist */
  }
}

export function getAccessToken(): string | null {
  try {
    return localStorage.getItem(ACCESS_KEY);
  } catch {
    return null;
  }
}

export function clearTokens() {
  try {
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
  } catch {
    /* ignore */
  }
}
