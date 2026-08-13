"use client";

import { useState, type FormEvent, type KeyboardEvent } from "react";
import { useVoiceInput } from "@/core/voice-input";

type InputBoxProps = {
  onSend: (message: string) => void | Promise<void>;
  onSlash?: (command: string, arg: string) => void | Promise<boolean | void>;
  onStop?: () => void;
  disabled?: boolean;
  streaming?: boolean;
  placeholder?: string;
};

const SLASH_HINTS = ["/goal ", "/compact", "/skill-name"];

export function InputBox({
  onSend,
  onSlash,
  onStop,
  disabled,
  streaming,
  placeholder = "给 DeerFlow 发消息…（可用 /goal /compact /skill）",
}: InputBoxProps) {
  const [value, setValue] = useState("");
  const { supported, listening, toggle: toggleVoice, error: voiceError } =
    useVoiceInput((text) => {
      setValue((prev) => (prev ? `${prev.trim()} ${text}` : text));
    });

  async function submit() {
    const text = value.trim();
    if (!text || disabled || streaming) return;

    if (text.startsWith("/") && onSlash) {
      const match = text.match(/^\/([^\s]+)(?:\s+([\s\S]*))?$/);
      if (match) {
        const cmd = match[1];
        const arg = (match[2] || "").trim();
        const handled = await onSlash(cmd, arg);
        if (handled !== false) {
          setValue("");
          return;
        }
      }
    }

    setValue("");
    await onSend(text);
  }

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    void submit();
  }

  function handleKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      void submit();
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="border-t border-[var(--border)] bg-[var(--panel)] px-4 py-4 sm:px-8"
    >
      <div className="mx-auto flex w-full max-w-3xl items-end gap-2 rounded-xl border border-[var(--border)] bg-[var(--surface)] p-3 shadow-[0_8px_30px_rgba(0,0,0,0.06)]">
        {supported && (
          <button
            type="button"
            onClick={toggleVoice}
            disabled={disabled || streaming}
            title={listening ? "停止语音输入" : "语音输入"}
            className={`mb-0.5 rounded-lg border px-2.5 py-2 text-sm transition disabled:opacity-40 ${
              listening
                ? "border-[var(--accent)] bg-[var(--accent-soft)] text-[var(--accent)]"
                : "border-[var(--border)] text-[var(--muted)] hover:text-[var(--foreground)]"
            }`}
          >
            {listening ? "●" : "麦"}
          </button>
        )}
        <textarea
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={handleKeyDown}
          rows={1}
          placeholder={placeholder}
          disabled={disabled}
          className="max-h-40 min-h-[44px] flex-1 resize-none bg-transparent px-1 py-2 text-[15px] leading-relaxed text-[var(--foreground)] outline-none placeholder:text-[var(--muted)] disabled:opacity-50"
        />
        {streaming ? (
          <button
            type="button"
            onClick={onStop}
            className="rounded-lg border border-[var(--border)] bg-[var(--panel)] px-4 py-2 text-sm font-medium text-[var(--foreground)] transition hover:border-[var(--danger)] hover:text-[var(--danger)]"
          >
            停止
          </button>
        ) : (
          <button
            type="submit"
            disabled={disabled || !value.trim()}
            className="rounded-lg bg-[var(--accent)] px-4 py-2 text-sm font-medium text-[var(--accent-fg)] transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-40"
          >
            发送
          </button>
        )}
      </div>
      <div className="mx-auto mt-2 flex max-w-3xl flex-wrap items-center justify-between gap-2 text-[11px] text-[var(--muted)]">
        <p>Enter 发送 · Shift+Enter 换行 · {SLASH_HINTS.join(" · ")}</p>
        {voiceError && <p className="text-[var(--danger)]">{voiceError}</p>}
      </div>
    </form>
  );
}
