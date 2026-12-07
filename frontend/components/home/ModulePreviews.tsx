import Link from "next/link";
import { Landmark, Scale, ShieldAlert, Sparkles, type LucideIcon } from "lucide-react";

interface Module {
  icon: LucideIcon;
  title: string;
  description: string;
  href: string;
  linkLabel: string;
}

const MODULES: Module[] = [
  {
    icon: Landmark,
    title: "Temple & heritage discovery",
    description:
      "A searchable directory of temples with history, architecture and accessibility details — every entry carries its sources and a verification status, never an unsourced claim.",
    href: "/temples",
    linkLabel: "Browse temples",
  },
  {
    icon: ShieldAlert,
    title: "Community reporting",
    description:
      "Report damage, vandalism or access difficulties affecting a heritage site. Reports enter moderation before any status beyond \"submitted\" is assigned — an allegation is never shown as confirmed fact.",
    href: "/reports",
    linkLabel: "View reporting process",
  },
  {
    icon: Scale,
    title: "Legal awareness centre",
    description:
      "Constitutional provisions, laws, and publicly available court judgments relevant to heritage and worship — each entry cites its original source and jurisdiction.",
    href: "/legal",
    linkLabel: "Browse legal resources",
  },
  {
    icon: Sparkles,
    title: "Dharma AI assistant",
    description:
      "Ask about heritage, history or documented law in Hindi or English. Dharma AI cites its sources, distinguishes fact from allegation, and says plainly when it doesn't know.",
    href: "/ai-assistant",
    linkLabel: "Talk to Dharma AI",
  },
];

export function ModulePreviews() {
  return (
    <section className="mx-auto max-w-7xl px-5 py-20 sm:px-8">
      <div className="max-w-2xl">
        <h2 className="font-display text-3xl font-bold text-ivory-100 sm:text-4xl">
          One platform, four ways to help preserve what matters.
        </h2>
      </div>

      <div className="mt-12 grid gap-px overflow-hidden rounded-sm border border-brass-400/20 bg-brass-400/20 sm:grid-cols-2">
        {MODULES.map((mod) => (
          <div key={mod.title} className="bg-navy-900 p-8">
            <mod.icon className="text-saffron-400" size={26} strokeWidth={1.75} />
            <h3 className="mt-5 font-display text-xl font-semibold text-ivory-100">{mod.title}</h3>
            <p className="mt-3 text-[0.95rem] leading-relaxed text-ivory-300">{mod.description}</p>
            <Link
              href={mod.href}
              className="mt-5 inline-block text-sm font-medium text-saffron-400 hover:text-saffron-200"
            >
              {mod.linkLabel}
            </Link>
          </div>
        ))}
      </div>
    </section>
  );
}
