// The chat page: the conversation above and the composer below. Its three pieces are
// src/chat/useChat.ts, src/components/MessageView.tsx and src/components/Composer.tsx.
import { useEffect, useRef } from "react";
import { useChat } from "./chat/useChat";
import { Composer } from "./components/Composer";
import { MessageView } from "./components/MessageView";

export default function App() {
  const chat = useChat();
  const end = useRef<HTMLDivElement>(null);
  const last = chat.messages.at(-1);

  useEffect(() => {
    end.current?.scrollIntoView?.({ block: "end" });
  }, [chat.messages.length, last?.content]);

  return (
    <div className="mx-auto flex h-dvh max-w-3xl flex-col bg-slate-50 text-slate-800">
      <header className="flex items-center gap-3 border-b border-slate-200 bg-white px-5 py-3">
        <span className="grid size-9 place-items-center rounded-xl bg-teal-500 text-lg font-bold text-white">آ</span>
        <div>
          <h1 className="font-bold">دستیار مستندات ابر آروان</h1>
          <p className="text-xs text-slate-500">نسخهٔ آزمایشی</p>
        </div>
      </header>
      <main role="log" aria-label="گفتگو" className="flex-1 space-y-4 overflow-y-auto px-5 py-6">
        {chat.messages.length === 0 && (
          <p className="mt-24 text-center text-slate-400">سؤالتان را دربارهٔ CDN، DNS یا ذخیره‌سازی ابری بپرسید.</p>
        )}
        {chat.messages.map((message) => (
          <MessageView key={message.id} message={message} onRetry={chat.retry} />
        ))}
        <div ref={end} />
      </main>
      <Composer busy={chat.busy} onSend={chat.send} onStop={chat.stop} />
    </div>
  );
}
