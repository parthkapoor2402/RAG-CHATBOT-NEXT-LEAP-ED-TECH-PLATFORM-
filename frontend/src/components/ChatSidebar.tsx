import { Grid3X3, MessageCircle, Phone, Users } from "lucide-react";
import { useMemo, useState } from "react";

type Props = {
  activeTitle: string;
  lastPreview: string;
};

export function ChatSidebar({ activeTitle, lastPreview }: Props) {
  const [tab, setTab] = useState<"direct" | "group" | "public">("direct");
  const [q, setQ] = useState("");

  const preview = useMemo(() => {
    if (!q.trim()) return lastPreview;
    return lastPreview.toLowerCase().includes(q.toLowerCase()) ? lastPreview : "No match in this thread…";
  }, [q, lastPreview]);

  return (
    <aside className="flex w-full min-w-[280px] max-w-[320px] flex-col border-r border-slate-800/80 bg-navy-900">
      <div className="flex justify-center gap-1 border-b border-slate-800/60 px-2 py-3">
        <button
          type="button"
          className="rounded-xl bg-blue-500/20 p-2.5 text-blue-400"
          title="Chats"
        >
          <MessageCircle className="h-5 w-5" />
        </button>
        <button type="button" className="rounded-xl p-2.5 text-slate-500 hover:bg-slate-800 hover:text-slate-300">
          <Phone className="h-5 w-5" />
        </button>
        <button type="button" className="rounded-xl p-2.5 text-slate-500 hover:bg-slate-800 hover:text-slate-300">
          <Grid3X3 className="h-5 w-5" />
        </button>
        <button type="button" className="rounded-xl p-2.5 text-slate-500 hover:bg-slate-800 hover:text-slate-300">
          <Users className="h-5 w-5" />
        </button>
      </div>

      <div className="px-3 pt-3">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">Chats</h2>
        <div className="mt-2 flex rounded-lg bg-navy-850 p-0.5">
          {(
            [
              ["direct", "Direct"],
              ["group", "Group"],
              ["public", "Public"],
            ] as const
          ).map(([id, label]) => (
            <button
              key={id}
              type="button"
              onClick={() => setTab(id)}
              className={`flex-1 rounded-md py-1.5 text-xs font-medium transition ${
                tab === id
                  ? "bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      <div className="p-3">
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search conversations…"
          className="w-full rounded-xl border border-slate-700 bg-navy-850 px-3 py-2 text-sm text-slate-200 placeholder:text-slate-500 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
        />
      </div>

      <div className="flex-1 overflow-y-auto px-2 pb-4">
        <button
          type="button"
          className="flex w-full gap-3 rounded-xl border border-blue-500/30 bg-navy-850/90 p-3 text-left shadow-glow transition hover:border-blue-500/50"
        >
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-blue-500 to-indigo-600 text-sm font-bold text-white">
            NL
          </div>
          <div className="min-w-0 flex-1">
            <div className="flex items-baseline justify-between gap-2">
              <span className="truncate font-medium text-white">{activeTitle}</span>
              <span className="shrink-0 text-[10px] text-slate-500">now</span>
            </div>
            <p className="mt-0.5 truncate text-xs text-slate-400">{preview}</p>
          </div>
        </button>
      </div>
    </aside>
  );
}
