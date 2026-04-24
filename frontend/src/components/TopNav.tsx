import { Bell, LayoutGrid, Maximize2, MessageSquare, Search, Volume2 } from "lucide-react";

const links = ["Logs", "Analysis", "Registrations", "Groups", "Tasks", "Charts", "Pages", "Details"];

export function TopNav() {
  return (
    <header className="flex h-14 shrink-0 items-center gap-4 border-b border-slate-800/80 bg-navy-900 px-4 shadow-sm">
      <div className="flex items-center gap-3">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-blue-500 to-indigo-600 shadow-glow">
          <MessageSquare className="h-5 w-5 text-white" />
        </div>
        <span className="text-lg font-semibold tracking-tight text-white">Chat Bot</span>
        <div className="hidden items-center gap-1 sm:flex">
          <button
            type="button"
            className="rounded-lg p-2 text-slate-400 hover:bg-slate-800 hover:text-white"
            title="Grid"
          >
            <LayoutGrid className="h-4 w-4" />
          </button>
        </div>
        <button
          type="button"
          className="rounded-full bg-gradient-to-r from-blue-500 to-indigo-600 px-4 py-1.5 text-sm font-medium text-white shadow-md hover:opacity-95"
          onClick={() => window.alert("Feedback: wire this to your analytics or email.")}
        >
          Feedback
        </button>
      </div>

      <nav className="hidden flex-1 items-center justify-center gap-1 lg:flex">
        {links.map((label) => (
          <button
            key={label}
            type="button"
            className="rounded-md px-2 py-1 text-xs font-medium text-slate-500 hover:bg-slate-800/80 hover:text-slate-300"
          >
            {label}
          </button>
        ))}
      </nav>

      <div className="ml-auto flex items-center gap-2">
        <div className="relative hidden md:block">
          <Search className="absolute left-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
          <input
            type="search"
            placeholder="Search…"
            className="w-48 rounded-full border border-slate-700 bg-navy-850 py-1.5 pl-9 pr-3 text-sm text-slate-200 placeholder:text-slate-500 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
          />
        </div>
        <button type="button" className="rounded-lg p-2 text-slate-400 hover:bg-slate-800 hover:text-white">
          <Maximize2 className="h-4 w-4" />
        </button>
        <button type="button" className="rounded-lg p-2 text-slate-400 hover:bg-slate-800 hover:text-white">
          <Volume2 className="h-4 w-4" />
        </button>
        <button type="button" className="rounded-lg p-2 text-slate-400 hover:bg-slate-800 hover:text-white">
          <Bell className="h-4 w-4" />
        </button>
        <div
          className="h-8 w-8 rounded-full bg-gradient-to-br from-violet-500 to-fuchsia-600 ring-2 ring-slate-700"
          title="Profile"
        />
      </div>
    </header>
  );
}
