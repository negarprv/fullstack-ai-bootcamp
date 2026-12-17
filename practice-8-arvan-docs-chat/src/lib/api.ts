// Sends the conversation to the page's own server and streams the reply back. The server
// (server/chat-proxy.ts during development) adds the system prompt and the API key.
import { readSse } from "./sse";

export type ChatPart =
  | { type: "text"; text: string }
  | { type: "image_url"; image_url: { url: string } }
  | { type: "file"; file: { filename: string; file_data: string } };

/** One message of the history that the server receives. */
export type ChatTurn = { role: "user" | "assistant"; content: string | ChatPart[] };

export type ChatRequest = { messages: ChatTurn[] };

/** The server answered with a status code outside 200 to 299. */
export class HttpError extends Error {
  readonly status: number;

  constructor(status: number) {
    super(`the chat server answered with status ${status}`);
    this.name = "HttpError";
    this.status = status;
  }
}

/** The model provider reported an error in the middle of the stream. */
export class StreamError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "StreamError";
  }
}

type ChatChunk = {
  choices?: { delta?: { content?: string | null }; finish_reason?: string | null }[];
  error?: { message?: string };
};

function parse(data: string): ChatChunk {
  try {
    return JSON.parse(data) as ChatChunk;
  } catch {
    throw new StreamError(`the stream sent data that is not JSON: ${data.slice(0, 40)}`);
  }
}

/**
 * Posts the request to /api/chat and calls onDelta with every piece of the reply, in order,
 * then resolves with the finish reason. Rejects with HttpError for a status outside 2xx,
 * with StreamError for an error in the stream, and with the error of fetch when the
 * connection fails; after signal.abort() that error is an AbortError.
 */
export async function streamChat(
  request: ChatRequest,
  options: { signal: AbortSignal; onDelta: (text: string) => void },
): Promise<string> {
  const response = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
    body: JSON.stringify(request),
    signal: options.signal,
  });
  if (!response.ok || !response.body) throw new HttpError(response.status);

  let finishReason = "stop";
  await readSse(response.body, ({ event, data }) => {
    const chunk = parse(data);
    if (event === "error" || chunk.error) throw new StreamError(chunk.error?.message ?? "the stream reported an error");
    const choice = chunk.choices?.[0];
    if (choice?.delta?.content) options.onDelta(choice.delta.content);
    if (choice?.finish_reason) finishReason = choice.finish_reason;
  });
  return finishReason;
}
