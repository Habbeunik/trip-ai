"use client";

import { IntroPage } from "@/components/chat/intro-page";
import { ChatHeader } from "@/components/chat/chat-header";
import { ChatFooter } from "@/components/chat/chat-footer";
import { MessageList } from "@/components/chat/message-list";
import type { ChatController } from "@/hooks/use-chat";

interface ChatShellProps {
  chat: ChatController;
}

export function ChatShell({ chat }: ChatShellProps) {
  const {
    agent,
    messages,
    draft,
    setDraft,
    sendMessage,
    selectStarter,
    selectSuggestedReply,
    showWelcome,
    isStreaming,
    suggestedReplies,
  } = chat;

  return (
    <div className="relative flex h-[100dvh] flex-col bg-background">
      <ChatHeader />

      <main className="flex min-h-0 flex-1 flex-col overflow-hidden">
        {showWelcome ? (
          <IntroPage
            agent={agent}
            draft={draft}
            onDraftChange={setDraft}
            onSend={sendMessage}
            onSelectStarter={selectStarter}
            isStreaming={isStreaming}
          />
        ) : (
          <MessageList messages={messages} />
        )}
      </main>

      {!showWelcome && (
        <ChatFooter
          value={draft}
          onChange={setDraft}
          onSend={sendMessage}
          isStreaming={isStreaming}
          suggestedReplies={suggestedReplies}
          onSelectSuggestedReply={selectSuggestedReply}
        />
      )}
    </div>
  );
}
