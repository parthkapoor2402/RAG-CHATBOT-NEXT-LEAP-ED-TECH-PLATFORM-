import { Loader2, Paperclip, SendHorizontal, Smile } from "lucide-react";
import { useEffect, useRef } from "react";
import type { Citation } from "../api";

type Props = {
  messages: { id: string; role: "user" | "assistant"; content: string; citations?: Citation[]; ts: number }[];
  sending: boolean;
  onSend: (text: string) => void;
  assistantName: string;
  statusLine: string;
};

function formatClock(ts: number) {
  return new Date(ts).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export function ChatMain({ messages, sending, onSend, assistantName, statusLine }: Props) {
  const bottomRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  return (
    <section className="flex min-w-0 flex-1 flex-col bg-navy-950">
      <div className="flex items-center justify-between border-b border-slate-800/80 px-5 py-3">
        <div>
          <h1 className="font-semibold text-white">{assistantName}</h1>
          <p className="text-xs text-slate-500">{statusLine}</p>
        </div>
        <div className="flex gap-2">
          <span className="rounded-full bg-emerald-500/15 px-2 py-0.5 text-[10px] font-medium text-emerald-400">
            RAG
          </span>
        </div>
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto px-4 py-6 md:px-8">
        {messages.length === 0 && (
          <div className="mx-auto max-w-lg rounded-2xl border border-slate-800 bg-navy-900/80 p-6 text-center text-sm text-slate-400">
            Ask about NextLeap fellowships (duration, price, instructors, schedule). Answers use only{" "}
            <span className="text-slate-300">embedded course pages</span> + citations.
          </div>
        )}
        {messages.map((m) => (
          <div key={m.id} className={`flex gap-3 ${m.role === "user" ? "flex-row-reverse" : ""}`}>
            <div
              className={`mt-1 flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-xs font-bold text-white ${
                m.role === "user"
                  ? "bg-gradient-to-br from-violet-500 to-fuchsia-600"
                  : "bg-gradient-to-br from-blue-500 to-indigo-600"
              }`}
            >
              {m.role === "user" ? "You" : "NL"}
            </div>
            <div className={`max-w-[min(100%,720px)] ${m.role === "user" ? "text-right" : ""}`}>
              <div
                className={`relative inline-block rounded-2xl px-4 py-3 text-left text-sm leading-relaxed ${
                  m.role === "user"
                    ? "bg-gradient-to-br from-blue-500 to-indigo-600 text-white shadow-lg"
                    : "border border-slate-700/80 bg-navy-850 text-slate-200"
                }`}
              >
                <span
                  className={`absolute -top-1 text-[10px] font-medium ${
                    m.role === "user" ? "right-3 text-blue-100/80" : "right-3 text-slate-500"
                  }`}
                >
                  {formatClock(m.ts)}
                </span>
                <p className="whitespace-pre-wrap pt-2">{m.content}</p>
              </div>
              {m.role === "assistant" && m.citations && m.citations.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-2">
                  {m.citations.map((c, i) => (
                    <a
                      key={`${c.source_url}-${i}`}
                      href={c.source_url}
                      target="_blank"
                      rel="noreferrer"
                      className="max-w-full truncate rounded-lg border border-slate-700 bg-navy-900 px-2 py-1 text-[11px] text-blue-300 hover:border-blue-500/50 hover:text-blue-200"
                    >
                      {c.cohort_id || "source"}
                    </a>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}
        {sending && (
          <div className="flex items-center gap-2 pl-12 text-sm text-slate-500">
            <Loader2 className="h-4 w-4 animate-spin text-blue-400" />
            Retrieving & generating…
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <form
        className="border-t border-slate-800/80 bg-navy-900/90 p-4"
        onSubmit={(e) => {
          e.preventDefault();
          const v = inputRef.current?.value?.trim();
          if (!v || sending) return;
          onSend(v);
          if (inputRef.current) inputRef.current.value = "";
        }}
      >
        <div className="mx-auto flex max-w-4xl items-end gap-2 rounded-2xl border border-slate-700 bg-navy-850 p-2 shadow-inner">
          <button type="button" className="rounded-lg p-2 text-slate-500 hover:bg-slate-800 hover:text-slate-300">
            <Paperclip className="h-5 w-5" />
          </button>
          <button type="button" className="rounded-lg p-2 text-slate-500 hover:bg-slate-800 hover:text-slate-300">
            <Smile className="h-5 w-5" />
          </button>
          <input
            ref={inputRef}
            name="msg"
            placeholder="Say something…"
            disabled={sending}
            className="min-h-[44px] flex-1 bg-transparent px-2 py-2 text-sm text-white placeholder:text-slate-500 focus:outline-none disabled:opacity-50"
            autoComplete="off"
          />
          <button
            type="submit"
            disabled={sending}
            className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-blue-500 to-indigo-600 text-white shadow-md hover:opacity-90 disabled:opacity-40"
          >
            <SendHorizontal className="h-5 w-5" />
          </button>
        </div>
      </form>
    </section>
  );
}
