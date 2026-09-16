import { createFileRoute, Link } from "@tanstack/react-router";
import { ArrowUpRight, TrendingUp } from "lucide-react";
import { TopNav } from "@/components/TopNav";
import { PropertyCard } from "@/components/PropertyCard";
import { FloatingTools } from "@/components/FloatingTools";
import { HeroCarousel } from "@/components/HeroCarousel";
import { properties } from "@/lib/properties";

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

      <main className="px-6 py-8">
        {/* Hero */}
        <HeroCarousel />


        {/* Stats */}
        <section className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          <Stat label="Saved properties" value="24" delta="+3" />
          <Stat label="Avg. portfolio yield" value="7.8%" delta="+0.4%" />
          <Stat label="Areas watched" value="6" />
          <Stat label="Agents in network" value="12" delta="+2" />
        </section>

        <section>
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

        <FloatingTools />

      </main>

      <footer className="border-t border-border/60 mt-10">
        <div className="px-6 py-8 text-sm text-muted-foreground flex flex-wrap items-center justify-between gap-4">
          <span>© SpaCfy 2026 · Specify your space.</span>
          <span className="text-xs">Powered by SpaCy AI</span>
        </div>
      </footer>
    </div>
  );
}
