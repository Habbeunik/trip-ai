"use client";

import { ChevronDown, Link2, Search, Share2 } from "lucide-react";

import { ThemeToggle } from "@/components/theme/theme-toggle";

interface ChatHeaderProps {
  title?: string;
}

export function ChatHeader({ title = "TripMind" }: ChatHeaderProps) {
  return (
    <header className="flex shrink-0 items-center justify-between border-b border-border px-5 py-3">
      <button
        type="button"
        className="flex items-center gap-1.5 text-base font-bold text-foreground"
        aria-label="App menu"
      >
        {title}
        <ChevronDown className="h-4 w-4 text-muted" />
      </button>

      <div className="flex items-center gap-2">
        <button
          type="button"
          className="hidden rounded-xl border border-border p-2 text-muted transition-colors hover:bg-surface-hover hover:text-foreground sm:flex"
          aria-label="Search"
        >
          <Search className="h-4 w-4" />
        </button>
        <button
          type="button"
          className="hidden rounded-xl border border-border p-2 text-muted transition-colors hover:bg-surface-hover hover:text-foreground sm:flex"
          aria-label="Copy link"
        >
          <Link2 className="h-4 w-4" />
        </button>
        <button
          type="button"
          className="hidden items-center gap-1.5 rounded-xl border border-border px-3 py-2 text-sm font-semibold text-foreground transition-colors hover:bg-surface-hover sm:flex"
        >
          <Share2 className="h-4 w-4" />
          Share
        </button>
        <ThemeToggle />
      </div>
    </header>
  );
}
