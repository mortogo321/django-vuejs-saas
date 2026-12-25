import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [vue()],
  server: {
    // The same paths that nginx.conf passes on to Django. Without the short form, which changes
    // the host: Django compares it with the Origin header of a form.
    proxy: { "^/(api|admin|static)(/|$)": { target: "http://127.0.0.1:8000" } },
  },
  test: { environment: "happy-dom" },
});
