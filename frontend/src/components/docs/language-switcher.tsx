"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { DocLang } from "@/lib/docs";

type LanguageSwitcherProps = {
  lang: DocLang;
};

export function LanguageSwitcher({ lang }: LanguageSwitcherProps) {
  const pathname = usePathname();

  function switchHref(next: DocLang) {
    const rest = pathname.replace(/^\/(en|zh)(\/|$)/, "/");
    if (rest.startsWith("/docs")) {
      return `/${next}${rest}`;
    }
    return `/${next}/docs`;
  }

  return (
    <div className="inline-flex items-center rounded-md border border-[var(--border)] bg-[var(--surface)] p-0.5 text-xs">
      {(["en", "zh"] as const).map((code) => (
        <Link
          key={code}
          href={switchHref(code)}
          className={`rounded px-2.5 py-1 transition ${
            lang === code
              ? "bg-[var(--accent)] text-[var(--accent-fg)]"
              : "text-[var(--muted)] hover:text-[var(--foreground)]"
          }`}
          hrefLang={code === "zh" ? "zh-CN" : "en"}
        >
          {code === "zh" ? "中文" : "EN"}
        </Link>
      ))}
    </div>
  );
}
