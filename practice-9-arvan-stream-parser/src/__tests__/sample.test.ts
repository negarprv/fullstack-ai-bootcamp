// Sample tests, one for each step of the task. Run the test of one step with:
//   pnpm test -t "step 1"
import { readSse, type SseEvent } from "../lib/sse";
import { bodyOf, byteLength, cutAt, type FakeBody } from "./streams";

async function eventsOf(body: FakeBody): Promise<SseEvent[]> {
  const events: SseEvent[] = [];
  await readSse(body.stream, (event) => events.push(event));
  return events;
}

test("step 1: a line cut between two chunks is read whole", async () => {
  const body = bodyOf(["data: purge the ", "cache\n\ndata: done\n\n"]);
  expect(await eventsOf(body)).toEqual([
    { event: "message", data: "purge the cache" },
    { event: "message", data: "done" },
  ]);
});

test("step 2: a Persian name cut inside a letter arrives intact", async () => {
  const text = "data: ژیلا\n\n";
  const body = bodyOf(cutAt(text, byteLength("data: ") + 1));
  expect(await eventsOf(body)).toEqual([{ event: "message", data: "ژیلا" }]);
});

test("step 3: data lines join, the event field names the event and the space is optional", async () => {
  const body = bodyOf([": hello\nevent: error\ndata:quota\ndata: exceeded\n\ndata: next\n\n"]);
  expect(await eventsOf(body)).toEqual([
    { event: "error", data: "quota\nexceeded" },
    { event: "message", data: "next" },
  ]);
});

test("step 4: CRLF and lone CR end lines, even when a chunk ends between CR and LF", async () => {
  const body = bodyOf(["data: a\r", "\ndata: b\r\n\r", "\ndata: c\r\r"]);
  expect(await eventsOf(body)).toEqual([
    { event: "message", data: "a\nb" },
    { event: "message", data: "c" },
  ]);
});

test("step 5: [DONE] cancels a stream that stays open, and a broken stream rejects with its error", async () => {
  const body = bodyOf(["data: a\n\ndata: [DONE]\n\n"], { keepOpen: true });
  expect(await eventsOf(body)).toEqual([{ event: "message", data: "a" }]);
  expect(body.cancelled).toBe(true);
  const broken = bodyOf([], { keepOpen: true });
  broken.fail(new TypeError("network error"));
  await expect(eventsOf(broken)).rejects.toThrow("network error");
});
