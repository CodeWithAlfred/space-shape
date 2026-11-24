import { createFileRoute, Link, notFound } from "@tanstack/react-router";
import { useState, useMemo } from "react";
import { TopNav } from "@/components/TopNav";
import { PropertyGallery } from "@/components/PropertyGallery";
import { GoogleMapEmbed } from "@/components/GoogleMapEmbed";
import { ContactAgencyDialog } from "@/components/ContactAgencyDialog";
import { ScheduleTourDialog } from "@/components/ScheduleTourDialog";
import { SaveButton } from "@/components/SaveButton";
import { CommentThread } from "@/components/CommentThread";
import { StatePanel } from "@/components/StatePanel";
import { Button } from "@/components/ui/button";
import {
  getProperty, similarProperties, propertyGallery, DEMO_VIDEO_URL,
  type Amenity, type Property,
} from "@/lib/properties";
import {
  ArrowLeft, MapPin, Sparkles, TrendingUp, MessageCircle, Phone, Mail, Star, Share2,
  Shield, Footprints, Building2, Bed, Bath, Ruler, Tag, ShoppingBag, GraduationCap,
  HeartPulse, Dumbbell, Bus, Trees, UtensilsCrossed, Landmark, BadgeCheck, Compass,
} from "lucide-react";


export const Route = createFileRoute("/property/$id")({
  head: ({ params }) => {
    const p = getProperty(params.id);
    return {
      meta: [
        { title: p ? `${p.title} · SpaCfy` : "Property · SpaCfy" },
        { name: "description", content: p ? `${p.subType} in ${p.location}, ${p.country} — ${p.price}. Listed by ${p.agent.agency}.` : "Property details in Nairobi, Kenya." },
        { property: "og:title", content: p ? `${p.title} in ${p.location} · SpaCfy` : "Nairobi Property · SpaCfy" },
        { property: "og:description", content: p ? `Explore this ${p.subType.toLowerCase()} in ${p.location}, Nairobi, Kenya.` : "Explore property listings in Nairobi, Kenya." },
        { property: "og:type", content: "website" },
        { name: "twitter:card", content: "summary_large_image" },
      ],
    };
  },
  loader: ({ params }): Property => {
    const p = getProperty(params.id);
    if (!p) throw notFound();
    return p;
  },
  notFoundComponent: () => (
    <main className="grid min-h-screen place-items-center bg-background px-5 py-12">
      <StatePanel
        className="w-full max-w-xl"
        icon={Compass}
        eyebrow="Listing unavailable"
        title="We couldn't find this property"
        description="It may have been sold, rented, or removed by the agent. Explore current listings to find a similar place."
        actions={<Button asChild><Link to="/fyp">Explore properties</Link></Button>}
      />
    </main>
  ),
  component: PropertyPage,
});

const tabs = ["Overview", "Location & Safety", "Analytics", "Agent", "Reviews"] as const;
type Tab = (typeof tabs)[number];

const amenityIcon: Record<Amenity["category"], React.ComponentType<{ className?: string }>> = {
  mall: ShoppingBag, school: GraduationCap, hospital: HeartPulse, gym: Dumbbell,
  transit: Bus, park: Trees, restaurant: UtensilsCrossed, bank: Landmark,
};

function PropertyPage() {
  const { id } = Route.useParams();
  const p = getProperty(id);
  if (!p) return null;
  const [tab, setTab] = useState<Tab>("Overview");
  const suggestions = useMemo(() => similarProperties(p, 6), [p]);
  const priceRange = useMemo(() => {
    if (suggestions.length === 0) return null;
    const lo = Math.min(...suggestions.map((s) => s.priceUSD));
    const hi = Math.max(...suggestions.map((s) => s.priceUSD));
    return `$${(lo / 1000).toFixed(0)}K – $${(hi / 1000).toFixed(0)}K`;
  }, [suggestions]);

  const listingBadge =
    p.listingKind === "buy" ? "For Sale" : p.listingKind === "rent" ? "For Rent" : "For Lease";

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="px-6 py-6">
        <Link to="/fyp" className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground mb-4">
          <ArrowLeft className="size-4" /> Back to feed
        </Link>

        {/* Hero gallery */}
        <div className="relative">
          <div className="absolute top-4 left-4 z-10 flex gap-2">
            <span className="px-3 py-1 rounded-full text-xs font-medium bg-primary text-primary-foreground shadow-glow">{listingBadge}</span>
            <span className="px-3 py-1 rounded-full text-xs font-medium glass">{p.subType}</span>
          </div>
          <PropertyGallery images={propertyGallery(p)} videoUrl={DEMO_VIDEO_URL} />
        </div>


        {/* Header row */}
        <section className="mt-6 flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0">
            <div className="flex items-center gap-2 text-xs text-muted-foreground mb-1">
              <Building2 className="size-3.5" /> {p.subType} · <span className="capitalize">{p.type}</span>
            </div>
            <h1 className="text-3xl md:text-4xl font-display font-semibold">{p.title}</h1>
            <div className="mt-2 flex flex-wrap items-center gap-3 text-sm text-muted-foreground">
              <span className="inline-flex items-center gap-1"><MapPin className="size-3.5" /> {p.location}</span>
              <span>·</span>
              <span className="inline-flex items-center gap-1"><Ruler className="size-3.5" />{p.size}</span>
              {p.beds != null && (<><span>·</span><span className="inline-flex items-center gap-1"><Bed className="size-3.5" />{p.beds} bd</span></>)}
              {p.baths != null && (<><span>·</span><span className="inline-flex items-center gap-1"><Bath className="size-3.5" />{p.baths} ba</span></>)}
            </div>
            <div className="mt-3 flex flex-wrap gap-1.5">
              {p.tags.map((t: string) => (
                <span key={t} className="text-xs px-2.5 py-1 rounded-full border border-border bg-surface/60 inline-flex items-center gap-1">
                  <Tag className="size-3" /> {t}
                </span>
              ))}
            </div>
          </div>
          <div className="flex flex-col items-end gap-2">
            <div className="text-xs uppercase tracking-wide text-muted-foreground">
              {p.listingKind === "buy" ? "Buying price" : p.listingKind === "rent" ? "Monthly rent" : "Lease (asset value)"}
            </div>
            <div className="text-3xl font-display font-semibold text-gradient">{p.price}</div>
            {p.monthlyRentUSD && p.listingKind !== "rent" && (
              <div className="text-xs text-muted-foreground">Est. rent ${p.monthlyRentUSD.toLocaleString()}/mo</div>
            )}
            <div className="flex gap-2 mt-1">
              <SaveButton listingId={p.id} />
              <button className="size-10 grid place-items-center rounded-full glass hover:bg-secondary"><Share2 className="size-4" /></button>
              <ScheduleTourDialog
                listingId={p.id}
                propertyTitle={p.title}
                trigger={
                  <button className="h-10 px-4 rounded-full bg-[image:var(--gradient-indigo)] text-primary-foreground text-sm font-medium shadow-glow">Schedule tour</button>
                }
              />
            </div>
          </div>
        </section>

        {/* Listed-by strip */}
        <section className="mt-5 rounded-2xl border border-border/60 bg-[image:var(--gradient-card)] p-4 flex flex-wrap items-center gap-4 shadow-card">
          <Link to="/agency/$slug" params={{ slug: p.agent.slug }} className="size-12 rounded-xl bg-[image:var(--gradient-indigo)] grid place-items-center font-display font-semibold text-primary-foreground hover:shadow-glow transition">
            {p.agent.initials}
          </Link>
          <div className="flex-1 min-w-[220px]">
            <div className="flex items-center gap-2">
              <span className="font-medium">{p.agent.name}</span>
              <span className="text-xs text-muted-foreground">· {p.agent.title}</span>
            </div>
            <div className="text-xs text-muted-foreground inline-flex items-center gap-1.5 mt-0.5">
              <BadgeCheck className="size-3.5 text-primary" /> Listed by{" "}
              <Link to="/agency/$slug" params={{ slug: p.agent.slug }} className="font-medium text-foreground hover:text-primary transition">
                {p.agent.agency}
              </Link>
              <span className="px-1.5 py-0.5 rounded bg-primary/10 text-primary text-[10px] font-semibold">{p.agent.agencyTag}</span>
            </div>
          </div>
          <div className="flex gap-2">
            <ContactAgencyDialog
              agent={p.agent}
              propertyTitle={p.title}
              propertyId={p.id}
              trigger={
                <button className="h-9 px-3 rounded-full bg-[image:var(--gradient-indigo)] text-primary-foreground text-sm inline-flex items-center gap-2 shadow-glow">
                  <MessageCircle className="size-4" /> Contact agency
                </button>
              }
            />
            <a href={`tel:${p.agent.phone}`} className="h-9 px-3 rounded-full glass text-sm inline-flex items-center gap-2"><Phone className="size-4" /> Call</a>
            <Link to="/agency/$slug" params={{ slug: p.agent.slug }} className="h-9 px-3 rounded-full glass text-sm inline-flex items-center gap-2">
              <Building2 className="size-4" /> View profile
            </Link>
          </div>
        </section>


        {/* SpaCy assistant */}
        <section className="mt-5 rounded-2xl border border-primary/30 bg-primary/5 p-5 flex flex-wrap items-center gap-4">
          <span className="size-10 grid place-items-center rounded-xl bg-[image:var(--gradient-indigo)] shadow-glow">
            <Sparkles className="size-5 text-primary-foreground" />
          </span>
          <div className="flex-1 min-w-[240px]">
            <div className="font-display font-semibold">Ask SpaCy about this property</div>
            <div className="text-sm text-muted-foreground">"Is {p.location} safe for a family? How does this {p.subType.toLowerCase()} compare on price?"</div>
          </div>
          <button className="inline-flex items-center gap-2 h-10 px-4 rounded-full glass text-sm">
            <MessageCircle className="size-4" /> Start chat
          </button>
        </section>

        {/* Tabs */}
        <section className="mt-6">
          <div className="flex gap-1 border-b border-border/60 overflow-x-auto">
            {tabs.map((t) => (
              <button
                key={t}
                onClick={() => setTab(t)}
                className={`px-4 py-2.5 text-sm whitespace-nowrap relative transition ${tab === t ? "text-foreground" : "text-muted-foreground hover:text-foreground"}`}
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
                    A distinguished {p.subType.toLowerCase()} nestled in {p.location}, offering {p.size} of thoughtfully designed space.
                    Bright interiors, premium finishes and a setting curated for both lifestyle and long-term value. SpaCy estimates
                    a projected area appreciation of {p.forecast}% YoY based on transit, development pipeline and demand signals.
                  </p>
                  <div className="mt-5 grid grid-cols-2 sm:grid-cols-4 gap-3 text-sm">
                    <SpecCell label="Sub-type" value={p.subType} />
                    <SpecCell label="Category" value={p.type} />
                    <SpecCell label="Size" value={p.size} />
                    <SpecCell label="Listing" value={listingBadge} />
                    {p.beds != null && <SpecCell label="Bedrooms" value={String(p.beds)} />}
                    {p.baths != null && <SpecCell label="Bathrooms" value={String(p.baths)} />}
                    <SpecCell label="City" value={`${p.city}, ${p.country}`} />
                    <SpecCell label="Yield" value={`${p.yieldPct}%`} />
                  </div>
                </div>
                <div className="space-y-3">
                  <div className="rounded-2xl bg-[image:var(--gradient-card)] border border-border/60 p-5 shadow-card">
                    <div className="text-xs text-muted-foreground">{p.listingKind === "rent" ? "Monthly rent" : "Buying price"}</div>
                    <div className="text-2xl font-display font-semibold text-gradient mt-1">{p.price}</div>
                    {p.monthlyRentUSD && p.listingKind !== "rent" && (
                      <div className="text-xs text-muted-foreground mt-1">Rent estimate ${p.monthlyRentUSD.toLocaleString()}/mo</div>
                    )}
                  </div>
                  {[
                    { k: "Forecast", v: `+${p.forecast}% YoY` },
                    { k: "Safety score", v: `${p.safetyScore}/100` },
                    { k: "Walkability", v: `${p.walkScore}/100` },
                  ].map((r) => (
                    <div key={r.k} className="flex justify-between rounded-xl bg-surface/60 border border-border/60 px-4 py-3 text-sm">
                      <span className="text-muted-foreground">{r.k}</span>
                      <span className="font-medium">{r.v}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {tab === "Location & Safety" && (
              <div className="grid md:grid-cols-3 gap-4">
                <div className="rounded-2xl bg-[image:var(--gradient-card)] border border-border/60 p-6 shadow-card">
                  <div className="flex items-center gap-2 mb-3">
                    <Shield className="size-4 text-primary" />
                    <h3 className="font-display text-lg">Safety profile</h3>
                  </div>
                  <ScoreBar label="Safety score" value={p.safetyScore} />
                  <ScoreBar label="Walkability" value={p.walkScore} />
                  <div className="mt-4 flex items-center justify-between text-sm border-t border-border/60 pt-4">
                    <span className="text-muted-foreground">Crime index</span>
                    <span className="font-medium">{p.crimeIndex}</span>
                  </div>
                  <div className="mt-2 flex items-center justify-between text-sm">
                    <span className="text-muted-foreground inline-flex items-center gap-1"><Footprints className="size-3.5" /> Pedestrian-friendly</span>
                    <span className="font-medium">{p.walkScore >= 80 ? "Yes" : "Moderate"}</span>
                  </div>
                </div>

                <div className="md:col-span-2 rounded-2xl bg-[image:var(--gradient-card)] border border-border/60 p-6 shadow-card">
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="font-display text-lg">Nearby amenities</h3>
                    <span className="text-xs text-muted-foreground">{p.amenities.length} within 3 km</span>
                  </div>
                  <div className="grid sm:grid-cols-2 gap-2.5">
                    {p.amenities.map((a: Amenity) => {
                      const Icon = amenityIcon[a.category];
                      return (
                        <div key={a.name} className="flex items-center justify-between rounded-xl bg-surface/60 border border-border/60 px-3.5 py-2.5">
                          <div className="flex items-center gap-3 min-w-0">
                            <span className="size-8 grid place-items-center rounded-lg bg-primary/10 text-primary">
                              <Icon className="size-4" />
                            </span>
                            <div className="min-w-0">
                              <div className="text-sm font-medium truncate">{a.name}</div>
                              <div className="text-xs text-muted-foreground capitalize">{a.category}</div>
                            </div>
                          </div>
                          <span className="text-xs font-medium text-muted-foreground">{a.distanceKm} km</span>
                        </div>
                      );
                    })}
                  </div>
                </div>
                <div className="md:col-span-3">
                  <h3 className="mb-3 font-display text-lg">Location map</h3>
                  <GoogleMapEmbed
                    location={`${p.location}, ${p.country}`}
                    title={`${p.title} location in ${p.location}`}
                    className="h-72"
                  />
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
              <div className="grid md:grid-cols-3 gap-4">
                <div className="md:col-span-2 rounded-2xl bg-[image:var(--gradient-card)] border border-border/60 p-6 shadow-card flex flex-wrap items-center gap-5">
                  <div className="size-16 rounded-2xl bg-[image:var(--gradient-indigo)] grid place-items-center font-display text-xl font-semibold text-primary-foreground">
                    {p.agent.initials}
                  </div>
                  <div className="flex-1 min-w-[200px]">
                    <div className="font-display text-lg">{p.agent.name}</div>
                    <div className="text-sm text-muted-foreground">{p.agent.title} · {p.agent.yearsExp} yrs in {p.location}</div>
                    <div className="text-xs text-muted-foreground mt-1 flex items-center gap-1">
                      <Star className="size-3 text-primary" /> {p.agent.rating} · {p.agent.deals} closed deals
                    </div>
                    <Link to="/agency/$slug" params={{ slug: p.agent.slug }} className="mt-2 inline-flex items-center gap-1.5 text-xs text-muted-foreground hover:text-primary transition">
                      <BadgeCheck className="size-3.5 text-primary" />
                      <span className="text-foreground font-medium">{p.agent.agency}</span>
                      <span className="px-1.5 py-0.5 rounded bg-primary/10 text-primary font-semibold">{p.agent.agencyTag}</span>
                      <span className="text-primary">· View profile →</span>
                    </Link>
                  </div>
                  <div className="flex flex-col gap-2">
                    <ContactAgencyDialog
                      agent={p.agent}
                      propertyTitle={p.title}
                      propertyId={p.id}
                      trigger={
                        <button className="h-10 px-4 rounded-full bg-[image:var(--gradient-indigo)] text-primary-foreground text-sm inline-flex items-center gap-2 shadow-glow"><MessageCircle className="size-4" /> Message</button>
                      }
                    />
                    <a href={`tel:${p.agent.phone}`} className="h-10 px-4 rounded-full glass text-sm inline-flex items-center gap-2"><Phone className="size-4" /> Call</a>
                  </div>
                </div>
                <div className="rounded-2xl bg-[image:var(--gradient-card)] border border-border/60 p-6 shadow-card">
                  <h4 className="font-display mb-3">Contact</h4>
                  <div className="space-y-2 text-sm">
                    <div className="flex items-center gap-2"><Phone className="size-4 text-primary" /> {p.agent.phone}</div>
                    <div className="flex items-center gap-2"><Mail className="size-4 text-primary" /> {p.agent.email}</div>
                    <div className="flex items-center gap-2"><Building2 className="size-4 text-primary" /> {p.agent.agency}</div>
                  </div>
                  <Link to="/agency/$slug" params={{ slug: p.agent.slug }} className="mt-4 inline-flex w-full justify-center h-9 items-center gap-2 rounded-full bg-primary/10 text-primary text-sm font-medium hover:bg-primary/20">
                    Visit agency profile →
                  </Link>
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
                      <span className="text-xs text-primary inline-flex items-center gap-0.5">
                        {Array.from({ length: 5 }).map((_, i) => <Star key={i} className="size-3" />)}
                      </span>
                    </div>
                    <p className="mt-1 text-sm text-muted-foreground">{rev.r}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </section>

        {/* Suggestions */}
        <section className="mt-10">
          <div className="flex flex-wrap items-end justify-between gap-3 mb-4">
            <div>
              <h3 className="font-display text-2xl">Similar {p.subType.toLowerCase()}s nearby</h3>
              <p className="text-sm text-muted-foreground">
                Matched by type & location in {p.city}{priceRange ? ` · Price range ${priceRange}` : ""}
              </p>
            </div>
            <Link to="/search" className="text-sm text-primary hover:underline">See all in {p.city} →</Link>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
            {suggestions.map((x) => (
              <Link key={x.id} to="/property/$id" params={{ id: x.id }} className="group rounded-2xl overflow-hidden border border-border/60 bg-[image:var(--gradient-card)] hover:shadow-glow transition">
                <div className="relative aspect-[4/5]">
                  <img src={x.image} alt={x.title} className="absolute inset-0 size-full object-cover group-hover:scale-105 transition-transform duration-700" />
                  <span className="absolute top-3 left-3 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-primary text-primary-foreground">
                    {x.subType}
                  </span>
                </div>
                <div className="p-3">
                  <div className="text-sm font-medium truncate">{x.title}</div>
                  <div className="text-xs text-muted-foreground truncate">{x.location}</div>
                  <div className="mt-1 flex items-center justify-between">
                    <span className="text-sm font-semibold text-gradient">{x.price}</span>
                    <span className="text-[10px] text-muted-foreground">{x.agent.agencyTag}</span>
                  </div>
                </div>
              </Link>
            ))}
          </div>
        </section>

        {/* Comments */}
        <section className="mt-10">
          <CommentThread listingId={p.id} />
        </section>
      </main>
    </div>
  );
}

function SpecCell({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl bg-surface/60 border border-border/60 px-3 py-2.5">
      <div className="text-[10px] uppercase tracking-wide text-muted-foreground">{label}</div>
      <div className="text-sm font-medium capitalize mt-0.5">{value}</div>
    </div>
  );
}

function ScoreBar({ label, value }: { label: string; value: number }) {
  return (
    <div className="mb-3">
      <div className="flex items-center justify-between text-sm mb-1">
        <span className="text-muted-foreground">{label}</span>
        <span className="font-medium">{value}/100</span>
      </div>
      <div className="h-2 rounded-full bg-surface/60 overflow-hidden">
        <div className="h-full bg-[image:var(--gradient-indigo)]" style={{ width: `${value}%` }} />
      </div>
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
  const path = points.map((pt, i) => (i === 0 ? `M${pt[0]},${pt[1]}` : `L${pt[0]},${pt[1]}`)).join(" ");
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
