import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import { TopNav } from "@/components/TopNav";
import { PropertyCard } from "@/components/PropertyCard";
import { properties } from "@/lib/properties";
import { Sparkles } from "lucide-react";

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

function FYP() {
  const [active, setActive] = useState("All");
  const feed = [...properties, ...properties].map((p, i) => ({ ...p, id: `${p.id}-${i}` }));

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="mx-auto max-w-[1500px] px-6 py-8">
        <div className="flex items-center gap-3 mb-2">
          <Sparkles className="size-4 text-primary" />
          <span className="text-xs uppercase tracking-widest text-muted-foreground">For You</span>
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
                    : "border-border text-muted-foreground hover:text-foreground hover:bg-white/5"
                }`}
              >
                {c}
              </button>
            ))}
          </div>
        </div>

        <div className="masonry">
          {feed.map((p) => <PropertyCard key={p.id} p={p} />)}
        </div>
      </main>
    </div>
  );
}
