import { Link, useRouterState } from "@tanstack/react-router";
import { Bell, Sparkles, LogOut, User as UserIcon, Bookmark, Inbox, Search, Home, Calendar } from "lucide-react";
import { useAuth } from "@/hooks/use-auth";

const items = [
  { to: "/fyp", label: "Feed", icon: Home },
  { to: "/search", label: "Search", icon: Search },
  { to: "/saved", label: "Saved", icon: Bookmark },
  { to: "/viewings", label: "Tours", icon: Calendar },
  { to: "/inbox", label: "Inbox", icon: Inbox },
] as const;

export function TopNav() {
  const pathname = useRouterState({ select: (s) => s.location.pathname });
  const { user, signOut } = useAuth();

  return (
    <header className="sticky top-0 z-40 glass border-b border-border/60">
      <div className="px-6 h-16 flex items-center gap-8">
        <Link to="/" className="flex items-center gap-2 font-display font-semibold text-lg">
          <span className="size-7 rounded-lg bg-[image:var(--gradient-indigo)] grid place-items-center shadow-glow">
            <Sparkles className="size-4 text-primary-foreground" />
          </span>
          <span>SpaCfy</span>
        </Link>

        <nav className="hidden md:flex items-center gap-1">
          {items.map((i) => {
            const active = pathname.startsWith(i.to);
            const Icon = i.icon;
            return (
              <Link
                key={i.to}
                to={i.to}
                className={`px-3 py-1.5 rounded-full text-sm transition inline-flex items-center gap-1.5 ${
                  active
                    ? "bg-primary/15 text-foreground"
                    : "text-muted-foreground hover:text-foreground hover:bg-secondary"
                }`}
              >
                <Icon className="size-3.5" />
                {i.label}
              </Link>
            );
          })}
        </nav>

        <div className="ml-auto flex items-center gap-3">
          <button className="relative size-9 grid place-items-center rounded-full glass hover:bg-secondary transition">
            <Bell className="size-4" />
            <span className="absolute top-2 right-2 size-1.5 rounded-full bg-primary"></span>
          </button>
          {user ? (
            <>
              <Link
                to="/profile"
                className="hidden sm:flex items-center gap-2 h-9 px-3 rounded-full glass text-sm hover:bg-secondary transition"
              >
                <UserIcon className="size-4 text-muted-foreground" />
                <span className="max-w-[140px] truncate">{user.email}</span>
              </Link>
              <button
                onClick={() => signOut()}
                className="size-9 grid place-items-center rounded-full glass hover:bg-secondary transition"
                aria-label="Sign out"
              >
                <LogOut className="size-4" />
              </button>
            </>
          ) : (
            <Link
              to="/auth"
              className="inline-flex items-center gap-2 px-4 h-9 rounded-full bg-[image:var(--gradient-indigo)] text-primary-foreground text-sm font-medium shadow-glow hover:opacity-95 transition"
            >
              <Sparkles className="size-4" /> Join SpaCfy
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}
