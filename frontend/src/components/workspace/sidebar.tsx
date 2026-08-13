"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useTheme } from "@/core/theme/use-theme";
import { useThreads } from "@/core/threads/hooks";

type SidebarProps = {
  activeThreadId?: string | null;
};

export function Sidebar({ activeThreadId }: SidebarProps) {
  const router = useRouter();
  const { threads, loading, error, create, refresh } = useThreads();
  const [creating, setCreating] = useState(false);
  const { toggle } = useTheme();

  async function handleNewThread() {
    if (creating) return;
    setCreating(true);
    try {
      const thread = await create("新对话");
      router.push(`/workspace/chats/${thread.id}`);
    } catch (err) {
      console.error(err);
    } finally {
      setCreating(false);
    }
  }

  return (
    <aside className="flex h-full w-64 shrink-0 flex-col border-r border-[var(--border)] bg-[var(--sidebar)]">
      <div className="flex items-center justify-between gap-2 border-b border-[var(--border)] px-4 py-4">
        <Link href="/workspace/chats" className="group min-w-0">
          <div className="font-[family-name:var(--font-display)] text-lg tracking-tight text-[var(--foreground)]">
            DeerFlow
          </div>
          <div className="text-[11px] uppercase tracking-[0.16em] text-[var(--muted)]">
            工作区
          </div>
        </Link>
        <button
          type="button"
          onClick={() => void handleNewThread()}
          disabled={creating}
          className="rounded-md border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-xs font-medium text-[var(--foreground)] transition hover:border-[var(--accent)] hover:text-[var(--accent)] disabled:opacity-50"
        >
          {creating ? "…" : "新建"}
        </button>
      </div>

      <div className="flex items-center justify-between px-4 py-2">
        <span className="text-[11px] tracking-[0.14em] text-[var(--muted)]">
          对话列表
        </span>
        <button
          type="button"
          onClick={() => void refresh()}
          className="text-[11px] text-[var(--muted)] transition hover:text-[var(--accent)]"
        >
          刷新
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto px-2 pb-4">
        {loading && (
          <p className="px-2 py-3 text-sm text-[var(--muted)]">加载中…</p>
        )}
        {!loading && error && (
          <p className="px-2 py-3 text-sm text-[var(--danger)]">{error}</p>
        )}
        {!loading && !error && threads.length === 0 && (
          <p className="px-2 py-3 text-sm text-[var(--muted)]">
            还没有对话，点击「新建」开始。
          </p>
        )}
        <ul className="flex flex-col gap-0.5">
          {threads.map((thread) => {
            const active = thread.id === activeThreadId;
            return (
              <li key={thread.id}>
                <Link
                  href={`/workspace/chats/${thread.id}`}
                  className={`block truncate rounded-md px-3 py-2 text-sm transition ${
                    active
                      ? "bg-[var(--accent-soft)] text-[var(--accent)]"
                      : "text-[var(--foreground)] hover:bg-[var(--surface)]"
                  }`}
                >
                  {thread.title || "未命名"}
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>

      <div className="border-t border-[var(--border)] p-3">
        <div className="flex gap-2">
          <Link
            href="/workspace/settings"
            className="flex-1 rounded-md border border-[var(--border)] px-3 py-2 text-center text-xs text-[var(--foreground)] transition hover:border-[var(--accent)] hover:text-[var(--accent)]"
          >
            设置
          </Link>
          <button
            type="button"
            onClick={toggle}
            className="rounded-md border border-[var(--border)] px-3 py-2 text-xs text-[var(--muted)] transition hover:text-[var(--foreground)]"
          >
            主题
          </button>
        </div>
      </div>
    </aside>
  );
}
