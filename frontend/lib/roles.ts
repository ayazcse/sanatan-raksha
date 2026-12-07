/**
 * Mirrors app/models/enums.py UserRole. The frontend only uses this to
 * decide what to SHOW — the backend re-checks the real role on every
 * privileged request, so hiding a link here is a UX convenience, never the
 * actual access control.
 */
export const ANALYST_ROLES = ["researcher", "moderator", "administrator"];
export const MODERATOR_ROLES = ["moderator", "administrator"];
export const ADMIN_ROLES = ["administrator"];

export function hasAnyRole(role: string | undefined, allowed: string[]): boolean {
  return !!role && allowed.includes(role);
}

export const ROLE_LABELS: Record<string, string> = {
  public_visitor: "Visitor",
  registered_user: "Registered user",
  verified_contributor: "Verified contributor",
  temple_representative: "Temple representative",
  researcher: "Researcher",
  moderator: "Moderator",
  administrator: "Administrator",
};
