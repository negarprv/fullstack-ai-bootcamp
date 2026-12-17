// One message of the conversation: steps 1 to 3 of the task.
import type { ChatMessage } from "../types";

export type MessageViewProps = {
  message: ChatMessage;
  onRetry: (id: string) => void;
};

export function MessageView({ message }: MessageViewProps) {
  // TODO: steps 1 to 3
  return <p className="text-sm text-rose-600">MessageView هنوز نوشته نشده است ({message.role}).</p>;
}
