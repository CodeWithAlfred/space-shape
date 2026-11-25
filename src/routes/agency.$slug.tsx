import { createFileRoute, Link, notFound } from "@tanstack/react-router";
import { TopNav } from "@/components/TopNav";
import type { Property } from "@/lib/properties";
import { ContactAgencyDialog } from "@/components/ContactAgencyDialog";
import { StatePanel } from "@/components/StatePanel";
import { Button } from "@/components/ui/button";
import { getAgentBySlug, propertiesByAgentSlug } from "@/lib/properties";
import {
  ArrowLeft, BadgeCheck, Star, MapPin, Globe, Phone, Mail, Users, Building2,
  MessageCircle, Share2, UserPlus, Calendar, Building,
} from "lucide-react";

export const Route = createFileRoute("/agency/$slug")({
  head: ({ params }) => {
    const a = getAgentBySlug(params.slug);
    return {
      meta: [
        { title: a ? `${a.agency} · SpaCfy` : "Agency · SpaCfy" },
        { name: "description", content: a?.about ?? "Real-estate agency profile on SpaCfy" },
        { property: "og:title", content: a ? `${a.agency} · SpaCfy` : "Agency Profile · SpaCfy" },
        { property: "og:description", content: a?.about ?? "Explore Nairobi real-estate professionals on SpaCfy." },
        { property: "og:type", content: "profile" },
        { name: "twitter:card", content: "summary" },
      ],
    };
  },
  loader: ({ params }): { agent: Property["agent"]; listings: Property[] } => {
    const a = getAgentBySlug(params.slug);
    if (!a) throw notFound();
    return { agent: a, listings: propertiesByAgentSlug(params.slug) };
  },
  notFoundComponent: () => (
    <main className="grid min-h-screen place-items-center bg-background px-5 py-12">
      <StatePanel
        className="w-full max-w-xl"
        icon={Building}
        eyebrow="Profile unavailable"
        title="We couldn't find this agency"
        description="This profile may have moved or is no longer active. Browse verified listings from other property professionals."
        actions={<Button asChild><Link to="/fyp">Browse listings</Link></Button>}
      />
    </main>
  ),
  component: AgencyPage,
});

function AgencyPage() {
  const { slug } = Route.useParams();
  const agent = getAgentBySlug(slug);
  if (!agent) return null;
  const listings = propertiesByAgentSlug(slug);

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="px-6 py-6">
        <Link to="/fyp" className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground mb-4">
          <ArrowLeft className="size-4" /> Back to feed
        </Link>

        {/* Cover + header */}
        <section className="rounded-3xl overflow-hidden border border-border/60 shadow-card">
          <div className="h-44 md:h-56 bg-[image:var(--gradient-indigo)] relative">
            <div className="absolute inset-0 opacity-30 mix-blend-overlay"
              style={{ backgroundImage: "radial-gradient(circle at 20% 30%, rgba(255,255,255,.4), transparent 40%), radial-gradient(circle at 80% 70%, rgba(255,255,255,.3), transparent 40%)" }} />
          </div>
          <div className="px-6 pb-6 -mt-12 flex flex-wrap items-end gap-6">
            <div className="size-28 rounded-2xl bg-background border-4 border-background shadow-card grid place-items-center">
              <div className="size-full rounded-xl bg-[image:var(--gradient-indigo)] grid place-items-center text-primary-foreground font-display text-3xl font-semibold">
                {agent.initials}
              </div>
            </div>
            <div className="flex-1 min-w-[240px]">
              <div className="flex items-center gap-2">
                <h1 className="text-2xl md:text-3xl font-display font-semibold">{agent.agency}</h1>
                <BadgeCheck className="size-5 text-primary" />
                <span className="px-2 py-0.5 rounded bg-primary/10 text-primary text-xs font-semibold">{agent.agencyTag}</span>
              </div>
              <div className="text-sm text-muted-foreground mt-1 flex flex-wrap items-center gap-3">
                <span className="inline-flex items-center gap-1"><MapPin className="size-3.5" /> {agent.hq}</span>
                <span>·</span>
                <span className="inline-flex items-center gap-1"><Calendar className="size-3.5" /> Founded {agent.founded}</span>
                <span>·</span>
                <span className="inline-flex items-center gap-1"><Users className="size-3.5" /> {agent.followers.toLocaleString()} followers</span>
              </div>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {agent.specialties.map((s: string) => (
                  <span key={s} className="text-xs px-2.5 py-1 rounded-full border border-border bg-surface/60">{s}</span>
                ))}
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              <button className="h-10 px-4 rounded-full bg-[image:var(--gradient-indigo)] text-primary-foreground text-sm font-medium shadow-glow inline-flex items-center gap-2">
                <UserPlus className="size-4" /> Follow
              </button>
              <ContactAgencyDialog
                agent={agent}
                trigger={
                  <button className="h-10 px-4 rounded-full glass text-sm inline-flex items-center gap-2">
                    <MessageCircle className="size-4" /> Contact
                  </button>
                }
              />
              <button className="size-10 grid place-items-center rounded-full glass">
                <Share2 className="size-4" />
              </button>
            </div>
          </div>
        </section>

        {/* Stats + About + Contact */}
        <section className="mt-6 grid md:grid-cols-3 gap-4">
          <div className="md:col-span-2 rounded-2xl bg-[image:var(--gradient-card)] border border-border/60 p-6 shadow-card">
            <h3 className="font-display text-lg mb-2">About</h3>
            <p className="text-sm text-muted-foreground leading-relaxed">{agent.about}</p>
            <div className="mt-5 grid grid-cols-2 sm:grid-cols-4 gap-3">
              <Stat label="Active listings" value={String(listings.length)} />
              <Stat label="Closed deals" value={String(agent.deals)} />
              <Stat label="Rating" value={`${agent.rating} ★`} />
              <Stat label="Years in market" value={`${agent.yearsExp} yrs`} />
            </div>
          </div>
          <div className="rounded-2xl bg-[image:var(--gradient-card)] border border-border/60 p-6 shadow-card">
            <h3 className="font-display text-lg mb-3">Get in touch</h3>
            <div className="space-y-2.5 text-sm">
              <div className="flex items-center gap-2"><Phone className="size-4 text-primary" /> {agent.phone}</div>
              <div className="flex items-center gap-2"><Mail className="size-4 text-primary" /> {agent.email}</div>
              <div className="flex items-center gap-2"><Globe className="size-4 text-primary" /> {agent.website}</div>
              <div className="flex items-center gap-2"><Building2 className="size-4 text-primary" /> {agent.hq}</div>
            </div>
            <div className="mt-4 p-3 rounded-xl bg-primary/5 border border-primary/20 flex items-start gap-2">
              <Star className="size-4 text-primary mt-0.5" />
              <div className="text-xs text-muted-foreground">
                <span className="text-foreground font-medium">{agent.name}</span> is your direct point of contact at {agent.agency}.
              </div>
            </div>
          </div>
        </section>

        {/* Listings */}
        <section className="mt-10">
          <div className="flex flex-wrap items-end justify-between gap-3 mb-4">
            <div>
              <h3 className="font-display text-2xl">Listings by {agent.agency}</h3>
              <p className="text-sm text-muted-foreground">{listings.length} properties currently on SpaCfy</p>
            </div>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
            {listings.map((x: Property) => (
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
                    <span className="text-[10px] text-muted-foreground capitalize">{x.listingKind}</span>
                  </div>
                </div>
              </Link>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl bg-surface/60 border border-border/60 px-3 py-3">
      <div className="text-[10px] uppercase tracking-wide text-muted-foreground">{label}</div>
      <div className="text-lg font-display font-semibold mt-0.5">{value}</div>
    </div>
  );
}
