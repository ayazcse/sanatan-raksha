"use client";

import { useState } from "react";
import Link from "next/link";
import clsx from "clsx";
import { SiteHeader } from "@/components/layout/SiteHeader";
import { SiteFooter } from "@/components/layout/SiteFooter";
import { LoadingState, NotAuthorised, RequiresLogin } from "@/components/layout/AuthGate";
import { Card } from "@/components/ui/Card";
import { UserManagementPanel } from "@/components/admin/UserManagementPanel";
import { DeletionRequestsPanel } from "@/components/admin/DeletionRequestsPanel";
import { MlModelsPanel } from "@/components/admin/MlModelsPanel";
import { AuditLogPanel } from "@/components/admin/AuditLogPanel";
import { useCurrentUser } from "@/lib/use-current-user";
import { ADMIN_ROLES, MODERATOR_ROLES, hasAnyRole } from "@/lib/roles";

type AdminTab = "users" | "deletions" | "models" | "audit";

const ADMIN_TABS: { id: AdminTab; label: string }[] = [
  { id: "users", label: "Users" },
  { id: "deletions", label: "Deletion requests" },
  { id: "models", label: "ML models" },
  { id: "audit", label: "Audit log" },
];

export default function AdminPage() {
  const { user, loading, accessToken } = useCurrentUser();
  const [tab, setTab] = useState<AdminTab>("users");

  if (loading) return <LoadingState />;
  if (!user) return <RequiresLogin />;
  if (!hasAnyRole(user.role, MODERATOR_ROLES)) return <NotAuthorised />;

  const isAdmin = hasAnyRole(user.role, ADMIN_ROLES);

  return (
    <>
      <SiteHeader />
      <main className="mx-auto min-h-[70vh] max-w-6xl px-5 py-14 sm:px-8 sm:py-16">
        <header className="max-w-2xl border-b border-brass-400/20 pb-8">
          <h1 className="font-display text-3xl font-bold text-ivory-100 sm:text-4xl">Admin panel</h1>
          <p className="mt-4 text-ivory-300">
            Privileged platform management. Every action here is recorded in the audit log.
          </p>
        </header>

        <section className="mt-10">
          <h2 className="font-display text-lg font-semibold text-ivory-100">Moderation</h2>
          <div className="mt-4 grid gap-5 sm:grid-cols-2">
            <Link href="/dashboard/reports">
              <Card className="h-full transition-colors hover:border-saffron-500/40">
                <p className="font-display font-semibold text-ivory-100">Report moderation queue</p>
                <p className="mt-2 text-sm text-ivory-300">
                  Review submitted incident reports, check for duplicates, and decide what becomes public.
                </p>
              </Card>
            </Link>
            <Link href="/dashboard/temples">
              <Card className="h-full transition-colors hover:border-saffron-500/40">
                <p className="font-display font-semibold text-ivory-100">Temple verification queue</p>
                <p className="mt-2 text-sm text-ivory-300">
                  Verify, reject, or request more evidence for submitted temple records.
                </p>
              </Card>
            </Link>
          </div>
        </section>

        {isAdmin ? (
          <section className="mt-12">
            <h2 className="font-display text-lg font-semibold text-ivory-100">Administration</h2>
            <nav className="mt-4 flex gap-1 border-b border-brass-400/20">
              {ADMIN_TABS.map((t) => (
                <button
                  key={t.id}
                  onClick={() => setTab(t.id)}
                  className={clsx(
                    "border-b-2 px-3.5 py-2.5 text-sm transition-colors",
                    tab === t.id
                      ? "border-saffron-500 text-ivory-100"
                      : "border-transparent text-ivory-300 hover:text-ivory-100"
                  )}
                >
                  {t.label}
                </button>
              ))}
            </nav>
            <div className="mt-6">
              {tab === "users" && <UserManagementPanel accessToken={accessToken} currentUserId={user.id} />}
              {tab === "deletions" && <DeletionRequestsPanel accessToken={accessToken} />}
              {tab === "models" && <MlModelsPanel accessToken={accessToken} />}
              {tab === "audit" && <AuditLogPanel accessToken={accessToken} />}
            </div>
          </section>
        ) : (
          <p className="mt-12 text-sm text-ivory-300/60">
            User management, deletion requests, ML model governance and the audit log require the Administrator
            role.
          </p>
        )}
      </main>
      <SiteFooter />
    </>
  );
}
