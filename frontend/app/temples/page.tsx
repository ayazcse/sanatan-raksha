import Link from "next/link";
import { SiteHeader } from "@/components/layout/SiteHeader";
import { SiteFooter } from "@/components/layout/SiteFooter";
import { TempleFilterBar } from "@/components/temples/TempleFilterBar";
import { VerificationBadge } from "@/components/ui/VerificationBadge";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";
import { HERITAGE_CATEGORY_LABELS, searchTemples } from "@/lib/temples-api";

export const metadata = { title: "Temple Directory" };

export default async function TemplesPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | undefined>>;
}) {
  const params = await searchParams;

  let result;
  let error: string | null = null;
  try {
    result = await searchTemples({
      q: params.q,
      state: params.state,
      heritage_category: params.heritage_category,
    });
  } catch {
    error = "We couldn't load the temple directory right now. Please try again shortly.";
  }

  return (
    <>
      <SiteHeader />
      <main className="mx-auto min-h-[60vh] max-w-7xl px-5 py-14 sm:px-8 sm:py-20">
        <header className="max-w-2xl border-b border-brass-400/20 pb-8">
          <h1 className="font-display text-3xl font-bold text-ivory-100 sm:text-4xl">
            Temple Directory
          </h1>
          <p className="mt-4 text-ivory-300">
            Every entry carries its verification status and sources. Unverified submissions are
            shown as such — never presented as confirmed fact.
          </p>
        </header>

        <div className="pt-10">
          <TempleFilterBar />

          <div className="mt-10">
            {error && <ErrorState message={error} />}

            {result && result.total === 0 && (
              <EmptyState
                title="No matching temples yet"
                description="Try a different search, or be the first to submit a source-backed record for this temple."
              />
            )}

            {result && result.total > 0 && (
              <>
                <p className="mb-5 text-sm text-ivory-300/70">
                  {result.total} record{result.total === 1 ? "" : "s"}
                </p>
                <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
                  {result.items.map((temple) => (
                    <Link
                      key={temple.id}
                      href={`/temples/${temple.slug}`}
                      className="block rounded-sm border border-brass-400/20 bg-navy-800/60 p-6 transition-colors hover:border-saffron-500/40"
                    >
                      <div className="flex items-start justify-between gap-3">
                        <h2 className="font-display text-lg font-semibold text-ivory-100">
                          {temple.name}
                        </h2>
                        <VerificationBadge status={temple.verification_status} />
                      </div>
                      <p className="mt-2 text-sm text-ivory-300">
                        {temple.district}, {temple.state}
                      </p>
                      <p className="mt-3 text-xs text-brass-400">
                        {HERITAGE_CATEGORY_LABELS[temple.heritage_category] ?? temple.heritage_category}
                      </p>
                    </Link>
                  ))}
                </div>
              </>
            )}
          </div>
        </div>
      </main>
      <SiteFooter />
    </>
  );
}
