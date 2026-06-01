import { createFileRoute, Link } from "@tanstack/react-router";
import { ArrowUpRight, Sparkles, TrendingUp } from "lucide-react";
import { TopNav } from "@/components/TopNav";
import { PropertyCard } from "@/components/PropertyCard";
import { SidebarWidgets } from "@/components/SidebarWidgets";
import { properties } from "@/lib/properties";
import heroImg from "@/assets/hero-tower.jpg";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "SpaCfy — Specify your space. Shape your future." },
      { name: "description", content: "AI-personalized real estate dashboard. Discover, compare and forecast properties with SpaCy." },
      { property: "og:title", content: "SpaCfy — Specify your space" },
      { property: "og:description", content: "AI-personalized real estate dashboard." },
    ],
  }),
  component: Dashboard,
});

function Stat({ label, value, delta }: { label: string; value: string; delta?: string }) {
  return (
    <div className="rounded-2xl bg-[image:var(--gradient-card)] border border-border/60 p-4 shadow-card">
      <div className="text-xs text-muted-foreground">{label}</div>
      <div className="mt-1 flex items-end gap-2">
        <span className="text-2xl font-display font-semibold">{value}</span>
        {delta && (
          <span className="text-xs text-primary flex items-center gap-0.5 mb-1">
            <TrendingUp className="size-3" /> {delta}
          </span>
        )}
      </div>
    </div>
  );
}

function Dashboard() {
  const recs = properties.slice(0, 8);

  return (
    <div className="min-h-screen">
      <TopNav />

      <main className="mx-auto max-w-[1500px] px-6 py-8">
        {/* Hero */}
        <section className="relative overflow-hidden rounded-3xl border border-border/60 mb-8">
          <img src={heroImg} alt="" className="absolute inset-0 size-full object-cover opacity-40" width={1600} height={1024} />
          <div className="absolute inset-0" style={{ background: "var(--gradient-hero)", opacity: 0.85 }} />
          <div className="relative px-8 md:px-12 py-12 md:py-16 max-w-2xl">
            <span className="inline-flex items-center gap-1.5 text-xs px-3 py-1 rounded-full glass mb-5">
              <Sparkles className="size-3 text-primary" /> Personalized by SpaCy
            </span>
            <h1 className="text-4xl md:text-5xl font-display font-semibold leading-[1.05]">
              Specify your space.<br />
              <span className="text-gradient">Shape your future.</span>
            </h1>
            <p className="mt-4 text-muted-foreground max-w-md">
              Your AI co-pilot for property discovery, ROI forecasting and side-by-side comparison — across residential, office and commercial.
            </p>
            <div className="mt-6 flex flex-wrap gap-3">
              <Link to="/fyp" className="inline-flex items-center gap-2 px-5 h-11 rounded-full bg-[image:var(--gradient-indigo)] text-primary-foreground font-medium shadow-glow hover:opacity-95 transition">
                Explore For You <ArrowUpRight className="size-4" />
              </Link>
              <Link to="/search" className="inline-flex items-center gap-2 px-5 h-11 rounded-full glass hover:bg-white/5 transition">
                Open search
              </Link>
            </div>
          </div>
        </section>

        {/* Stats */}
        <section className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          <Stat label="Saved properties" value="24" delta="+3" />
          <Stat label="Avg. portfolio yield" value="7.8%" delta="+0.4%" />
          <Stat label="Areas watched" value="6" />
          <Stat label="Agents in network" value="12" delta="+2" />
        </section>

        <div className="flex gap-6">
          <SidebarWidgets />

          <section className="flex-1 min-w-0">
            <div className="flex items-end justify-between mb-4">
              <div>
                <h2 className="text-2xl font-display font-semibold">Curated for you</h2>
                <p className="text-sm text-muted-foreground">Recommendations refined by SpaCy from your preferences.</p>
              </div>
              <Link to="/fyp" className="text-sm text-muted-foreground hover:text-foreground flex items-center gap-1">
                See all <ArrowUpRight className="size-3" />
              </Link>
            </div>

            <div className="masonry">
              {recs.map((p) => <PropertyCard key={p.id} p={p} />)}
            </div>
          </section>
        </div>
      </main>

      <footer className="border-t border-border/60 mt-10">
        <div className="mx-auto max-w-[1500px] px-6 py-8 text-sm text-muted-foreground flex flex-wrap items-center justify-between gap-4">
          <span>© SpaCfy 2026 · Specify your space.</span>
          <span className="text-xs">Powered by SpaCy AI</span>
        </div>
      </footer>
    </div>
  );
}
