import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// The Pages workflow sets SITE_BASE=/deep-stone-crypt/; local dev serves from the root.
export default defineConfig({
  base: process.env.SITE_BASE ?? "/",
  plugins: [react()],
  test: { include: ["src/**/*.test.{ts,tsx}"] },
});
