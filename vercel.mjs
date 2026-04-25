/**
 * Vercel programmatic config (evaluated at build time).
 * Proxies same-origin /api/* to your public FastAPI so the static UI works without CORS.
 */
import { routes } from "@vercel/config/v1";

const target = (
  process.env.NEXTLEAP_API_PROXY_TARGET ||
  process.env.VITE_API_BASE_URL ||
  ""
)
  .trim()
  .replace(/\/$/, "");

const rewrites = target
  ? [
      routes.rewrite("/api/(.*)", `${target}/api/$1`),
      routes.rewrite("/(.*)", "/index.html"),
    ]
  : [routes.rewrite("/(.*)", "/index.html")];

export const config = {
  installCommand: "npm ci && npm ci --prefix frontend",
  buildCommand: "npm run build --prefix frontend",
  outputDirectory: "frontend/dist",
  framework: null,
  rewrites,
};
