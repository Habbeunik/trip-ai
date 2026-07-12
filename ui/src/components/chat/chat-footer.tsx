"use client";

import { CHAT_DISCLAIMER } from "@/lib/constants";

import { ChatComposer } from "@/components/chat/chat-composer";
import { SuggestedReplies } from "@/components/chat/suggested-replies";

interface ChatFooterProps {
  value: string;
  onChange: (value: string) => void;
  onSend: (text: string) => void;
  isStreaming?: boolean;
  suggestedReplies?: string[];
  onSelectSuggestedReply?: (reply: string) => void;
}

export function ChatFooter({
  value,
  onChange,
  onSend,
  isStreaming = false,
  suggestedReplies = [],
  onSelectSuggestedReply,
}: ChatFooterProps) {
  return (
    <footer className="shrink-0 pb-6 pt-2">
      <SuggestedReplies
        replies={suggestedReplies}
        onSelect={(reply) => onSelectSuggestedReply?.(reply)}
        disabled={isStreaming}
      />
      <ChatComposer
        value={value}
        onChange={onChange}
        onSend={onSend}
        disabled={isStreaming}
        placeholder={isStreaming ? "TripMind is thinking…" : undefined}
      />
      <p className="mx-auto mt-3 max-w-2xl px-4 text-center text-xs text-muted-foreground">
        {CHAT_DISCLAIMER}
      </p>
    </footer>
  );
}
