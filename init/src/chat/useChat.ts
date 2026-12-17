// The conversation and its requests to the server: steps 6 to 8 of the task.
import type { ChatMessage } from "../types";

export type Chat = {
  messages: ChatMessage[];
  /** A reply is waiting or streaming. */
  busy: boolean;
  send: (text: string, file: File | null) => void;
  stop: () => void;
  retry: (id: string) => void;
};

export function useChat(): Chat {
  // TODO: steps 6 to 8
  return { messages: [], busy: false, send() {}, stop() {}, retry() {} };
}
