import Link from "next/link";

const nav = [
  { href: "/#capabilities", label: "能力" },
  { href: "/zh/docs", label: "文档" },
  { href: "/blog", label: "博客" },
];

type SiteHeaderProps = {
  variant?: "default" | "overlay";
};

export function SiteHeader({ variant = "default" }: SiteHeaderProps) {
  const overlay = variant === "overlay";

  return (
    <header
      className={`relative z-20 border-b ${
        overlay
          ? "border-white/10 bg-[rgba(8,18,14,0.55)] backdrop-blur-md"
          : "border-[var(--border)] bg-[color-mix(in_oklab,var(--panel)_88%,transparent)] backdrop-blur-md"
      }`}
    >
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-3 px-5 sm:px-8">
        <Link
          href="/"
          className={`shrink-0 font-[family-name:var(--font-display)] text-lg tracking-tight transition ${
            overlay ? "text-[#e8f5ee]" : "text-[var(--foreground)]"
          }`}
        >
          DeerFlow
        </Link>

        <nav className="flex min-w-0 items-center gap-3 overflow-x-auto sm:gap-7">
          {nav.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className={`shrink-0 text-sm transition ${
                overlay
                  ? "text-[#b7cfc3] hover:text-white"
                  : "text-[var(--muted)] hover:text-[var(--accent)]"
              }`}
            >
              {item.label}
            </Link>
          ))}
        </nav>

        <Link
          href="/workspace/chats"
          className={`shrink-0 rounded-md px-3 py-1.5 text-sm font-medium transition sm:px-3.5 ${
            overlay
              ? "bg-[#3dba8f] text-[#042117] hover:brightness-110"
              : "bg-[var(--accent)] text-[var(--accent-fg)] hover:brightness-110"
          }`}
        >
          打开应用
        </Link>
      </div>
    </header>
  );
}
