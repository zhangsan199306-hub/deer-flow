import Link from "next/link";
import { LanguageSwitcher } from "@/components/docs/language-switcher";
import type { DocLang } from "@/lib/docs";

type DocsHeaderProps = {
  lang: DocLang;
};

export function DocsHeader({ lang }: DocsHeaderProps) {
  return (
    <header className="sticky top-0 z-20 border-b border-[var(--border)] bg-[color-mix(in_oklab,var(--panel)_90%,transparent)] backdrop-blur-md">
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-4 px-5 sm:px-8">
        <div className="flex items-center gap-5">
          <Link
            href="/"
            className="font-[family-name:var(--font-display)] text-lg tracking-tight"
          >
            DeerFlow
          </Link>
          <span className="hidden text-sm text-[var(--muted)] sm:inline">
            {lang === "zh" ? "文档" : "Docs"}
          </span>
        </div>
        <div className="flex items-center gap-3">
          <LanguageSwitcher lang={lang} />
          <Link
            href="/workspace/chats"
            className="rounded-md bg-[var(--accent)] px-3 py-1.5 text-sm font-medium text-[var(--accent-fg)] transition hover:brightness-110"
          >
            {lang === "zh" ? "打开应用" : "Open app"}
          </Link>
        </div>
      </div>
    </header>
  );
}
