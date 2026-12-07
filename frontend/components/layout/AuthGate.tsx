import { SiteHeader } from "@/components/layout/SiteHeader";
import { SiteFooter } from "@/components/layout/SiteFooter";
import { LinkButton } from "@/components/ui/Button";

export function RequiresLogin() {
  return (
    <>
      <SiteHeader />
      <main className="mx-auto flex min-h-[60vh] max-w-xl flex-col items-center justify-center px-5 py-20 text-center">
        <h1 className="font-display text-2xl font-bold text-ivory-100">Log in to continue</h1>
        <p className="mt-3 text-ivory-300">This page is only available to signed-in members.</p>
        <LinkButton href="/login" className="mt-6">
          Log in
        </LinkButton>
      </main>
      <SiteFooter />
    </>
  );
}

export function NotAuthorised() {
  return (
    <>
      <SiteHeader />
      <main className="mx-auto flex min-h-[60vh] max-w-xl flex-col items-center justify-center px-5 py-20 text-center">
        <h1 className="font-display text-2xl font-bold text-ivory-100">Not available for your account</h1>
        <p className="mt-3 text-ivory-300">
          This section requires a role your account doesn&apos;t currently have.
        </p>
        <LinkButton href="/dashboard" className="mt-6" variant="secondary">
          Back to dashboard
        </LinkButton>
      </main>
      <SiteFooter />
    </>
  );
}

export function LoadingState() {
  return (
    <>
      <SiteHeader />
      <main className="flex min-h-[60vh] items-center justify-center px-5">
        <p className="text-ivory-300">Loading…</p>
      </main>
      <SiteFooter />
    </>
  );
}
