import Link from "next/link";

const COLUMNS: { title: string; links: { href: string; label: string }[] }[] = [
  {
    title: "Platform",
    links: [
      { href: "/explore", label: "Explore" },
      { href: "/temples", label: "Temple directory" },
      { href: "/heritage", label: "Heritage archive" },
      { href: "/legal", label: "Legal awareness centre" },
    ],
  },
  {
    title: "Community",
    links: [
      { href: "/reports", label: "Incident reports" },
      { href: "/reports/submit", label: "Submit a report" },
      { href: "/community", label: "Resource directory" },
      { href: "/ai-assistant", label: "Dharma AI assistant" },
    ],
  },
  {
    title: "Platform policy",
    links: [
      { href: "/about", label: "About Sanatan Raksha" },
      { href: "/privacy", label: "Privacy policy" },
      { href: "/terms", label: "Terms of service" },
    ],
  },
];

export function SiteFooter() {
  return (
    <footer className="border-t border-brass-400/15 bg-navy-900">
      <div className="mx-auto max-w-7xl px-5 py-14 sm:px-8">
        <div className="grid grid-cols-2 gap-10 sm:grid-cols-4">
          <div className="col-span-2 sm:col-span-1">
            <div className="font-display text-lg font-bold text-ivory-100">Sanatan Raksha</div>
            <p className="mt-3 max-w-[32ch] text-sm leading-relaxed text-ivory-300">
              Protecting our heritage. Preserving our rights. Empowering our future.
            </p>
          </div>
          {COLUMNS.map((col) => (
            <div key={col.title}>
              <div className="text-sm font-semibold text-brass-400">{col.title}</div>
              <ul className="mt-3 space-y-2.5">
                {col.links.map((link) => (
                  <li key={link.href}>
                    <Link
                      href={link.href}
                      className="text-sm text-ivory-300 transition-colors hover:text-saffron-400"
                    >
                      {link.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        <div className="rule-dotted mt-12 text-brass-400/40" />

        <div className="mt-6 flex flex-col gap-3 text-xs text-ivory-300/70 sm:flex-row sm:items-center sm:justify-between">
          <p>
            © {new Date().getFullYear()} Sanatan Raksha. Records are evidence-based and subject to
            independent verification — see our{" "}
            <Link href="/terms" className="underline decoration-brass-400/50 underline-offset-2">
              verification principles
            </Link>
            .
          </p>
          <p>Built for devotees, temple trusts, researchers and community organisations.</p>
        </div>
      </div>
    </footer>
  );
}
