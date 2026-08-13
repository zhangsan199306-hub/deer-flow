import fs from "node:fs";
import path from "node:path";
import matter from "gray-matter";

export const DOC_LANGS = ["en", "zh"] as const;
export type DocLang = (typeof DOC_LANGS)[number];

export type DocNavItem = {
  slug: string;
  title: string;
};

export type DocPage = {
  lang: DocLang;
  slug: string;
  title: string;
  description: string;
  content: string;
};

const DOCS_DIR = path.join(process.cwd(), "content", "docs");

/** Canonical nav order for both languages */
export const DOC_NAV_SLUGS = [
  "getting-started",
  "configuration",
  "skills",
  "sandbox",
  "memory",
  "mcp",
] as const;

export function isDocLang(value: string): value is DocLang {
  return (DOC_LANGS as readonly string[]).includes(value);
}

function docsLangDir(lang: DocLang) {
  return path.join(DOCS_DIR, lang);
}

export function getDocNav(lang: DocLang): DocNavItem[] {
  return DOC_NAV_SLUGS.map((slug) => {
    const page = getDocPage(lang, slug);
    return {
      slug,
      title: page?.title ?? slug,
    };
  });
}

export function getDocPage(lang: DocLang, slug: string): DocPage | null {
  const fullPath = path.join(docsLangDir(lang), `${slug}.md`);
  if (!fs.existsSync(fullPath)) return null;
  const raw = fs.readFileSync(fullPath, "utf8");
  const { data, content } = matter(raw);
  return {
    lang,
    slug,
    title: String(data.title ?? slug),
    description: String(data.description ?? ""),
    content,
  };
}

export function getAllDocParams(): { lang: DocLang; slug: string[] }[] {
  const params: { lang: DocLang; slug: string[] }[] = [];
  for (const lang of DOC_LANGS) {
    params.push({ lang, slug: [] });
    for (const slug of DOC_NAV_SLUGS) {
      params.push({ lang, slug: [slug] });
    }
  }
  return params;
}

export function resolveDocSlug(slug?: string[]): string {
  if (!slug || slug.length === 0) return "getting-started";
  return slug[0]!;
}
