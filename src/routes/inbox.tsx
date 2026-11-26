import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useEffect, useMemo, useState } from "react";
import { Inbox as InboxIcon, MessageSquare } from "lucide-react";
import { TopNav } from "@/components/TopNav";
import { useAuth } from "@/hooks/use-auth";
import { supabase } from "@/integrations/supabase/client";
import { StatePanel } from "@/components/StatePanel";
import { Button } from "@/components/ui/button";

export const Route = createFileRoute("/inbox")({
  head: () => ({
    meta: [
      { title: "Property Messages · SpaCfy" },
      { name: "description", content: "Manage your property conversations with agents and other SpaCfy members." },
      { property: "og:title", content: "Property Messages · SpaCfy" },
      { property: "og:description", content: "Your real-estate conversations on SpaCfy." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: InboxPage,
});

type Msg = {
  id: string; sender_id: string; recipient_id: string; body: string;
  created_at: string; read_at: string | null;
};
type Profile = { id: string; full_name: string | null; avatar_url: string | null };

function InboxPage() {
  const { user, loading } = useAuth();
  const navigate = useNavigate();
  const [messages, setMessages] = useState<Msg[]>([]);
  const [profiles, setProfiles] = useState<Record<string, Profile>>({});

  useEffect(() => { if (!loading && !user) navigate({ to: "/auth" }); }, [loading, user, navigate]);

  async function load() {
    if (!user) return;
    const { data } = await supabase
      .from("direct_messages").select("*")
      .or(`sender_id.eq.${user.id},recipient_id.eq.${user.id}`)
      .order("created_at", { ascending: false });
    const msgs = (data as Msg[]) ?? [];
    setMessages(msgs);
    const ids = Array.from(new Set(msgs.flatMap((m) => [m.sender_id, m.recipient_id]).filter((i) => i !== user.id)));
    if (ids.length) {
      const { data: ps } = await supabase.from("public_profiles").select("id, full_name, avatar_url").in("id", ids);
      const map: Record<string, Profile> = {};
      (ps as Profile[] ?? []).forEach((p) => { map[p.id] = p; });
      setProfiles(map);
    }
  }
  useEffect(() => { load(); }, [user]);

  useEffect(() => {
    if (!user) return;
    const ch = supabase.channel("inbox")
      .on("postgres_changes", { event: "*", schema: "public", table: "direct_messages" }, load)
      .subscribe();
    return () => { supabase.removeChannel(ch); };
  }, [user]);

  const threads = useMemo(() => {
    if (!user) return [];
    const map = new Map<string, Msg>();
    messages.forEach((m) => {
      const other = m.sender_id === user.id ? m.recipient_id : m.sender_id;
      if (!map.has(other)) map.set(other, m);
    });
    return Array.from(map.entries()); // [otherId, lastMsg]
  }, [messages, user]);

  if (!user) return null;

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="px-6 py-8 max-w-3xl mx-auto">
        <div className="flex items-center gap-2 text-xs uppercase tracking-widest text-muted-foreground">
          <InboxIcon className="size-3 text-primary" /> Messages
        </div>
        <h1 className="mt-1 text-3xl md:text-4xl font-display font-semibold">Inbox</h1>
        <p className="text-sm text-muted-foreground mt-1">Direct conversations with agents and other members.</p>

        <div className="mt-6 rounded-lg border border-border/60 bg-[image:var(--gradient-card)] divide-y divide-border/40">
          {threads.length === 0 && (
            <StatePanel
              className="border-0 shadow-none"
              icon={MessageSquare}
              title="Your inbox is ready"
              description="Contact an agent from any property page and your conversation will appear here."
              actions={<Button asChild><Link to="/fyp">Browse properties</Link></Button>}
            />
          )}
          {threads.map(([otherId, last]) => {
            const p = profiles[otherId];
            const unread = last.recipient_id === user.id && !last.read_at;
            return (
              <Link
                key={otherId}
                to="/inbox/$userId"
                params={{ userId: otherId }}
                className="flex items-center gap-3 p-4 hover:bg-secondary transition"
              >
                <div className="size-11 rounded-full bg-[image:var(--gradient-indigo)] grid place-items-center text-primary-foreground font-semibold overflow-hidden">
                  {p?.avatar_url ? <img src={p.avatar_url} alt="" className="size-full object-cover" /> :
                    (p?.full_name?.[0] ?? "?").toUpperCase()}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between">
                    <span className="font-medium truncate">{p?.full_name ?? "Member"}</span>
                    <span className="text-xs text-muted-foreground">{new Date(last.created_at).toLocaleDateString()}</span>
                  </div>
                  <div className="text-sm text-muted-foreground truncate">{last.body}</div>
                </div>
                {unread && <span className="size-2 rounded-full bg-primary" />}
              </Link>
            );
          })}
        </div>
      </main>
    </div>
  );
}
