import { LinkButton } from "@/components/ui/Button";
import { Suspense } from "react";
import { StatsStrip } from "@/components/home/StatsStrip";

export function Hero() {
  return (
    <section className="relative overflow-hidden border-b border-brass-400/15">
      <div className="heritage-motif pointer-events-none absolute inset-0 opacity-[0.06]" />
      <div
        className="pointer-events-none absolute -right-40 -top-40 h-[520px] w-[520px] rounded-full opacity-[0.14] blur-3xl"
        style={{ background: "radial-gradient(circle, #E27E1F 0%, transparent 70%)" }}
      />

      <div className="relative mx-auto max-w-7xl px-5 pb-20 pt-16 sm:px-8 sm:pt-24">
        <div className="grid gap-14 lg:grid-cols-[1.15fr_0.85fr] lg:items-end">
          <div>
            <p className="font-display text-base text-saffron-400 sm:text-lg">सनातन रक्षा</p>
            <h1 className="mt-4 max-w-2xl font-display text-[2.6rem] font-bold leading-[1.08] text-ivory-100 sm:text-6xl">
              Heritage deserves evidence, not noise.
            </h1>
            <p className="mt-6 max-w-xl text-lg leading-relaxed text-ivory-300">
              Sanatan Raksha documents temple heritage, tracks property and legal records, and
              gives devotees, researchers and temple trusts a single, source-cited place to
              understand what is verified, what is alleged, and what is still unknown.
            </p>
            <div className="mt-9 flex flex-wrap gap-4">
              <LinkButton href="/register" size="lg">
                Join the platform
              </LinkButton>
              <LinkButton href="/explore" variant="secondary" size="lg">
                Explore the archive
              </LinkButton>
            </div>
          </div>

          <div className="rounded-sm border border-brass-400/25 bg-navy-800/70 p-7">
            <p className="text-sm font-medium text-brass-400">Live platform statistics</p>
            <div className="mt-5">
              <Suspense
                fallback={<div className="h-20 animate-pulse rounded-sm bg-navy-700/50" />}
              >
                <StatsStrip />
              </Suspense>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
