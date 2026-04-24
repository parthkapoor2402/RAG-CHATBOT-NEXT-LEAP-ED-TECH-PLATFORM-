import type { Citation } from "../api";

type Notif = { id: string; title: string; body: string; time: string };

const suggestions = [
  { name: "PM Fellowship price", sub: "product-management" },
  { name: "GenAI bootcamp weeks", sub: "genai-bootcamp" },
  { name: "UI/UX cohort schedule", sub: "ui-ux-design" },
];

type Props = {
  notifications: Notif[];
  onPickSuggestion: (cohortId: string, text: string) => void;
  lastCitations: Citation[];
};

export function RightPanel({ notifications, onPickSuggestion, lastCitations }: Props) {
  return (
    <aside className="hidden w-[300px] shrink-0 flex-col border-l border-slate-800/80 bg-navy-900 lg:flex">
      <div className="border-b border-slate-800/60 px-4 py-3">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">Sources</h2>
        <p className="mt-1 text-[11px] text-slate-600">Latest retrieval citations</p>
      </div>
      <div className="max-h-[42vh] space-y-2 overflow-y-auto px-3 py-3">
        {lastCitations.length === 0 && notifications.length === 0 && (
          <p className="px-1 text-xs text-slate-600">Citations appear after each assistant reply.</p>
        )}
        {lastCitations.map((c, i) => (
          <a
            key={`${c.source_url}-${i}`}
            href={c.source_url}
            target="_blank"
            rel="noreferrer"
            className="block rounded-xl border border-slate-800 bg-navy-850 p-3 transition hover:border-blue-500/40"
          >
            <div className="flex items-start gap-2">
              <div className="mt-0.5 h-8 w-8 shrink-0 rounded-full bg-slate-700 text-center text-[10px] font-bold leading-8 text-slate-300">
                ↗
              </div>
              <div className="min-w-0">
                <p className="truncate text-xs font-medium text-white">{c.cohort_id || "source"}</p>
                <p className="mt-1 line-clamp-3 text-[11px] text-slate-500">{c.snippet}</p>
                <p className="mt-1 truncate text-[10px] text-blue-400/90">{c.source_url}</p>
              </div>
            </div>
          </a>
        ))}
        {notifications.map((n) => (
          <div key={n.id} className="rounded-xl border border-slate-800 bg-navy-850 p-3">
            <div className="flex items-start gap-2">
              <div className="h-8 w-8 shrink-0 rounded-full bg-gradient-to-br from-slate-600 to-slate-700" />
              <div className="min-w-0">
                <p className="text-xs font-medium text-slate-200">{n.title}</p>
                <p className="mt-0.5 text-[11px] text-slate-500">{n.body}</p>
                <p className="mt-1 text-[10px] text-slate-600">{n.time}</p>
              </div>
            </div>
          </div>
        ))}
      </div>

      <div className="mt-auto border-t border-slate-800/60 px-4 py-3">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">Suggestions</h2>
        <div className="mt-2 space-y-2">
          {suggestions.map((s) => (
            <div
              key={s.name}
              className="flex items-center gap-2 rounded-xl border border-slate-800 bg-navy-850 px-2 py-2"
            >
              <div className="h-9 w-9 shrink-0 rounded-full bg-gradient-to-br from-indigo-500 to-purple-600" />
              <div className="min-w-0 flex-1">
                <p className="truncate text-xs font-medium text-slate-200">{s.name}</p>
                <p className="truncate text-[10px] text-slate-600">{s.sub}</p>
              </div>
              <button
                type="button"
                onClick={() => onPickSuggestion(s.sub, s.name)}
                className="shrink-0 rounded-full bg-gradient-to-r from-blue-500 to-indigo-600 px-3 py-1 text-[10px] font-semibold text-white hover:opacity-90"
              >
                Ask
              </button>
            </div>
          ))}
        </div>
      </div>
    </aside>
  );
}
