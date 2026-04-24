/** Production: set in Vercel to your FastAPI origin (no trailing slash). Local dev: leave unset to use Vite proxy. */
function apiOrigin(): string {
  const raw = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.trim() ?? "";
  return raw.replace(/\/$/, "");
}

function apiUrl(path: string): string {
  const base = apiOrigin();
  const p = path.startsWith("/") ? path : `/${path}`;
  return base ? `${base}${p}` : p;
}

export type Citation = {
  source_url: string;
  cohort_id: string;
  snippet: string;
};

export type ChatResponse = {
  answer: string;
  citations: Citation[];
  skipped_llm: boolean;
  refusal_reason: string | null;
};

export type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

export async function postChat(
  message: string,
  options?: { cohortId?: string | null; history?: ChatMessage[] },
): Promise<ChatResponse> {
  const r = await fetch(apiUrl("/api/chat"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      cohort_id: options?.cohortId || null,
      messages: options?.history?.length ? options.history : null,
    }),
  });
  if (!r.ok) {
    const t = await r.text();
    throw new Error(t || r.statusText);
  }
  return r.json() as Promise<ChatResponse>;
}

export type HealthResponse = {
  ok: boolean;
  chroma_index_present: boolean;
  groq_key_present: boolean;
  courses_json_present: boolean;
  courses_generated_at: string | null;
  courses_latest_last_updated: string | null;
};

export async function getHealth(): Promise<HealthResponse> {
  const r = await fetch(apiUrl("/api/health"));
  if (!r.ok) throw new Error("health check failed");
  return r.json();
}
