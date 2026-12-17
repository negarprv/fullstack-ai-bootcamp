// Builds the body of the next request to the model from the chat state.
import type {
  ApiMessage,
  ChatRequest,
  ChatState,
  Message,
  RequestOptions,
} from "./types";

function belongsInHistory(message: Message): boolean {
  if (message.role === "user")
    return message.status === "sending" || message.status === "sent";
  return (
    (message.status === "done" || message.status === "stopped") &&
    message.content.trim() !== ""
  );
}

function toApiMessage(message: Message): ApiMessage {
  return { role: message.role, content: message.content };
}

function historyWindow(
  history: ApiMessage[],
  maxHistory: number,
): ApiMessage[] {
  const newest = maxHistory > 0 ? history.slice(-maxHistory) : [];
  const firstUser = newest.findIndex((m) => m.role === "user");
  return firstUser === -1 ? [] : newest.slice(firstUser);
}

export function buildRequest(
  state: ChatState,
  options: RequestOptions,
): ChatRequest {
  const history = historyWindow(
    state.messages.filter(belongsInHistory).map(toApiMessage),
    options.maxHistory,
  );
  return {
    model: options.model,
    stream: true,
    messages: [{ role: "system", content: options.system }, ...history],
  };
}
