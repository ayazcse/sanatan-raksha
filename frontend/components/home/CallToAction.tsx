import { LinkButton } from "@/components/ui/Button";

export function CallToAction() {
  return (
    <section className="border-t border-brass-400/15">
      <div className="mx-auto max-w-7xl px-5 py-20 sm:px-8">
        <div className="rounded-sm border border-saffron-500/30 bg-gradient-to-br from-navy-800 to-navy-900 px-8 py-14 text-center sm:px-16">
          <h2 className="mx-auto max-w-2xl font-display text-3xl font-bold text-ivory-100 sm:text-4xl">
            Help build a record worth trusting.
          </h2>
          <p className="mx-auto mt-4 max-w-xl text-ivory-300">
            Devotees, researchers, temple representatives and community organisations are all
            welcome to contribute — every submission is reviewed before it's published.
          </p>
          <div className="mt-8 flex flex-wrap justify-center gap-4">
            <LinkButton href="/register" size="lg">
              Create your account
            </LinkButton>
            <LinkButton href="/about" variant="secondary" size="lg">
              Read about the platform
            </LinkButton>
          </div>
        </div>
      </div>
    </section>
  );
}
