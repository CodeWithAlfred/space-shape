import { createFileRoute } from "@tanstack/react-router";
import { useMemo, useState } from "react";
import { TopNav } from "@/components/TopNav";
import { PropertyCard } from "@/components/PropertyCard";
import { marketAreas, marketProperties } from "@/lib/properties";
import { getMarketArea } from "@/lib/market-scope";
import { GoogleMapEmbed } from "@/components/GoogleMapEmbed";
import { List, MapPin, Search, SlidersHorizontal, Sparkles } from "lucide-react";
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
  const [showMap, setShowMap] = useState(false);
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

        <div className="mb-3 flex gap-2 lg:hidden" role="group" aria-label="Search view">
          <Button type="button" size="sm" variant={!showMap ? "default" : "outline"} onClick={() => setShowMap(false)}>
            <List className="size-4" /> Listings
          </Button>
          <Button type="button" size="sm" variant={showMap ? "default" : "outline"} onClick={() => setShowMap(true)}>
            <MapPin className="size-4" /> Map
          </Button>
        </div>

        <div className="grid lg:grid-cols-[1fr_420px] gap-6 mt-6">
          <section className={showMap ? "hidden lg:block" : ""}>
            <div className="text-sm text-muted-foreground mb-3">{filtered.length} properties · {selectedArea === "All Nairobi" ? "Nairobi, Kenya" : `${selectedArea}, Nairobi`}</div>
            <div className="grid sm:grid-cols-2 gap-4">
              {filtered.map((p) => <PropertyCard key={p.id} p={p} />)}
            </div>
          </section>

          <aside className={`${showMap ? "block" : "hidden"} lg:sticky lg:top-44 lg:block lg:self-start h-[45vh] min-h-80 lg:h-[calc(100vh-12rem)]`}>
            <GoogleMapEmbed
              location={selectedArea === "All Nairobi" ? "Nairobi, Kenya" : `${selectedArea}, Nairobi, Kenya`}
              title={`${selectedArea === "All Nairobi" ? "Nairobi" : selectedArea} property map`}
              className="h-full"
            />
          </aside>
        </div>
      </main>
    </div>
  );
}
