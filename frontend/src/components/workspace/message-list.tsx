"use client";

import { useEffect, useRef } from "react";
import type { Message } from "@/core/api/client";

type MessageListProps = {
  messages: Message[];
  streaming?: boolean;
};

export function MessageList({ messages, streaming }: MessageListProps) {
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streaming]);

  if (messages.length === 0) {
    return (
      <div className="flex flex-1 items-center justify-center px-6">
        <div className="max-w-md text-center">
          <h2 className="font-[family-name:var(--font-display)] text-2xl tracking-tight text-[var(--foreground)]">
            随时可以开始
          </h2>
          <p className="mt-2 text-sm leading-relaxed text-[var(--muted)]">
            发送一条消息开始对话，回复会从 Gateway 实时流出。
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto px-4 py-6 sm:px-8">
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-5">
        {messages.map((message) => {
          const isUser = message.role === "user";
          const isStreamingEmpty =
            streaming &&
            message.role === "assistant" &&
            message.content.length === 0;

          return (
            <div
              key={message.id}
              className={`flex ${isUser ? "justify-end" : "justify-start"}`}
            >
              <div
                className={`max-w-[85%] rounded-xl px-4 py-3 text-[15px] leading-relaxed ${
                  isUser
                    ? "bg-[var(--user-bubble)] text-[var(--user-bubble-fg)]"
                    : "border border-[var(--border)] bg-[var(--surface)] text-[var(--foreground)]"
                }`}
              >
                <div className="mb-1 text-[10px] tracking-[0.14em] opacity-60">
                  {isUser ? "你" : "DeerFlow"}
                </div>
                {isStreamingEmpty ? (
                  <span className="inline-flex gap-1 text-[var(--muted)]">
                    <span className="animate-pulse">●</span>
                    <span className="animate-pulse [animation-delay:120ms]">
                      ●
                    </span>
                    <span className="animate-pulse [animation-delay:240ms]">
                      ●
                    </span>
                  </span>
                ) : (
                  <div className="whitespace-pre-wrap break-words">
                    {message.content}
                    {streaming &&
                      message.role === "assistant" &&
                      messages[messages.length - 1]?.id === message.id && (
                        <span className="ml-0.5 inline-block h-4 w-1.5 animate-pulse bg-[var(--accent)] align-middle" />
                      )}
                  </div>
                )}
              </div>
            </div>
          );
        })}
        <div ref={endRef} />
      </div>
    </div>
  );
}
