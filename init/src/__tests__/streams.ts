// Fake response bodies for the tests. A body hands its bytes to the reader in pieces of our
// choosing, the way a CDN or a slow network cuts a real response, and remembers whether the
// reader cancelled it.
import { readFileSync } from "node:fs";
import path from "node:path";

const encoder = new TextEncoder();

/** The bytes of a file in recordings/. */
export function recording(name: string): Uint8Array {
  return new Uint8Array(readFileSync(path.join(__dirname, "..", "..", "recordings", name)));
}

/** Length of a text in UTF-8 bytes. A Persian letter is two bytes, an emoji is four. */
export function byteLength(text: string): number {
  return encoder.encode(text).length;
}

/** Cuts the bytes of `content` at the given byte offsets. */
export function cutAt(content: string | Uint8Array, ...offsets: number[]): Uint8Array[] {
  const bytes = typeof content === "string" ? encoder.encode(content) : content;
  const edges = [0, ...offsets, bytes.length];
  return edges.slice(1).map((end, i) => bytes.slice(edges[i], end));
}

/** Cuts the bytes of `content` into pieces of `size` bytes. */
export function cutEvery(content: string | Uint8Array, size: number): Uint8Array[] {
  const bytes = typeof content === "string" ? encoder.encode(content) : content;
  const pieces: Uint8Array[] = [];
  for (let start = 0; start < bytes.length; start += size) pieces.push(bytes.slice(start, start + size));
  return pieces;
}

/** A response body whose pieces the test pushes one by one. */
export class FakeBody {
  readonly stream: ReadableStream<Uint8Array>;
  /** True once the reader has cancelled the stream, which closes the connection. */
  cancelled = false;
  private controller!: ReadableStreamDefaultController<Uint8Array>;

  constructor() {
    this.stream = new ReadableStream<Uint8Array>({
      start: (controller) => {
        this.controller = controller;
      },
      cancel: () => {
        this.cancelled = true;
      },
    });
  }

  push(piece: string | Uint8Array): void {
    this.controller.enqueue(typeof piece === "string" ? encoder.encode(piece) : piece);
  }

  /** The server ends the response. */
  close(): void {
    this.controller.close();
  }

  /** The connection breaks. */
  fail(error: unknown): void {
    this.controller.error(error);
  }
}

/**
 * A body that hands over the given pieces and then ends. With `keepOpen` it never ends, like a
 * server that keeps the connection open after its last event.
 */
export function bodyOf(pieces: (string | Uint8Array)[], { keepOpen = false } = {}): FakeBody {
  const body = new FakeBody();
  for (const piece of pieces) body.push(piece);
  if (!keepOpen) body.close();
  return body;
}
