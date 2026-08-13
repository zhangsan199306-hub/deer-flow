import type { Metadata } from "next";
import Link from "next/link";
import { SiteFooter } from "@/components/landing/site-footer";
import { SiteHeader } from "@/components/landing/site-header";
import { getAllPosts } from "@/lib/blog";

export const metadata: Metadata = {
  title: "博客 — DeerFlow",
  description: "关于 DeerFlow 的技能、沙箱与记忆等 Agent 能力笔记。",
};

export default function BlogIndexPage() {
  const posts = getAllPosts();

  return (
    <div className="min-h-dvh">
      <SiteHeader />
      <main className="mx-auto max-w-3xl px-5 py-16 sm:px-8 sm:py-20">
        <p className="text-[11px] tracking-[0.18em] text-[var(--muted)]">
          博客
        </p>
        <h1 className="mt-3 font-[family-name:var(--font-display)] text-4xl tracking-tight">
          DeerFlow 笔记
        </h1>
        <p className="mt-4 max-w-xl text-[var(--muted)]">
          Agent 能力、技能、沙箱边界，以及会跟着工作走的记忆。
        </p>

        <ul className="mt-14 space-y-10">
          {posts.map((post) => (
            <li key={post.slug} className="border-t border-[var(--border)] pt-8">
              <time
                dateTime={post.date}
                className="text-xs tracking-[0.12em] text-[var(--muted)]"
              >
                {post.date}
              </time>
              <h2 className="mt-2 font-[family-name:var(--font-display)] text-2xl tracking-tight">
                <Link
                  href={`/blog/${post.slug}`}
                  className="transition hover:text-[var(--accent)]"
                >
                  {post.title}
                </Link>
              </h2>
              <p className="mt-3 text-[var(--muted)]">{post.description}</p>
              <Link
                href={`/blog/${post.slug}`}
                className="mt-4 inline-block text-sm text-[var(--accent)] underline-offset-4 hover:underline"
              >
                阅读 →
              </Link>
            </li>
          ))}
        </ul>
      </main>
      <SiteFooter />
    </div>
  );
}
