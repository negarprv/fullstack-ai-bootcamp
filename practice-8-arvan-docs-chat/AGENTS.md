# ArvanCloud docs chat (prototype)

A React and TypeScript chat page for a documentation assistant. The page is Persian and
right-to-left, and it is styled with Tailwind classes.

## Commands

- `pnpm install` once, then `pnpm dev` serves the page at http://localhost:5173
- `pnpm test` runs the sample tests, and `pnpm test -t "step 3"` runs the test of one step
- `pnpm typecheck` checks the types

## Where to work

- Edit only `src/components/MessageView.tsx`, `src/components/Composer.tsx` and `src/chat/useChat.ts`.
- Do not change the tests, `src/lib/`, `src/types.ts`, `src/App.tsx`, `server/` or the config files,
  and do not add packages.

## Rules

- Render replies with `markdown-to-jsx/react`. Never use `dangerouslySetInnerHTML`.
- Keep roles, `aria-label`s, `alt` texts, button texts and messages exactly as the task describes
  them: the tests find elements by these names. An icon next to a button's text gets
  `aria-hidden="true"`, so it stays out of the button's name.
- Code blocks are left-to-right (`dir="ltr"`) inside the right-to-left page.
- The API key stays on the server: `server/chat-proxy.ts` reads it from `.env`. Never read it in
  `src/`, and never put it in a variable that starts with `VITE_`.
- Send requests only through `streamChat` in `src/lib/api.ts`.
