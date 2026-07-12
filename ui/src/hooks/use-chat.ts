"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { AGENT } from "@/lib/constants";
import { streamTripTurn } from "@/lib/tripmind-stream";
import { createThreadId } from "@/lib/thread-id";
import { generateId } from "@/lib/utils";
import type { ChatMessage } from "@/types/chat";

function createMessage(
  role: ChatMessage["role"],
  content: string,
  extra?: Partial<ChatMessage>,
): ChatMessage {
  return {
    id: generateId(),
    role,
    content,
    createdAt: Date.now(),
    ...extra,
  };
}

export function useChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [draft, setDraft] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);
  const [suggestedReplies, setSuggestedReplies] = useState<string[]>([]);
  const threadIdRef = useRef<string>("");
  const abortRef = useRef<AbortController | null>(null);

  const showWelcome = messages.length === 0 && !isStreaming;

  useEffect(() => {
    threadIdRef.current = createThreadId();
    return () => abortRef.current?.abort();
  }, []);

  const sendMessage = useCallback(
    async (text: string) => {
      const trimmed = text.trim();
      if (!trimmed || isStreaming) return;

      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;

      const assistantId = generateId();
      // Accumulate outside React state so batched setState calls (many SSE frames
      // parsed in one read) do not each start from the same stale content snapshot.
      let assistantContent = "";
      let turnEnded = false;

      const syncAssistantContent = (next: string) => {
        assistantContent = next;
        setMessages((prev) =>
          prev.map((m) => (m.id === assistantId ? { ...m, content: next } : m)),
        );
      };

      let renderFrame: number | null = null;
      const flushAssistantRender = () => {
        if (renderFrame !== null) {
          cancelAnimationFrame(renderFrame);
          renderFrame = null;
        }
        syncAssistantContent(assistantContent);
      };
      const scheduleAssistantRender = () => {
        if (renderFrame !== null) return;
        renderFrame = requestAnimationFrame(() => {
          renderFrame = null;
          syncAssistantContent(assistantContent);
        });
      };

      const appendAssistantContent = (chunk: string) => {
        if (!chunk) return;
        assistantContent += chunk;
        scheduleAssistantRender();
      };

      setDraft("");
      setSuggestedReplies([]);
      setIsStreaming(true);
      setMessages((prev) => [
        ...prev,
        createMessage("user", trimmed),
        createMessage("assistant", "", { id: assistantId, isStreaming: true }),
      ]);

      try {
        await streamTripTurn({
          threadId: threadIdRef.current,
          text: trimmed,
          format: "markdown",
          signal: controller.signal,
          onEvent: (event) => {
            switch (event.type) {
              case "token":
                appendAssistantContent(event.text ?? "");
                break;
              case "assistant_message":
                appendAssistantContent(event.text ?? "");
                break;
              case "suggested_replies":
                setSuggestedReplies(event.replies ?? []);
                break;
              case "error":
                // Ignore late errors after a successful turn_end (server cleanup bug).
                if (turnEnded && assistantContent.trim()) {
                  console.error("[TripMind stream]", event.message, event.code);
                  break;
                }
                syncAssistantContent(event.message ?? "Something went wrong.");
                setIsStreaming(false);
                break;
              case "turn_end":
                turnEnded = true;
                flushAssistantRender();
                setMessages((prev) =>
                  prev.map((m) => (m.id === assistantId ? { ...m, isStreaming: false } : m)),
                );
                setIsStreaming(false);
                break;
              default:
                break;
            }
          },
        });
      } catch (err) {
        if ((err as Error).name === "AbortError") return;
        syncAssistantContent("Could not reach TripMind. Is the API running on port 8000?");
      } finally {
        flushAssistantRender();
        setIsStreaming(false);
        setMessages((prev) =>
          prev.map((m) => (m.id === assistantId ? { ...m, isStreaming: false } : m)),
        );
      }
    },
    [isStreaming],
  );

  const selectStarter = useCallback(
    (prompt: string) => {
      void sendMessage(prompt);
    },
    [sendMessage],
  );

  const selectSuggestedReply = useCallback(
    (reply: string) => {
      void sendMessage(reply);
    },
    [sendMessage],
  );

  return {
    agent: AGENT,
    messages,
    draft,
    setDraft,
    sendMessage,
    selectStarter,
    selectSuggestedReply,
    showWelcome,
    isStreaming,
    suggestedReplies,
  };
}

export type ChatController = ReturnType<typeof useChat>;
