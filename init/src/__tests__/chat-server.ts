// A fake /api/chat for the tests. It records every request and answers the way the real server
// does, with a Server-Sent Events stream. A test decides what each request gets and, with
// stream(), when every piece of the reply arrives.

/** A reply that the test writes piece by piece. */
export class ReplyStream {
  readonly body: ReadableStream<Uint8Array>;
  private controller!: ReadableStreamDefaultController<Uint8Array>;
  private open = true;

  constructor() {
    this.body = new ReadableStream<Uint8Array>({
      start: (controller) => {
        this.controller = controller;
      },
      cancel: () => {
        this.open = false;
      },
    });
  }

  /** One piece of the reply text. */
  delta(text: string): void {
    this.event({ choices: [{ index: 0, delta: { content: text }, finish_reason: null }] });
  }

  /** The last event, then [DONE] and the end of the stream. */
  finish(reason = "stop"): void {
    this.event({ choices: [{ index: 0, delta: {}, finish_reason: reason }] });
    this.write("data: [DONE]\n\n");
    if (this.open) {
      this.open = false;
      this.controller.close();
    }
  }

  /** The connection drops in the middle of the reply. */
  drop(): void {
    this.fail(new TypeError("network error"));
  }

  /** What a stream does after its request is aborted. */
  abort(): void {
    this.fail(new DOMException("The user aborted a request.", "AbortError"));
  }

  private event(data: unknown): void {
    this.write(`data: ${JSON.stringify(data)}\n\n`);
  }

  private write(text: string): void {
    if (this.open) this.controller.enqueue(new TextEncoder().encode(text));
  }

  private fail(error: unknown): void {
    if (!this.open) return;
    this.open = false;
    this.controller.error(error);
  }
}

export type SentRequest = {
  url: string;
  method: string;
  body: { messages: unknown[] };
  signal: AbortSignal | null;
};

type Answer =
  | { kind: "stream"; stream: ReplyStream; pieces: string[] | null }
  | { kind: "status"; status: number }
  | { kind: "offline" };

export type FakeChatServer = {
  /** Every request so far, in order. */
  requests: SentRequest[];
  /** The next request gets a stream that the test writes with delta() and finish(). */
  stream(): ReplyStream;
  /** The next request gets these pieces of text and the end of the reply, all at once. */
  reply(...pieces: string[]): void;
  /** The next request gets this status code and no stream. */
  status(code: number): void;
  /** The next request never reaches the server. */
  offline(): void;
};

function response(status: number, body: ReadableStream<Uint8Array> | null): Response {
  return { ok: status >= 200 && status < 300, status, body, headers: { get: () => null } } as unknown as Response;
}

/** Puts the fake server in place of fetch for the rest of the test. */
export function fakeChatServer(): FakeChatServer {
  const answers: Answer[] = [];
  const requests: SentRequest[] = [];

  const fakeFetch = async (url: RequestInfo | URL, init: RequestInit = {}): Promise<Response> => {
    const signal = init.signal ?? null;
    requests.push({ url: String(url), method: init.method ?? "GET", body: JSON.parse(String(init.body ?? "{}")), signal });
    const answer = answers.shift();
    if (!answer) throw new Error(`the fake server did not expect request number ${requests.length}`);
    if (signal?.aborted) throw new DOMException("The user aborted a request.", "AbortError");
    if (answer.kind === "offline") throw new TypeError("Failed to fetch");
    if (answer.kind === "status") return response(answer.status, null);
    const { stream, pieces } = answer;
    signal?.addEventListener("abort", () => stream.abort());
    if (pieces) {
      for (const piece of pieces) stream.delta(piece);
      stream.finish();
    }
    return response(200, stream.body);
  };
  Object.assign(globalThis, { fetch: fakeFetch });

  return {
    requests,
    stream() {
      const stream = new ReplyStream();
      answers.push({ kind: "stream", stream, pieces: null });
      return stream;
    },
    reply(...pieces) {
      answers.push({ kind: "stream", stream: new ReplyStream(), pieces });
    },
    status(code) {
      answers.push({ kind: "status", status: code });
    },
    offline() {
      answers.push({ kind: "offline" });
    },
  };
}
