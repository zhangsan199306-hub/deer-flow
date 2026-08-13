"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Sidebar } from "@/components/workspace/sidebar";
import {
  createMemory,
  deleteMemory,
  getMcpConfig,
  listMemory,
  listModels,
  listSkills,
  patchMcpConfig,
  patchSkill,
  type MemoryFact,
  type Model,
  type Skill,
} from "@/core/api/client";
import { useTheme } from "@/core/theme/use-theme";

const THEME_LABELS = {
  light: "浅色",
  dark: "深色",
  system: "跟随系统",
} as const;

export default function SettingsPage() {
  const { theme, setTheme } = useTheme();
  const [models, setModels] = useState<Model[]>([]);
  const [skills, setSkills] = useState<Skill[]>([]);
  const [facts, setFacts] = useState<MemoryFact[]>([]);
  const [mcpJson, setMcpJson] = useState("{}");
  const [memoryDraft, setMemoryDraft] = useState("");
  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setError(null);
    try {
      const [m, s, mem, mcp] = await Promise.all([
        listModels(),
        listSkills(),
        listMemory(),
        getMcpConfig(),
      ]);
      setModels(m);
      setSkills(s);
      setFacts(mem);
      setMcpJson(JSON.stringify(mcp, null, 2));
    } catch (err) {
      setError(err instanceof Error ? err.message : "加载设置失败");
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  async function toggleSkill(name: string, enabled: boolean) {
    await patchSkill(name, enabled);
    setSkills((prev) =>
      prev.map((s) => (s.name === name ? { ...s, enabled } : s)),
    );
  }

  async function saveMcp() {
    setStatus(null);
    setError(null);
    try {
      const parsed = JSON.parse(mcpJson) as Record<string, unknown>;
      const updated = await patchMcpConfig(parsed);
      setMcpJson(JSON.stringify(updated, null, 2));
      setStatus("MCP 配置已保存");
    } catch (err) {
      setError(err instanceof Error ? err.message : "MCP JSON 无效");
    }
  }

  async function addMemory() {
    if (!memoryDraft.trim()) return;
    await createMemory(memoryDraft.trim());
    setMemoryDraft("");
    setFacts(await listMemory());
  }

  async function removeMemory(id: string) {
    await deleteMemory(id);
    setFacts(await listMemory());
  }

  return (
    <div className="flex h-dvh overflow-hidden bg-[var(--background)]">
      <Sidebar />
      <main className="relative flex min-w-0 flex-1 flex-col overflow-y-auto">
        <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top,var(--glow),transparent_50%)]" />
        <header className="relative z-10 border-b border-[var(--border)] bg-[color-mix(in_oklab,var(--panel)_88%,transparent)] px-6 py-4 backdrop-blur-md">
          <div className="flex items-center justify-between gap-4">
            <div>
              <h1 className="font-[family-name:var(--font-display)] text-2xl tracking-tight">
                设置
              </h1>
              <p className="text-sm text-[var(--muted)]">
                模型、技能、MCP、记忆与主题
              </p>
            </div>
            <Link
              href="/workspace/chats"
              className="text-sm text-[var(--accent)] hover:underline"
            >
              ← 返回对话
            </Link>
          </div>
        </header>

        <div className="relative z-10 mx-auto flex w-full max-w-3xl flex-col gap-10 px-6 py-8">
          {error && (
            <p className="rounded-lg border border-[var(--danger)]/30 bg-[var(--danger-soft)] px-3 py-2 text-sm text-[var(--danger)]">
              {error}
            </p>
          )}
          {status && (
            <p className="rounded-lg border border-[var(--accent)]/30 bg-[var(--accent-soft)] px-3 py-2 text-sm text-[var(--accent)]">
              {status}
            </p>
          )}

          <section>
            <h2 className="font-[family-name:var(--font-display)] text-lg">
              主题
            </h2>
            <div className="mt-3 flex gap-2">
              {(["light", "dark", "system"] as const).map((mode) => (
                <button
                  key={mode}
                  type="button"
                  onClick={() => setTheme(mode)}
                  className={`rounded-lg border px-3 py-2 text-sm ${
                    theme === mode
                      ? "border-[var(--accent)] bg-[var(--accent-soft)] text-[var(--accent)]"
                      : "border-[var(--border)] text-[var(--foreground)]"
                  }`}
                >
                  {THEME_LABELS[mode]}
                </button>
              ))}
            </div>
          </section>

          <section>
            <h2 className="font-[family-name:var(--font-display)] text-lg">
              模型
            </h2>
            <ul className="mt-3 space-y-2">
              {models.map((m) => (
                <li
                  key={m.name}
                  className="rounded-lg border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-sm"
                >
                  <span className="font-medium">{m.display_name || m.name}</span>
                  <span className="ml-2 font-mono text-[11px] text-[var(--muted)]">
                    {m.name}
                  </span>
                </li>
              ))}
              {models.length === 0 && (
                <p className="text-sm text-[var(--muted)]">
                  config.yaml 中暂无模型
                </p>
              )}
            </ul>
          </section>

          <section>
            <h2 className="font-[family-name:var(--font-display)] text-lg">
              技能
            </h2>
            <ul className="mt-3 space-y-2">
              {skills.map((s) => (
                <li
                  key={s.name}
                  className="flex items-center justify-between gap-3 rounded-lg border border-[var(--border)] bg-[var(--surface)] px-3 py-2"
                >
                  <div className="min-w-0">
                    <div className="text-sm font-medium">/{s.name}</div>
                    <div className="truncate text-[12px] text-[var(--muted)]">
                      {s.description}
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => void toggleSkill(s.name, !s.enabled)}
                    className={`shrink-0 rounded-md border px-2.5 py-1 text-xs ${
                      s.enabled
                        ? "border-[var(--accent)] text-[var(--accent)]"
                        : "border-[var(--border)] text-[var(--muted)]"
                    }`}
                  >
                    {s.enabled ? "已启用" : "已禁用"}
                  </button>
                </li>
              ))}
            </ul>
          </section>

          <section>
            <h2 className="font-[family-name:var(--font-display)] text-lg">
              MCP 配置
            </h2>
            <p className="mt-1 text-sm text-[var(--muted)]">
              编辑 extensions_config 中的 MCP 段（servers、deferred_loading、routing_hints）。
            </p>
            <textarea
              value={mcpJson}
              onChange={(e) => setMcpJson(e.target.value)}
              rows={14}
              className="mt-3 w-full rounded-lg border border-[var(--border)] bg-[var(--surface)] p-3 font-mono text-[12px] text-[var(--foreground)] outline-none focus:border-[var(--accent)]"
            />
            <button
              type="button"
              onClick={() => void saveMcp()}
              className="mt-3 rounded-lg bg-[var(--accent)] px-4 py-2 text-sm font-medium text-[var(--accent-fg)]"
            >
              保存 MCP 配置
            </button>
          </section>

          <section>
            <h2 className="font-[family-name:var(--font-display)] text-lg">
              记忆
            </h2>
            <div className="mt-3 flex gap-2">
              <input
                value={memoryDraft}
                onChange={(e) => setMemoryDraft(e.target.value)}
                placeholder="添加一条记忆…"
                className="flex-1 rounded-lg border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-sm outline-none focus:border-[var(--accent)]"
              />
              <button
                type="button"
                onClick={() => void addMemory()}
                className="rounded-lg bg-[var(--accent)] px-3 py-2 text-sm text-[var(--accent-fg)]"
              >
                添加
              </button>
            </div>
            <ul className="mt-3 space-y-2">
              {facts.map((f) => (
                <li
                  key={f.id}
                  className="flex items-start justify-between gap-3 rounded-lg border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-sm"
                >
                  <div>
                    <div>{f.content}</div>
                    <div className="text-[11px] text-[var(--muted)]">
                      {f.category || "general"} · {f.id}
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => void removeMemory(f.id)}
                    className="text-xs text-[var(--danger)]"
                  >
                    删除
                  </button>
                </li>
              ))}
              {facts.length === 0 && (
                <p className="text-sm text-[var(--muted)]">暂无记忆。</p>
              )}
            </ul>
          </section>
        </div>
      </main>
    </div>
  );
}
