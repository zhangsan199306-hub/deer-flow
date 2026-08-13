import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Markdown } from "@/components/docs/markdown";
import { SiteFooter } from "@/components/landing/site-footer";
import { SiteHeader } from "@/components/landing/site-header";
import { getBlogSlugs, getPostBySlug } from "@/lib/blog";

type Props = {
  params: Promise<{ slug: string }>;
};

export function generateStaticParams() {
  return getBlogSlugs().map((slug) => ({ slug }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug } = await params;
  const post = getPostBySlug(slug);
  if (!post) return { title: "文章 — DeerFlow" };
  return {
    title: `${post.title} — DeerFlow`,
    description: post.description,
  };
}

export default async function BlogPostPage({ params }: Props) {
  const { slug } = await params;
  const post = getPostBySlug(slug);
  if (!post) notFound();

  return (
    <div className="min-h-dvh">
      <SiteHeader />
      <article className="mx-auto max-w-2xl px-5 py-16 sm:px-8 sm:py-20">
        <Link
          href="/blog"
          className="text-sm text-[var(--muted)] transition hover:text-[var(--accent)]"
        >
          ← 博客
        </Link>
        <header className="mt-8 border-b border-[var(--border)] pb-8">
          <time
            dateTime={post.date}
            className="text-xs uppercase tracking-[0.12em] text-[var(--muted)]"
          >
            {post.date}
          </time>
          <h1 className="mt-3 font-[family-name:var(--font-display)] text-4xl tracking-tight">
            {post.title}
          </h1>
          <p className="mt-4 text-[var(--muted)]">{post.description}</p>
          <p className="mt-3 text-sm text-[var(--muted)]">{post.author}</p>
        </header>
        <div className="prose-deer mt-8">
          <Markdown content={post.content} />
        </div>
      </article>
      <SiteFooter />
    </div>
  );
}
