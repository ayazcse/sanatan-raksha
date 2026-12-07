import { SiteHeader } from "@/components/layout/SiteHeader";
import { SiteFooter } from "@/components/layout/SiteFooter";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";
import { Card, Badge } from "@/components/ui/Card";
import { LEGAL_CATEGORY_LABELS, searchLegalResources } from "@/lib/legal-api";

export const metadata = { title: "Legal Awareness Centre" };

export default async function LegalPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | undefined>>;
}) {
  const params = await searchParams;
  let result;
  let error: string | null = null;
  try {
    result = await searchLegalResources({ category: params.category, q: params.q });
  } catch {
    error = "We couldn't load the legal awareness centre right now. Please try again shortly.";
  }

  return (
    <>
      <SiteHeader />
      <main className="mx-auto min-h-[60vh] max-w-5xl px-5 py-14 sm:px-8 sm:py-20">
        <header className="max-w-2xl border-b border-brass-400/20 pb-8">
          <h1 className="font-display text-3xl font-bold text-ivory-100 sm:text-4xl">
            Legal Awareness Centre
          </h1>
          <p className="mt-4 text-ivory-300">
            Constitutional provisions, laws, government notifications and publicly available court
            judgments relevant to heritage and worship. Every entry cites its original source — this
            is factual information, not legal advice.
          </p>
        </header>

        <div className="pt-10">
          {error && <ErrorState message={error} />}

          {result && result.total === 0 && (
            <EmptyState
              title="No legal resources published yet"
              description="This centre is populated and reviewed by our moderation team from official sources such as India Code, eCourts and government notifications."
            />
          )}

          {result && result.total > 0 && (
            <div className="space-y-5">
              {result.items.map((res) => (
                <Card key={res.id}>
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <h2 className="font-display text-lg font-semibold text-ivory-100">
                      {res.title}
                    </h2>
                    <Badge tone="neutral">
                      {LEGAL_CATEGORY_LABELS[res.category] ?? res.category}
                    </Badge>
                  </div>
                  <p className="mt-3 text-sm leading-relaxed text-ivory-300">
                    {res.short_explanation}
                  </p>
                  <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-ivory-300/60">
                    <span>Source: {res.source_organisation}</span>
                    <span>Jurisdiction: {res.jurisdiction}</span>
                    {res.last_verified_date && <span>Last verified: {res.last_verified_date}</span>}
                  </div>
                  <a
                    href={res.original_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="mt-3 inline-block text-sm text-saffron-400 hover:text-saffron-200"
                  >
                    View original source
                  </a>
                </Card>
              ))}
            </div>
          )}

          <p className="mt-10 text-xs text-ivory-300/50">
            This information is provided for general awareness and does not constitute legal
            advice. Consult a qualified lawyer for guidance on a specific matter.
          </p>
        </div>
      </main>
      <SiteFooter />
    </>
  );
}
