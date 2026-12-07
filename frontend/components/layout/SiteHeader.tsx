"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Menu, X } from "lucide-react";
import { LinkButton } from "@/components/ui/Button";
import { useCurrentUser } from "@/lib/use-current-user";
import { clearTokens } from "@/lib/auth-client";
import { MODERATOR_ROLES, hasAnyRole } from "@/lib/roles";

const NAV_LINKS = [
  { href: "/temples", label: "Temples" },
  { href: "/heritage", label: "Heritage Archive" },\n  { href: "/property-records", label: "Property Records" },
  { href: "/legal", label: "Legal Awareness" },
  { href: "/community", label: "Community" },
  { href: "/ai-assistant", label: "Dharma AI" },
];

export function SiteHeader() {
  const [open, setOpen] = useState(false);
  const { user, loading } = useCurrentUser();
  const router = useRouter();

  function handleLogout() {
    clearTokens();
    setOpen(false);
    router.push("/");
    router.refresh();
  }

  return (
    <header className="sticky top-0 z-50 border-b border-brass-400/15 bg-navy-900/90 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4 sm:px-8">
        <Link href="/" className="flex items-baseline gap-2">
          <span className="font-display text-xl font-bold text-ivory-100 sm:text-2xl">
            Sanatan Raksha
          </span>
          <span className="hidden text-sm text-brass-400 sm:inline">सनातन रक्षा</span>
        </Link>

        <nav className="hidden items-center gap-7 lg:flex">
          {NAV_LINKS.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              className="text-[0.925rem] text-ivory-300 transition-colors hover:text-saffron-400"
            >
              {link.label}
            </Link>
          ))}
        </nav>

        <div className="hidden items-center gap-3 lg:flex">
          {!loading && user ? (
            <>
              {hasAnyRole(user.role, MODERATOR_ROLES) && (
                <LinkButton href="/admin" variant="ghost" size="md">
                  Admin
                </LinkButton>
              )}
              <LinkButton href="/dashboard" variant="secondary" size="md">
                Dashboard
              </LinkButton>
              <button
                onClick={handleLogout}
                className="text-[0.925rem] text-ivory-300 transition-colors hover:text-saffron-400"
              >
                Log out
              </button>
            </>
          ) : (
            <>
              <LinkButton href="/login" variant="ghost" size="md">
                Log in
              </LinkButton>
              <LinkButton href="/register" variant="primary" size="md">
                Join the platform
              </LinkButton>
            </>
          )}
        </div>

        <button
          aria-label={open ? "Close menu" : "Open menu"}
          aria-expanded={open}
          onClick={() => setOpen((v) => !v)}
          className="rounded-sm p-2 text-ivory-200 lg:hidden"
        >
          {open ? <X size={24} /> : <Menu size={24} />}
        </button>
      </div>

      {open && (
        <div className="border-t border-brass-400/15 bg-navy-900 px-5 py-4 lg:hidden">
          <nav className="flex flex-col gap-1">
            {NAV_LINKS.map((link) => (
              <Link
                key={link.href}
                href={link.href}
                onClick={() => setOpen(false)}
                className="rounded-sm px-2 py-2.5 text-ivory-200 hover:bg-ivory-100/5"
              >
                {link.label}
              </Link>
            ))}
            <div className="mt-3 flex flex-col gap-2 border-t border-brass-400/15 pt-3">
              {!loading && user ? (
                <>
                  {hasAnyRole(user.role, MODERATOR_ROLES) && (
                    <LinkButton href="/admin" variant="ghost" size="md">
                      Admin
                    </LinkButton>
                  )}
                  <LinkButton href="/dashboard" variant="secondary" size="md">
                    Dashboard
                  </LinkButton>
                  <button
                    onClick={handleLogout}
                    className="rounded-sm px-2 py-2.5 text-left text-ivory-200 hover:bg-ivory-100/5"
                  >
                    Log out
                  </button>
                </>
              ) : (
                <>
                  <LinkButton href="/login" variant="secondary" size="md">
                    Log in
                  </LinkButton>
                  <LinkButton href="/register" variant="primary" size="md">
                    Join the platform
                  </LinkButton>
                </>
              )}
            </div>
          </nav>
        </div>
      )}
    </header>
  );
}
