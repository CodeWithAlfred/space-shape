import { createFileRoute, Link, notFound } from "@tanstack/react-router";
import { useState } from "react";
import { TopNav } from "@/components/TopNav";
import { getProperty, properties } from "@/lib/properties";
import { ArrowLeft, MapPin, Sparkles, TrendingUp, MessageCircle, Phone, Star, Heart, Share2 } from "lucide-react";

export const Route = createFileRoute("/property/$id")({
  head: ({ params }) => {
    const p = getProperty(params.id);
    return {
      meta: [
        { title: p ? `${p.title} · SpaCfy` : "Property · SpaCfy" },
        { name: "description", content: p ? `${p.title} in ${p.location} — ${p.price}, ${p.size}. Yield ${p.yieldPct}%.` : "Property details" },
        ...(p ? [{ property: "og:image", content: p.image }] : []),
      ],
    };
  },
  loader: ({ params }) => {
    const p = getProperty(params.id);
    if (!p) throw notFound();
    return p;
  },
  notFoundComponent: () => (
    <div className="min-h-screen grid place-items-center">
      <div className="text-center">
        <h1 className="text-3xl font-display font-semibold">Property not found</h1>
        <Link to="/fyp" className="text-primary mt-4 inline-block">Back to feed</Link>
      </div>
    </div>
  ),
  component: PropertyPage,
});

const tabs = ["Overview", "Analytics", "Agent", "Reviews"] as const;
type Tab = (typeof tabs)[number];

function PropertyPage() {
  const p = Route.useLoaderData();
  const [tab, setTab] = useState<Tab>("Overview");
  const more = properties.filter((x) => x.id !== p.id).slice(0, 4);

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="mx-auto max-w-[1500px] px-6 py-6">
        <Link to="/fyp" className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground mb-4">
          <ArrowLeft className="size-4" /> Back to feed
        </Link>

        {/* Hero */}
        <section className="grid md:grid-cols-[1.6fr_1fr] gap-3 rounded-3xl overflow-hidden border border-border/60 shadow-card">
          <div className="relative aspect-[4/3] md:aspect-auto">
            <img src={p.image} alt={p.title} className="absolute inset-0 size-full object-cover" />
            <div className="absolute inset-0 bg-gradient-to-t from-background/60 to-transparent" />
          </div>
          <div className="grid grid-cols-2 grid-rows-2 gap-3 p-3 bg-surface/40">
            {properties.slice(0, 4).map((x) => (
              <div key={x.id} className="relative overflow-hidden rounded-2xl">
                <img src={x.image} alt="" className="absolute inset-0 size-full object-cover" />
              </div>
            ))}
          </div>
        </section>

        {/* Header row */}
        <section className="mt-6 flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="text-3xl md:text-4xl font-display font-semibold">{p.title}</h1>
            <div className="mt-2 flex items-center gap-3 text-sm text-muted-foreground">
              <span className="inline-flex items-center gap-1"><MapPin className="size-3.5" /> {p.location}</span>
              <span>·</span>
              <span>{p.size}</span>
              <span>·</span>
              <span className="capitalize">{p.type}</span>
            </div>
            <div className="mt-3 flex flex-wrap gap-1.5">
              {p.tags.map((t: string) => (
                <span key={t} className="text-xs px-2.5 py-1 rounded-full border border-border bg-surface/60">{t}</span>
              ))}
            </div>
          </div>
          <div className="flex flex-col items-end gap-2">
            <div className="text-3xl font-display font-semibold text-gradient">{p.price}</div>
            <div className="flex gap-2">
              <button className="size-10 grid place-items-center rounded-full glass hover:bg-white/5"><Heart className="size-4" /></button>
              <button className="size-10 grid place-items-center rounded-full glass hover:bg-white/5"><Share2 className="size-4" /></button>
              <button className="h-10 px-4 rounded-full bg-[image:var(--gradient-indigo)] text-primary-foreground text-sm font-medium shadow-glow">Schedule tour</button>
            </div>
          </div>
        </section>

        {/* SpaCy assistant card */}
        <section className="mt-6 rounded-2xl border border-primary/30 bg-primary/5 p-5 flex flex-wrap items-center gap-4">
          <span className="size-10 grid place-items-center rounded-xl bg-[image:var(--gradient-indigo)] shadow-glow">
            <Sparkles className="size-5 text-primary-foreground" />
          </span>
          <div className="flex-1 min-w-[240px]">
            <div className="font-display font-semibold">Ask SpaCy about this property</div>
            <div className="text-sm text-muted-foreground">"Explain this property's ROI given current Westlands trends."</div>
          </div>
          <button className="inline-flex items-center gap-2 h-10 px-4 rounded-full glass hover:bg-white/5 text-sm">
            <MessageCircle className="size-4" /> Start chat
          </button>
        </section>

        {/* Tabs */}
        <section className="mt-6">
          <div className="flex gap-1 border-b border-border/60">
            {tabs.map((t) => (
              <button
                key={t}
                onClick={() => setTab(t)}
                className={`px-4 py-2.5 text-sm relative transition ${tab === t ? "text-foreground" : "text-muted-foreground hover:text-foreground"}`}
              >
                {t}
                {tab === t && <span className="absolute left-0 right-0 -bottom-px h-0.5 bg-[image:var(--gradient-indigo)]" />}
              </button>
            ))}
          </div>

          <div className="py-6">
            {tab === "Overview" && (
              <div className="grid md:grid-cols-3 gap-4">
                <div className="md:col-span-2 rounded-2xl bg-[image:var(--gradient-card)] border border-border/60 p-6 shadow-card">
                  <h3 className="font-display text-lg mb-2">About this space</h3>
                  <p className="text-sm text-muted-foreground leading-relaxed">
                    A distinguished {p.type} property nestled in {p.location}, offering {p.size} of thoughtfully designed space.
                    Bright interiors, premium finishes and a setting curated for both lifestyle and long-term value. SpaCy estimates
                    a projected area appreciation of {p.forecast}% YoY based on transit, development pipeline and demand signals.
                  </p>
                </div>
                <div className="space-y-3">
                  {[
                    { k: "Yield", v: `${p.yieldPct}%` },
                    { k: "Forecast", v: `+${p.forecast}% YoY` },
                    { k: "Size", v: p.size },
                    { k: "Type", v: p.type },
                  ].map((r) => (
                    <div key={r.k} className="flex justify-between rounded-xl bg-surface/60 border border-border/60 px-4 py-3 text-sm">
                      <span className="text-muted-foreground">{r.k}</span>
                      <span className="font-medium">{r.v}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {tab === "Analytics" && (
              <div className="rounded-2xl bg-[image:var(--gradient-card)] border border-border/60 p-6 shadow-card">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="font-display text-lg">Area growth forecast</h3>
                  <span className="text-xs text-primary inline-flex items-center gap-1"><TrendingUp className="size-3" /> +{p.forecast}% YoY</span>
                </div>
                <Chart values={Array.from({ length: 12 }).map((_, i) => 40 + Math.sin(i / 2) * 12 + i * 2)} />
                <div className="mt-6 grid sm:grid-cols-3 gap-3 text-sm">
                  <div className="rounded-xl bg-surface/60 border border-border/60 p-4">
                    <div className="text-xs text-muted-foreground">Rental yield</div>
                    <div className="text-2xl font-display font-semibold mt-1">{p.yieldPct}%</div>
                  </div>
                  <div className="rounded-xl bg-surface/60 border border-border/60 p-4">
                    <div className="text-xs text-muted-foreground">Demand index</div>
                    <div className="text-2xl font-display font-semibold mt-1">82 / 100</div>
                  </div>
                  <div className="rounded-xl bg-surface/60 border border-border/60 p-4">
                    <div className="text-xs text-muted-foreground">Avg time on market</div>
                    <div className="text-2xl font-display font-semibold mt-1">21d</div>
                  </div>
                </div>
              </div>
            )}

            {tab === "Agent" && (
              <div className="rounded-2xl bg-[image:var(--gradient-card)] border border-border/60 p-6 shadow-card flex flex-wrap items-center gap-5">
                <div className="size-16 rounded-2xl bg-[image:var(--gradient-indigo)] grid place-items-center font-display text-xl font-semibold">MA</div>
                <div className="flex-1 min-w-[200px]">
                  <div className="font-display text-lg">Maya Achieng</div>
                  <div className="text-sm text-muted-foreground">Senior Advisor · 12 yrs in {p.location}</div>
                  <div className="text-xs text-muted-foreground mt-1 flex items-center gap-1"><Star className="size-3 text-primary" /> 4.9 · 138 closed deals</div>
                </div>
                <div className="flex gap-2">
                  <button className="h-10 px-4 rounded-full glass text-sm inline-flex items-center gap-2"><MessageCircle className="size-4" /> Message</button>
                  <button className="h-10 px-4 rounded-full bg-[image:var(--gradient-indigo)] text-primary-foreground text-sm inline-flex items-center gap-2"><Phone className="size-4" /> Call</button>
                </div>
              </div>
            )}

            {tab === "Reviews" && (
              <div className="space-y-3">
                {[
                  { n: "Daniel K.", r: "Beautifully maintained, great area energy and walkable to cafés." },
                  { n: "Priya S.", r: "ROI math checks out. SpaCy's forecast matched my advisor's view." },
                  { n: "Lerato M.", r: "Tour was seamless, agent was responsive throughout." },
                ].map((rev) => (
                  <div key={rev.n} className="rounded-2xl bg-[image:var(--gradient-card)] border border-border/60 p-5">
                    <div className="flex items-center justify-between">
                      <span className="font-medium">{rev.n}</span>
                      <span className="text-xs text-primary inline-flex items-center gap-0.5"><Star className="size-3" /><Star className="size-3" /><Star className="size-3" /><Star className="size-3" /><Star className="size-3" /></span>
                    </div>
                    <p className="mt-1 text-sm text-muted-foreground">{rev.r}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </section>

        {/* Related */}
        <section className="mt-10">
          <h3 className="font-display text-xl mb-4">More like this</h3>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {more.map((x) => (
              <Link key={x.id} to="/property/$id" params={{ id: x.id }} className="group rounded-2xl overflow-hidden border border-border/60 bg-[image:var(--gradient-card)] hover:shadow-glow transition">
                <div className="relative aspect-[4/5]">
                  <img src={x.image} alt={x.title} className="absolute inset-0 size-full object-cover group-hover:scale-105 transition-transform duration-700" />
                </div>
                <div className="p-3">
                  <div className="text-sm font-medium truncate">{x.title}</div>
                  <div className="text-xs text-muted-foreground">{x.price} · {x.location}</div>
                </div>
              </Link>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}

function Chart({ values }: { values: number[] }) {
  const w = 600, h = 180, max = Math.max(...values), min = Math.min(...values);
  const points = values.map((v, i) => {
    const x = (i / (values.length - 1)) * w;
    const y = h - ((v - min) / (max - min || 1)) * (h - 20) - 10;
    return [x, y] as const;
  });
  const path = points.map((p, i) => (i === 0 ? `M${p[0]},${p[1]}` : `L${p[0]},${p[1]}`)).join(" ");
  const area = `${path} L${w},${h} L0,${h} Z`;

  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="w-full h-44">
      <defs>
        <linearGradient id="g" x1="0" x2="0" y1="0" y2="1">
          <stop offset="0%" stopColor="oklch(0.7 0.2 285)" stopOpacity="0.5" />
          <stop offset="100%" stopColor="oklch(0.7 0.2 285)" stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={area} fill="url(#g)" />
      <path d={path} stroke="oklch(0.75 0.2 285)" strokeWidth="2" fill="none" />
      {points.map(([x, y], i) => (
        <circle key={i} cx={x} cy={y} r="3" fill="oklch(0.7 0.2 285)" />
      ))}
    </svg>
  );
}
