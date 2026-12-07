const STEPS = [
  {
    step: "01",
    title: "Submit or search",
    description:
      "Search verified records, or submit a temple detail, legal resource, document or incident report with supporting evidence.",
  },
  {
    step: "02",
    title: "Independent moderation",
    description:
      "A moderator checks evidence and source quality before any submission's status changes from \"submitted\" or \"unverified\".",
  },
  {
    step: "03",
    title: "Verified & cited",
    description:
      "Approved records are published with their sources, verification status and last-updated date — always traceable, never anonymous claims.",
  },
  {
    step: "04",
    title: "Open for correction",
    description:
      "Authorised representatives and researchers can submit corrections with supporting documents at any time.",
  },
];

export function HowItWorks() {
  return (
    <section className="border-y border-brass-400/15 bg-navy-800/40">
      <div className="mx-auto max-w-7xl px-5 py-20 sm:px-8">
        <h2 className="font-display text-3xl font-bold text-ivory-100 sm:text-4xl">
          How a record becomes verified.
        </h2>
        <div className="mt-12 grid gap-10 sm:grid-cols-2 lg:grid-cols-4">
          {STEPS.map((s) => (
            <div key={s.step}>
              <div className="font-display text-sm text-brass-400">{s.step}</div>
              <h3 className="mt-2 font-display text-lg font-semibold text-ivory-100">{s.title}</h3>
              <p className="mt-2.5 text-sm leading-relaxed text-ivory-300">{s.description}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
