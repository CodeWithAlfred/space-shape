import { createFileRoute, Link } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { Globe, Lock, Share2 } from "lucide-react";
import { toast } from "sonner";
import { TopNav } from "@/components/TopNav";
import { supabase } from "@/integrations/supabase/client";
import { getProperty } from "@/lib/properties";

export const Route = createFileRoute("/collection/$id")({
  head: () => ({ meta: [{ title: "Collection — SpaCfy" }] }),
  component: CollectionPage,
});

type Collection = { id: string; name: string; description: string | null; is_public: boolean; owner_id: string };

function CollectionPage() {
  const { id } = Route.useParams();
  const [col, setCol] = useState<Collection | null>(null);
  const [listingIds, setListingIds] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      const [{ data: c }, { data: items }] = await Promise.all([
        supabase.from("collections").select("*").eq("id", id).maybeSingle(),
        supabase.from("saved_listings").select("listing_id").eq("collection_id", id),
      ]);
      setCol((c as Collection) ?? null);
      setListingIds(((items ?? []) as { listing_id: string }[]).map((s) => s.listing_id));
      setLoading(false);
    })();
  }, [id]);

  function share() {
    navigator.clipboard.writeText(window.location.href);
    toast.success("Link copied");
  }

  if (loading) return (
    <div className="min-h-screen"><TopNav /><div className="px-6 py-10 text-muted-foreground">Loading…</div></div>
  );
  if (!col) return (
    <div className="min-h-screen"><TopNav /><div className="px-6 py-10 text-muted-foreground">Collection not found.</div></div>
  );

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="px-6 py-8 max-w-6xl mx-auto">
        <div className="flex items-end justify-between mb-6">
          <div>
            <div className="text-xs uppercase tracking-widest text-muted-foreground flex items-center gap-1">
              {col.is_public ? <Globe className="size-3" /> : <Lock className="size-3" />}
              {col.is_public ? "Public collection" : "Private collection"}
            </div>
            <h1 className="mt-1 text-3xl md:text-4xl font-display font-semibold">{col.name}</h1>
            {col.description && <p className="text-sm text-muted-foreground mt-1">{col.description}</p>}
          </div>
          {col.is_public && (
            <button onClick={share} className="inline-flex items-center gap-2 px-4 h-10 rounded-full glass text-sm">
              <Share2 className="size-4" /> Share
            </button>
          )}
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-4">
          {listingIds.map((lid) => {
            const p = getProperty(lid);
            if (!p) return null;
            return (
              <Link key={lid} to="/property/$id" params={{ id: p.id }} className="rounded-2xl border border-border/60 overflow-hidden bg-[image:var(--gradient-card)] group">
                <img src={p.image} alt={p.title} className="aspect-[4/3] w-full object-cover group-hover:scale-105 transition" />
                <div className="p-3">
                  <div className="font-medium text-sm">{p.title}</div>
                  <div className="text-xs text-muted-foreground">{p.location}</div>
                  <div className="text-xs mt-1">{p.price}</div>
                </div>
              </Link>
            );
          })}
          {listingIds.length === 0 && (
            <div className="col-span-full rounded-2xl border border-dashed border-border p-8 text-sm text-muted-foreground text-center">
              No properties in this collection yet.
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
