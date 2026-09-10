import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useMemo, useState } from "react";
import { TopNav } from "@/components/TopNav";
import { PropertyCard } from "@/components/PropertyCard";
import { properties, type Property } from "@/lib/properties";
import { Sparkles } from "lucide-react";
import { useAuth } from "@/hooks/use-auth";
import { supabase } from "@/integrations/supabase/client";

export const Route = createFileRoute("/fyp")({
  head: () => ({
    meta: [
      { title: "For You · SpaCfy" },
      { name: "description", content: "An infinite, AI-curated feed of properties tuned to your taste and goals." },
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
  if (i.includes("urban")) return p.tags.includes("urban");
  if (i.includes("green")) return p.tags.some((t) => /green|garden|park/.test(t));
  if (i.includes("luxury")) return p.priceUSD > 500_000;
  return p.tags.some((t) => t.toLowerCase().includes(i));
}

function FYP() {
  const { user } = useAuth();
  const [active, setActive] = useState("All");
  const [interests, setInterests] = useState<string[]>([]);

  useEffect(() => {
    if (!user) return;
    supabase.from("profiles").select("interests").eq("id", user.id).maybeSingle()
      .then(({ data }) => setInterests((data?.interests as string[]) ?? []));
  }, [user]);

  const personalized = useMemo(() => {
    if (interests.length === 0) return properties;
    const scored = properties.map((p) => {
      const score = interests.reduce((s, tag) => s + (matchesInterest(p, tag) ? 1 : 0), 0);
      return { p, score };
    });
    scored.sort((a, b) => b.score - a.score);
    return scored.map((x) => x.p);
  }, [interests]);

  // duplicate for "infinite" feel but keep unique React keys via prefix
  const feed = [...personalized, ...personalized].map((p, i) => ({ p, key: `${p.id}-${i}` }));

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
        <h1 className="text-3xl md:text-4xl font-display font-semibold">Tuned to your taste</h1>
        <p className="text-muted-foreground mt-2 max-w-xl">An ever-evolving feed shaped by what you save, skip and ask SpaCy about.</p>

        <div className="sticky top-16 z-30 -mx-6 px-6 py-3 bg-background/70 backdrop-blur-xl border-b border-border/40 mt-6 mb-6">
          <div className="flex gap-2 overflow-x-auto no-scrollbar">
            {chips.map((c) => (
              <button
                key={c}
                onClick={() => setActive(c)}
                className={`shrink-0 px-3.5 py-1.5 rounded-full text-sm border transition ${
                  active === c
                    ? "bg-[image:var(--gradient-indigo)] text-primary-foreground border-transparent shadow-glow"
                    : "border-border text-muted-foreground hover:text-foreground hover:bg-secondary"
                }`}
              >
                {c}
              </button>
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
