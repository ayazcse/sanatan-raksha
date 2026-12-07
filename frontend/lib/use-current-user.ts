"use client";

import { useEffect, useState } from "react";
import { getMe, CurrentUser } from "@/lib/api";
import { clearTokens, getAccessToken } from "@/lib/auth-client";

interface UseCurrentUserResult {
  user: CurrentUser | null;
  loading: boolean;
  accessToken: string | null;
  refresh: () => void;
}

/**
 * Client-side session lookup used by the dashboard, admin panel, and the
 * site header. Resolves the stored bearer token against GET /auth/me so
 * role-gated UI always reflects the server's current record of the user —
 * never a role cached from an old token.
 */
export function useCurrentUser(): UseCurrentUserResult {
  const [user, setUser] = useState<CurrentUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [version, setVersion] = useState(0);

  useEffect(() => {
    const token = getAccessToken();
    setAccessToken(token);
    if (!token) {
      setLoading(false);
      setUser(null);
      return;
    }
    let cancelled = false;
    setLoading(true);
    getMe(token)
      .then((me) => {
        if (!cancelled) setUser(me);
      })
      .catch(() => {
        if (!cancelled) {
          clearTokens();
          setUser(null);
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [version]);

  return { user, loading, accessToken, refresh: () => setVersion((v) => v + 1) };
}
