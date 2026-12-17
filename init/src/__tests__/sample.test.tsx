// Sample tests, one for each step of the task. Run the test of one step with:
//   pnpm test -t "step 1"
import { act, render, renderHook, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useChat } from "../chat/useChat";
import { Composer } from "../components/Composer";
import { MessageView } from "../components/MessageView";
import type { ChatMessage } from "../types";
import { fakeChatServer } from "./chat-server";

const reply = (fields: Partial<ChatMessage>): ChatMessage => ({
  id: "r1",
  role: "assistant",
  content: "",
  status: "done",
  ...fields,
});

test("step 1: a reply shows markdown and keeps raw HTML as text", () => {
  render(<MessageView message={reply({ content: "**CDN** فایل‌ها را نزدیک کاربر نگه می‌دارد. <b>مهم</b>" })} onRetry={() => {}} />);
  const answer = screen.getByRole("article", { name: "پاسخ دستیار" });
  expect(within(answer).getByText("CDN").tagName).toBe("STRONG");
  expect(answer.textContent).toContain("<b>مهم</b>");
});

test("step 2: a code block has its language, left-to-right code and a copy button", async () => {
  const user = userEvent.setup();
  render(<MessageView message={reply({ content: "```bash\ncurl -I https://example.com\n```" })} onRetry={() => {}} />);
  const block = screen.getByRole("figure", { name: "bash" });
  expect(block.querySelector("pre")?.getAttribute("dir")).toBe("ltr");
  await user.click(within(block).getByRole("button", { name: "کپی کد" }));
  expect(await navigator.clipboard.readText()).toBe("curl -I https://example.com");
  expect(await within(block).findByRole("button", { name: "کپی شد" })).toBeTruthy();
});

test("step 3: an error reply keeps its text and offers a retry", async () => {
  const user = userEvent.setup();
  const onRetry = jest.fn();
  render(<MessageView message={reply({ content: "کش", status: "error", error: "ارتباط با سرور قطع شد." })} onRetry={onRetry} />);
  expect(screen.getByRole("alert").textContent).toBe("ارتباط با سرور قطع شد.");
  await user.click(screen.getByRole("button", { name: "تلاش دوباره" }));
  expect(onRetry).toHaveBeenCalledWith("r1");
});

test("step 4: Enter sends the trimmed question and clears the box", async () => {
  const user = userEvent.setup();
  const onSend = jest.fn();
  render(<Composer busy={false} onSend={onSend} onStop={() => {}} />);
  const box = screen.getByRole("textbox", { name: "پیام" }) as HTMLTextAreaElement;
  await user.type(box, "  کش CDN چطور پاک می‌شود؟ {Enter}");
  expect(onSend).toHaveBeenCalledWith("کش CDN چطور پاک می‌شود؟", null);
  expect(box.value).toBe("");
});

test("step 5: a chosen image shows its preview", async () => {
  const user = userEvent.setup();
  URL.createObjectURL = jest.fn(() => "blob:preview-1");
  URL.revokeObjectURL = jest.fn();
  render(<Composer busy={false} onSend={() => {}} onStop={() => {}} />);
  await user.upload(screen.getByLabelText("پیوست فایل"), new File(["png"], "error.png", { type: "image/png" }));
  const preview = await screen.findByRole("img", { name: "پیش‌نمایش error.png" });
  expect(preview.getAttribute("src")).toBe("blob:preview-1");
});

test("step 6: a question streams its reply into the conversation", async () => {
  const server = fakeChatServer();
  server.reply("CDN شبکهٔ ", "توزیع محتواست.");
  const { result } = renderHook(() => useChat());
  act(() => {
    result.current.send("CDN چیست؟", null);
  });
  await waitFor(() => expect(result.current.messages[1]?.status).toBe("done"));
  expect(result.current.messages[1].content).toBe("CDN شبکهٔ توزیع محتواست.");
  expect(server.requests[0].body).toEqual({ messages: [{ role: "user", content: "CDN چیست؟" }] });
});

test("step 7: an attached image travels as a text part and an image part", async () => {
  URL.createObjectURL = jest.fn(() => "blob:preview-1");
  const server = fakeChatServer();
  server.reply("این خطای ۵۰۲ است.");
  const { result } = renderHook(() => useChat());
  const shot = new File(["png"], "error.png", { type: "image/png" });
  act(() => {
    result.current.send("این خطا چیست؟", shot);
  });
  await waitFor(() => expect(result.current.messages[1]?.status).toBe("done"));
  expect(result.current.messages[0].attachment?.previewUrl).toBe("blob:preview-1");
  expect(server.requests[0].body).toEqual({
    messages: [
      {
        role: "user",
        content: [
          { type: "text", text: "این خطا چیست؟" },
          { type: "image_url", image_url: { url: `data:image/png;base64,${btoa("png")}` } },
        ],
      },
    ],
  });
});

test("step 8: stop keeps the part of the reply that arrived", async () => {
  const server = fakeChatServer();
  const stream = server.stream();
  const { result } = renderHook(() => useChat());
  act(() => {
    result.current.send("DNS چیست؟", null);
  });
  await waitFor(() => expect(server.requests).toHaveLength(1));
  stream.delta("DNS نام دامنه را ");
  await waitFor(() => expect(result.current.messages[1]?.status).toBe("streaming"));
  act(() => {
    result.current.stop();
  });
  await waitFor(() => expect(result.current.messages[1]?.status).toBe("stopped"));
  expect(result.current.messages[1].content).toBe("DNS نام دامنه را ");
  expect(server.requests[0].signal?.aborted).toBe(true);
  expect(result.current.busy).toBe(false);
});
