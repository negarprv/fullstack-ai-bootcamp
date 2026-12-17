// Reads a Server-Sent Events (SSE) stream, the format in which the chat server sends a reply piece by piece.

/** One event of the stream: its type (message, unless the server names another) and its data. */
export type SseEvent = { event: string; data: string };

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
  for (;;) {
    const { done, value } = await reader.read();
    if (done) return;
    for (const line of decoder.decode(value).split("\n")) {
      if (!line.startsWith("data: ")) continue;
      const data = line.slice("data: ".length);
      if (data === "[DONE]") return;
      onEvent({ event: "message", data });
    }
  }
}
