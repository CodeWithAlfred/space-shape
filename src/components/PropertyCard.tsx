import { Link } from "@tanstack/react-router";
import { MapPin, Sparkles, TrendingUp } from "lucide-react";
import type { Property } from "@/lib/properties";
import { SaveButton } from "@/components/SaveButton";

export function PropertyCard({ p }: { p: Property }) {
  return (
    <Link
      to="/property/$id"
      params={{ id: p.id }}
      className="group block rounded-2xl overflow-hidden bg-[image:var(--gradient-card)] border border-border/60 shadow-card hover:shadow-glow transition-[box-shadow,transform] duration-300 ease-out hover:-translate-y-0.5"
    >
      <div className="relative overflow-hidden" style={{ aspectRatio: `1 / ${p.ratio}` }}>
        <img
          src={p.image}
          alt={p.title}
          loading="lazy"
          decoding="async"
          sizes="(min-width: 1280px) 20vw, (min-width: 640px) 33vw, 100vw"
          className="absolute inset-0 size-full object-cover will-change-transform group-hover:scale-105 transition-transform duration-700"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-background/90 via-transparent to-transparent" />
        <div className="absolute top-3 left-3 flex gap-1.5">
          <span className="px-2 py-1 rounded-full text-[11px] font-medium glass text-foreground/90 flex items-center gap-1">
            <TrendingUp className="size-3 text-primary" /> Yield {p.yieldPct}%
          </span>
        </div>
        <div className="absolute top-3 right-3 opacity-90 group-hover:opacity-100 transition">
          <SaveButton listingId={p.id} compact />
        </div>

        <div className="absolute bottom-3 left-3 right-3">
          <h3 className="font-display font-semibold text-base leading-tight">{p.title}</h3>
          <div className="mt-1 flex items-center gap-1 text-xs text-muted-foreground">
            <MapPin className="size-3" /> {p.location}
          </div>
        </div>
      </div>

      <div className="px-4 py-3 flex items-center justify-between">
        <div>
          <div className="font-display font-semibold">{p.price}</div>
          <div className="text-[11px] text-muted-foreground">{p.size} · {p.type}</div>
        </div>
        <button
          onClick={(e) => e.preventDefault()}
          className="inline-flex items-center gap-1 text-xs px-2.5 py-1.5 rounded-full bg-primary/10 text-foreground hover:bg-primary/20 transition"
        >
          <Sparkles className="size-3 text-primary" /> Ask SpaCy
        </button>
      </div>
    </Link>
  );
}
