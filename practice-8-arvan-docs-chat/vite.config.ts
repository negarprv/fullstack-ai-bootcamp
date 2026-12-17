import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";
import { chatProxy } from "./server/chat-proxy.ts";

// Only variables that start with LLM_ are read, and only here on the server, never in the page.
export default defineConfig(({ mode }) => ({
  plugins: [react(), tailwindcss(), chatProxy(loadEnv(mode, process.cwd(), "LLM_"))],
}));
