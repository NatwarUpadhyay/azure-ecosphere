import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The built console is committed to src/api/app/console and served by FastAPI.
// Assets live under /console/ so the page at / can load them.
export default defineConfig({
  plugins: [react()],
  base: "/console/",
  build: {
    outDir: "../app/console",
    emptyOutDir: true,
    sourcemap: false,
  },
});
