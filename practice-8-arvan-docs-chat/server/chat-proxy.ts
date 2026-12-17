// The page's own server for development: `pnpm dev` serves the page and answers POST /api/chat.
// With LLM_API_KEY in .env it adds the system prompt and the key and streams the provider's reply
// back unchanged. Without a key it streams a demo reply, so the page works offline too.
import type { IncomingMessage, ServerResponse } from "node:http";
import type { Plugin } from "vite";

const SYSTEM_PROMPT =
  "تو دستیار مستندات ابر آروان هستی. کوتاه و به فارسی جواب بده و دستورها و تنظیمات را در بلوک کد بنویس. " +
  "اگر جواب را نمی‌دانی، همین را بگو و دیدن مستندات رسمی را پیشنهاد کن.";

type Env = Record<string, string>;
type Turn = { role: string; content: unknown };

export function chatProxy(env: Env): Plugin {
  return {
    name: "chat-proxy",
    configureServer(server) {
      server.middlewares.use("/api/chat", (req, res) => {
        handle(req, res, env).catch((error: unknown) => {
          // A stopped reply closes the connection on purpose, which is not an error.
          if (error instanceof Error && error.name === "AbortError") {
            res.end();
            return;
          }
          console.error("[chat-proxy]", error);
          if (!res.headersSent) res.writeHead(502, { "Content-Type": "application/json" });
          res.end();
        });
      });
    },
  };
}

async function handle(req: IncomingMessage, res: ServerResponse, env: Env): Promise<void> {
  if (req.method !== "POST") {
    res.writeHead(405, { Allow: "POST" }).end();
    return;
  }
  const { messages } = JSON.parse(await readBody(req)) as { messages: Turn[] };
  const stop = new AbortController();
  res.on("close", () => stop.abort());

  if (!env.LLM_API_KEY) {
    await streamDemo(res, messages, stop.signal);
    return;
  }
  const upstream = await fetch(`${env.LLM_BASE_URL.replace(/\/+$/, "")}/chat/completions`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${env.LLM_API_KEY}` },
    body: JSON.stringify({
      model: env.LLM_MODEL,
      stream: true,
      messages: [{ role: "system", content: SYSTEM_PROMPT }, ...messages],
    }),
    signal: stop.signal,
  });
  res.writeHead(upstream.status, {
    "Content-Type": upstream.headers.get("content-type") ?? "text/event-stream",
    "Cache-Control": "no-cache",
  });
  if (upstream.body) {
    for await (const chunk of upstream.body) res.write(chunk);
  }
  res.end();
}

function readBody(req: IncomingMessage): Promise<string> {
  return new Promise((resolve, reject) => {
    const parts: Buffer[] = [];
    req.on("data", (part: Buffer) => parts.push(part));
    req.on("end", () => resolve(Buffer.concat(parts).toString("utf8")));
    req.on("error", reject);
  });
}

/** The question of the last user message, whether it was sent as text or as content parts. */
function lastQuestion(messages: Turn[]): string {
  const content = messages.findLast((turn) => turn.role === "user")?.content;
  if (typeof content === "string") return content;
  if (Array.isArray(content)) {
    const text = content.find((part) => part?.type === "text");
    if (typeof text?.text === "string") return text.text;
  }
  return "";
}

async function streamDemo(res: ServerResponse, messages: Turn[], signal: AbortSignal): Promise<void> {
  const reply = [
    "این یک **پاسخ نمایشی** است، چون کلید API در فایل `.env` تنظیم نشده است.",
    "",
    "برای وصل شدن به مدل واقعی:",
    "",
    "1. فایل `.env.example` را کپی کنید و نامش را `.env` بگذارید.",
    "2. آدرس پایه، کلید و نام مدل را در آن بنویسید.",
    "3. فایل را ذخیره کنید. سرور توسعه خودش دوباره اجرا می‌شود.",
    "",
    "برای دیدن هدرهای کش یک آدرس، این دستور را امتحان کنید:",
    "",
    "```bash",
    "curl -I https://example.com",
    "```",
    "",
    `سؤال شما این بود: «${lastQuestion(messages)}»`,
  ].join("\n");

  res.writeHead(200, { "Content-Type": "text/event-stream", "Cache-Control": "no-cache" });
  const send = (data: unknown) => res.write(`data: ${JSON.stringify(data)}\n\n`);
  for (const piece of reply.match(/\S+\s*/g) ?? []) {
    if (signal.aborted) return;
    send({ choices: [{ index: 0, delta: { content: piece }, finish_reason: null }] });
    await new Promise((resolve) => setTimeout(resolve, 45));
  }
  send({ choices: [{ index: 0, delta: {}, finish_reason: "stop" }] });
  res.end("data: [DONE]\n\n");
}
