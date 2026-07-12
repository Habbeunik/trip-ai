"use client";

import { motion, useReducedMotion } from "framer-motion";

import { FeatureCards } from "@/components/chat/feature-cards";
import { ChatComposer } from "@/components/chat/chat-composer";
import { TripMindLogo } from "@/components/brand/tripmind-logo";
import type { AgentProfile } from "@/types/chat";

interface IntroPageProps {
  agent: AgentProfile;
  draft: string;
  onDraftChange: (value: string) => void;
  onSend: (text: string) => void;
  onSelectStarter: (prompt: string) => void;
  isStreaming?: boolean;
}

export function IntroPage({
  agent,
  draft,
  onDraftChange,
  onSend,
  onSelectStarter,
  isStreaming = false,
}: IntroPageProps) {
  const reduceMotion = useReducedMotion();

  return (
    <motion.div
      initial={reduceMotion ? false : { opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.4 }}
      className="flex min-h-0 flex-1 flex-col overflow-y-auto px-4 pb-8"
    >
      <div className="mx-auto flex w-full max-w-3xl flex-1 flex-col items-center justify-center py-8 text-center">
        <TripMindLogo size="lg" className="mx-auto" />

        <h1 className="mt-8 max-w-xl text-3xl font-bold leading-tight tracking-tight text-foreground sm:text-4xl">
          {agent.introHeading}
        </h1>

        <p className="mt-3 max-w-md text-base font-medium text-muted">{agent.introSubtext}</p>

        <div className="mt-10 w-full">
          <ChatComposer
            variant="hero"
            value={draft}
            onChange={onDraftChange}
            onSend={onSend}
            disabled={isStreaming}
            placeholder="Ask anything…"
            className="px-0"
          />
        </div>
      </div>

      <FeatureCards onSelect={onSelectStarter} className="mx-auto w-full max-w-3xl pt-4" />
    </motion.div>
  );
}
