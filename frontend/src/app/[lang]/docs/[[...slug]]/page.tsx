import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Markdown } from "@/components/docs/markdown";
import {
  getAllDocParams,
  getDocPage,
  isDocLang,
  resolveDocSlug,
} from "@/lib/docs";

type Props = {
  params: Promise<{ lang: string; slug?: string[] }>;
};

export function generateStaticParams() {
  return getAllDocParams();
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { lang, slug } = await params;
  if (!isDocLang(lang)) return { title: "Docs — DeerFlow" };
  const page = getDocPage(lang, resolveDocSlug(slug));
  if (!page) return { title: "Docs — DeerFlow" };
  return {
    title: `${page.title} — DeerFlow Docs`,
    description: page.description,
  };
}

export default async function DocsPage({ params }: Props) {
  const { lang, slug } = await params;
  if (!isDocLang(lang)) notFound();

  const docSlug = resolveDocSlug(slug);
  if (slug && slug.length > 1) notFound();

  const page = getDocPage(lang, docSlug);
  if (!page) notFound();

  return (
    <main className="px-5 py-10 sm:px-8 sm:py-12">
      <p className="text-[11px] uppercase tracking-[0.16em] text-[var(--muted)]">
        {lang === "zh" ? "文档" : "Docs"}
      </p>
      <div className="mt-4 max-w-2xl">
        <Markdown content={page.content} />
      </div>
    </main>
  );
}
