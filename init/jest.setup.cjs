// Browsers have these and jsdom, the page the tests run in, does not, so the tests borrow Node's.
const { TextDecoder, TextEncoder } = require("node:util");
const { ReadableStream } = require("node:stream/web");
const { randomUUID } = require("node:crypto");

for (const [name, value] of Object.entries({ TextDecoder, TextEncoder, ReadableStream })) {
  if (globalThis[name] === undefined) globalThis[name] = value;
}
// jsdom has crypto.getRandomValues but not crypto.randomUUID.
if (globalThis.crypto && typeof globalThis.crypto.randomUUID !== "function") globalThis.crypto.randomUUID = randomUUID;
