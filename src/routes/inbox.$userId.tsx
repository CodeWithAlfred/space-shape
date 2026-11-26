import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useEffect, useRef, useState } from "react";
import { ArrowLeft, Send } from "lucide-react";
import { toast } from "sonner";
import { TopNav } from "@/components/TopNav";
import { useAuth } from "@/hooks/use-auth";
import { supabase } from "@/integrations/supabase/client";
import { StatePanel } from "@/components/StatePanel";

export const Route = createFileRoute("/inbox/$userId")({
  head: () => ({
    meta: [
      { title: "Property Conversation · SpaCfy" },
      { name: "description", content: "Continue a private property conversation on SpaCfy." },
      { property: "og:title", content: "Property Conversation · SpaCfy" },
      { property: "og:description", content: "Private real-estate messages on SpaCfy." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: Thread,
});

type Msg = { id: string; sender_id: string; recipient_id: string; body: string; created_at: string };
type Profile = { id: string; full_name: string | null; avatar_url: string | null; headline: string | null };

function Thread() {
  const { userId: otherId } = Route.useParams();
  const { user, loading } = useAuth();
  const navigate = useNavigate();
  const [other, setOther] = useState<Profile | null>(null);
  const [messages, setMessages] = useState<Msg[]>([]);
  const [body, setBody] = useState("");
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => { if (!loading && !user) navigate({ to: "/auth" }); }, [loading, user, navigate]);

  async function load() {
    if (!user) return;
    const [{ data: p }, { data: m }] = await Promise.all([
      supabase.from("public_profiles").select("id, full_name, avatar_url, headline").eq("id", otherId).maybeSingle(),
      supabase.from("direct_messages").select("*")
        .or(`and(sender_id.eq.${user.id},recipient_id.eq.${otherId}),and(sender_id.eq.${otherId},recipient_id.eq.${user.id})`)
        .order("created_at", { ascending: true }),
    ]);
    setOther((p as Profile) ?? null);
    setMessages((m as Msg[]) ?? []);
    // mark received messages read
    await supabase.from("direct_messages").update({ read_at: new Date().toISOString() })
      .eq("sender_id", otherId).eq("recipient_id", user.id).is("read_at", null);
  }
  useEffect(() => { load(); }, [user, otherId]);

  useEffect(() => {
    if (!user) return;
    const ch = supabase.channel(`dm-${otherId}`)
      .on("postgres_changes", { event: "INSERT", schema: "public", table: "direct_messages" }, (payload) => {
        const m = payload.new as Msg;
        if ((m.sender_id === user.id && m.recipient_id === otherId) ||
            (m.sender_id === otherId && m.recipient_id === user.id)) {
          setMessages((prev) => prev.some((x) => x.id === m.id) ? prev : [...prev, m]);
        }
      })
      .subscribe();
    return () => { supabase.removeChannel(ch); };
  }, [user, otherId]);

  useEffect(() => { endRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages]);

  async function send() {
    if (!user || !body.trim()) return;
    const txt = body.trim();
    setBody("");
    const { error } = await supabase.from("direct_messages").insert({
      sender_id: user.id, recipient_id: otherId, body: txt,
    });
    if (error) { toast.error(error.message); setBody(txt); }
  }

  if (!user) return null;

  return (
    <div className="min-h-screen flex flex-col">
      <TopNav />
      <div className="px-6 py-4 border-b border-border/60 flex items-center gap-3">
        <Link to="/inbox" className="size-9 grid place-items-center rounded-full glass hover:bg-secondary">
          <ArrowLeft className="size-4" />
        </Link>
        <div className="size-10 rounded-full bg-[image:var(--gradient-indigo)] grid place-items-center text-primary-foreground font-semibold overflow-hidden">
          {other?.avatar_url ? <img src={other.avatar_url} alt="" className="size-full object-cover" /> :
            (other?.full_name?.[0] ?? "?").toUpperCase()}
        </div>
        <div>
          <div className="font-medium">{other?.full_name ?? "Member"}</div>
          {other?.headline && <div className="text-xs text-muted-foreground">{other.headline}</div>}
        </div>
      </div>

      <main className="flex-1 overflow-y-auto px-6 py-6 max-w-3xl w-full mx-auto space-y-3">
        {messages.length === 0 && (
          <StatePanel
            compact
            icon={Send}
            title="Start the conversation"
            description="Ask about availability, pricing, amenities, or arrange a viewing."
          />
        )}
        {messages.map((m) => {
          const mine = m.sender_id === user.id;
          return (
            <div key={m.id} className={`flex ${mine ? "justify-end" : "justify-start"}`}>
              <div className={`max-w-[70%] px-4 py-2 rounded-2xl text-sm ${
                mine ? "bg-[image:var(--gradient-indigo)] text-primary-foreground" : "glass"
              }`}>
                <div className="whitespace-pre-wrap">{m.body}</div>
                <div className={`text-[10px] mt-1 ${mine ? "text-primary-foreground/70" : "text-muted-foreground"}`}>
                  {new Date(m.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                </div>
              </div>
            </div>
          );
        })}
        <div ref={endRef} />
      </main>

      <div className="border-t border-border/60 px-6 py-4">
        <div className="max-w-3xl mx-auto flex gap-2">
          <textarea
            value={body}
            onChange={(e) => setBody(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }}
            placeholder="Write a message…"
            rows={1}
            className="flex-1 px-3 py-2 rounded-xl glass text-sm outline-none focus:ring-2 focus:ring-primary/40 resize-none"
          />
          <button
            onClick={send}
            disabled={!body.trim()}
            className="size-10 grid place-items-center rounded-full bg-[image:var(--gradient-indigo)] text-primary-foreground shadow-glow disabled:opacity-50"
          >
            <Send className="size-4" />
          </button>
        </div>
      </div>
    </div>
  );
}
