import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => {
  const port = Number(
    loadEnv(mode, process.cwd(), "CYP_DEV_API_PORT").CYP_DEV_API_PORT || 8000,
  );
  return {
    plugins: [react()],
    server: {
      host: "127.0.0.1",
      proxy: {
        "/api": {
          target: `http://127.0.0.1:${port}`,
          rewrite: (path) => path.replace(/^\/api/, ""),
        },
        "/ws": {
          target: `ws://127.0.0.1:${port}`,
          ws: true,
        },
      },
    },
  };
});
