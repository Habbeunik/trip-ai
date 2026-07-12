"use client";

import { Compass, Sparkles, Wallet } from "lucide-react";

import { FEATURE_CARDS } from "@/lib/constants";
import type { FeatureCard } from "@/types/chat";
import { cn } from "@/lib/utils";

const ICONS = {
  compass: Compass,
  wallet: Wallet,
  sparkles: Sparkles,
} as const;

interface FeatureCardsProps {
  onSelect: (prompt: string) => void;
  className?: string;
}

function Card({ card, onSelect }: { card: FeatureCard; onSelect: (prompt: string) => void }) {
  const Icon = ICONS[card.icon];

  return (
    <button
      type="button"
      onClick={() => onSelect(card.prompt)}
      className="flex flex-1 flex-col rounded-2xl border border-border bg-surface p-5 text-left shadow-sm transition-all hover:border-accent/30 hover:shadow-md"
    >
      <Icon className="h-5 w-5 text-accent" strokeWidth={2} />
      <p className="mt-4 text-base font-bold text-foreground">{card.title}</p>
      <p className="mt-1.5 text-sm leading-relaxed text-muted">{card.description}</p>
    </button>
  );
}

export function FeatureCards({ onSelect, className }: FeatureCardsProps) {
  return (
    <div className={cn("grid gap-4 sm:grid-cols-3", className)}>
      {FEATURE_CARDS.map((card) => (
        <Card key={card.id} card={card} onSelect={onSelect} />
      ))}
    </div>
  );
}
