import { PageShell } from "@/components/layout/PageShell";

export const metadata = { title: "About" };

export default function AboutPage() {
  return (
    <PageShell
      title="About Sanatan Raksha"
      description="A platform for evidence-based heritage documentation and community support."
    >
      <div className="prose-sanatan space-y-6 text-ivory-300">
        <p>
          Sanatan Raksha exists to give devotees, temple trusts, researchers and community
          organisations a single, reliable place to document Sanatan heritage, track temple
          property and legal records, and understand publicly available law relevant to worship
          and heritage preservation.
        </p>
        <h2 className="font-display text-xl font-semibold text-ivory-100">What we are</h2>
        <p>
          We are a community-oriented, evidence-based documentation platform. Every factual claim
          on this platform — a temple's history, a legal provision, a heritage document — carries a
          citation to its original source. Submissions move through moderation before they are
          shown as verified, and we clearly distinguish fact, allegation, opinion and pending
          investigation at every step.
        </p>
        <h2 className="font-display text-xl font-semibold text-ivory-100">What we are not</h2>
        <p>
          Sanatan Raksha is not a platform for collective blame, religious profiling, or vigilante
          coordination. Our incident-reporting system records events — what happened, where and
          when — with evidence. It never records or infers the religion, caste or ethnicity of an
          alleged perpetrator, and it never presumes guilt based on identity. Reports remain
          unverified allegations until independent moderation confirms them with evidence, and
          reporter identities and sensitive evidence are never published.
        </p>
        <h2 className="font-display text-xl font-semibold text-ivory-100">Who this is for</h2>
        <p>
          Temple trusts seeking a structured way to record property and legal history; researchers
          and heritage conservators who need citable archive material; devotees who want reliable,
          sourced information about temples and applicable law; and community organisations
          coordinating restoration or legal aid efforts.
        </p>
        <h2 className="font-display text-xl font-semibold text-ivory-100">How accuracy is maintained</h2>
        <p>
          Every record carries a verification status — unverified, pending review, verified,
          rejected, or needs more evidence — and a last-updated date. Moderators review evidence
          quality before promoting a record's status, and every status change is logged in an
          auditable trail. Authorised temple representatives and researchers can submit corrections
          with supporting documents at any time.
        </p>
      </div>
    </PageShell>
  );
}
