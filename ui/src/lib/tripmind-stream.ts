/** SSE event payloads from TripMind POST /v1/trips/{thread_id}/messages/stream */

export type StreamEventType =
  | "token"
  | "assistant_message"
  | "structured"
  | "suggested_replies"
  | "error"
  | "turn_end";

export interface StreamEvent {
  type: StreamEventType;
  text?: string;
  message?: string;
  code?: string;
  replies?: string[];
  trip_structured_data?: Record<string, unknown>;
  current_node?: string;
  format?: string;
}

export interface StreamTurnOptions {
  threadId: string;
  text: string;
  format?: "markdown" | "plain" | "html";
  onEvent: (event: StreamEvent) => void;
  signal?: AbortSignal;
}

function parseSseBlock(block: string): StreamEvent | null {
  const lines = block.split("\n");
  let dataLine = "";

  for (const line of lines) {
    if (line.startsWith("data:")) {
      dataLine += line.slice(5).trimStart();
    }
  }

  if (!dataLine) return null;

  try {
    return JSON.parse(dataLine) as StreamEvent;
  } catch {
    return null;
  }
}

/** POST a streaming turn and invoke `onEvent` for each SSE frame. */
export async function streamTripTurn({
  threadId,
  text,
  format = "markdown",
  onEvent,
  signal,
}: StreamTurnOptions): Promise<void> {
  const res = await fetch(`/api/tripmind/v1/trips/${encodeURIComponent(threadId)}/messages/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, format }),
    signal,
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body.detail) detail = String(body.detail);
    } catch {
      /* ignore */
    }
    onEvent({ type: "error", message: detail, code: "http_error" });
    return;
  }

  if (!res.body) {
    onEvent({ type: "error", message: "No response stream from server.", code: "no_body" });
    return;
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const frames = buffer.split("\n\n");
    buffer = frames.pop() ?? "";

    for (const frame of frames) {
      const trimmed = frame.trim();
      if (!trimmed || trimmed.startsWith(":")) continue;
      const event = parseSseBlock(trimmed);
      if (event) onEvent(event);
    }
  }

  if (buffer.trim()) {
    const event = parseSseBlock(buffer.trim());
    if (event) onEvent(event);
  }
}
