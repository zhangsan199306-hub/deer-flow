import Link from "next/link";

export function LandingHero() {
  return (
    <section className="landing-hero relative isolate min-h-[calc(100dvh-3.5rem)] overflow-hidden">
      <div className="landing-hero-bg" aria-hidden />
      <div className="landing-hero-grid" aria-hidden />
      <div className="landing-hero-orb landing-hero-orb-a" aria-hidden />
      <div className="landing-hero-orb landing-hero-orb-b" aria-hidden />

      <div className="relative z-10 mx-auto flex min-h-[calc(100dvh-3.5rem)] max-w-6xl flex-col justify-center px-5 py-20 sm:px-8 sm:py-24">
        <p className="landing-fade-up font-[family-name:var(--font-display)] text-5xl font-semibold tracking-tight text-[#eaf7f0] sm:text-7xl md:text-8xl">
          DeerFlow
        </p>
        <h1 className="landing-fade-up landing-delay-1 mt-6 max-w-2xl font-[family-name:var(--font-display)] text-2xl font-medium tracking-tight text-[#d7ebe1] sm:text-3xl md:text-4xl">
          面向技能、沙箱与记忆的 Agent 工作区
        </h1>
        <p className="landing-fade-up landing-delay-2 mt-5 max-w-xl text-base leading-relaxed text-[#9eb5aa] sm:text-lg">
          给 DeerFlow 一个目标。它会加载合适能力，在可控环境中执行，并把重要信息留给下次。
        </p>

        <div className="landing-fade-up landing-delay-3 mt-10 flex flex-wrap items-center gap-3">
          <Link
            href="/workspace/chats"
            className="rounded-md bg-[#3dba8f] px-5 py-2.5 text-sm font-semibold text-[#042117] transition hover:brightness-110"
          >
            开始对话
          </Link>
          <Link
            href="/zh/docs"
            className="rounded-md border border-white/20 bg-white/5 px-5 py-2.5 text-sm text-[#e8f5ee] transition hover:border-white/40 hover:bg-white/10"
          >
            文档
          </Link>
          <Link
            href="/blog"
            className="rounded-md px-4 py-2.5 text-sm text-[#9eb5aa] transition hover:text-[#e8f5ee]"
          >
            博客
          </Link>
        </div>
      </div>
    </section>
  );
}
