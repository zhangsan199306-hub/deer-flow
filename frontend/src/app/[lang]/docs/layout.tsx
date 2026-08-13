import { notFound } from "next/navigation";
import { DocsHeader } from "@/components/docs/docs-header";
import { DocsSidebar } from "@/components/docs/docs-sidebar";
import { getDocNav, isDocLang } from "@/lib/docs";

type Props = {
  children: React.ReactNode;
  params: Promise<{ lang: string }>;
};

export default async function DocsLayout({ children, params }: Props) {
  const { lang } = await params;
  if (!isDocLang(lang)) notFound();

  const items = getDocNav(lang);

  return (
    <div className="min-h-dvh bg-[var(--background)]">
      <DocsHeader lang={lang} />
      <div className="mx-auto flex max-w-6xl flex-col md:flex-row">
        <DocsSidebar lang={lang} items={items} />
        <div className="min-w-0 flex-1">{children}</div>
      </div>
    </div>
  );
}
