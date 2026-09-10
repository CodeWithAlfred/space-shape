import { useEffect, useState } from "react";
import { Bookmark, BookmarkCheck, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { useNavigate } from "@tanstack/react-router";
import { useAuth } from "@/hooks/use-auth";
import { supabase } from "@/integrations/supabase/client";

export function SaveButton({ listingId, compact = false }: { listingId: string; compact?: boolean }) {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [saved, setSaved] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!user) return setSaved(false);
    supabase
      .from("saved_listings")
      .select("id")
      .eq("user_id", user.id)
      .eq("listing_id", listingId)
      .is("collection_id", null)
      .maybeSingle()
      .then(({ data }) => setSaved(!!data));
  }, [user, listingId]);

  async function toggle(e: React.MouseEvent) {
    e.preventDefault();
    e.stopPropagation();
    if (!user) {
      toast.message("Sign in to save listings");
      navigate({ to: "/auth" });
      return;
    }
    setLoading(true);
    if (saved) {
      await supabase.from("saved_listings").delete()
        .eq("user_id", user.id).eq("listing_id", listingId).is("collection_id", null);
      setSaved(false);
      toast.success("Removed from saves");
    } else {
      const { error } = await supabase.from("saved_listings").insert({
        user_id: user.id, listing_id: listingId,
      });
      if (error) toast.error(error.message);
      else { setSaved(true); toast.success("Saved"); }
    }
    setLoading(false);
  }

  if (compact) {
    return (
      <button
        onClick={toggle}
        className="size-8 grid place-items-center rounded-full glass hover:bg-primary/20 transition"
        aria-label={saved ? "Unsave" : "Save"}
      >
        {loading ? <Loader2 className="size-4 animate-spin" /> :
          saved ? <BookmarkCheck className="size-4 text-primary" /> : <Bookmark className="size-4" />}
      </button>
    );
  }

  return (
    <button
      onClick={toggle}
      className="inline-flex items-center gap-2 h-10 px-4 rounded-full glass hover:bg-secondary transition text-sm"
    >
      {loading ? <Loader2 className="size-4 animate-spin" /> :
        saved ? <BookmarkCheck className="size-4 text-primary" /> : <Bookmark className="size-4" />}
      {saved ? "Saved" : "Save"}
    </button>
  );
}
