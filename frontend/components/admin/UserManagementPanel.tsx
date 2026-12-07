"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { inputClasses } from "@/components/ui/FormField";
import { ROLE_LABELS } from "@/lib/roles";
import { AdminUser, deactivateUser, listUsers, updateUserRole } from "@/lib/admin-api";

const ASSIGNABLE_ROLES = [
  "registered_user",
  "verified_contributor",
  "temple_representative",
  "researcher",
  "moderator",
  "administrator",
];

export function UserManagementPanel({ accessToken, currentUserId }: { accessToken: string | null; currentUserId: string }) {
  const [users, setUsers] = useState<AdminUser[] | null>(null);
  const [query, setQuery] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  function load(q?: string) {
    listUsers(accessToken, { q })
      .then(setUsers)
      .catch(() => setError("Unable to load users."));
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [accessToken]);

  async function handleRoleChange(userId: string, role: string) {
    setBusyId(userId);
    try {
      const updated = await updateUserRole(userId, role, accessToken);
      setUsers((prev) => prev?.map((u) => (u.id === userId ? updated : u)) ?? null);
    } catch {
      setError("Unable to update that user's role.");
    } finally {
      setBusyId(null);
    }
  }

  async function handleDeactivate(userId: string) {
    setBusyId(userId);
    try {
      const updated = await deactivateUser(userId, accessToken);
      setUsers((prev) => prev?.map((u) => (u.id === userId ? updated : u)) ?? null);
    } catch {
      setError("Unable to deactivate that user.");
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          load(query || undefined);
        }}
        className="flex gap-2"
      >
        <input
          className={inputClasses + " max-w-xs py-1.5 text-sm"}
          placeholder="Search by name or email"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <Button type="submit" size="md" variant="secondary">
          Search
        </Button>
      </form>

      {error && <p className="mt-3 text-sm text-red-400">{error}</p>}

      <div className="mt-4 space-y-2">
        {users === null && <p className="text-sm text-ivory-300/60">Loading…</p>}
        {users?.length === 0 && <p className="text-sm text-ivory-300/60">No users found.</p>}
        {users?.map((u) => (
          <div
            key={u.id}
            className="flex flex-wrap items-center justify-between gap-3 rounded-sm border border-brass-400/20 bg-navy-800/60 p-4"
          >
            <div>
              <p className="text-sm font-medium text-ivory-100">{u.full_name}</p>
              <p className="text-xs text-ivory-300/60">{u.email}</p>
            </div>
            <div className="flex items-center gap-3">
              {!u.is_active && <Badge tone="rejected">Deactivated</Badge>}
              <select
                value={u.role}
                disabled={busyId === u.id || u.id === currentUserId}
                onChange={(e) => handleRoleChange(u.id, e.target.value)}
                className="rounded-sm border border-brass-400/30 bg-navy-800 px-2.5 py-1.5 text-sm text-ivory-100 focus:border-saffron-500 focus:outline-none disabled:opacity-50"
              >
                {ASSIGNABLE_ROLES.map((r) => (
                  <option key={r} value={r}>
                    {ROLE_LABELS[r] ?? r}
                  </option>
                ))}
              </select>
              <Button
                type="button"
                variant="ghost"
                size="md"
                disabled={busyId === u.id || u.id === currentUserId || !u.is_active}
                onClick={() => handleDeactivate(u.id)}
              >
                Deactivate
              </Button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
