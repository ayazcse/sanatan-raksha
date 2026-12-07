import { SiteHeader } from "@/components/layout/SiteHeader";
import { SiteFooter } from "@/components/layout/SiteFooter";

/**
 * Standard shell for public content pages (not the homepage, not the
 * authenticated dashboard — see DashboardShell for that). Keeps nav/footer
 * and content width consistent across every public route.
 */
export function PageShell({
  title,
  description,
  children,
}: {
  title: string;
  description?: string;
  children: React.ReactNode;
}) {
  return (
    <>
      <SiteHeader />
      <main className="mx-auto min-h-[60vh] max-w-7xl px-5 py-14 sm:px-8 sm:py-20">
        <header className="max-w-2xl border-b border-brass-400/20 pb-8">
          <h1 className="font-display text-3xl font-bold text-ivory-100 sm:text-4xl">{title}</h1>
          {description && <p className="mt-4 text-ivory-300">{description}</p>}
        </header>
        <div className="pt-10">{children}</div>
      </main>
      <SiteFooter />
    </>
  );
}
