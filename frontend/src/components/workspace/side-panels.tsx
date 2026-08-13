"use client";

import type { Artifact, TodoItem } from "@/core/api/client";

type SidePanelsProps = {
  artifacts: Artifact[];
  todos: TodoItem[];
  goal?: string | null;
};

export function ArtifactsPanel({ artifacts }: { artifacts: Artifact[] }) {
  return (
    <section>
      <h3 className="text-[11px] tracking-[0.14em] text-[var(--muted)]">
        产物
      </h3>
      {artifacts.length === 0 ? (
        <p className="mt-2 text-sm text-[var(--muted)]">暂无输出文件。</p>
      ) : (
        <ul className="mt-2 space-y-1.5">
          {artifacts.map((a) => (
            <li
              key={a.path}
              className="rounded-md border border-[var(--border)] bg-[var(--surface)] px-2.5 py-2"
            >
              <div className="truncate text-sm text-[var(--foreground)]">
                {a.name}
              </div>
              <div className="truncate font-mono text-[10px] text-[var(--muted)]">
                {a.path}
                {a.size != null ? ` · ${a.size}B` : ""}
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export function TodosPanel({ todos }: { todos: TodoItem[] }) {
  return (
    <section>
      <h3 className="text-[11px] tracking-[0.14em] text-[var(--muted)]">
        待办
      </h3>
      {todos.length === 0 ? (
        <p className="mt-2 text-sm text-[var(--muted)]">暂无计划项。</p>
      ) : (
        <ul className="mt-2 space-y-1.5">
          {todos.map((t, i) => {
            const done =
              Boolean(t.done) ||
              t.status === "done" ||
              t.status === "completed";
            const label = t.content || t.text || t.id || `项目 ${i + 1}`;
            return (
              <li
                key={t.id || `${i}-${label}`}
                className="flex items-start gap-2 text-sm text-[var(--foreground)]"
              >
                <span
                  className={`mt-1 h-2 w-2 shrink-0 rounded-full ${
                    done
                      ? "bg-[var(--accent)]"
                      : "border border-[var(--border)]"
                  }`}
                />
                <span className={done ? "line-through opacity-60" : ""}>
                  {label}
                </span>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}

export function ThreadSidePanel({ artifacts, todos, goal }: SidePanelsProps) {
  const show = artifacts.length > 0 || todos.length > 0 || !!goal;
  if (!show) return null;

  return (
    <aside className="hidden w-64 shrink-0 flex-col gap-6 overflow-y-auto border-l border-[var(--border)] bg-[var(--sidebar)] p-4 lg:flex">
      {goal && (
        <section>
          <h3 className="text-[11px] tracking-[0.14em] text-[var(--muted)]">
            目标
          </h3>
          <p className="mt-2 text-sm leading-relaxed text-[var(--foreground)]">
            {goal}
          </p>
        </section>
      )}
      <TodosPanel todos={todos} />
      <ArtifactsPanel artifacts={artifacts} />
    </aside>
  );
}
