import type { Metadata } from "next";
import { LandingFeatures } from "@/components/landing/landing-features";
import { LandingHero } from "@/components/landing/landing-hero";
import { SiteFooter } from "@/components/landing/site-footer";
import { SiteHeader } from "@/components/landing/site-header";

export const metadata: Metadata = {
  title: "DeerFlow — Agent 工作区",
  description:
    "DeerFlow 是面向技能、沙箱执行与长期记忆的 Agent 工作区。",
};

export default function HomePage() {
  return (
    <div className="min-h-dvh">
      <SiteHeader variant="overlay" />
      <LandingHero />
      <LandingFeatures />
      <SiteFooter />
    </div>
  );
}
