import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Relative paths, so the build works from any folder the Space serves it from.
export default defineConfig({ base: "./", plugins: [react()], build: { target: "es2022", chunkSizeWarningLimit: 900 } });
