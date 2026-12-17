import { useRef, useState } from "react";
import {
  HttpError,
  streamChat,
  type ChatPart,
  type ChatTurn,
} from "../lib/api";
import { isImage, readAsDataUrl } from "../lib/files";
import type { Attachment, ChatMessage } from "../types";

export type Chat = {
  messages: ChatMessage[];
  busy: boolean;
  send: (text: string, file: File | null) => void;
  stop: () => void;
  retry: (id: string) => void;
};

function isActive(message: ChatMessage): boolean {
  return message.status === "waiting" || message.status === "streaming";
}

function belongsInHistory(message: ChatMessage): boolean {
  if (message.role === "user") return true;
  const finished = message.status === "done" || message.status === "stopped";
  return finished && message.content !== "";
}

function attachmentPart(attachment: Attachment): ChatPart {
  if (isImage(attachment.type)) {
    return { type: "image_url", image_url: { url: attachment.dataUrl } };
  }
  return {
    type: "file",
    file: { filename: attachment.name, file_data: attachment.dataUrl },
  };
}

function toTurn(message: ChatMessage): ChatTurn {
  if (!message.attachment) {
    return { role: message.role, content: message.content };
  }
  return {
    role: message.role,
    content: [
      { type: "text", text: message.content },
      attachmentPart(message.attachment),
    ],
  };
}

function toHistory(messages: ChatMessage[]): ChatTurn[] {
  return messages.filter(belongsInHistory).map(toTurn);
}

function errorText(error: unknown): string {
  if (!(error instanceof HttpError)) return "ارتباط با سرور قطع شد.";
  if (error.status === 429) {
    return "سرویس شلوغ است. چند لحظهٔ دیگر دوباره تلاش کنید.";
  }
  return `پاسخ دریافت نشد (HTTP ${error.status}).`;
}

export function useChat(): Chat {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const messagesRef = useRef<ChatMessage[]>([]);
  const filesRef = useRef(new Map<string, File>());
  const controllerRef = useRef<AbortController | null>(null);

  function changeMessages(change: (current: ChatMessage[]) => ChatMessage[]) {
    messagesRef.current = change(messagesRef.current);
    setMessages(messagesRef.current);
  }

  function updateMessage(
    id: string,
    change: (message: ChatMessage) => ChatMessage,
  ) {
    changeMessages((current) =>
      current.map((message) => (message.id === id ? change(message) : message)),
    );
  }

  function messagesBefore(id: string): ChatMessage[] {
    const index = messagesRef.current.findIndex((message) => message.id === id);
    return messagesRef.current.slice(0, index);
  }

  async function readMissingFiles(messages: ChatMessage[]) {
    for (const message of messages) {
      const file = filesRef.current.get(message.id);
      if (!file || !message.attachment || message.attachment.dataUrl) continue;
      const dataUrl = await readAsDataUrl(file);
      updateMessage(message.id, (current) =>
        current.attachment
          ? { ...current, attachment: { ...current.attachment, dataUrl } }
          : current,
      );
    }
  }

  async function streamReply(replyId: string) {
    const controller = new AbortController();
    const { signal } = controller;
    controllerRef.current = controller;
    try {
      await readMissingFiles(messagesBefore(replyId));
      if (signal.aborted) return;
      await streamChat(
        { messages: toHistory(messagesBefore(replyId)) },
        {
          signal,
          onDelta: (text) => {
            if (signal.aborted) return;
            updateMessage(replyId, (reply) => ({
              ...reply,
              content: reply.content + text,
              status: "streaming",
            }));
          },
        },
      );
      if (signal.aborted) return;
      updateMessage(replyId, (reply) => ({ ...reply, status: "done" }));
    } catch (error) {
      if (signal.aborted) return;
      updateMessage(replyId, (reply) => ({
        ...reply,
        status: "error",
        error: errorText(error),
      }));
    } finally {
      if (controllerRef.current === controller) controllerRef.current = null;
    }
  }

  function stop() {
    const controller = controllerRef.current;
    if (!controller) return;
    controller.abort();
    changeMessages((current) =>
      current.map((message) =>
        isActive(message) ? { ...message, status: "stopped" } : message,
      ),
    );
  }

  function retry(id: string) {
    const reply = messagesRef.current.find((message) => message.id === id);
    if (!reply || reply.role !== "assistant" || reply.status !== "error") {
      return;
    }
    if (messagesRef.current.some(isActive)) return;
    updateMessage(id, (message) => ({
      id: message.id,
      role: message.role,
      content: "",
      status: "waiting",
    }));
    void streamReply(id);
  }

  function send(text: string, file: File | null) {
    const content = text.trim();
    if (content === "" || messagesRef.current.some(isActive)) return;
    const userMessage: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content,
      status: "done",
    };
    if (file) {
      userMessage.attachment = {
        name: file.name,
        type: file.type,
        size: file.size,
        dataUrl: "",
        previewUrl: URL.createObjectURL(file),
      };
      filesRef.current.set(userMessage.id, file);
    }
    const reply: ChatMessage = {
      id: crypto.randomUUID(),
      role: "assistant",
      content: "",
      status: "waiting",
    };
    changeMessages((current) => [...current, userMessage, reply]);
    void streamReply(reply.id);
  }

  return {
    messages,
    busy: messages.some(isActive),
    send,
    stop,
    retry,
  };
}
