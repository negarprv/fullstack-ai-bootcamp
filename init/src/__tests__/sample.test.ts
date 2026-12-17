// Sample tests, one per step of the statement. Run one step with:
//   pnpm test -t "step 1"
import { chatReducer } from "../chat/reducer";
import { buildRequest } from "../chat/request";
import { initialState, type ChatAction, type ChatState } from "../chat/types";

/** Freezes a value and everything inside it, as the judge does, so changing the input state fails. */
function freeze<T>(value: T): T {
  if (value && typeof value === "object" && !Object.isFrozen(value)) {
    Object.freeze(value);
    Object.values(value).forEach(freeze);
  }
  return value;
}

const reduce = (state: ChatState, action: ChatAction): ChatState => chatReducer(freeze(state), action);

/** A sent question with its waiting reply. */
const sent = (): ChatState =>
  reduce(reduce(initialState, { type: "send", id: "u1", replyId: "a1", text: " بلیت شیراز " }), {
    type: "accepted",
    id: "u1",
  });

test("step 1: send adds the user message and a waiting reply", () => {
  const state = reduce(initialState, { type: "send", id: "u1", replyId: "a1", text: " بلیت شیراز " });
  expect(state.messages).toEqual([
    { id: "u1", role: "user", content: "بلیت شیراز", status: "sending" },
    { id: "a1", role: "assistant", content: "", status: "waiting", replyTo: "u1" },
  ]);
  expect(reduce(state, { type: "send", id: "u2", replyId: "a2", text: "سلام" })).toBe(state);
});

test("step 2: accepted and rejected settle the user message", () => {
  expect(sent().messages[0]).toEqual({ id: "u1", role: "user", content: "بلیت شیراز", status: "sent" });
  const offline = reduce(initialState, { type: "send", id: "u1", replyId: "a1", text: "بلیت شیراز" });
  expect(reduce(offline, { type: "rejected", id: "u1" }).messages).toEqual([
    { id: "u1", role: "user", content: "بلیت شیراز", status: "failed" },
  ]);
});

test("step 3: deltas stream into the reply until finish", () => {
  let state = reduce(sent(), { type: "delta", replyId: "a1", text: "قطار " });
  state = reduce(state, { type: "delta", replyId: "a1", text: "ساعت ۲۱" });
  state = reduce(state, { type: "finish", replyId: "a1", reason: "stop" });
  expect(state.messages[1]).toEqual({
    id: "a1",
    role: "assistant",
    content: "قطار ساعت ۲۱",
    status: "done",
    replyTo: "u1",
    finishReason: "stop",
  });
});

test("step 4: retry moves a failed message to the end", () => {
  const steps: ChatAction[] = [
    { type: "send", id: "u1", replyId: "a1", text: "بلیت شیراز" },
    { type: "rejected", id: "u1" },
    { type: "send", id: "u2", replyId: "a2", text: "هتل شیراز" },
    { type: "accepted", id: "u2" },
    { type: "finish", replyId: "a2", reason: "stop" },
  ];
  const retried = reduce(steps.reduce(reduce, initialState), { type: "retry", id: "u1", replyId: "a3" });
  expect(retried.messages.map((m) => `${m.id} ${m.status}`)).toEqual(["u2 sent", "a2 done", "u1 sending", "a3 waiting"]);
  expect(retried.messages[3]).toEqual({ id: "a3", role: "assistant", content: "", status: "waiting", replyTo: "u1" });
});

/** A failed question, an answered one and a new one that is still waiting. */
function shirazChat(): ChatState {
  const steps: ChatAction[] = [
    { type: "send", id: "u1", replyId: "a1", text: "بلیت شیراز" },
    { type: "rejected", id: "u1" },
    { type: "send", id: "u2", replyId: "a2", text: "هتل شیراز" },
    { type: "accepted", id: "u2" },
    { type: "delta", replyId: "a2", text: "سه هتل پیدا شد." },
    { type: "finish", replyId: "a2", reason: "stop" },
    { type: "send", id: "u3", replyId: "a3", text: "ارزان‌ترینش کدام است؟" },
  ];
  return freeze(steps.reduce(reduce, initialState));
}

const OPTIONS = { model: "trip-mini", system: "کوتاه جواب بده.", maxHistory: 10 };

test("step 5: buildRequest sends the system prompt and the finished history", () => {
  expect(buildRequest(shirazChat(), OPTIONS)).toEqual({
    model: "trip-mini",
    stream: true,
    messages: [
      { role: "system", content: "کوتاه جواب بده." },
      { role: "user", content: "هتل شیراز" },
      { role: "assistant", content: "سه هتل پیدا شد." },
      { role: "user", content: "ارزان‌ترینش کدام است؟" },
    ],
  });
});

test("step 6: only the newest maxHistory messages follow the system prompt", () => {
  expect(buildRequest(shirazChat(), { ...OPTIONS, maxHistory: 2 }).messages).toEqual([
    { role: "system", content: "کوتاه جواب بده." },
    { role: "user", content: "ارزان‌ترینش کدام است؟" },
  ]);
});
