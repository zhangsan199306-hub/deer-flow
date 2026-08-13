"use client";

import { ChatBox } from "@/components/workspace/chat-box";
import { Sidebar } from "@/components/workspace/sidebar";

export default function ChatsPage() {
  return (
    <div className="flex h-dvh overflow-hidden bg-[var(--background)]">
      <Sidebar />
      <main className="flex min-w-0 flex-1 flex-col">
        <ChatBox threadId={null} />
      </main>
    </div>
  );
}
