import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useMemo, useState } from "react";
import { TopNav } from "@/components/TopNav";
import { PropertyCard } from "@/components/PropertyCard";
import { marketAreas, marketProperties, type Property } from "@/lib/properties";
import { getMarketArea } from "@/lib/market-scope";
import { Button } from "@/components/ui/button";
import { MapPin, Sparkles } from "lucide-react";
import { useAuth } from "@/hooks/use-auth";
import { supabase } from "@/integrations/supabase/client";

export const Route = createFileRoute("/fyp")({
  head: () => ({
    meta: [
      { title: "For You · SpaCfy" },
      { name: "description", content: "Browse a personalized feed of homes, rentals, and commercial property in Nairobi, Kenya." },
      { property: "og:title", content: "Nairobi Property Feed · SpaCfy" },
      { property: "og:description", content: "Discover Nairobi listings tuned to your property interests." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: FYP,
});

const chips = ["All", "Urban", "Green", "High ROI", "Family", "Office", "Commercial", "Near schools"];

// Map each interest tag → predicate(s) over a Property
function matchesInterest(p: Property, interest: string): boolean {
  const i = interest.toLowerCase();
  const sub = p.subType.toLowerCase();
  if (sub.includes(i.replace(/s$/, ""))) return true;
  if (i.includes("office") && p.type === "office") return true;
  if (i.includes("retail") || i.includes("warehouse") || i.includes("commercial")) return p.type === "commercial";
  if (i.includes("roi") || i.includes("investment")) return p.yieldPct >= 7.5;
  if (i.includes("family")) return (p.beds ?? 0) >= 3;
  if (i.includes("school")) return p.amenities.some((a) => a.category === "school");
  if (p.location.toLowerCase().startsWith(`${i},`)) return true;
  if (i.includes("urban")) return p.tags.includes("urban");
  if (i.includes("green")) return p.tags.some((t) => /green|garden|park/.test(t));
  if (i.includes("luxury")) return p.priceUSD > 500_000;
  return p.tags.some((t) => t.toLowerCase().includes(i));
}

function FYP() {
  const { user } = useAuth();
  const [active, setActive] = useState("All");
  const [activeArea, setActiveArea] = useState("All Nairobi");
  const [interests, setInterests] = useState<string[]>([]);

  useEffect(() => {
    if (!user) return;
    supabase.from("profiles").select("interests").eq("id", user.id).maybeSingle()
      .then(({ data }) => setInterests((data?.interests as string[]) ?? []));
  }, [user]);

  const personalized = useMemo(() => {
    if (interests.length === 0) return marketProperties;
    const scored = marketProperties.map((p) => {
      const score = interests.reduce((s, tag) => s + (matchesInterest(p, tag) ? 1 : 0), 0);
      return { p, score };
    });
    scored.sort((a, b) => b.score - a.score);
    return scored.map((x) => x.p);
  }, [interests]);

  const visibleProperties = personalized.filter((p) =>
    (activeArea === "All Nairobi" || getMarketArea(p.location) === activeArea) &&
    (active === "All" || matchesInterest(p, active)),
  );

  // duplicate for "infinite" feel but keep unique React keys via prefix
  const feed = [...visibleProperties, ...visibleProperties].map((p, i) => ({ p, key: `${p.id}-${i}` }));

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="px-6 py-8">
        <div className="flex items-center gap-3 mb-2">
          <Sparkles className="size-4 text-primary" />
          <span className="text-xs uppercase tracking-widest text-muted-foreground">
            {interests.length > 0 ? `Tuned to: ${interests.slice(0, 3).join(" · ")}${interests.length > 3 ? "…" : ""}` : "For You"}
          </span>
        </div>
        <div className="mb-2 flex items-center gap-2 text-sm text-muted-foreground">
          <MapPin className="size-4 text-primary" />
          <span className="font-medium text-foreground">Nairobi, Kenya</span>
          <span aria-hidden="true">·</span>
          <span>{marketAreas.length} neighborhoods</span>
        </div>
        <h1 className="text-3xl md:text-4xl font-display font-semibold">Tuned to your taste</h1>
        <p className="text-muted-foreground mt-2 max-w-xl">An evolving Nairobi property feed shaped by what you save, skip and ask SpaCy about.</p>

        <div className="sticky top-16 z-30 -mx-6 px-6 py-3 bg-background/70 backdrop-blur-xl border-b border-border/40 mt-6 mb-6">
          <div className="mb-2 flex gap-2 overflow-x-auto no-scrollbar">
            <Button
              type="button"
              size="sm"
              variant={activeArea === "All Nairobi" ? "default" : "outline"}
              className="shrink-0 rounded-full"
              onClick={() => setActiveArea("All Nairobi")}
            >
              All Nairobi
            </Button>
            {marketAreas.map((area) => (
              <Button
                key={area}
                type="button"
                size="sm"
                variant={activeArea === area ? "default" : "outline"}
                className="shrink-0 rounded-full"
                onClick={() => setActiveArea(area)}
              >
                {area}
              </Button>
            ))}
          </div>
          <div className="flex gap-2 overflow-x-auto no-scrollbar">
            {chips.map((c) => (
              <Button
                key={c}
                type="button"
                size="sm"
                variant={active === c ? "default" : "outline"}
                className="shrink-0 rounded-full"
                onClick={() => setActive(c)}
              >
                {c}
              </Button>
            ))}
          </div>
        </div>

        <div className="masonry">
          {feed.map(({ p, key }) => <PropertyCard key={key} p={p} />)}
        </div>
      </main>
    </div>
  );
}
