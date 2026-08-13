import Link from "next/link";

const features = [
  {
    title: "技能",
    body: "任务需要时再加载模块化能力，保持上下文干净、专注。",
  },
  {
    title: "沙箱",
    body: "在清晰边界内执行工具，副作用可在对话中检查。",
  },
  {
    title: "记忆",
    body: "跨轮次保留项目事实，不必反复向 Agent 交代背景。",
  },
];

export function LandingFeatures() {
  return (
    <section
      id="capabilities"
      className="border-t border-[var(--border)] bg-[var(--panel)]"
    >
      <div className="mx-auto max-w-6xl px-5 py-20 sm:px-8 sm:py-24">
        <p className="text-[11px] tracking-[0.18em] text-[var(--muted)]">
          核心能力
        </p>
        <h2 className="mt-3 max-w-xl font-[family-name:var(--font-display)] text-3xl tracking-tight sm:text-4xl">
          为真正干活的 Agent 而建
        </h2>
        <p className="mt-4 max-w-2xl text-[var(--muted)]">
          DeerFlow 保持工作区安静、执行面诚实：用技能专业化，用沙箱行动，用记忆延续。
        </p>

        <ul className="mt-14 grid gap-10 sm:grid-cols-3 sm:gap-8">
          {features.map((feature, index) => (
            <li
              key={feature.title}
              className="landing-feature-item border-t border-[var(--border)] pt-5"
              style={{ animationDelay: `${0.08 * index}s` }}
            >
              <h3 className="font-[family-name:var(--font-display)] text-xl tracking-tight">
                {feature.title}
              </h3>
              <p className="mt-3 text-sm leading-relaxed text-[var(--muted)]">
                {feature.body}
              </p>
            </li>
          ))}
        </ul>

        <div className="mt-14">
          <Link
            href="/zh/docs/getting-started"
            className="text-sm text-[var(--accent)] underline-offset-4 hover:underline"
          >
            阅读文档 →
          </Link>
        </div>
      </div>
    </section>
  );
}
