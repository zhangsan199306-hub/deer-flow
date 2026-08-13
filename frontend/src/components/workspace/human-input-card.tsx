"use client";

import { useState } from "react";
import type { ClarificationArtifact } from "@/core/api/client";

type HumanInputCardProps = {
  artifact: ClarificationArtifact;
  disabled?: boolean;
  onSubmit: (payload: {
    text?: string;
    option_id?: string;
    form_values?: Record<string, unknown>;
  }) => void | Promise<void>;
};

export function HumanInputCard({
  artifact,
  disabled,
  onSubmit,
}: HumanInputCardProps) {
  const [text, setText] = useState("");
  const [formValues, setFormValues] = useState<Record<string, string>>({});
  const options = artifact.options || [];
  const schema = artifact.form_schema;
  const fields =
    schema &&
    typeof schema === "object" &&
    Array.isArray((schema as { fields?: unknown }).fields)
      ? (
          schema as {
            fields: Array<{ name?: string; label?: string; type?: string }>;
          }
        ).fields
      : schema && typeof schema === "object"
        ? Object.keys(schema)
            .filter((k) => k !== "type" && k !== "properties")
            .map((name) => ({ name, label: name, type: "text" }))
        : [];

  const properties =
    schema &&
    typeof schema === "object" &&
    (schema as { properties?: Record<string, { title?: string; type?: string }> })
      .properties;

  const propFields = properties
    ? Object.entries(properties).map(([name, def]) => ({
        name,
        label: def.title || name,
        type: def.type || "text",
      }))
    : fields;

  return (
    <div className="mx-auto mb-3 w-full max-w-3xl rounded-xl border border-[var(--accent)]/35 bg-[var(--accent-soft)] px-4 py-4">
      <p className="text-[11px] tracking-[0.14em] text-[var(--accent)]">
        需要你补充信息
      </p>
      <p className="mt-2 text-[15px] leading-relaxed text-[var(--foreground)]">
        {artifact.question || "请补充更多信息后再继续。"}
      </p>

      {options.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-2">
          {options.map((opt, idx) => {
            const id =
              typeof opt === "string"
                ? opt
                : opt.id || opt.label || String(idx);
            const label =
              typeof opt === "string" ? opt : opt.label || opt.id || id;
            return (
              <button
                key={id}
                type="button"
                disabled={disabled}
                onClick={() => void onSubmit({ option_id: id, text: label })}
                className="rounded-lg border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-sm text-[var(--foreground)] transition hover:border-[var(--accent)] hover:text-[var(--accent)] disabled:opacity-50"
              >
                {label}
              </button>
            );
          })}
        </div>
      )}

      {propFields.length > 0 && (
        <div className="mt-3 space-y-2">
          {propFields.map((field) => (
            <label key={field.name} className="block text-sm">
              <span className="text-[var(--muted)]">
                {field.label || field.name}
              </span>
              <input
                value={formValues[field.name || ""] || ""}
                onChange={(e) =>
                  setFormValues((prev) => ({
                    ...prev,
                    [field.name || ""]: e.target.value,
                  }))
                }
                disabled={disabled}
                className="mt-1 w-full rounded-lg border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-[var(--foreground)] outline-none focus:border-[var(--accent)]"
              />
            </label>
          ))}
          <button
            type="button"
            disabled={disabled}
            onClick={() => void onSubmit({ form_values: formValues })}
            className="rounded-lg bg-[var(--accent)] px-3 py-2 text-sm font-medium text-[var(--accent-fg)] disabled:opacity-50"
          >
            提交表单
          </button>
        </div>
      )}

      {(artifact.allow_free_text !== false || options.length === 0) &&
        propFields.length === 0 && (
          <div className="mt-3 flex gap-2">
            <input
              value={text}
              onChange={(e) => setText(e.target.value)}
              disabled={disabled}
              placeholder="输入你的回答…"
              className="flex-1 rounded-lg border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-sm text-[var(--foreground)] outline-none focus:border-[var(--accent)]"
              onKeyDown={(e) => {
                if (e.key === "Enter" && text.trim()) {
                  e.preventDefault();
                  void onSubmit({ text: text.trim() });
                }
              }}
            />
            <button
              type="button"
              disabled={disabled || !text.trim()}
              onClick={() => void onSubmit({ text: text.trim() })}
              className="rounded-lg bg-[var(--accent)] px-3 py-2 text-sm font-medium text-[var(--accent-fg)] disabled:opacity-50"
            >
              继续
            </button>
          </div>
        )}
    </div>
  );
}
