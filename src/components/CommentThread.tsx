import { useCallback, useEffect, useState, type ReactNode } from "react";
import { toast } from "sonner";
import { Link } from "@tanstack/react-router";
import { CornerDownRight, MessageCircle, Pencil, Send, Trash2, X } from "lucide-react";
import { useAuth } from "@/hooks/use-auth";
import { supabase } from "@/integrations/supabase/client";
import { Button } from "@/components/ui/button";

type CommentNode = {
  id: string;
  listing_id: string;
  author_id: string;
  body: string;
  created_at: string;
  parent_id: string | null;
  author: { full_name: string | null; avatar_url: string | null } | null;
  children: CommentNode[];
};

export function CommentThread({ listingId }: { listingId: string }) {
  const { user } = useAuth();
  const [comments, setComments] = useState<CommentNode[]>([]);
  const [body, setBody] = useState("");
  const [replyingTo, setReplyingTo] = useState<string | null>(null);
  const [replyBody, setReplyBody] = useState("");
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editBody, setEditBody] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const load = useCallback(async () => {
    const { data, error } = await supabase
      .from("public_listing_comments")
      .select("id, listing_id, author_id, body, created_at, parent_id")
      .eq("listing_id", listingId)
      .order("created_at", { ascending: true });

    if (error) {
      toast.error("Comments couldn't be loaded.");
      return;
    }

    const rows = (data ?? []).flatMap((row) => {
      if (
        typeof row.id !== "string" ||
        typeof row.listing_id !== "string" ||
        typeof row.author_id !== "string" ||
        typeof row.body !== "string" ||
        typeof row.created_at !== "string"
      ) {
        return [];
      }

      return [{
        id: row.id,
        listing_id: row.listing_id,
        author_id: row.author_id,
        body: row.body,
        created_at: row.created_at,
        parent_id: row.parent_id ?? null,
      }];
    });

    const authorIds = Array.from(new Set(rows.map((row) => row.author_id)));
    const authors = new Map<string, { full_name: string | null; avatar_url: string | null }>();

    if (authorIds.length > 0) {
      const { data: profiles } = await supabase
        .from("public_profiles")
        .select("id, full_name, avatar_url")
        .in("id", authorIds);

      for (const profile of profiles ?? []) {
        if (typeof profile.id === "string") {
          authors.set(profile.id, {
            full_name: profile.full_name,
            avatar_url: profile.avatar_url,
          });
        }
      }
    }

    const nodes: CommentNode[] = rows.map((row) => ({
      ...row,
      author: authors.get(row.author_id) ?? null,
      children: [],
    }));
    const nodesById = new Map(nodes.map((node) => [node.id, node]));
    const roots: CommentNode[] = [];

    for (const node of nodes) {
      const parent = node.parent_id ? nodesById.get(node.parent_id) : undefined;
      if (parent && parent.id !== node.id) parent.children.push(node);
      else roots.push(node);
    }

    setComments(roots);
  }, [listingId]);

  useEffect(() => {
    void load();
  }, [load]);

  async function submitComment(parentId: string | null, text: string) {
    if (!user) return toast.message("Sign in to comment");
    const trimmed = text.trim();
    if (!trimmed) return;

    setSubmitting(true);
    const { error } = await supabase.from("listing_comments").insert({
      listing_id: listingId,
      author_id: user.id,
      body: trimmed,
      parent_id: parentId,
    });
    setSubmitting(false);

    if (error) return toast.error(error.message);
    if (parentId) {
      setReplyBody("");
      setReplyingTo(null);
    } else {
      setBody("");
    }
    await load();
  }

  async function saveEdit(comment: CommentNode) {
    if (!user) return;
    const trimmed = editBody.trim();
    if (!trimmed) return toast.message("A comment can't be empty.");

    setSubmitting(true);
    const { data, error } = await supabase
      .from("listing_comments")
      .update({ body: trimmed, updated_at: new Date().toISOString() })
      .eq("id", comment.id)
      .eq("author_id", user.id)
      .select("id")
      .maybeSingle();
    setSubmitting(false);

    if (error) return toast.error(error.message);
    if (!data) return toast.error("You can only edit your own comments.");

    setEditingId(null);
    setEditBody("");
    toast.success("Comment updated.");
    await load();
  }

  async function deleteComment(comment: CommentNode) {
    if (!user || !window.confirm("Delete this comment and keep its replies?")) return;

    setSubmitting(true);
    const { data, error } = await supabase
      .from("listing_comments")
      .delete()
      .eq("id", comment.id)
      .eq("author_id", user.id)
      .select("id")
      .maybeSingle();
    setSubmitting(false);

    if (error) return toast.error(error.message);
    if (!data) return toast.error("You can only delete your own comments.");

    toast.success("Comment deleted.");
    await load();
  }

  function renderComment(comment: CommentNode, depth = 0): ReactNode {
    const isAuthor = user?.id === comment.author_id;

    return (
      <div key={comment.id} className={depth > 0 ? "ml-3 border-l border-border pl-3 sm:ml-5" : ""}>
        <div className="flex gap-3">
          <div className="size-9 shrink-0 rounded-full bg-primary/10 grid place-items-center text-sm font-semibold text-primary overflow-hidden">
            {comment.author?.avatar_url ? (
              <img src={comment.author.avatar_url} alt="" className="size-full object-cover" />
            ) : (
              (comment.author?.full_name?.[0] ?? "?").toUpperCase()
            )}
          </div>
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
              <span className="text-sm font-medium">{comment.author?.full_name ?? "Member"}</span>
              <span className="text-xs text-muted-foreground">
                {new Date(comment.created_at).toLocaleDateString()}
              </span>
            </div>

            {editingId === comment.id ? (
              <div className="mt-2 space-y-2">
                <textarea
                  aria-label="Edit comment"
                  value={editBody}
                  onChange={(event) => setEditBody(event.target.value)}
                  rows={3}
                  className="w-full resize-y rounded-md border border-input bg-background px-3 py-2 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
                />
                <div className="flex gap-2">
                  <Button size="sm" disabled={submitting || !editBody.trim()} onClick={() => void saveEdit(comment)}>
                    Save changes
                  </Button>
                  <Button
                    size="sm"
                    variant="ghost"
                    disabled={submitting}
                    onClick={() => { setEditingId(null); setEditBody(""); }}
                  >
                    <X aria-hidden="true" /> Cancel
                  </Button>
                </div>
              </div>
            ) : (
              <p className="mt-0.5 whitespace-pre-wrap break-words text-sm">{comment.body}</p>
            )}

            {user && editingId !== comment.id && (
              <div className="mt-1 flex flex-wrap items-center gap-1">
                <Button
                  size="sm"
                  variant="ghost"
                  className="h-7 px-2 text-xs"
                  onClick={() => { setReplyingTo(comment.id); setReplyBody(""); }}
                >
                  <CornerDownRight aria-hidden="true" /> Reply
                </Button>
                {isAuthor && (
                  <>
                    <Button
                      size="sm"
                      variant="ghost"
                      className="h-7 px-2 text-xs"
                      aria-label="Edit your comment"
                      onClick={() => { setEditingId(comment.id); setEditBody(comment.body); }}
                    >
                      <Pencil aria-hidden="true" /> Edit
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      className="h-7 px-2 text-xs text-destructive hover:text-destructive"
                      aria-label="Delete your comment"
                      disabled={submitting}
                      onClick={() => void deleteComment(comment)}
                    >
                      <Trash2 aria-hidden="true" /> Delete
                    </Button>
                  </>
                )}
              </div>
            )}

            {user && replyingTo === comment.id && (
              <div className="mt-2 flex items-end gap-2">
                <textarea
                  aria-label={`Reply to ${comment.author?.full_name ?? "comment"}`}
                  value={replyBody}
                  onChange={(event) => setReplyBody(event.target.value)}
                  rows={2}
                  placeholder="Write a reply…"
                  className="min-w-0 flex-1 resize-y rounded-md border border-input bg-background px-3 py-2 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
                />
                <Button
                  size="icon"
                  aria-label="Send reply"
                  disabled={submitting || !replyBody.trim()}
                  onClick={() => void submitComment(comment.id, replyBody)}
                >
                  <Send aria-hidden="true" />
                </Button>
                <Button
                  size="icon"
                  variant="ghost"
                  aria-label="Cancel reply"
                  disabled={submitting}
                  onClick={() => { setReplyingTo(null); setReplyBody(""); }}
                >
                  <X aria-hidden="true" />
                </Button>
              </div>
            )}
          </div>
        </div>
        {comment.children.length > 0 && (
          <div className="mt-3 space-y-3">
            {comment.children.map((child) => renderComment(child, Math.min(depth + 1, 4)))}
          </div>
        )}
      </div>
    );
  }

  const commentCount = countComments(comments);

  return (
    <section className="rounded-lg border border-border/60 bg-[image:var(--gradient-card)] p-4 sm:p-5">
      <div className="mb-4 flex items-center gap-2">
        <MessageCircle className="size-4 text-primary" aria-hidden="true" />
        <h3 className="font-display font-semibold">Comments ({commentCount})</h3>
      </div>

      {user ? (
        <div className="mb-5 flex items-end gap-2">
          <textarea
            aria-label="Write a comment"
            value={body}
            onChange={(event) => setBody(event.target.value)}
            placeholder="Ask a question or share your take…"
            rows={2}
            className="min-w-0 flex-1 resize-y rounded-md border border-input bg-background px-3 py-2 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
          />
          <Button
            size="icon"
            aria-label="Post comment"
            disabled={submitting || !body.trim()}
            onClick={() => void submitComment(null, body)}
          >
            <Send aria-hidden="true" />
          </Button>
        </div>
      ) : (
        <Link to="/auth" className="mb-5 block text-sm text-primary hover:underline">
          Sign in to comment →
        </Link>
      )}

      <div className="space-y-4">
        {comments.length === 0 ? (
          <div className="py-6 text-center">
            <p className="text-sm font-medium">No questions yet</p>
            <p className="mt-1 text-sm text-muted-foreground">
              Start the conversation by asking about this property.
            </p>
          </div>
        ) : (
          comments.map((comment) => renderComment(comment))
        )}
      </div>
    </section>
  );
}

function countComments(comments: CommentNode[]): number {
  return comments.reduce((total, comment) => total + 1 + countComments(comment.children), 0);
}