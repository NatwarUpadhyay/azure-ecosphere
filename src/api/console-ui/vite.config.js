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
  test: {
    environment: "jsdom",
    setupFiles: "./src/test/setup.js",
    include: ["src/**/*.test.{js,jsx}"],
    coverage: {
      provider: "v8",
      reporter: ["text"],
      include: ["src/**/*.{js,jsx}"],
      exclude: ["src/main.jsx", "src/test/**", "src/**/*.test.{js,jsx}"],
      thresholds: { statements: 70, branches: 70, functions: 70, lines: 70 },
    },
  },
});
