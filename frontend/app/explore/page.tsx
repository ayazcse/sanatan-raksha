import { PageShell } from "@/components/layout/PageShell";
import { Card } from "@/components/ui/Card";
import { Landmark, Scale, ShieldAlert, Sparkles, Users, BarChart3 } from "lucide-react";
import Link from "next/link";

export const metadata = { title: "Explore" };

const SECTIONS = [
  {
    icon: Landmark,
    title: "Temple directory",
    description: "Search temples by state, district, heritage category and verification status.",
    href: "/temples",
  },
  {
    icon: Scale,
    title: "Legal awareness centre",
    description: "Constitutional provisions, laws and court judgments relevant to heritage and worship.",
    href: "/legal",
  },
  {
    icon: ShieldAlert,
    title: "Community incident reports",
    description: "Moderator-reviewed reports of damage, vandalism and access difficulties.",
    href: "/reports",
  },
  {
    icon: Users,
    title: "Community resource directory",
    description: "Temple trusts, heritage conservation bodies, legal aid and research institutions.",
    href: "/community",
  },
  {
    icon: Sparkles,
    title: "Dharma AI assistant",
    description: "Ask about heritage, history and documented law, with cited sources.",
    href: "/ai-assistant",
  },
  {
    icon: BarChart3,
    title: "Platform dashboard",
    description: "Live, real aggregate statistics calculated from the database.",
    href: "/dashboard",
  },
];

export default function ExplorePage() {
  return (
    <PageShell
      title="Explore Sanatan Raksha"
      description="Every module below is backed by real, source-cited records in the database."
    >
      <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
        {SECTIONS.map((s) => (
          <Link key={s.href} href={s.href}>
            <Card className="h-full transition-colors hover:border-saffron-500/40">
              <s.icon className="text-saffron-400" size={22} strokeWidth={1.75} />
              <h2 className="mt-4 font-display text-lg font-semibold text-ivory-100">{s.title}</h2>
              <p className="mt-2 text-sm text-ivory-300">{s.description}</p>
            </Card>
          </Link>
        ))}
      </div>
    </PageShell>
  );
}
