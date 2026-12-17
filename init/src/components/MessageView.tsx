import { useState } from "react";
import Markdown, { RuleType } from "markdown-to-jsx/react";
import { isImage } from "../lib/files";
import type { Attachment, ChatMessage } from "../types";

export type MessageViewProps = {
  message: ChatMessage;
  onRetry: (id: string) => void;
};

type CodeBlockProps = {
  name: string;
  code: string;
};

function CodeBlock({ name, code }: CodeBlockProps) {
  const [copyLabel, setCopyLabel] = useState("کپی کد");

  async function copy() {
    try {
      await navigator.clipboard.writeText(code);
      setCopyLabel("کپی شد");
    } catch {
      setCopyLabel("کپی نشد");
    }
  }

  return (
    <figure
      aria-label={name}
      className="my-3 overflow-hidden rounded-xl bg-slate-900 text-slate-100"
    >
      <figcaption className="flex items-center justify-between px-3 py-2 text-xs text-slate-300">
        <span>{name}</span>
        <button
          type="button"
          onClick={copy}
          className="rounded-md px-2 py-1 hover:bg-slate-700"
        >
          {copyLabel}
        </button>
      </figcaption>
      <pre dir="ltr" className="overflow-x-auto px-3 pb-3 text-sm">
        <code>{code}</code>
      </pre>
    </figure>
  );
}

function AttachmentView({ attachment }: { attachment: Attachment }) {
  if (isImage(attachment.type)) {
    return (
      <img
        src={attachment.previewUrl}
        alt={attachment.name}
        className="mb-2 max-h-48 rounded-lg"
      />
    );
  }
  return <p className="mb-2 text-sm opacity-90">{attachment.name}</p>;
}

function StatusView({ message, onRetry }: MessageViewProps) {
  if (message.status === "waiting") {
    return (
      <p role="status" className="text-sm text-slate-400">
        در حال نوشتن…
      </p>
    );
  }
  if (message.status === "stopped") {
    return <p className="mt-2 text-xs text-slate-400">پاسخ متوقف شد.</p>;
  }
  if (message.status === "error") {
    return (
      <div className="mt-2 flex items-center gap-3">
        <p role="alert" className="text-sm text-rose-600">
          {message.error}
        </p>
        <button
          type="button"
          onClick={() => onRetry(message.id)}
          className="rounded-lg border border-rose-200 px-3 py-1 text-sm text-rose-700 hover:bg-rose-50"
        >
          تلاش دوباره
        </button>
      </div>
    );
  }
  return null;
}

export function MessageView({ message, onRetry }: MessageViewProps) {
  if (message.role === "user") {
    return (
      <article
        aria-label="پیام شما"
        className="ms-auto max-w-[85%] rounded-2xl bg-teal-600 px-4 py-3 text-white"
      >
        {message.attachment && (
          <AttachmentView attachment={message.attachment} />
        )}
        <p className="whitespace-pre-wrap">{message.content}</p>
      </article>
    );
  }

  return (
    <article
      aria-label="پاسخ دستیار"
      className="me-auto max-w-[85%] rounded-2xl bg-white px-4 py-3 shadow-sm"
    >
      <Markdown
        options={{
          disableParsingRawHTML: true,
          optimizeForStreaming: message.status === "streaming",
          overrides: {
            a: { props: { target: "_blank", rel: "noopener noreferrer" } },
          },
          renderRule(next, node, _renderChildren, state) {
            if (node.type === RuleType.codeBlock) {
              return (
                <CodeBlock
                  key={state.key}
                  name={node.lang || "کد"}
                  code={node.text}
                />
              );
            }
            if (node.type === RuleType.codeInline) {
              return (
                <code key={state.key} dir="ltr">
                  {node.text}
                </code>
              );
            }
            return next();
          },
        }}
      >
        {message.content}
      </Markdown>
      <StatusView message={message} onRetry={onRetry} />
    </article>
  );
}
