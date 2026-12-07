import { notFound } from "next/navigation";
import { SiteHeader } from "@/components/layout/SiteHeader";
import { SiteFooter } from "@/components/layout/SiteFooter";
import { VerificationBadge } from "@/components/ui/VerificationBadge";
import { HERITAGE_CATEGORY_LABELS, getTempleBySlug } from "@/lib/temples-api";

// Route param is named [id] per the spec's required route list, but the
// value we actually look up by is the temple's slug — a readable permalink
// rather than a bare UUID. `/api/v1/temples/{id}` (by UUID) also exists on
// the backend for API consumers that already have the id.
export default async function TempleDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const temple = await getTempleBySlug(id);

  if (!temple) notFound();

  return (
    <>
      <SiteHeader />
      <main className="mx-auto min-h-[60vh] max-w-4xl px-5 py-14 sm:px-8 sm:py-20">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-brass-400/20 pb-8">
          <div>
            <p className="font-display text-sm text-brass-400">
              {HERITAGE_CATEGORY_LABELS[temple.heritage_category] ?? temple.heritage_category}
            </p>
            <h1 className="mt-2 font-display text-3xl font-bold text-ivory-100 sm:text-4xl">
              {temple.name}
            </h1>
            <p className="mt-2 text-ivory-300">
              {temple.district}, {temple.state}
              {temple.historical_period ? ` · ${temple.historical_period}` : ""}
            </p>
          </div>
          <VerificationBadge status={temple.verification_status} />
        </div>

        <div className="prose-sanatan mt-10 space-y-8">
          {temple.historical_background && (
            <section>
              <h2 className="font-display text-xl font-semibold text-ivory-100">
                Historical background
              </h2>
              <p className="mt-3 leading-relaxed text-ivory-300">{temple.historical_background}</p>
            </section>
          )}

          {temple.architecture_details && (
            <section>
              <h2 className="font-display text-xl font-semibold text-ivory-100">
                Architecture & heritage
              </h2>
              <p className="mt-3 leading-relaxed text-ivory-300">{temple.architecture_details}</p>
            </section>
          )}

          {temple.accessibility_info && (
            <section>
              <h2 className="font-display text-xl font-semibold text-ivory-100">Accessibility</h2>
              <p className="mt-3 leading-relaxed text-ivory-300">{temple.accessibility_info}</p>
            </section>
          )}

          {temple.address && (
            <section>
              <h2 className="font-display text-xl font-semibold text-ivory-100">Address</h2>
              <p className="mt-3 text-ivory-300">{temple.address}</p>
              {temple.latitude && temple.longitude && (
                <p className="mt-1 text-sm text-ivory-300/60">
                  {temple.coordinates_verified ? "Verified coordinates" : "Unverified coordinates"}:{" "}
                  {temple.latitude.toFixed(5)}, {temple.longitude.toFixed(5)}
                </p>
              )}
            </section>
          )}

          {temple.official_website && (
            <section>
              <h2 className="font-display text-xl font-semibold text-ivory-100">Official website</h2>
              <a
                href={temple.official_website}
                target="_blank"
                rel="noopener noreferrer"
                className="mt-3 inline-block text-saffron-400 hover:text-saffron-200"
              >
                {temple.official_website}
              </a>
            </section>
          )}

          <section>
            <h2 className="font-display text-xl font-semibold text-ivory-100">Sources</h2>
            {temple.sources.length === 0 ? (
              <p className="mt-3 text-sm text-ivory-300/70">
                No sources have been attached to this record yet.
              </p>
            ) : (
              <ul className="mt-3 space-y-2">
                {temple.sources.map((src) => (
                  <li key={src.id} className="text-sm text-ivory-300">
                    {src.source_url ? (
                      <a
                        href={src.source_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-saffron-400 hover:text-saffron-200"
                      >
                        {src.source_name}
                      </a>
                    ) : (
                      src.source_name
                    )}
                    {src.note && <span className="text-ivory-300/60"> — {src.note}</span>}
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      </main>
      <SiteFooter />
    </>
  );
}
