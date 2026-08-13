"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  compactThread,
  createThread,
  getThread,
  listThreads,
  resumeThread,
  setThreadGoal,
  streamRun,
  type Artifact,
  type ClarificationArtifact,
  type Message,
  type Thread,
  type ThreadDetail,
  type TodoItem,
} from "@/core/api/client";

function uid() {
  return `${Date.now()}-${Math.random().toString(36).slice(2, 9)}`;
}

export function useThreads() {
  const [threads, setThreads] = useState<Thread[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await listThreads();
      setThreads(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "加载对话列表失败");
      setThreads([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const create = useCallback(async (title?: string) => {
    const thread = await createThread(title);
    setThreads((prev) => [thread, ...prev.filter((t) => t.id !== thread.id)]);
    return thread;
  }, []);

  return { threads, loading, error, refresh, create };
}

export function useThreadChat(threadId: string | null) {
  const [thread, setThread] = useState<ThreadDetail | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [artifacts, setArtifacts] = useState<Artifact[]>([]);
  const [todos, setTodos] = useState<TodoItem[]>([]);
  const [clarification, setClarification] =
    useState<ClarificationArtifact | null>(null);
  const [loading, setLoading] = useState(false);
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const applyThread = useCallback((data: ThreadDetail) => {
    setThread(data);
    setMessages(Array.isArray(data.messages) ? data.messages : []);
    setArtifacts(data.artifacts || []);
    setTodos(data.todos || []);
    setClarification(data.pending_clarification || null);
  }, []);

  const reload = useCallback(async () => {
    if (!threadId) return;
    const data = await getThread(threadId);
    applyThread(data);
  }, [threadId, applyThread]);

  useEffect(() => {
    abortRef.current?.abort();
    abortRef.current = null;

    if (!threadId) {
      setThread(null);
      setMessages([]);
      setArtifacts([]);
      setTodos([]);
      setClarification(null);
      setLoading(false);
      setError(null);
      return;
    }

    let cancelled = false;
    setLoading(true);
    setError(null);

    void getThread(threadId)
      .then((data) => {
        if (cancelled) return;
        applyThread(data);
      })
      .catch((err) => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : "加载对话失败");
        setThread(null);
        setMessages([]);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [threadId, applyThread]);

  const runStream = useCallback(
    async (
      starter: (
        onEvent: Parameters<typeof streamRun>[2],
        signal: AbortSignal,
      ) => Promise<void>,
      opts?: { userContent?: string },
    ) => {
      if (!threadId || streaming) return;

      const assistantId = uid();
      if (opts?.userContent) {
        const userMessage: Message = {
          id: uid(),
          role: "user",
          content: opts.userContent,
        };
        setMessages((prev) => [
          ...prev,
          userMessage,
          { id: assistantId, role: "assistant", content: "" },
        ]);
      } else {
        setMessages((prev) => [
          ...prev,
          { id: assistantId, role: "assistant", content: "" },
        ]);
      }

      setStreaming(true);
      setError(null);
      setClarification(null);

      const controller = new AbortController();
      abortRef.current = controller;

      try {
        await starter((event) => {
          if (event.type === "token") {
            setMessages((prev) =>
              prev.map((m) =>
                m.id === assistantId
                  ? { ...m, content: m.content + event.content }
                  : m,
              ),
            );
          } else if (event.type === "clarification") {
            setClarification(event.artifact);
          } else if (event.type === "error") {
            setError(event.message);
            setMessages((prev) =>
              prev.map((m) =>
                m.id === assistantId
                  ? { ...m, content: m.content || `Error: ${event.message}` }
                  : m,
              ),
            );
          } else if (event.type === "done") {
            if (event.status === "awaiting_clarification") {
              // keep clarification card
            }
          }
        }, controller.signal);
        try {
          await reload();
        } catch {
          // ignore refresh errors after stream
        }
      } catch (err) {
        if (controller.signal.aborted) return;
        const message =
          err instanceof Error ? err.message : "流式回复失败";
        setError(message);
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantId
              ? { ...m, content: m.content || `Error: ${message}` }
              : m,
          ),
        );
      } finally {
        setStreaming(false);
        abortRef.current = null;
      }
    },
    [threadId, streaming, reload],
  );

  const sendMessage = useCallback(
    async (content: string, modelName?: string) => {
      if (!threadId || !content.trim()) return;
      await runStream(
        (onEvent, signal) =>
          streamRun(
            threadId,
            { message: content.trim(), model_name: modelName },
            onEvent,
            signal,
          ),
        { userContent: content.trim() },
      );
    },
    [threadId, runStream],
  );

  const submitClarification = useCallback(
    async (payload: {
      text?: string;
      option_id?: string;
      form_values?: Record<string, unknown>;
    }) => {
      if (!threadId) return;
      const display =
        payload.text ||
        payload.option_id ||
        (payload.form_values
          ? JSON.stringify(payload.form_values)
          : "已回答");
      await runStream(
        (onEvent, signal) =>
          resumeThread(threadId, payload, onEvent, signal),
        { userContent: String(display) },
      );
    },
    [threadId, runStream],
  );

  const handleSlash = useCallback(
    async (command: string, arg: string): Promise<boolean> => {
      if (!threadId) return false;
      const cmd = command.toLowerCase();

      if (cmd === "goal") {
        const goal = arg || null;
        await setThreadGoal(threadId, goal);
        await reload();
        return true;
      }
      if (cmd === "compact") {
        await compactThread(threadId);
        await reload();
        return true;
      }
      // /skill-name → send as normal message so SkillActivationMiddleware can pick it up
      await sendMessage(`/${command}${arg ? ` ${arg}` : ""}`);
      return true;
    },
    [threadId, reload, sendMessage],
  );

  const stop = useCallback(() => {
    abortRef.current?.abort();
    abortRef.current = null;
    setStreaming(false);
  }, []);

  return {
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
    reload,
  };
}
