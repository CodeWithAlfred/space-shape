import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Building2, Check, Coins, Home, KeyRound, Sparkles, Users } from "lucide-react";
import { TopNav } from "@/components/TopNav";
import { useAuth } from "@/hooks/use-auth";
import { supabase } from "@/integrations/supabase/client";
import { marketAreas } from "@/lib/properties";
import { Button } from "@/components/ui/button";
import { GoogleMapEmbed } from "@/components/GoogleMapEmbed";

export const Route = createFileRoute("/onboarding")({
  head: () => ({
    meta: [
      { title: "Set Your Nairobi Property Interests · SpaCfy" },
      { name: "description", content: "Choose your property interests and Nairobi neighborhoods to personalize your SpaCfy feed." },
      { property: "og:title", content: "Set Your Nairobi Property Interests · SpaCfy" },
      { property: "og:description", content: "Personalize your property feed with Nairobi neighborhoods and property types." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Onboarding,
});

const ROLES = [
  { id: "buyer", label: "Buyer", desc: "Looking to purchase property", icon: Home },
  { id: "renter", label: "Renter", desc: "Searching for a rental", icon: KeyRound },
  { id: "investor", label: "Investor", desc: "Yield, ROI, portfolio", icon: Coins },
  { id: "agent", label: "Agent / Agency", desc: "I list & sell properties", icon: Building2 },
  { id: "peer", label: "Industry peer", desc: "Architect, advisor, other", icon: Users },
] as const;

const INTERESTS = [
  "Apartments", "Villas", "Penthouses", "Townhouses", "Lofts", "Studios",
  "Office space", "Retail", "Warehouses", "Mixed-Use", "Land",
  "Investment / ROI", "Family homes", "Near schools", "Green / sustainable",
  "Urban core", "Luxury", "Off-plan",
];

function Onboarding() {
  const { user, loading } = useAuth();
  const navigate = useNavigate();
  const [step, setStep] = useState<1 | 2>(1);
  const [role, setRole] = useState<string>("");
  const [interests, setInterests] = useState<string[]>([]);
  const [previewArea, setPreviewArea] = useState("Nairobi");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!loading && !user) navigate({ to: "/auth" });
  }, [loading, user, navigate]);

  function toggle(tag: string) {
    setInterests((p) => p.includes(tag) ? p.filter((t) => t !== tag) : [...p, tag]);
  }

  async function finish() {
    if (!user) return;
    if (!role) return toast.error("Pick a role to continue");
    if (interests.length < 1) return toast.error("Pick at least one interest");
    setSaving(true);
    const { error } = await supabase.from("profiles").upsert({
      id: user.id,
      role,
      interests,
      onboarded_at: new Date().toISOString(),
    });
    setSaving(false);
    if (error) return toast.error(error.message);
    toast.success("Welcome to SpaCfy");
    navigate({ to: "/fyp" });
  }

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="px-6 py-10 max-w-3xl mx-auto">
        <div className="flex items-center gap-2 text-xs uppercase tracking-widest text-muted-foreground">
          <Sparkles className="size-3 text-primary" /> Step {step} of 2
        </div>
        <h1 className="mt-2 text-3xl md:text-4xl font-display font-semibold">
          {step === 1 ? "What brings you to SpaCfy?" : "What are you into?"}
        </h1>
        <p className="text-muted-foreground mt-2">
          {step === 1 ? "Pick the role that fits — we'll tune the feed around it." : "Choose property types and Nairobi neighborhoods for your Home feed."}
        </p>

        {step === 1 && (
          <section className="mt-8 grid sm:grid-cols-2 gap-3">
            {ROLES.map((r) => {
              const Icon = r.icon;
              const active = role === r.id;
              return (
                <button
                  key={r.id}
                  onClick={() => setRole(r.id)}
                  className={`text-left rounded-2xl p-5 border transition ${
                    active
                      ? "border-primary bg-primary/10 shadow-glow"
                      : "border-border/60 bg-[image:var(--gradient-card)] hover:border-primary/50"
                  }`}
                >
                  <div className="flex items-center gap-3">
                    <span className="size-10 rounded-xl bg-[image:var(--gradient-indigo)] grid place-items-center text-primary-foreground">
                      <Icon className="size-5" />
                    </span>
                    <div>
                      <div className="font-display font-semibold">{r.label}</div>
                      <div className="text-xs text-muted-foreground">{r.desc}</div>
                    </div>
                    {active && <Check className="ml-auto size-5 text-primary" />}
                  </div>
                </button>
              );
            })}
          </section>
        )}

        {step === 2 && (
          <section className="mt-8">
            <div className="flex flex-wrap gap-2">
              {INTERESTS.map((tag) => {
                const active = interests.includes(tag);
                return (
                  <button
                    key={tag}
                    onClick={() => toggle(tag)}
                    className={`px-3.5 h-9 rounded-full text-sm border transition ${
                      active
                        ? "bg-[image:var(--gradient-indigo)] text-primary-foreground border-transparent shadow-glow"
                        : "border-border text-muted-foreground hover:text-foreground hover:bg-secondary"
                    }`}
                  >
                    {tag}
                  </button>
                );
              })}
            </div>
            <div className="mt-7">
              <h2 className="font-display text-lg font-semibold">Nairobi neighborhoods</h2>
              <p className="mt-1 mb-3 text-sm text-muted-foreground">Choose the areas you want to explore.</p>
              <div className="flex flex-wrap gap-2">
                {marketAreas.map((area) => {
                  const active = interests.includes(area);
                  return (
                    <Button
                      key={area}
                      type="button"
                      size="sm"
                      variant={active ? "default" : "outline"}
                      className="rounded-full"
                      onClick={() => {
                        toggle(area);
                        setPreviewArea(area);
                      }}
                    >
                      {area}
                    </Button>
                  );
                })}
              </div>
              <p className="mt-4 mb-2 text-xs text-muted-foreground">Map preview · {previewArea}</p>
              <GoogleMapEmbed
                location={previewArea === "Nairobi" ? "Nairobi, Kenya" : `${previewArea}, Nairobi, Kenya`}
                title={`${previewArea} neighborhood map`}
                className="h-64"
              />
            </div>
            <p className="text-xs text-muted-foreground mt-3">{interests.length} selected</p>
          </section>
        )}

        <div className="mt-10 flex items-center justify-between">
          <button
            onClick={() => (step === 2 ? setStep(1) : navigate({ to: "/" }))}
            className="text-sm text-muted-foreground hover:text-foreground"
          >
            ← Back
          </button>
          {step === 1 ? (
            <button
              onClick={() => role ? setStep(2) : toast.error("Pick a role")}
              className="inline-flex items-center gap-2 px-5 h-11 rounded-full bg-[image:var(--gradient-indigo)] text-primary-foreground font-medium shadow-glow disabled:opacity-50"
            >
              Continue
            </button>
          ) : (
            <button
              onClick={finish}
              disabled={saving}
              className="inline-flex items-center gap-2 px-5 h-11 rounded-full bg-[image:var(--gradient-indigo)] text-primary-foreground font-medium shadow-glow disabled:opacity-50"
            >
              {saving ? "Setting up…" : "Enter SpaCfy"}
            </button>
          )}
        </div>
      </main>
    </div>
  );
}
