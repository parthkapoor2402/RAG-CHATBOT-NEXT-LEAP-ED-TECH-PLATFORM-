import { useCallback, useEffect, useState } from "react";
import { getHealth, postChat, type ChatMessage, type Citation, type HealthResponse } from "./api";
import { ChatMain } from "./components/ChatMain";
import { ChatSidebar } from "./components/ChatSidebar";
import { RightPanel } from "./components/RightPanel";
import { TopNav } from "./components/TopNav";

function formatCatalogTs(iso: string | null | undefined): string | null {
  if (!iso) return null;
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}

type Row = {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  ts: number;
};

const COHORTS: { id: string; label: string }[] = [
  { id: "", label: "All cohorts (search)" },
  { id: "product-management", label: "Product Management" },
  { id: "ui-ux-design", label: "UI/UX Design" },
  { id: "data-analyst", label: "Data Analyst" },
  { id: "business-analyst", label: "Business Analyst" },
  { id: "genai-bootcamp", label: "GenAI Bootcamp" },
];

export default function App() {
  const [messages, setMessages] = useState<Row[]>([]);
  const [sending, setSending] = useState(false);
  const [cohortId, setCohortId] = useState<string>("");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthLoad, setHealthLoad] = useState<"loading" | "ok" | "error">("loading");
  const [notifs, setNotifs] = useState<{ id: string; title: string; body: string; time: string }[]>([]);
  const [lastCites, setLastCites] = useState<Citation[]>([]);

  useEffect(() => {
    let cancelled = false;
    const tick = () => {
      getHealth()
        .then((h) => {
          if (!cancelled) {
            setHealth(h);
            setHealthLoad("ok");
          }
        })
        .catch(() => {
          if (!cancelled) {
            setHealth(null);
            setHealthLoad("error");
          }
        });
    };
    tick();
    const id = window.setInterval(tick, 60_000);
    return () => {
      cancelled = true;
      window.clearInterval(id);
    };
  }, []);

  const pushNotif = useCallback((title: string, body: string) => {
    const id = crypto.randomUUID();
    const time = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    setNotifs((n) => [{ id, title, body, time }, ...n].slice(0, 12));
  }, []);

  const lastUserPreview = messages.filter((m) => m.role === "user").at(-1)?.content ?? "Start a conversation…";

  const send = useCallback(
    async (text: string) => {
      const uid = crypto.randomUUID();
      setMessages((m) => [...m, { id: uid, role: "user", content: text, ts: Date.now() }]);
      setSending(true);
      try {
        const historyForApi: ChatMessage[] = messages.map((x) => ({
          role: x.role,
          content: x.content,
        }));
        const res = await postChat(text, {
          cohortId: cohortId || null,
          history: historyForApi.length ? historyForApi : undefined,
        });
        setLastCites(res.citations);
        setMessages((m) => [
          ...m,
          {
            id: crypto.randomUUID(),
            role: "assistant",
            content: res.answer,
            citations: res.citations,
            ts: Date.now(),
          },
        ]);
        if (res.skipped_llm) {
          pushNotif("Assistant (no LLM)", res.refusal_reason || "skipped");
        }
      } catch (e) {
        const msg = e instanceof Error ? e.message : "Request failed";
        pushNotif("Error", msg);
        setMessages((m) => [
          ...m,
          {
            id: crypto.randomUUID(),
            role: "assistant",
            content: `Something went wrong: ${msg}`,
            ts: Date.now(),
          },
        ]);
      } finally {
        setSending(false);
      }
    },
    [cohortId, messages, pushNotif],
  );

  const onPickSuggestion = (id: string, label: string) => {
    setCohortId(id);
    void send(`Tell me about: ${label}`);
  };

  const catalogLine = (() => {
    if (!health?.courses_json_present) return "Course catalog: not found (run Phase 1 or Phase 6)";
    const gen = formatCatalogTs(health.courses_generated_at);
    const latest = formatCatalogTs(health.courses_latest_last_updated);
    if (gen && latest && health.courses_generated_at !== health.courses_latest_last_updated) {
      return `Course catalog: ${gen} · latest page crawl ${latest}`;
    }
    if (gen) return `Course catalog refreshed: ${gen}`;
    if (latest) return `Course data (last crawl): ${latest}`;
    return "Course catalog: present (no timestamps in JSON)";
  })();

  const statusLine =
    healthLoad === "error"
      ? "API unreachable from this host"
      : healthLoad === "loading" || health == null
        ? "Checking backend…"
        : !health.chroma_index_present
          ? "Index missing — run Phase 2 or Phase 6 (`python scripts/run_phase6.py`)"
          : !health.groq_key_present
            ? "Groq key missing — set GROQ_API_KEY in `.env`"
            : "Online · answers grounded in course embeddings";

  return (
    <div className="flex h-screen min-h-[480px] flex-col bg-navy-950">
      <TopNav />
      {healthLoad === "error" && (
        <div className="border-b border-amber-900/60 bg-amber-950/50 px-4 py-2.5 text-xs leading-relaxed text-amber-100/95">
          <p className="font-medium text-amber-50">The UI cannot reach the FastAPI backend.</p>
          <p className="mt-1.5 text-amber-200/90">
            <strong>Vercel:</strong> in Project → Settings → Environment Variables, add{" "}
            <code className="rounded bg-black/35 px-1 py-0.5 font-mono text-[11px]">NEXTLEAP_API_PROXY_TARGET</code>{" "}
            (your API base URL, <code className="font-mono">https://…</code>, no trailing slash), enable it for{" "}
            <strong>Production</strong>, then <strong>Redeploy</strong>. The deploy reads it at build time and proxies{" "}
            <code className="font-mono">/api/*</code> to your server. Locally, run{" "}
            <code className="font-mono">npm run dev</code> in <code className="font-mono">frontend/</code> with the API on port 8000.
          </p>
        </div>
      )}
      <div className="flex flex-wrap items-center gap-3 border-b border-slate-800/60 bg-navy-900 px-4 py-2">
        <label className="flex items-center gap-2 text-xs text-slate-400">
          Cohort filter
          <select
            value={cohortId}
            onChange={(e) => setCohortId(e.target.value)}
            className="rounded-lg border border-slate-700 bg-navy-850 px-2 py-1.5 text-xs text-slate-200 focus:border-blue-500 focus:outline-none"
          >
            {COHORTS.map((c) => (
              <option key={c.id || "all"} value={c.id}>
                {c.label}
              </option>
            ))}
          </select>
        </label>
        {health && (!health.chroma_index_present || !health.groq_key_present) && (
          <span className="text-xs text-amber-400/90">
            {!health.chroma_index_present && "Chroma inactive. "}
            {!health.groq_key_present && "Groq API key not loaded."}
          </span>
        )}
        {health && (
          <span className="ml-auto text-xs text-slate-500" title="From data/structured/courses.json (updates when Phase 1 or Phase 6 finishes)">
            {catalogLine}
          </span>
        )}
      </div>

      <div className="flex min-h-0 flex-1">
        <ChatSidebar activeTitle="NextLeap Course Assistant" lastPreview={lastUserPreview} />
        <ChatMain
          messages={messages}
          sending={sending}
          onSend={(t) => void send(t)}
          assistantName="NextLeap Course Assistant"
          statusLine={statusLine}
        />
        <RightPanel
          notifications={notifs}
          onPickSuggestion={onPickSuggestion}
          lastCitations={lastCites}
        />
      </div>
    </div>
  );
}
