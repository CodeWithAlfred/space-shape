import { useEffect, useState } from "react";
import { Link, useRouterState } from "@tanstack/react-router";
import {
  Bell,
  Sparkles,
  LogOut,
  User as UserIcon,
  Bookmark,
  Inbox,
  Search,
  Home,
  Calendar,
  Menu,
  X,
  Plus,
} from "lucide-react";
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
  const [open, setOpen] = useState(false);

  useEffect(() => {
    setOpen(false);
  }, [pathname]);

  return (
    <>
      {/* Floating bar — large screens only */}
      <header className="hidden lg:block sticky top-3 z-50 px-[clamp(0.75rem,2vw,1.5rem)] pt-1">
        <div className="rounded-full border border-border bg-[color-mix(in_srgb,var(--surface)_88%,transparent)] backdrop-blur-xl shadow-card transition-all duration-500 ease-out">
          <div className="px-5 h-[clamp(3.25rem,4.5vw,4rem)] flex items-center gap-[clamp(1rem,2.5vw,2rem)]">
            <Link
              to="/"
              className="flex items-center gap-2 font-display font-semibold text-[clamp(1rem,1.2vw,1.15rem)] text-foreground shrink-0 transition-transform duration-300 hover:scale-[1.02]"
            >
              <span className="size-7 rounded-lg bg-[image:var(--gradient-indigo)] grid place-items-center">
                <Sparkles className="size-4 text-primary-foreground" />
              </span>
              <span>SpaCfy</span>
            </Link>

            <nav className="flex items-center gap-1 min-w-0">
              {items.map((i) => {
                const active = pathname.startsWith(i.to);
                const Icon = i.icon;
                return (
                  <Link
                    key={i.to}
                    to={i.to}
                    className={`px-3 py-1.5 rounded-full text-sm font-medium inline-flex items-center gap-1.5 transition-all duration-300 ease-out ${
                      active
                        ? "bg-primary text-primary-foreground"
                        : "text-foreground/75 hover:text-foreground hover:bg-secondary"
                    }`}
                  >
                    <Icon className="size-3.5" />
                    {i.label}
                  </Link>
                );
              })}
            </nav>

            <div className="ml-auto flex items-center gap-3">
              <Link
                to={user ? "/post-listing" : "/auth"}
                className="inline-flex h-9 items-center gap-2 rounded-full bg-primary px-4 text-sm font-medium text-primary-foreground transition-opacity hover:opacity-90"
              >
                <Plus className="size-4" /> Post a listing
              </Link>
              <button
                className="relative size-9 grid place-items-center rounded-full border border-border text-foreground hover:bg-secondary transition-colors duration-300"
                aria-label="Notifications"
              >
                <Bell className="size-4" />
                <span className="absolute top-2 right-2 size-1.5 rounded-full bg-primary" />
              </button>

              {user ? (
                <>
                  <Link
                    to="/profile"
                    className="flex items-center gap-2 h-9 px-3 rounded-full border border-border text-sm text-foreground hover:bg-secondary transition-colors duration-300"
                  >
                    <UserIcon className="size-4" />
                    <span className="max-w-[140px] truncate">{user.email}</span>
                  </Link>
                  <button
                    onClick={() => signOut()}
                    className="size-9 grid place-items-center rounded-full border border-border text-foreground hover:bg-secondary transition-colors duration-300"
                    aria-label="Sign out"
                  >
                    <LogOut className="size-4" />
                  </button>
                </>
              ) : (
                <Link
                  to="/auth"
                  className="inline-flex items-center gap-2 px-4 h-9 rounded-full bg-primary text-primary-foreground text-sm font-medium hover:opacity-90 transition-all duration-300"
                >
                  <Sparkles className="size-4" /> Join SpaCfy
                </Link>
              )}
            </div>
          </div>
        </div>
      </header>

      {/* Floating action button + dropdown — small screens */}
      <div className="lg:hidden fixed top-4 right-4 z-50 flex flex-col items-end gap-2">
        <button
          type="button"
          onClick={() => setOpen((o) => !o)}
          aria-label={open ? "Close menu" : "Open menu"}
          aria-expanded={open}
          className="size-12 grid place-items-center rounded-full bg-primary text-primary-foreground shadow-card transition-transform duration-300 ease-out active:scale-95"
        >
          <span className="relative grid place-items-center">
            <Menu
              className={`size-5 transition-all duration-300 ease-out ${open ? "opacity-0 rotate-90 scale-75" : "opacity-100 rotate-0 scale-100"}`}
            />
            <X
              className={`size-5 absolute transition-all duration-300 ease-out ${open ? "opacity-100 rotate-0 scale-100" : "opacity-0 -rotate-90 scale-75"}`}
            />
          </span>
        </button>

        <div
          className={`w-60 max-w-[75vw] origin-top-right rounded-3xl border border-border bg-[color-mix(in_srgb,var(--surface)_94%,transparent)] backdrop-blur-xl shadow-card p-2 transition-all duration-300 ease-out ${
            open ? "opacity-100 translate-y-0 scale-100" : "pointer-events-none opacity-0 -translate-y-2 scale-95"
          }`}
          aria-hidden={!open}
        >
          <Link
            to="/"
            className="flex items-center gap-2.5 px-3 h-11 rounded-2xl font-display font-semibold text-foreground hover:bg-secondary transition-colors duration-300"
          >
            <span className="size-6 rounded-lg bg-[image:var(--gradient-indigo)] grid place-items-center">
              <Sparkles className="size-3.5 text-primary-foreground" />
            </span>
            SpaCfy
          </Link>

          <div className="my-2 h-px bg-border" />

          {items.map((i) => {
            const active = pathname.startsWith(i.to);
            const Icon = i.icon;
            return (
              <Link
                key={i.to}
                to={i.to}
                className={`flex items-center gap-2.5 px-3 h-11 rounded-2xl text-sm font-medium transition-colors duration-300 ${
                  active ? "bg-primary text-primary-foreground" : "text-foreground hover:bg-secondary"
                }`}
              >
                <Icon className="size-4" />
                {i.label}
              </Link>
            );
          })}

          <Link
            to={user ? "/post-listing" : "/auth"}
            className="flex h-11 items-center gap-2.5 rounded-2xl bg-primary px-3 text-sm font-medium text-primary-foreground"
          >
            <Plus className="size-4" /> Post a listing
          </Link>

          <div className="my-2 h-px bg-border" />

          {user ? (
            <>
              <Link
                to="/profile"
                className="flex items-center gap-2.5 px-3 h-11 rounded-2xl text-sm text-foreground hover:bg-secondary transition-colors duration-300"
              >
                <UserIcon className="size-4" />
                <span className="truncate">{user.email}</span>
              </Link>
              <button
                onClick={() => signOut()}
                className="w-full flex items-center gap-2.5 px-3 h-11 rounded-2xl text-sm text-foreground hover:bg-secondary transition-colors duration-300"
              >
                <LogOut className="size-4" /> Sign out
              </button>
            </>
          ) : (
            <Link
              to="/auth"
              className="flex items-center gap-2.5 px-3 h-11 rounded-2xl bg-primary text-primary-foreground text-sm font-medium"
            >
              <Sparkles className="size-4" /> Join SpaCfy
            </Link>
          )}
        </div>
      </div>
    </>
  );
}
