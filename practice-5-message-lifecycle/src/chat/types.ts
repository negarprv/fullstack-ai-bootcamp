// The data model of the trip assistant's chat. The reducer and the request
// builder both work on these types; the page only renders them.

export type Role = "system" | "user" | "assistant";

export type UserStatus = "sending" | "sent" | "failed";

export type ReplyStatus = "waiting" | "streaming" | "done" | "stopped" | "error";

export interface UserMessage {
  id: string;
  role: "user";
  content: string;
  status: UserStatus;
}

export interface AssistantMessage {
  id: string;
  role: "assistant";
  content: string;
  status: ReplyStatus;
  /** The id of the user message this reply answers. */
  replyTo: string;
  finishReason?: "stop" | "length";
  error?: string;
}

export type Message = UserMessage | AssistantMessage;

export interface ChatState {
  messages: Message[];
}

export const initialState: ChatState = { messages: [] };

export type ChatAction =
  | { type: "send"; id: string; replyId: string; text: string }
  | { type: "accepted"; id: string }
  | { type: "rejected"; id: string }
  | { type: "delta"; replyId: string; text: string }
  | { type: "finish"; replyId: string; reason: "stop" | "length" }
  | { type: "fail"; replyId: string; error: string }
  | { type: "stop"; replyId: string }
  | { type: "retry"; id: string; replyId: string };

/** One message the way the model provider expects it. */
export interface ApiMessage {
  role: Role;
  content: string;
}

export interface ChatRequest {
  model: string;
  stream: true;
  messages: ApiMessage[];
}

export interface RequestOptions {
  model: string;
  system: string;
  /** How many history messages may follow the system prompt (at least 1). */
  maxHistory: number;
}
