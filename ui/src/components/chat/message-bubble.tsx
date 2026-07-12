"use client";

import type { ChatMessage } from "@/types/chat";

interface MessageBubbleProps {
  message: ChatMessage;
}

export function MessageBubble({ message }: MessageBubbleProps) {
  const isUser = message.role === "user";

  if (isUser) {
    return (
      <div className="flex justify-end">
        <div
          className="max-w-[85%] rounded-2xl px-4 py-3 text-base font-medium leading-relaxed text-white"
          style={{ background: "var(--user-bubble)" }}
        >
          {message.content}
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-2xl">
      <p className="whitespace-pre-wrap text-base font-medium leading-[1.75] text-foreground">
        {message.content}
        {message.isStreaming && (
          <span className="ml-0.5 inline-block animate-pulse text-accent">▋</span>
        )}
      </p>
    </div>
  );
}
