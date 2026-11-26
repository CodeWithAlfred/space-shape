import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Link } from "@tanstack/react-router";
import { MessageCircle, Send } from "lucide-react";
import { useAuth } from "@/hooks/use-auth";
import { supabase } from "@/integrations/supabase/client";
import { StatePanel } from "@/components/StatePanel";

type Comment = {
  id: string;
  author_id: string;
  body: string;
  created_at: string;
  author?: { full_name: string | null; avatar_url: string | null };
};

export function CommentThread({ listingId }: { listingId: string }) {
  const { user } = useAuth();
  const [comments, setComments] = useState<Comment[]>([]);
  const [body, setBody] = useState("");
  const [posting, setPosting] = useState(false);

  async function load() {
    const { data } = await supabase
      .from("public_listing_comments")
      .select("id, author_id, body, created_at")
      .eq("listing_id", listingId)
      .order("created_at", { ascending: false })
      .limit(50);
    const rows = (data as Comment[]) ?? [];
    const ids = Array.from(new Set(rows.map((r) => r.author_id)));
    if (ids.length) {
      const { data: profs } = await supabase.from("public_profiles")
        .select("id, full_name, avatar_url").in("id", ids);
      const map = new Map((profs ?? []).map((p: any) => [p.id, p]));
      rows.forEach((r) => { r.author = map.get(r.author_id) as any; });
    }
    setComments(rows);
  }

  useEffect(() => { load(); }, [listingId]);

  async function post() {
    if (!user) return toast.message("Sign in to comment");
    if (!body.trim()) return;
    setPosting(true);
    const { error } = await supabase.from("listing_comments").insert({
      listing_id: listingId, author_id: user.id, body: body.trim(),
    });
    setPosting(false);
    if (error) return toast.error(error.message);
    setBody("");
    load();
  }

  return (
    <section className="rounded-2xl border border-border/60 bg-[image:var(--gradient-card)] p-5">
      <div className="flex items-center gap-2 mb-4">
        <MessageCircle className="size-4 text-primary" />
        <h3 className="font-display font-semibold">Comments ({comments.length})</h3>
      </div>

      {user ? (
        <div className="flex gap-2 mb-5">
          <textarea
            value={body}
            onChange={(e) => setBody(e.target.value)}
            placeholder="Ask a question or share your take…"
            rows={2}
            className="flex-1 px-3 py-2 rounded-xl glass text-sm outline-none focus:ring-2 focus:ring-primary/40 resize-none"
          />
          <button
            onClick={post}
            disabled={posting || !body.trim()}
            className="self-end size-10 grid place-items-center rounded-full bg-[image:var(--gradient-indigo)] text-primary-foreground shadow-glow disabled:opacity-50"
          >
            <Send className="size-4" />
          </button>
        </div>
      ) : (
        <Link to="/auth" className="block mb-5 text-sm text-primary hover:underline">
          Sign in to comment →
        </Link>
      )}

      <div className="space-y-4">
        {comments.length === 0 && (
          <StatePanel
            compact
            icon={MessageCircle}
            title="No questions yet"
            description="Start the conversation by asking about this property."
          />
        )}
        {comments.map((c) => (
          <div key={c.id} className="flex gap-3">
            <div className="size-9 shrink-0 rounded-full bg-[image:var(--gradient-indigo)] grid place-items-center text-sm font-semibold text-primary-foreground overflow-hidden">
              {c.author?.avatar_url
                ? <img src={c.author.avatar_url} alt="" className="size-full object-cover" />
                : (c.author?.full_name?.[0] ?? "?").toUpperCase()}
            </div>
            <div className="flex-1">
              <div className="flex items-center gap-2">
                <span className="text-sm font-medium">{c.author?.full_name ?? "Member"}</span>
                <span className="text-xs text-muted-foreground">{new Date(c.created_at).toLocaleDateString()}</span>
              </div>
              <p className="text-sm mt-0.5 whitespace-pre-wrap">{c.body}</p>
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
