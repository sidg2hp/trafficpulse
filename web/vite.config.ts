import { defineConfig } from "vite";
export default defineConfig({
  server: {
    proxy: Object.fromEntries(
      ["/api", "/replay.json", "/report.json", "/evidence"].map((key) => [
        key,
        "http://127.0.0.1:8010",
      ]),
    ),
  },
});
