import {
  useEffect,
  useState,
  type ChangeEvent,
  type FormEvent,
  type KeyboardEvent,
} from "react";
import { ACCEPTED_TYPES, MAX_FILE_BYTES, isImage } from "../lib/files";

export type ComposerProps = {
  busy: boolean;
  onSend: (text: string, file: File | null) => void;
  onStop: () => void;
};

function fileProblem(file: File): string | null {
  if (!ACCEPTED_TYPES.includes(file.type)) {
    return "این نوع فایل پذیرفته نمی‌شود.";
  }
  if (file.size > MAX_FILE_BYTES) {
    return "حجم فایل بیشتر از ۵ مگابایت است.";
  }
  return null;
}

export function Composer({ busy, onSend, onStop }: ComposerProps) {
  const [text, setText] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const canSend = text.trim() !== "" && !busy;

  useEffect(() => {
    if (!file || !isImage(file.type)) {
      setPreviewUrl(null);
      return;
    }
    const url = URL.createObjectURL(file);
    setPreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  function send() {
    if (!canSend) return;
    onSend(text.trim(), file);
    setText("");
    setFile(null);
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    send();
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key !== "Enter" || event.shiftKey) return;
    if (event.nativeEvent.isComposing) return;
    event.preventDefault();
    send();
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const chosen = event.target.files?.[0] ?? null;
    event.target.value = "";
    if (!chosen) return;
    const problem = fileProblem(chosen);
    setFileError(problem);
    if (problem === null) setFile(chosen);
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="space-y-2 border-t border-slate-200 bg-white px-5 py-3"
    >
      {fileError && (
        <p role="alert" className="text-sm text-rose-600">
          {fileError}
        </p>
      )}
      {file && (
        <div className="flex items-center gap-3 rounded-xl bg-slate-100 p-2">
          {previewUrl ? (
            <img
              src={previewUrl}
              alt={"پیش‌نمایش " + file.name}
              className="size-14 rounded-lg object-cover"
            />
          ) : (
            <span className="text-sm">{file.name}</span>
          )}
          <button
            type="button"
            onClick={() => setFile(null)}
            className="rounded-lg px-2 py-1 text-sm text-rose-600 hover:bg-rose-50"
          >
            حذف پیوست
          </button>
        </div>
      )}
      <div className="flex items-end gap-2">
        <textarea
          aria-label="پیام"
          value={text}
          onChange={(event) => setText(event.target.value)}
          onKeyDown={handleKeyDown}
          rows={2}
          placeholder="سؤالتان را بنویسید…"
          className="flex-1 resize-none rounded-xl border border-slate-300 px-3 py-2 focus:border-teal-500 focus:outline-none"
        />
        {busy ? (
          <button
            type="button"
            onClick={onStop}
            className="rounded-xl bg-rose-500 px-4 py-2 font-medium text-white hover:bg-rose-600"
          >
            توقف
          </button>
        ) : (
          <button
            type="submit"
            disabled={!canSend}
            className="rounded-xl bg-teal-600 px-4 py-2 font-medium text-white hover:bg-teal-700 disabled:cursor-not-allowed disabled:bg-slate-300"
          >
            ارسال
          </button>
        )}
      </div>
      <input
        type="file"
        aria-label="پیوست فایل"
        accept={ACCEPTED_TYPES.join(",")}
        onChange={handleFileChange}
        className="text-xs text-slate-500 file:me-2 file:rounded-lg file:border-0 file:bg-slate-100 file:px-3 file:py-1"
      />
    </form>
  );
}
