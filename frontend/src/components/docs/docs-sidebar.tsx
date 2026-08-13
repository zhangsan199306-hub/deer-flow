"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { DocLang, DocNavItem } from "@/lib/docs";

type DocsSidebarProps = {
  lang: DocLang;
  items: DocNavItem[];
};

export function DocsSidebar({ lang, items }: DocsSidebarProps) {
  const pathname = usePathname();

  return (
    <aside className="w-full shrink-0 border-b border-[var(--border)] bg-[var(--sidebar)] md:w-60 md:border-b-0 md:border-r md:min-h-[calc(100dvh-3.5rem)]">
      <div className="px-5 py-5 md:sticky md:top-14">
        <p className="text-[11px] uppercase tracking-[0.16em] text-[var(--muted)]">
          {lang === "zh" ? "文档" : "Documentation"}
        </p>
        <nav className="mt-4 flex gap-2 overflow-x-auto md:flex-col md:gap-1 md:overflow-visible">
          {items.map((item) => {
            const href = `/${lang}/docs/${item.slug}`;
            const active =
              pathname === href ||
              (item.slug === "getting-started" &&
                (pathname === `/${lang}/docs` ||
                  pathname === `/${lang}/docs/`));

            return (
              <Link
                key={item.slug}
                href={href}
                className={`whitespace-nowrap rounded-md px-3 py-2 text-sm transition md:whitespace-normal ${
                  active
                    ? "bg-[var(--accent-soft)] text-[var(--accent)]"
                    : "text-[var(--muted)] hover:bg-[var(--surface)] hover:text-[var(--foreground)]"
                }`}
              >
                {item.title}
              </Link>
            );
          })}
        </nav>
      </div>
    </aside>
  );
}
