import Link from "next/link";

export function SiteFooter() {
  return (
    <footer className="border-t border-[var(--border)] bg-[var(--panel)]">
      <div className="mx-auto flex max-w-6xl flex-col gap-6 px-5 py-10 sm:flex-row sm:items-end sm:justify-between sm:px-8">
        <div>
          <div className="font-[family-name:var(--font-display)] text-lg tracking-tight">
            DeerFlow
          </div>
          <p className="mt-2 max-w-sm text-sm text-[var(--muted)]">
            带技能、沙箱与记忆的 Agent 工作区。
          </p>
        </div>
        <div className="flex flex-wrap gap-x-6 gap-y-2 text-sm text-[var(--muted)]">
          <Link href="/zh/docs" className="hover:text-[var(--accent)]">
            文档
          </Link>
          <Link href="/blog" className="hover:text-[var(--accent)]">
            博客
          </Link>
          <Link href="/workspace/chats" className="hover:text-[var(--accent)]">
            工作区
          </Link>
        </div>
      </div>
    </footer>
  );
}
