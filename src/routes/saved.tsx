import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { Bookmark, FolderPlus, Globe, Lock, Plus } from "lucide-react";
import { toast } from "sonner";
import { TopNav } from "@/components/TopNav";
import { useAuth } from "@/hooks/use-auth";
import { supabase } from "@/integrations/supabase/client";
import { getProperty } from "@/lib/properties";
import { StatePanel } from "@/components/StatePanel";
import { Button } from "@/components/ui/button";

export const Route = createFileRoute("/saved")({
  head: () => ({
    meta: [
      { title: "Saved Nairobi Properties · SpaCfy" },
      { name: "description", content: "Organize the Nairobi properties you have saved into collections." },
      { property: "og:title", content: "Saved Nairobi Properties · SpaCfy" },
      { property: "og:description", content: "Your saved property ideas and collections on SpaCfy." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: SavedPage,
});

type Collection = { id: string; name: string; slug: string; is_public: boolean; description: string | null };
type Save = { id: string; listing_id: string; collection_id: string | null; created_at: string };

function SavedPage() {
  const { user, loading: authLoading } = useAuth();
  const navigate = useNavigate();
  const [collections, setCollections] = useState<Collection[]>([]);
  const [saves, setSaves] = useState<Save[]>([]);
  const [creating, setCreating] = useState(false);
  const [newName, setNewName] = useState("");
  const [newPublic, setNewPublic] = useState(false);

  useEffect(() => {
    if (!authLoading && !user) navigate({ to: "/auth" });
  }, [authLoading, user, navigate]);

  async function load() {
    if (!user) return;
    const [{ data: c }, { data: s }] = await Promise.all([
      supabase.from("collections").select("*").eq("owner_id", user.id).order("created_at", { ascending: false }),
      supabase.from("saved_listings").select("*").eq("user_id", user.id).order("created_at", { ascending: false }),
    ]);
    setCollections((c as Collection[]) ?? []);
    setSaves((s as Save[]) ?? []);
  }
  useEffect(() => { load(); }, [user]);

  async function createCollection() {
    if (!user || !newName.trim()) return;
    const slug = newName.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/(^-|-$)/g, "");
    const { error } = await supabase.from("collections").insert({
      owner_id: user.id, name: newName.trim(), slug, is_public: newPublic,
    });
    if (error) return toast.error(error.message);
    setNewName(""); setNewPublic(false); setCreating(false);
    toast.success("Collection created");
    load();
  }

  async function moveSave(saveId: string, collectionId: string | null) {
    await supabase.from("saved_listings").update({ collection_id: collectionId }).eq("id", saveId);
    load();
  }

  const unfiled = saves.filter((s) => !s.collection_id);

  if (!user) return null;

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="px-6 py-8 max-w-6xl mx-auto">
        <div className="flex items-end justify-between mb-6">
          <div>
            <div className="flex items-center gap-2 text-xs uppercase tracking-widest text-muted-foreground">
              <Bookmark className="size-3 text-primary" /> Your library
            </div>
            <h1 className="mt-1 text-3xl md:text-4xl font-display font-semibold">Saved & Collections</h1>
            <p className="text-sm text-muted-foreground mt-1">Organize properties into boards. Share them with co-buyers or family.</p>
          </div>
          <button
            onClick={() => setCreating((v) => !v)}
            className="inline-flex items-center gap-2 px-4 h-10 rounded-full bg-[image:var(--gradient-indigo)] text-primary-foreground text-sm font-medium shadow-glow"
          >
            <FolderPlus className="size-4" /> New collection
          </button>
        </div>

        {creating && (
          <div className="rounded-2xl border border-border/60 p-4 mb-6 bg-[image:var(--gradient-card)] flex flex-wrap gap-3 items-center">
            <input
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              placeholder="Dream Homes, Rental Options, Investment Picks…"
              className="flex-1 min-w-[220px] h-10 px-3 rounded-xl glass text-sm outline-none focus:ring-2 focus:ring-primary/40"
            />
            <label className="text-sm inline-flex items-center gap-2">
              <input type="checkbox" checked={newPublic} onChange={(e) => setNewPublic(e.target.checked)} />
              Public (shareable link)
            </label>
            <button onClick={createCollection} className="px-4 h-10 rounded-full bg-primary text-primary-foreground text-sm inline-flex items-center gap-1">
              <Plus className="size-4" /> Create
            </button>
          </div>
        )}

        <section className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4 mb-10">
          {collections.map((c) => {
            const items = saves.filter((s) => s.collection_id === c.id);
            return (
              <Link
                key={c.id}
                to="/collection/$id"
                params={{ id: c.id }}
                className="rounded-2xl border border-border/60 p-5 bg-[image:var(--gradient-card)] hover:border-primary/60 transition group"
              >
                <div className="flex items-center gap-2 text-xs text-muted-foreground">
                  {c.is_public ? <Globe className="size-3" /> : <Lock className="size-3" />}
                  {c.is_public ? "Public" : "Private"}
                </div>
                <div className="font-display font-semibold text-lg mt-1">{c.name}</div>
                <div className="text-sm text-muted-foreground mt-1">{items.length} properties</div>
                <div className="mt-3 grid grid-cols-3 gap-1">
                  {items.slice(0, 3).map((s) => {
                    const p = getProperty(s.listing_id);
                    return (
                      <div key={s.id} className="aspect-square rounded-lg overflow-hidden bg-muted">
                        {p && <img src={p.image} alt="" className="size-full object-cover" />}
                      </div>
                    );
                  })}
                  {Array.from({ length: Math.max(0, 3 - items.length) }).map((_, i) => (
                    <div key={i} className="aspect-square rounded-lg bg-muted/30" />
                  ))}
                </div>
              </Link>
            );
          })}
          {collections.length === 0 && (
            <StatePanel
              compact
              className="col-span-full"
              icon={FolderPlus}
              title="Create your first collection"
              description="Group saved properties into boards for homes, rentals, or investment ideas."
              actions={<Button onClick={() => setCreating(true)}>New collection</Button>}
            />
          )}
        </section>

        <section>
          <h2 className="text-xl font-display font-semibold mb-4">Unfiled saves ({unfiled.length})</h2>
          {unfiled.length === 0 ? (
            <StatePanel
              compact
              icon={Bookmark}
              title="No unfiled properties"
              description="Save a property from the feed, and it will appear here until you add it to a collection."
              actions={<Button asChild variant="outline"><Link to="/fyp">Browse properties</Link></Button>}
            />
          ) : (
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-4">
              {unfiled.map((s) => {
                const p = getProperty(s.listing_id);
                if (!p) return null;
                return (
                  <div key={s.id} className="rounded-2xl border border-border/60 overflow-hidden bg-[image:var(--gradient-card)]">
                    <Link to="/property/$id" params={{ id: p.id }} className="block">
                      <img src={p.image} alt={p.title} className="aspect-[4/3] w-full object-cover" />
                    </Link>
                    <div className="p-3">
                      <div className="font-medium text-sm">{p.title}</div>
                      <div className="text-xs text-muted-foreground">{p.location}</div>
                      {collections.length > 0 && (
                        <select
                          defaultValue=""
                          onChange={(e) => moveSave(s.id, e.target.value || null)}
                          className="mt-2 w-full h-8 text-xs rounded-md glass px-2"
                        >
                          <option value="">Move to collection…</option>
                          {collections.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                        </select>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
