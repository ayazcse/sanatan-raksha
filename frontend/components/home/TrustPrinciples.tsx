const PRINCIPLES = [
  {
    title: "Evidence before status",
    description:
      "A submitted report or document is never shown as verified fact. Status changes only through moderation, and every change is logged.",
  },
  {
    title: "No identity-based accusation",
    description:
      "Incident reports record what happened, where and when — never an alleged perpetrator's religion, caste or community. The platform documents events and individual actions, not groups.",
  },
  {
    title: "Privacy by default",
    description:
      "Reporter identities, personal contact details and unresolved evidence are never exposed publicly. Anonymous reporting is supported where legally and technically feasible.",
  },
  {
    title: "Sources, always",
    description:
      "Every heritage, legal or archive entry carries a citation. Dharma AI cites its sources and says plainly when evidence is unavailable, rather than guessing.",
  },
];

export function TrustPrinciples() {
  return (
    <section className="mx-auto max-w-7xl px-5 py-20 sm:px-8">
      <div className="max-w-2xl">
        <h2 className="font-display text-3xl font-bold text-ivory-100 sm:text-4xl">
          Built on principles, not just policy.
        </h2>
        <p className="mt-4 text-ivory-300">
          These rules are enforced in how the platform is built, not only written in a policy
          document.
        </p>
      </div>
      <dl className="mt-12 grid gap-x-10 gap-y-10 sm:grid-cols-2">
        {PRINCIPLES.map((p) => (
          <div key={p.title} className="border-l-2 border-verdigris-500 pl-5">
            <dt className="font-display text-lg font-semibold text-ivory-100">{p.title}</dt>
            <dd className="mt-2 text-[0.95rem] leading-relaxed text-ivory-300">{p.description}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
