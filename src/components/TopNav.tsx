import { Link, useRouterState } from "@tanstack/react-router";
import { Bell, Sparkles } from "lucide-react";

const items = [
  { to: "/", label: "Home" },
  { to: "/fyp", label: "For You" },
  { to: "/search", label: "Search" },
  { to: "/compare", label: "Compare" },
  { to: "/agents", label: "Agents" },
  { to: "/analytics", label: "Analytics" },
] as const;

export function TopNav() {
  const pathname = useRouterState({ select: (s) => s.location.pathname });

  return (
    <header className="sticky top-0 z-40 glass border-b border-border/60">
      <div className="mx-auto max-w-[1500px] px-6 h-16 flex items-center gap-8">
        <Link to="/" className="flex items-center gap-2 font-display font-semibold text-lg">
          <span className="size-7 rounded-lg bg-[image:var(--gradient-indigo)] grid place-items-center shadow-glow">
            <Sparkles className="size-4 text-primary-foreground" />
          </span>
          <span>SpaCfy</span>
        </Link>

        <nav className="hidden md:flex items-center gap-1">
          {items.map((i) => {
            const active = i.to === "/" ? pathname === "/" : pathname.startsWith(i.to);
            return (
              <Link
                key={i.to}
                to={i.to}
                className={`px-3 py-1.5 rounded-full text-sm transition ${
                  active
                    ? "bg-primary/15 text-foreground"
                    : "text-muted-foreground hover:text-foreground hover:bg-white/5"
                }`}
              >
                {i.label}
              </Link>
            );
          })}
        </nav>

        <div className="ml-auto flex items-center gap-3">
          <button className="relative size-9 grid place-items-center rounded-full glass hover:bg-white/5 transition">
            <Bell className="size-4" />
            <span className="absolute top-2 right-2 size-1.5 rounded-full bg-primary"></span>
          </button>
          <button className="hidden sm:inline-flex items-center gap-2 px-3 h-9 rounded-full bg-[image:var(--gradient-indigo)] text-primary-foreground text-sm font-medium shadow-glow hover:opacity-95 transition">
            <Sparkles className="size-4" /> Ask SpaCy
          </button>
        </div>
      </div>
    </header>
  );
}
