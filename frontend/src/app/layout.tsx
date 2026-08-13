import type { Metadata } from "next";
import { IBM_Plex_Mono, Source_Serif_4, Syne } from "next/font/google";
import "./globals.css";

const display = Syne({
  variable: "--font-display",
  subsets: ["latin"],
  weight: ["500", "600", "700"],
});

const body = Source_Serif_4({
  variable: "--font-body",
  subsets: ["latin"],
  weight: ["400", "500", "600"],
});

const mono = IBM_Plex_Mono({
  variable: "--font-mono",
  subsets: ["latin"],
  weight: ["400", "500"],
});

export const metadata: Metadata = {
  title: {
    default: "DeerFlow",
    template: "%s · DeerFlow",
  },
  description:
    "DeerFlow Agent 工作区 — 技能、沙箱执行与长期记忆。",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="zh-CN"
      className={`${display.variable} ${body.variable} ${mono.variable} h-full antialiased`}
    >
      <body className="min-h-full font-[family-name:var(--font-body)] text-[var(--foreground)]">
        {children}
      </body>
    </html>
  );
}
