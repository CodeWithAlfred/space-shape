import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Briefcase, Building2, Globe, MapPin, Plus, Sparkles, X } from "lucide-react";
import { TopNav } from "@/components/TopNav";
import { useAuth } from "@/hooks/use-auth";
import { supabase } from "@/integrations/supabase/client";
import { StatePanel } from "@/components/StatePanel";
import { Button } from "@/components/ui/button";

export const Route = createFileRoute("/profile")({
  head: () => ({
    meta: [
      { title: "Your SpaCfy Profile · Nairobi Property Community" },
      { name: "description", content: "Manage your real-estate profile, interests, agency, and Nairobi property listings." },
      { property: "og:title", content: "Your SpaCfy Profile" },
      { property: "og:description", content: "Your professional profile and property interests on SpaCfy." },
      { property: "og:type", content: "profile" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: ProfilePage,
});

type Profile = {
  id: string;
  full_name: string | null;
  username: string | null;
  avatar_url: string | null;
  headline: string | null;
  bio: string | null;
  career: string | null;
  agency_name: string | null;
  agency_slug: string | null;
  location: string | null;
  interests: string[];
  website: string | null;
};

type Listing = {
  id: string;
  title: string;
  property_type: string;
  listing_type: string;
  price: number | null;
  currency: string;
  location: string | null;
  cover_url: string | null;
  status: string;
};

const CAREERS = [
  "Agent",
  "Broker",
  "Agency Owner",
  "Property Manager",
  "Architect",
  "Interior Designer",
  "Mortgage Advisor",
  "Investor",
  "Developer",
  "Surveyor",
  "Photographer",
  "Buyer / Renter",
];

function ProfilePage() {
  const { user, loading: authLoading } = useAuth();
  const navigate = useNavigate();
  const [profile, setProfile] = useState<Profile | null>(null);
  const [listings, setListings] = useState<Listing[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [newInterest, setNewInterest] = useState("");

  useEffect(() => {
    if (!authLoading && !user) navigate({ to: "/auth" });
  }, [authLoading, user, navigate]);

  useEffect(() => {
    if (!user) return;
    (async () => {
      setLoading(true);
      const [{ data: p }, { data: l }] = await Promise.all([
        supabase.from("profiles").select("*").eq("id", user.id).maybeSingle(),
        supabase.from("listings").select("*").eq("owner_id", user.id).order("created_at", { ascending: false }),
      ]);
      setProfile(
        (p as Profile) ?? {
          id: user.id,
          full_name: user.user_metadata?.full_name ?? user.email?.split("@")[0] ?? "",
          username: null, avatar_url: null, headline: null, bio: null,
          career: null, agency_name: null, agency_slug: null, location: null,
          interests: [], website: null,
        },
      );
      setListings((l as Listing[]) ?? []);
      setLoading(false);
    })();
  }, [user]);

  const update = <K extends keyof Profile>(k: K, v: Profile[K]) =>
    setProfile((p) => (p ? { ...p, [k]: v } : p));

  async function save() {
    if (!user || !profile) return;
    setSaving(true);
    const { error } = await supabase.from("profiles").upsert({ ...profile, id: user.id });
    setSaving(false);
    if (error) toast.error(error.message);
    else toast.success("Profile saved");
  }

  if (authLoading || loading || !profile) {
    return (
      <div className="min-h-screen">
        <TopNav />
        <div className="px-6 py-16 text-center text-muted-foreground">Loading your profile…</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="px-6 py-8 max-w-6xl mx-auto">
        {/* Header card */}
        <section className="rounded-3xl border border-border/60 p-6 md:p-8 bg-[image:var(--gradient-card)] shadow-card">
          <div className="flex flex-col md:flex-row gap-6 items-start">
            <div className="size-24 md:size-28 rounded-3xl bg-[image:var(--gradient-indigo)] grid place-items-center text-3xl font-display font-semibold text-primary-foreground shadow-glow overflow-hidden">
              {profile.avatar_url ? (
                <img src={profile.avatar_url} alt="" className="size-full object-cover" />
              ) : (
                (profile.full_name?.[0] ?? user?.email?.[0] ?? "?").toUpperCase()
              )}
            </div>
            <div className="flex-1 grid md:grid-cols-2 gap-4 w-full">
              <Field label="Full name" value={profile.full_name ?? ""} onChange={(v) => update("full_name", v)} />
              <Field label="Username" value={profile.username ?? ""} onChange={(v) => update("username", v)} placeholder="@yourname" />
              <Field label="Headline" value={profile.headline ?? ""} onChange={(v) => update("headline", v)} placeholder="e.g. Luxury homes in Nairobi" />
              <Field label="Location" value={profile.location ?? ""} onChange={(v) => update("location", v)} placeholder="City, Country" />
              <Field label="Avatar URL" value={profile.avatar_url ?? ""} onChange={(v) => update("avatar_url", v)} placeholder="https://…" />
              <Field label="Website" value={profile.website ?? ""} onChange={(v) => update("website", v)} placeholder="https://…" />
            </div>
          </div>

          <div className="mt-6 grid md:grid-cols-2 gap-4">
            <div>
              <label className="text-xs text-muted-foreground flex items-center gap-1.5 mb-1.5"><Briefcase className="size-3" /> Career in real estate</label>
              <select
                value={profile.career ?? ""}
                onChange={(e) => update("career", e.target.value)}
                className="w-full h-10 px-3 rounded-xl glass text-sm outline-none focus:ring-2 focus:ring-primary/40"
              >
                <option value="">Select your role…</option>
                {CAREERS.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <Field
              label="Affiliated agency"
              icon={<Building2 className="size-3" />}
              value={profile.agency_name ?? ""}
              onChange={(v) => update("agency_name", v)}
              placeholder="e.g. SpaCfy Realty"
            />
          </div>

          <div className="mt-4">
            <label className="text-xs text-muted-foreground mb-1.5 block">Bio</label>
            <textarea
              value={profile.bio ?? ""}
              onChange={(e) => update("bio", e.target.value)}
              rows={3}
              className="w-full px-3 py-2 rounded-xl glass text-sm outline-none focus:ring-2 focus:ring-primary/40 resize-none"
              placeholder="Tell other users what you do, your specialty, and what you're looking for."
            />
          </div>

          {/* Interests */}
          <div className="mt-4">
            <label className="text-xs text-muted-foreground mb-1.5 block">Interests</label>
            <div className="flex flex-wrap gap-2 mb-2">
              {profile.interests.map((tag) => (
                <span key={tag} className="inline-flex items-center gap-1 px-3 h-8 rounded-full bg-primary/15 text-sm">
                  {tag}
                  <button
                    onClick={() => update("interests", profile.interests.filter((t) => t !== tag))}
                    className="hover:text-primary"
                    aria-label={`Remove ${tag}`}
                  >
                    <X className="size-3" />
                  </button>
                </span>
              ))}
            </div>
            <div className="flex gap-2">
              <input
                value={newInterest}
                onChange={(e) => setNewInterest(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && newInterest.trim()) {
                    e.preventDefault();
                    update("interests", Array.from(new Set([...profile.interests, newInterest.trim()])));
                    setNewInterest("");
                  }
                }}
                placeholder="Add an interest (e.g. Penthouses, ROI, Off-plan)"
                className="flex-1 h-10 px-3 rounded-xl glass text-sm outline-none focus:ring-2 focus:ring-primary/40"
              />
              <button
                onClick={() => {
                  if (!newInterest.trim()) return;
                  update("interests", Array.from(new Set([...profile.interests, newInterest.trim()])));
                  setNewInterest("");
                }}
                className="px-4 h-10 rounded-xl glass hover:bg-secondary transition inline-flex items-center gap-1 text-sm"
              >
                <Plus className="size-4" /> Add
              </button>
            </div>
          </div>

          <div className="mt-6 flex flex-wrap gap-3 items-center">
            <button
              onClick={save}
              disabled={saving}
              className="inline-flex items-center gap-2 px-5 h-11 rounded-full bg-[image:var(--gradient-indigo)] text-primary-foreground font-medium shadow-glow hover:opacity-95 transition disabled:opacity-50"
            >
              <Sparkles className="size-4" /> {saving ? "Saving…" : "Save profile"}
            </button>
            {profile.location && (
              <span className="text-sm text-muted-foreground inline-flex items-center gap-1"><MapPin className="size-3" /> {profile.location}</span>
            )}
            {profile.website && (
              <a href={profile.website} target="_blank" rel="noreferrer" className="text-sm text-muted-foreground inline-flex items-center gap-1 hover:text-foreground">
                <Globe className="size-3" /> Website
              </a>
            )}
          </div>
        </section>

        {/* Listings */}
        <section className="mt-8">
          <div className="flex items-end justify-between mb-4">
            <div>
              <h2 className="text-2xl font-display font-semibold">Your listings</h2>
              <p className="text-sm text-muted-foreground">Properties you've posted on SpaCfy.</p>
            </div>
            <Link
              to="/search"
              className="text-sm px-3 h-9 inline-flex items-center rounded-full glass hover:bg-secondary"
            >
              Browse market
            </Link>
          </div>

          {listings.length === 0 ? (
            <StatePanel
              icon={Building2}
              title="No listings posted yet"
              description="Your published properties will appear here. In the meantime, explore the market and save ideas."
              actions={<Button asChild variant="outline"><Link to="/search">Browse the market</Link></Button>}
            />
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {listings.map((l) => (
                <div key={l.id} className="rounded-2xl border border-border/60 overflow-hidden bg-[image:var(--gradient-card)] shadow-card">
                  {l.cover_url && <img src={l.cover_url} alt="" className="aspect-[4/3] w-full object-cover" />}
                  <div className="p-4">
                    <div className="text-xs text-muted-foreground uppercase tracking-wide">{l.property_type} · {l.listing_type}</div>
                    <div className="font-display font-semibold mt-1">{l.title}</div>
                    {l.price && <div className="text-sm mt-1">{l.currency} {Number(l.price).toLocaleString()}</div>}
                    {l.location && <div className="text-xs text-muted-foreground mt-1">{l.location}</div>}
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      </main>
    </div>
  );
}

function Field({
  label, value, onChange, placeholder, icon,
}: { label: string; value: string; onChange: (v: string) => void; placeholder?: string; icon?: React.ReactNode }) {
  return (
    <div>
      <label className="text-xs text-muted-foreground mb-1.5 flex items-center gap-1.5">{icon}{label}</label>
      <input
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        className="w-full h-10 px-3 rounded-xl glass text-sm outline-none focus:ring-2 focus:ring-primary/40"
      />
    </div>
  );
}
