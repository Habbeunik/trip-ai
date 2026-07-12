"use client";

import { useCallback, type KeyboardEvent } from "react";
import { ArrowUp, Lightbulb, Mic, Paperclip } from "lucide-react";

import { cn } from "@/lib/utils";

interface ChatComposerProps {
  value: string;
  onChange: (value: string) => void;
  onSend: (text: string) => void;
  placeholder?: string;
  disabled?: boolean;
  className?: string;
  variant?: "default" | "hero";
}

export function ChatComposer({
  value,
  onChange,
  onSend,
  placeholder = "Ask anything…",
  disabled = false,
  className,
  variant = "default",
}: ChatComposerProps) {
  const isHero = variant === "hero";

  const handleSend = useCallback(() => {
    const trimmed = value.trim();
    if (!trimmed || disabled) return;
    onSend(trimmed);
  }, [value, onSend, disabled]);

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const canSend = !disabled && value.trim().length > 0;

  return (
    <div className={cn("mx-auto w-full", isHero ? "max-w-3xl px-4" : "max-w-2xl px-4", className)}>
      <div
        className={cn(
          "rounded-2xl border border-border bg-surface transition-shadow focus-within:ring-2 focus-within:ring-accent/20",
          isHero ? "min-h-[140px] shadow-md" : "shadow-lg",
        )}
        style={{ boxShadow: isHero ? undefined : `0 8px 32px var(--composer-shadow), 0 2px 8px var(--shadow)` }}
      >
        <textarea
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={placeholder}
          disabled={disabled}
          rows={isHero ? 3 : 1}
          className={cn(
            "block w-full resize-none bg-transparent px-5 text-base font-medium text-foreground placeholder:font-normal placeholder:text-muted-foreground focus:outline-none disabled:opacity-50",
            isHero ? "pt-5 pb-2" : "px-4 pt-4 pb-2",
          )}
        />
        <div className="flex items-center justify-between px-4 pb-4 pt-1">
          <div className="flex items-center gap-2">
            {isHero && (
              <span className="inline-flex items-center gap-1.5 rounded-full border border-accent/30 bg-accent-soft px-3 py-1.5 text-xs font-bold text-accent">
                <Lightbulb className="h-3.5 w-3.5" />
                Trip planning
              </span>
            )}
            {isHero && (
              <button
                type="button"
                className="rounded-lg p-2 text-muted transition-colors hover:bg-surface-hover hover:text-foreground"
                aria-label="Attach file"
                tabIndex={-1}
              >
                <Paperclip className="h-4 w-4" />
              </button>
            )}
            {!isHero && (
              <button
                type="button"
                className="rounded-lg p-2 text-muted transition-colors hover:bg-surface-hover hover:text-foreground"
                aria-label="Voice input"
                tabIndex={-1}
              >
                <Mic className="h-4 w-4" />
              </button>
            )}
          </div>
          <button
            type="button"
            onClick={handleSend}
            disabled={!canSend}
            aria-label="Send message"
            className={cn(
              "flex items-center justify-center transition-all",
              isHero ? "h-10 w-10 rounded-xl" : "h-9 w-9 rounded-full",
              canSend
                ? "bg-accent text-white shadow-md hover:bg-[var(--accent-hover)]"
                : "cursor-not-allowed bg-border text-muted-foreground",
            )}
          >
            <ArrowUp className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );
}
