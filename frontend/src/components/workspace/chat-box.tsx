"use client";

import { HumanInputCard } from "@/components/workspace/human-input-card";
import { InputBox } from "@/components/workspace/input-box";
import { MessageList } from "@/components/workspace/message-list";
import { ThreadSidePanel } from "@/components/workspace/side-panels";
import { useTheme } from "@/core/theme/use-theme";
import { useThreadChat } from "@/core/threads/hooks";

type ChatBoxProps = {
  threadId: string | null;
};

export function ChatBox({ threadId }: ChatBoxProps) {
  const {
    thread,
    messages,
    artifacts,
    todos,
    clarification,
    loading,
    streaming,
    error,
    sendMessage,
    submitClarification,
    handleSlash,
    stop,
  } = useThreadChat(threadId);
  const { theme, toggle } = useTheme();

  if (!threadId) {
    return (
      <div className="relative flex flex-1 flex-col">
        <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top,var(--glow),transparent_55%)]" />
        <div className="relative flex flex-1 flex-col items-center justify-center px-6 text-center">
          <p className="text-[11px] uppercase tracking-[0.18em] text-[var(--muted)]">
            DeerFlow
          </p>
          <h1 className="mt-3 font-[family-name:var(--font-display)] text-3xl tracking-tight text-[var(--foreground)] sm:text-4xl">
            选择或新建对话
          </h1>
          <p className="mt-3 max-w-md text-sm leading-relaxed text-[var(--muted)]">
            在左侧打开已有对话，或点击「新建」开始。
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="relative flex min-h-0 flex-1">
      <div className="relative flex min-h-0 min-w-0 flex-1 flex-col">
        <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top,var(--glow),transparent_50%)]" />
        <header className="relative z-10 flex items-center justify-between border-b border-[var(--border)] bg-[color-mix(in_oklab,var(--panel)_88%,transparent)] px-4 py-3 backdrop-blur-md sm:px-8">
          <div className="min-w-0">
            <h1 className="truncate font-[family-name:var(--font-display)] text-lg tracking-tight text-[var(--foreground)]">
              {thread?.title || (loading ? "加载中…" : "对话")}
            </h1>
            <p className="truncate font-mono text-[11px] text-[var(--muted)]">
              {threadId}
              {thread?.goal ? ` · 目标：${thread.goal}` : ""}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={toggle}
              className="rounded-md border border-[var(--border)] px-2.5 py-1.5 text-[11px] text-[var(--muted)] transition hover:text-[var(--foreground)]"
              title="切换主题"
            >
              {theme === "dark" ? "浅色" : "深色"}
            </button>
            {streaming && (
              <span className="rounded-md border border-[var(--accent)]/30 bg-[var(--accent-soft)] px-2 py-1 text-[11px] font-medium text-[var(--accent)]">
                生成中
              </span>
            )}
          </div>
        </header>

        <div className="relative z-10 flex min-h-0 flex-1 flex-col">
          {loading ? (
            <div className="flex flex-1 items-center justify-center text-sm text-[var(--muted)]">
              正在加载对话…
            </div>
          ) : (
            <MessageList messages={messages} streaming={streaming} />
          )}

          {error && (
            <div className="px-4 sm:px-8">
              <div className="mx-auto mb-2 max-w-3xl rounded-lg border border-[var(--danger)]/30 bg-[var(--danger-soft)] px-3 py-2 text-sm text-[var(--danger)]">
                {error}
              </div>
            </div>
          )}

          {clarification && (
            <div className="px-4 sm:px-8">
              <HumanInputCard
                artifact={clarification}
                disabled={streaming}
                onSubmit={submitClarification}
              />
            </div>
          )}

          <InputBox
            onSend={sendMessage}
            onSlash={handleSlash}
            onStop={stop}
            disabled={loading || !!clarification}
            streaming={streaming}
          />
        </div>
      </div>
      <ThreadSidePanel
        artifacts={artifacts}
        todos={todos}
        goal={thread?.goal}
      />
    </div>
  );
}
