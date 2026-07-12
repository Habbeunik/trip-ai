"use client";

import { AnimatePresence } from "framer-motion";

import { ChatShell } from "@/components/chat/chat-shell";
import { SplashOverlay } from "@/components/splash/splash-screen";
import { useChat } from "@/hooks/use-chat";
import { useSplashGate } from "@/hooks/use-splash-gate";

export function AppGate() {
  const { ready, showSplash, skipSplash } = useSplashGate({ minDurationMs: 1400 });
  const chat = useChat();

  if (!ready) {
    return <div className="h-[100dvh] bg-background" />;
  }

  return (
    <>
      <AnimatePresence mode="wait">
        {!showSplash ? <ChatShell key="chat" chat={chat} /> : null}
      </AnimatePresence>
      <SplashOverlay show={showSplash} onSkip={skipSplash} />
    </>
  );
}
