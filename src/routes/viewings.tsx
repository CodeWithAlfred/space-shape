import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { Calendar as CalendarIcon, MapPin, Video, Clock, X } from "lucide-react";
import { toast } from "sonner";
import { TopNav } from "@/components/TopNav";
import { useAuth } from "@/hooks/use-auth";
import { supabase } from "@/integrations/supabase/client";
import { getProperty } from "@/lib/properties";
import { StatePanel } from "@/components/StatePanel";
import { Button } from "@/components/ui/button";

export const Route = createFileRoute("/viewings")({
  head: () => ({
    meta: [
      { title: "Your Nairobi Property Tours · SpaCfy" },
      { name: "description", content: "Review and manage your upcoming property tours in Nairobi, Kenya." },
      { property: "og:title", content: "Your Nairobi Property Tours · SpaCfy" },
      { property: "og:description", content: "Keep track of property viewings in Nairobi." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: ViewingsPage,
});

type Viewing = {
  id: string;
  listing_id: string;
  scheduled_at: string;
  mode: string;
  notes: string | null;
  status: string;
};

function ViewingsPage() {
  const { user, loading } = useAuth();
  const navigate = useNavigate();
  const [items, setItems] = useState<Viewing[]>([]);

  useEffect(() => { if (!loading && !user) navigate({ to: "/auth" }); }, [loading, user, navigate]);

  async function load() {
    if (!user) return;
    const { data } = await supabase.from("viewings").select("*")
      .eq("requester_id", user.id).order("scheduled_at", { ascending: true });
    setItems((data as Viewing[]) ?? []);
  }
  useEffect(() => { load(); }, [user]);

  async function cancel(id: string) {
    const { error } = await supabase.from("viewings").delete().eq("id", id);
    if (error) return toast.error(error.message);
    toast.success("Tour cancelled");
    load();
  }

  if (!user) return null;

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="px-6 py-8 max-w-3xl mx-auto">
        <div className="flex items-center gap-2 text-xs uppercase tracking-widest text-muted-foreground">
          <CalendarIcon className="size-3 text-primary" /> Tours
        </div>
        <h1 className="mt-1 text-3xl md:text-4xl font-display font-semibold">Your viewings</h1>
        <p className="text-sm text-muted-foreground mt-1">Upcoming property tours you've requested.</p>

        <div className="mt-6 space-y-3">
          {items.length === 0 && (
            <StatePanel
              icon={CalendarIcon}
              title="No viewings scheduled"
              description="When a property catches your eye, schedule an in-person or video tour from its page."
              actions={<Button asChild><Link to="/fyp">Find a property</Link></Button>}
            />
          )}
          {items.map((v) => {
            const p = getProperty(v.listing_id);
            const when = new Date(v.scheduled_at);
            const past = when.getTime() < Date.now();
            return (
              <div key={v.id} className="rounded-2xl border border-border/60 bg-[image:var(--gradient-card)] p-4 flex gap-4 items-center">
                {p && (
                  <Link to="/property/$id" params={{ id: p.id }} className="shrink-0">
                    <img src={p.image} alt="" className="size-20 rounded-xl object-cover" />
                  </Link>
                )}
                <div className="flex-1 min-w-0">
                  <Link to="/property/$id" params={{ id: v.listing_id }} className="font-display font-semibold hover:text-primary">
                    {p?.title ?? "Listing"}
                  </Link>
                  {p && <div className="text-xs text-muted-foreground">{p.location}</div>}
                  <div className="mt-1 flex flex-wrap items-center gap-3 text-xs text-muted-foreground">
                    <span className="inline-flex items-center gap-1"><Clock className="size-3" /> {when.toLocaleString()}</span>
                    <span className="inline-flex items-center gap-1">
                      {v.mode === "video" ? <Video className="size-3" /> : <MapPin className="size-3" />}
                      {v.mode === "video" ? "Video tour" : "In-person"}
                    </span>
                    <span className={`px-2 py-0.5 rounded-full ${past ? "bg-muted" : "bg-primary/10 text-primary"}`}>
                      {past ? "Completed" : v.status}
                    </span>
                  </div>
                  {v.notes && <p className="text-xs text-muted-foreground mt-1 line-clamp-1">{v.notes}</p>}
                </div>
                {!past && (
                  <button onClick={() => cancel(v.id)} className="size-9 grid place-items-center rounded-full glass hover:bg-secondary" title="Cancel">
                    <X className="size-4" />
                  </button>
                )}
              </div>
            );
          })}
        </div>
      </main>
    </div>
  );
}
