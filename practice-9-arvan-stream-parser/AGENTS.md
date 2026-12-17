# ArvanCloud docs chat: stream parser

`src/lib/sse.ts` reads the Server-Sent Events (SSE) stream of the chat server, and
`src/lib/api.ts` turns that stream into the text of a reply. Both files come from the chat page
project. `recordings/` holds three streams captured from real servers, byte for byte.

## Commands

- `pnpm install` once
- `pnpm test` runs the sample tests, and `pnpm test -t "step 3"` runs the test of one step
- `pnpm typecheck` checks the types

## Where to work

- Edit only `src/lib/sse.ts`. Keep the names and signatures of its exports, `readSse` and
  `SseEvent`.
- Never change the tests, `src/__tests__/streams.ts`, `recordings/`, `src/lib/api.ts` or the
  config files, and do not add packages. A test that fails points at a bug in `sse.ts`.

## The format

Follow the event stream rules of the HTML standard (WHATWG, "Server-sent events"):

- The bytes are UTF-8, and a chunk can end anywhere: inside a line, inside a letter, or between
  the CR and the LF of a line ending. A chunk can also be empty.
- A line ends with CRLF, LF or CR. An empty line ends an event.
- A line that starts with a colon is a comment. Other lines are `field: value`, and one space
  after the colon is optional.
- `data` lines of one event join with a newline. `event` sets the type of the event, which is
  `message` when it is missing. Other fields are ignored.
- Send each event as soon as its empty line arrives.
- An event with no `data` line is not sent, and an event cut off by the end of the stream is
  dropped. Either way, the next event starts empty.

## The end of a reply

`[DONE]` is not part of SSE. The chat server, like other OpenAI-compatible servers, sends the
data `[DONE]` to end a reply.

- `[DONE]` is not an event. Stop reading there and send nothing after it, not even from the
  same chunk.
- Cancel the stream whenever reading stops before the end, also when `onEvent` throws.
- Errors from `onEvent` or from a broken connection reach the caller unchanged.

## How to work

- Before changing code, name the failing test and explain why it fails.
- Fix one step at a time, run its sample test, then run all the tests.
