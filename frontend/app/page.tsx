import { SiteHeader } from "@/components/layout/SiteHeader";
import { SiteFooter } from "@/components/layout/SiteFooter";
import { Hero } from "@/components/home/Hero";
import { ModulePreviews } from "@/components/home/ModulePreviews";
import { HowItWorks } from "@/components/home/HowItWorks";
import { TrustPrinciples } from "@/components/home/TrustPrinciples";
import { CallToAction } from "@/components/home/CallToAction";

export default function HomePage() {
  return (
    <>
      <SiteHeader />
      <main>
        <Hero />
        <ModulePreviews />
        <HowItWorks />
        <TrustPrinciples />
        <CallToAction />
      </main>
      <SiteFooter />
    </>
  );
}
