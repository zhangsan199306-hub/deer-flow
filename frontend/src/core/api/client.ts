const API_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") ||
  "http://localhost:8001";

export type Thread = {
  id: string;
  thread_id?: string;
  title: string;
  created_at?: string;
  updated_at?: string;
  goal?: string | null;
  status?: string;
};

export type Message = {
  id: string;
  role: "user" | "assistant" | "system" | "tool";
  content: string;
  created_at?: string;
  type?: string;
};

export type Artifact = {
  name: string;
  path: string;
  relative_path?: string;
  size?: number | null;
};

export type TodoItem = {
  id?: string;
  content?: string;
  text?: string;
  status?: string;
  done?: boolean;
};

export type ClarificationArtifact = {
  type?: string;
  question?: string;
  options?: Array<{ id?: string; label?: string } | string>;
  allow_free_text?: boolean;
  form_schema?: Record<string, unknown> | null;
  tool_call_id?: string;
};

export type ThreadDetail = Thread & {
  messages: Message[];
  artifacts?: Artifact[];
  todos?: TodoItem[];
  pending_clarification?: ClarificationArtifact | null;
  goal?: string | null;
  summary_text?: string | null;
};

export type Model = {
  name: string;
  display_name?: string;
};

export type Skill = {
  name: string;
  description?: string;
  enabled?: boolean;
  path?: string;
};

export type MemoryFact = {
  id: string;
  content: string;
  category?: string;
  metadata?: Record<string, unknown>;
};

export type StreamEvent =
  | { type: "token"; content: string }
  | { type: "done"; status?: string }
  | { type: "error"; message: string }
  | { type: "tool_call"; tool_calls: unknown }
  | { type: "tool_result"; message: unknown }
  | { type: "clarification"; artifact: ClarificationArtifact };

function normalizeMessage(raw: Record<string, unknown>): Message {
  const type = String(raw.type || raw.role || "assistant");
  let role: Message["role"] = "assistant";
  if (type === "human" || type === "user") role = "user";
  else if (type === "system") role = "system";
  else if (type === "tool") role = "tool";
  else role = "assistant";

  const content = raw.content;
  return {
    id: String(raw.id || `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`),
    role,
    content:
      typeof content === "string"
        ? content
        : content == null
          ? ""
          : JSON.stringify(content),
    type,
  };
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  });

  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(text || `Request failed: ${res.status} ${res.statusText}`);
  }

  if (res.status === 204) {
    return undefined as T;
  }

  return res.json() as Promise<T>;
}

export async function getHealth(): Promise<{ status: string }> {
  return request("/api/health");
}

export async function listModels(): Promise<Model[]> {
  const data = await request<{ models: Model[] } | Model[]>("/api/models");
  return Array.isArray(data) ? data : data.models ?? [];
}

export async function listThreads(): Promise<Thread[]> {
  const data = await request<{ threads: Thread[] } | Thread[]>("/api/threads");
  const threads = Array.isArray(data) ? data : data.threads ?? [];
  return threads.map((t) => ({
    ...t,
    id: t.id || t.thread_id || "",
  }));
}

export async function createThread(title?: string): Promise<Thread> {
  const t = await request<Thread>("/api/threads", {
    method: "POST",
    body: JSON.stringify(title ? { title } : {}),
  });
  return { ...t, id: t.id || t.thread_id || "" };
}

export async function getThread(threadId: string): Promise<ThreadDetail> {
  const data = await request<ThreadDetail & { messages?: Record<string, unknown>[] }>(
    `/api/threads/${threadId}`,
  );
  return {
    ...data,
    id: data.id || data.thread_id || threadId,
    messages: (data.messages || []).map((m) =>
      normalizeMessage(m as Record<string, unknown>),
    ),
    artifacts: data.artifacts || [],
    todos: data.todos || [],
    pending_clarification: data.pending_clarification || null,
  };
}

export async function listArtifacts(threadId: string): Promise<Artifact[]> {
  const data = await request<{ artifacts: Artifact[] }>(
    `/api/threads/${threadId}/artifacts`,
  );
  return data.artifacts || [];
}

export async function setThreadGoal(
  threadId: string,
  goal: string | null,
): Promise<{ goal: string | null }> {
  return request(`/api/threads/${threadId}/goal`, {
    method: "PUT",
    body: JSON.stringify({ goal }),
  });
}

export async function compactThread(threadId: string): Promise<{
  compacted: boolean;
  summary?: string;
  message_count?: number;
}> {
  return request(`/api/threads/${threadId}/compact`, {
    method: "POST",
    body: JSON.stringify({}),
  });
}

export async function listSkills(): Promise<Skill[]> {
  const data = await request<{ skills: Skill[] }>("/api/skills");
  return data.skills || [];
}

export async function patchSkill(
  name: string,
  enabled: boolean,
): Promise<Skill> {
  return request(`/api/skills/${encodeURIComponent(name)}`, {
    method: "PATCH",
    body: JSON.stringify({ enabled }),
  });
}

export async function listMemory(): Promise<MemoryFact[]> {
  const data = await request<{ facts: MemoryFact[] }>("/api/memory");
  return data.facts || [];
}

export async function createMemory(content: string, category = "general") {
  return request("/api/memory", {
    method: "POST",
    body: JSON.stringify({ content, category }),
  });
}

export async function updateMemory(
  id: string,
  body: { content?: string; category?: string },
) {
  return request(`/api/memory/${encodeURIComponent(id)}`, {
    method: "PUT",
    body: JSON.stringify(body),
  });
}

export async function deleteMemory(id: string) {
  return request(`/api/memory/${encodeURIComponent(id)}`, { method: "DELETE" });
}

export async function getMcpConfig(): Promise<Record<string, unknown>> {
  return request("/api/mcp/config");
}

export async function patchMcpConfig(
  body: Record<string, unknown>,
): Promise<Record<string, unknown>> {
  return request("/api/mcp/config", {
    method: "PATCH",
    body: JSON.stringify(body),
  });
}

export async function listMcpServers(): Promise<{
  servers: unknown[];
  tools: unknown[];
  sdk_available?: boolean;
}> {
  return request("/api/mcp/servers");
}

export async function getAuthStatus() {
  return request<{
    authenticated: boolean;
    auth_bypass: boolean;
    has_users: boolean;
    user_id: string | null;
  }>("/api/auth/status");
}

function normalizeStreamEvent(
  eventName: string | null,
  payload: unknown,
): StreamEvent | null {
  const data =
    payload && typeof payload === "object"
      ? (payload as Record<string, unknown>)
      : {};

  const name = eventName || (typeof data.type === "string" ? data.type : null);
  if (!name) return null;

  if (name === "token") {
    const content =
      typeof data.content === "string"
        ? data.content
        : typeof payload === "string"
          ? payload
          : "";
    return { type: "token", content };
  }
  if (name === "error") {
    return {
      type: "error",
      message: String(data.message ?? "Unknown error"),
    };
  }
  if (name === "run_finished" || name === "done") {
    return {
      type: "done",
      status: typeof data.status === "string" ? data.status : undefined,
    };
  }
  if (name === "tool_call") {
    return { type: "tool_call", tool_calls: data.tool_calls };
  }
  if (name === "tool_result") {
    return { type: "tool_result", message: data.message };
  }
  if (name === "clarification") {
    const artifact =
      (data.artifact as ClarificationArtifact) ||
      (data as ClarificationArtifact);
    return { type: "clarification", artifact };
  }
  return null;
}

async function consumeSse(
  res: Response,
  onEvent: (event: StreamEvent) => void,
): Promise<void> {
  if (!res.body) {
    throw new Error("No response body for SSE stream");
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let currentEvent: string | null = null;

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const chunks = buffer.split("\n");
    buffer = chunks.pop() ?? "";

    for (const line of chunks) {
      const trimmed = line.trimEnd();
      if (!trimmed) {
        currentEvent = null;
        continue;
      }
      if (trimmed.startsWith(":")) continue;

      if (trimmed.startsWith("event:")) {
        currentEvent = trimmed.slice(6).trim();
        continue;
      }

      if (!trimmed.startsWith("data:")) continue;

      const raw = trimmed.slice(5).trim();
      if (!raw || raw === "[DONE]") {
        onEvent({ type: "done" });
        return;
      }

      let payload: unknown = raw;
      try {
        payload = JSON.parse(raw);
      } catch {
        // keep raw string
      }

      const event = normalizeStreamEvent(currentEvent, payload);
      if (!event) continue;
      onEvent(event);
      if (event.type === "done" || event.type === "error") {
        return;
      }
    }
  }
}

export async function streamRun(
  threadId: string,
  body: { message: string; model_name?: string },
  onEvent: (event: StreamEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  const res = await fetch(`${API_URL}/api/threads/${threadId}/runs/stream`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      Accept: "text/event-stream",
    },
    body: JSON.stringify(body),
    signal,
  });

  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(text || `Run failed: ${res.status} ${res.statusText}`);
  }

  await consumeSse(res, onEvent);
}

export async function resumeThread(
  threadId: string,
  body: {
    text?: string;
    option_id?: string;
    form_values?: Record<string, unknown>;
    answer?: unknown;
  },
  onEvent: (event: StreamEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  const res = await fetch(`${API_URL}/api/threads/${threadId}/resume`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      Accept: "text/event-stream",
    },
    body: JSON.stringify(body),
    signal,
  });

  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(text || `Resume failed: ${res.status} ${res.statusText}`);
  }

  await consumeSse(res, onEvent);
}

export { API_URL };
