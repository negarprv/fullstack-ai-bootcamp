// The shape of the conversation that the hook keeps and the components show.

/** A file attached to a user message. */
export type Attachment = {
  name: string;
  /** The MIME type, such as image/png or application/pdf. */
  type: string;
  size: number;
  /** An object URL that shows the file on the page. */
  previewUrl: string;
  /** The whole file as a data URL, sent to the model with the message. */
  dataUrl: string;
};

/** waiting: no text yet, streaming: text is arriving, then one of done, stopped and error. */
export type MessageStatus = "waiting" | "streaming" | "done" | "stopped" | "error";

export type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  /** Always done for user messages. */
  status: MessageStatus;
  /** The text shown to the user when status is error. */
  error?: string;
  attachment?: Attachment;
};
