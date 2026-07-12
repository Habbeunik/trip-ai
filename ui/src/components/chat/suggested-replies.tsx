"use client";

interface SuggestedRepliesProps {
  replies: string[];
  onSelect: (reply: string) => void;
  disabled?: boolean;
}

export function SuggestedReplies({ replies, onSelect, disabled }: SuggestedRepliesProps) {
  if (replies.length === 0) return null;

  return (
    <div className="mx-auto mb-3 flex max-w-2xl flex-wrap gap-2 px-4">
      {replies.map((reply) => (
        <button
          key={reply}
          type="button"
          disabled={disabled}
          onClick={() => onSelect(reply)}
          className="rounded-full border border-border bg-surface px-3 py-1.5 text-sm font-semibold text-foreground shadow-sm transition-colors hover:border-accent/40 hover:bg-accent-soft disabled:opacity-50"
        >
          {reply}
        </button>
      ))}
    </div>
  );
}
