"use client";

import { use } from "react";
import { ChatBox } from "@/components/workspace/chat-box";
import { Sidebar } from "@/components/workspace/sidebar";

export default function ThreadChatPage({
  params,
}: {
  params: Promise<{ thread_id: string }>;
}) {
  const { thread_id } = use(params);

  return (
    <div className="flex h-dvh overflow-hidden bg-[var(--background)]">
      <Sidebar activeThreadId={thread_id} />
      <main className="flex min-w-0 flex-1 flex-col">
        <ChatBox threadId={thread_id} />
      </main>
    </div>
  );
}
