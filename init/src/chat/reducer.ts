// The life of every message in the trip assistant's chat: one reducer, no side effects.
import type {
  AssistantMessage,
  ChatAction,
  ChatState,
  Message,
  UserStatus,
} from "./types";

function isActiveReply(message: Message): message is AssistantMessage {
  return (
    message.role === "assistant" &&
    (message.status === "waiting" || message.status === "streaming")
  );
}

function createTurn(id: string, replyId: string, content: string): Message[] {
  return [
    { id, role: "user", content, status: "sending" },
    {
      id: replyId,
      role: "assistant",
      content: "",
      status: "waiting",
      replyTo: id,
    },
  ];
}

function send(
  state: ChatState,
  id: string,
  replyId: string,
  text: string,
): ChatState {
  const content = text.trim();
  if (content === "" || state.messages.some(isActiveReply)) return state;
  return {
    ...state,
    messages: [...state.messages, ...createTurn(id, replyId, content)],
  };
}

function hasUserMessage(
  state: ChatState,
  id: string,
  status: UserStatus,
): boolean {
  return state.messages.some(
    (m) => m.role === "user" && m.id === id && m.status === status,
  );
}

function setUserStatus(
  messages: Message[],
  id: string,
  status: UserStatus,
): Message[] {
  return messages.map((m) =>
    m.role === "user" && m.id === id ? { ...m, status } : m,
  );
}

function accept(state: ChatState, id: string): ChatState {
  if (!hasUserMessage(state, id, "sending")) return state;
  return { ...state, messages: setUserStatus(state.messages, id, "sent") };
}

function reject(state: ChatState, id: string): ChatState {
  if (!hasUserMessage(state, id, "sending")) return state;
  const withoutPlaceholder = state.messages.filter(
    (m) =>
      !(m.role === "assistant" && m.replyTo === id && m.status === "waiting"),
  );
  return {
    ...state,
    messages: setUserStatus(withoutPlaceholder, id, "failed"),
  };
}

function updateActiveReply(
  state: ChatState,
  replyId: string,
  changes: Partial<AssistantMessage>,
): ChatState {
  if (!state.messages.some((m) => isActiveReply(m) && m.id === replyId))
    return state;
  return {
    ...state,
    messages: state.messages.map((m) =>
      isActiveReply(m) && m.id === replyId ? { ...m, ...changes } : m,
    ),
  };
}

function appendDelta(
  state: ChatState,
  replyId: string,
  text: string,
): ChatState {
  const reply = state.messages
    .filter(isActiveReply)
    .find((m) => m.id === replyId);
  if (!reply || (text === "" && reply.status === "streaming")) return state;
  return updateActiveReply(state, replyId, {
    content: reply.content + text,
    status: "streaming",
  });
}

function retry(state: ChatState, id: string, replyId: string): ChatState {
  const failed = state.messages.find(
    (m) => m.role === "user" && m.id === id && m.status === "failed",
  );
  if (!failed || state.messages.some(isActiveReply)) return state;
  const others = state.messages.filter((m) => m !== failed);
  return {
    ...state,
    messages: [...others, ...createTurn(id, replyId, failed.content)],
  };
}

export function chatReducer(state: ChatState, action: ChatAction): ChatState {
  switch (action.type) {
    case "send":
      return send(state, action.id, action.replyId, action.text);
    case "accepted":
      return accept(state, action.id);
    case "rejected":
      return reject(state, action.id);
    case "delta":
      return appendDelta(state, action.replyId, action.text);
    case "finish":
      return updateActiveReply(state, action.replyId, {
        status: "done",
        finishReason: action.reason,
      });
    case "fail":
      return updateActiveReply(state, action.replyId, {
        status: "error",
        error: action.error,
      });
    case "stop":
      return updateActiveReply(state, action.replyId, { status: "stopped" });
    case "retry":
      return retry(state, action.id, action.replyId);
    default:
      return state;
  }
}
