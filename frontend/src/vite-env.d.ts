/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** FastAPI base URL for production (e.g. https://api.example.com). Omit in local dev. */
  readonly VITE_API_BASE_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
