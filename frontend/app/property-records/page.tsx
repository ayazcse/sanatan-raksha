import { SiteHeader } from "@/components/layout/SiteHeader";
import { SiteFooter } from "@/components/layout/SiteFooter";
import { Card } from "@/components/ui/Card";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";

export const metadata = { title: "Property & Public Records" };
type PropertyRecord = {
  id: string; title: string; description: string | null; record_type: string;
  case_reference_number: string | null; court_or_authority_name: string | null;
  source_url: string | null; verification_status: string;
};
const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export default async function PropertyRecordsPage() {
  let records: PropertyRecord[] = [];
  let error = false;
  try {
    const res = await fetch(`${API_URL}/api/v1/property-records?page_size=50`, { cache: "no-store" });
    if (!res.ok) throw new Error("API unavailable");
    records = (await res.json()).items;
  } catch { error = true; }
  return <>
    <SiteHeader />
    <main className="mx-auto min-h-[60vh] max-w-5xl px-5 py-14 sm:px-8 sm:py-20">
      <header className="max-w-3xl border-b border-brass-400/20 pb-8">
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-saffron-400">Module D · Public records</p>
        <h1 className="mt-3 font-display text-3xl font-bold text-ivory-100 sm:text-4xl">Property & Legal Records</h1>
        <p className="mt-4 text-ivory-300">A carefully reviewed index of official public records and cited case references. A submission is not proof of title, possession, encroachment or wrongdoing.</p>
      </header>
      <div className="pt-10">
        {error && <ErrorState message="Property records could not be loaded. Please try again shortly." />}
        {!error && records.length === 0 && <EmptyState title="No verified public records yet" description="New submissions remain private to the contributor and moderators until reviewed. Only verified official records are shown publicly." />}
        <div className="space-y-5">
          {records.map((record) => <Card key={record.id}>
            <div className="flex flex-wrap items-start justify-between gap-3">
              <h2 className="font-display text-lg font-semibold text-ivory-100">{record.title}</h2>
              <span className="rounded-full border border-brass-400/30 px-3 py-1 text-xs text-brass-300">Verified official record</span>
            </div>
            {record.description && <p className="mt-3 text-sm text-ivory-300">{record.description}</p>}
            <p className="mt-3 text-xs text-ivory-300/70">{record.court_or_authority_name ?? "Public authority"}{record.case_reference_number ? ` · Ref: ${record.case_reference_number}` : ""}</p>
            {record.source_url && <a href={record.source_url} target="_blank" rel="noopener noreferrer" className="mt-4 inline-block text-sm text-saffron-400 hover:text-saffron-200">View original source ↗</a>}
          </Card>)}
        </div>
        <p className="mt-10 text-xs text-ivory-300/50">This is a source index, not legal advice or a land-title verification service. Consult a qualified lawyer and competent authority for case-specific decisions.</p>
      </div>
    </main>
    <SiteFooter />
  </>;
}
