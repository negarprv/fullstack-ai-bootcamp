// Reads a Server-Sent Events (SSE) stream, the format in which the chat server sends a reply piece by piece.

/** One event of the stream: its type (message, unless the server names another) and its data. */
export type SseEvent = { event: string; data: string };

function splitField(line: string): { field: string; value: string } {
  const colon = line.indexOf(":");
  if (colon === -1) return { field: line, value: "" };
  const value = line.slice(colon + 1);
  return {
    field: line.slice(0, colon),
    value: value.startsWith(" ") ? value.slice(1) : value,
  };
}

/**
 * Reads the stream and calls onEvent for every event, in order. Returns when the data [DONE]
 * arrives, which is not passed to onEvent, or when the stream ends.
 */
export async function readSse(
  body: ReadableStream<Uint8Array>,
  onEvent: (event: SseEvent) => void,
): Promise<void> {
  const reader = body.getReader();
  const decoder = new TextDecoder();
  let pending = "";
  // A line already ended at "\r", so a "\n" arriving next, even chunks later, is the same ending.
  let skipLineFeed = false;
  let eventType = "";
  let dataLines: string[] = [];
  let streamEnded = false;
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) {
        streamEnded = true;
        return;
      }
      const lines: string[] = [];
      for (const char of decoder.decode(value, { stream: true })) {
        if (skipLineFeed) {
          skipLineFeed = false;
          if (char === "\n") continue;
        }
        if (char === "\r" || char === "\n") {
          lines.push(pending);
          pending = "";
          skipLineFeed = char === "\r";
        } else {
          pending += char;
        }
      }
      for (const line of lines) {
        if (line === "") {
          if (dataLines.length > 0) {
            const data = dataLines.join("\n");
            if (data === "[DONE]") return;
            onEvent({ event: eventType || "message", data });
          }
          eventType = "";
          dataLines = [];
          continue;
        }
        if (line.startsWith(":")) continue;
        const { field, value: fieldValue } = splitField(line);
        if (field === "data") dataLines.push(fieldValue);
        if (field === "event") eventType = fieldValue;
      }
    }
  } finally {
    // Not awaited, because cancel() may never settle; its rejection on a broken stream is
    // dropped so it cannot hide the original error.
    if (!streamEnded) reader.cancel().catch(() => {});
  }
}
