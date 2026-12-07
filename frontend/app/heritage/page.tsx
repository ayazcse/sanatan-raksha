import { SiteHeader } from "@/components/layout/SiteHeader";
import { SiteFooter } from "@/components/layout/SiteFooter";
import { Card } from "@/components/ui/Card";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";

export const metadata = { title: "Heritage Preservation Archive" };

type HeritageRecord = {
  id: string; title: string; document_type: string; language: string | null;
  source_url: string; source_attribution: string; license: string;
  copyright_notes: string | null; research_notes: string | null; verification_status: string;
};
const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export default async function HeritagePage() {
  let records: HeritageRecord[] = [];
  let error = false;
  try {
    const res = await fetch(`${API_URL}/api/v1/heritage/documents?page_size=50`, { cache: "no-store" });
    if (!res.ok) throw new Error("API unavailable");
    const data = await res.json();
    records = data.items;
  } catch { error = true; }

  return <>
    <SiteHeader />
    <main className="mx-auto min-h-[60vh] max-w-5xl px-5 py-14 sm:px-8 sm:py-20">
      <header className="max-w-3xl border-b border-brass-400/20 pb-8">
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-saffron-400">Module H · Archive</p>
        <h1 className="mt-3 font-display text-3xl font-bold text-ivory-100 sm:text-4xl">Heritage Preservation Archive</h1>
        <p className="mt-4 text-ivory-300">A source-attributed catalogue of manuscripts, inscriptions, photographs and research materials. Only moderator-verified entries appear publicly.</p>
      </header>
      <div className="pt-10">
        {error && <ErrorState message="The archive could not be loaded. Please try again shortly." />}
        {!error && records.length === 0 && <EmptyState title="No verified archive entries yet" description="Contributors can submit links to existing public sources. Every entry is reviewed before publication. Direct file uploads and OCR are not enabled in this MVP." />}
        <div className="space-y-5">
          {records.map((record) => <Card key={record.id}>
            <div className="flex flex-wrap items-start justify-between gap-3">
              <h2 className="font-display text-lg font-semibold text-ivory-100">{record.title}</h2>
              <span className="rounded-full border border-brass-400/30 px-3 py-1 text-xs text-brass-300">{record.document_type}</span>
            </div>
            <p className="mt-3 text-sm text-ivory-300">Source: {record.source_attribution} · Licence: {record.license}{record.language ? ` · ${record.language}` : ""}</p>
            {record.copyright_notes && <p className="mt-2 text-xs text-ivory-300/70">{record.copyright_notes}</p>}
            <a href={record.source_url} target="_blank" rel="noopener noreferrer" className="mt-4 inline-block text-sm text-saffron-400 hover:text-saffron-200">Open original source ↗</a>
          </Card>)}
        </div>
        <p className="mt-10 text-xs text-ivory-300/50">Entries retain source attribution and stated licence. Inclusion does not independently establish authenticity or ownership.</p>
      </div>
    </main>
    <SiteFooter />
  </>;
}
