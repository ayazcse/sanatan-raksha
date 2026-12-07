"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import clsx from "clsx";
import { SiteHeader } from "@/components/layout/SiteHeader";
import { SiteFooter } from "@/components/layout/SiteFooter";
import { CurrentUser } from "@/lib/api";
import { ANALYST_ROLES, ROLE_LABELS, hasAnyRole } from "@/lib/roles";

const NAV_ITEMS: { href: string; label: string; exact?: boolean; roles?: string[] }[] = [
  { href: "/dashboard", label: "Overview", exact: true },
  { href: "/dashboard/reports", label: "Reports" },
  { href: "/dashboard/temples", label: "Temples" },
  { href: "/dashboard/documents", label: "Documents" },
  { href: "/dashboard/analytics", label: "Analytics", roles: ANALYST_ROLES },
  { href: "/dashboard/settings", label: "Settings" },
];

export function DashboardShell({
  user,
  heading,
  description,
  children,
}: {
  user: CurrentUser | null;
  heading: string;
  description?: string;
  children: React.ReactNode;
}) {
  const pathname = usePathname();

  return (
    <>
      <SiteHeader />
      <div className="mx-auto flex min-h-[70vh] max-w-7xl flex-col gap-10 px-5 py-12 sm:px-8 lg:flex-row lg:gap-14 lg:py-16">
        <aside className="lg:w-56 lg:flex-shrink-0">
          <div className="pb-5">
            <p className="font-display text-base font-semibold text-brass-400">Dashboard</p>
            {user && (
              <p className="mt-1.5 text-sm text-ivory-300/80">
                {user.full_name}
                <span className="text-ivory-300/50"> · {ROLE_LABELS[user.role] ?? user.role}</span>
              </p>
            )}
          </div>
          <nav className="flex gap-1 overflow-x-auto border-t border-brass-400/15 lg:mt-1 lg:flex-col lg:overflow-visible lg:border-t-0">
            {NAV_ITEMS.filter((item) => !item.roles || hasAnyRole(user?.role, item.roles)).map((item) => {
              const active = item.exact ? pathname === item.href : pathname.startsWith(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={clsx(
                    "whitespace-nowrap border-b-2 px-3.5 py-2.5 text-sm transition-colors lg:border-b-0 lg:border-l-2 lg:px-3.5",
                    active
                      ? "border-saffron-500 bg-saffron-500/10 text-ivory-100"
                      : "border-transparent text-ivory-300 hover:text-ivory-100"
                  )}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>
        </aside>

        <div className="min-w-0 flex-1">
          <header className="max-w-2xl border-b border-brass-400/20 pb-6">
            <h1 className="font-display text-2xl font-bold text-ivory-100 sm:text-3xl">{heading}</h1>
            {description && <p className="mt-2 text-sm text-ivory-300 sm:text-base">{description}</p>}
          </header>
          <div className="pt-8">{children}</div>
        </div>
      </div>
      <SiteFooter />
    </>
  );
}
