import { createFileRoute } from "@tanstack/react-router";
import { useMemo, useState } from "react";
import { TopNav } from "@/components/TopNav";
import { PropertyCard } from "@/components/PropertyCard";
import { getMarketArea, marketAreas, marketProperties } from "@/lib/properties";
import { Search, SlidersHorizontal, Sparkles, MapPin } from "lucide-react";
import { Button } from "@/components/ui/button";

export const Route = createFileRoute("/search")({
  head: () => ({
    meta: [
      { title: "Search · SpaCfy" },
      { name: "description", content: "Search and compare Nairobi homes, rentals, and commercial property with local area filters." },
      { property: "og:title", content: "Search Nairobi Properties · SpaCfy" },
      { property: "og:description", content: "Explore homes and commercial listings across Nairobi neighborhoods." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: SearchPage,
});

const smart = ["Family-friendly near Kilimani", "High yield commercial", "Urban lofts under $300k", "Green homes with garden"];

function SearchPage() {
  const [q, setQ] = useState("");
  const [selectedArea, setSelectedArea] = useState("All Nairobi");
  const filtered = useMemo(
    () => marketProperties.filter((p) => {
      const matchesArea = selectedArea === "All Nairobi" || getMarketArea(p.location) === selectedArea;
      const searchable = `${p.title} ${p.location} ${p.tags.join(" ")} ${p.city} ${p.country}`.toLowerCase();
      return matchesArea && (!q || searchable.includes(q.toLowerCase()));
    }),
    [q, selectedArea]
  );

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="px-6 py-6">
        {/* Sticky search */}
        <div className="sticky top-16 z-30 -mx-6 px-6 py-4 bg-background/80 backdrop-blur-xl border-b border-border/40">
          <div className="flex items-center gap-3">
            <div className="flex-1 relative">
              <Search className="absolute left-4 top-1/2 -translate-y-1/2 size-4 text-muted-foreground" />
              <input
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="Search location, type, lifestyle tags…"
                className="w-full h-12 pl-11 pr-4 rounded-full bg-surface border border-border focus:border-primary focus:ring-2 focus:ring-primary/20 outline-none text-sm"
              />
            </div>
            <button className="h-12 px-4 rounded-full glass flex items-center gap-2 text-sm hover:bg-secondary">
              <SlidersHorizontal className="size-4" /> Filters
            </button>
          </div>
          <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
            <MapPin className="size-3.5 text-primary" />
            <span className="font-medium text-foreground">Nairobi, Kenya</span>
            <span aria-hidden="true">·</span>
            <span>Neighborhood</span>
          </div>
          <div className="mt-2 flex gap-2 overflow-x-auto no-scrollbar">
            <Button
              type="button"
              size="sm"
              variant={selectedArea === "All Nairobi" ? "default" : "outline"}
              className="shrink-0 rounded-full"
              onClick={() => setSelectedArea("All Nairobi")}
            >
              All Nairobi
            </Button>
            {marketAreas.map((area) => (
              <Button
                key={area}
                type="button"
                size="sm"
                variant={selectedArea === area ? "default" : "outline"}
                className="shrink-0 rounded-full"
                onClick={() => setSelectedArea(area)}
              >
                {area}
              </Button>
            ))}
          </div>
          <div className="flex flex-wrap gap-2 mt-3">
            <span className="text-xs text-muted-foreground inline-flex items-center gap-1 mr-1"><Sparkles className="size-3 text-primary" /> SpaCy suggests</span>
            {smart.map((s) => (
              <button key={s} onClick={() => setQ(s)} className="text-xs px-3 py-1.5 rounded-full border border-border hover:bg-primary/10 hover:border-primary/40 transition">
                {s}
              </button>
            ))}
          </div>
        </div>

        <div className="grid lg:grid-cols-[1fr_420px] gap-6 mt-6">
          <section>
            <div className="text-sm text-muted-foreground mb-3">{filtered.length} properties · {selectedArea === "All Nairobi" ? "Nairobi, Kenya" : `${selectedArea}, Nairobi`}</div>
            <div className="grid sm:grid-cols-2 gap-4">
              {filtered.map((p) => <PropertyCard key={p.id} p={p} />)}
            </div>
          </section>

          <aside className="hidden lg:block sticky top-44 self-start h-[calc(100vh-12rem)] rounded-3xl border border-border/60 overflow-hidden shadow-card">
            <div className="relative size-full" style={{ background: "radial-gradient(circle at 30% 40%, oklch(0.25 0.12 280), oklch(0.12 0.04 280))" }}>
              {/* fake map grid */}
              <svg className="absolute inset-0 size-full opacity-30" viewBox="0 0 400 600" preserveAspectRatio="none">
                {Array.from({ length: 20 }).map((_, i) => (
                  <line key={`h${i}`} x1="0" x2="400" y1={i * 30} y2={i * 30} stroke="oklch(0.6 0.22 280)" strokeOpacity="0.15" />
                ))}
                {Array.from({ length: 14 }).map((_, i) => (
                  <line key={`v${i}`} x1={i * 30} x2={i * 30} y1="0" y2="600" stroke="oklch(0.6 0.22 280)" strokeOpacity="0.15" />
                ))}
                <path d="M0 320 Q 100 280 200 340 T 400 300" stroke="oklch(0.7 0.2 285)" strokeWidth="2" fill="none" opacity="0.6" />
                <path d="M60 0 L 80 600" stroke="oklch(0.7 0.2 285)" strokeWidth="1.5" fill="none" opacity="0.4" />
              </svg>
              {filtered.slice(0, 6).map((p, i) => (
                <div
                  key={p.id}
                  className="absolute"
                  style={{ left: `${15 + (i * 13) % 70}%`, top: `${20 + (i * 17) % 60}%` }}
                >
                  <div className="px-2.5 py-1 rounded-full bg-[image:var(--gradient-indigo)] text-primary-foreground text-xs font-medium shadow-glow flex items-center gap-1 hover:scale-105 transition cursor-pointer">
                    <MapPin className="size-3" /> {p.price}
                  </div>
                </div>
              ))}
              <div className="absolute bottom-4 left-4 right-4 glass rounded-2xl p-3 text-xs text-muted-foreground">
                Nairobi, Kenya · select an area to narrow listings
              </div>
            </div>
          </aside>
        </div>
      </main>
    </div>
  );
}
