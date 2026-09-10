import { useEffect, useState } from "react";
import { UserPlus, UserCheck, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { useNavigate } from "@tanstack/react-router";
import { useAuth } from "@/hooks/use-auth";
import { supabase } from "@/integrations/supabase/client";

export function FollowButton({ followeeId }: { followeeId: string }) {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [following, setFollowing] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!user || user.id === followeeId) return;
    supabase.from("follows").select("follower_id")
      .eq("follower_id", user.id).eq("followee_id", followeeId).maybeSingle()
      .then(({ data }) => setFollowing(!!data));
  }, [user, followeeId]);

  if (user?.id === followeeId) return null;

  async function toggle() {
    if (!user) { navigate({ to: "/auth" }); return; }
    setLoading(true);
    if (following) {
      await supabase.from("follows").delete()
        .eq("follower_id", user.id).eq("followee_id", followeeId);
      setFollowing(false);
    } else {
      const { error } = await supabase.from("follows")
        .insert({ follower_id: user.id, followee_id: followeeId });
      if (error) toast.error(error.message);
      else setFollowing(true);
    }
    setLoading(false);
  }

  return (
    <button
      onClick={toggle}
      className={`inline-flex items-center gap-2 h-10 px-4 rounded-full text-sm font-medium transition ${
        following
          ? "glass hover:bg-secondary"
          : "bg-[image:var(--gradient-indigo)] text-primary-foreground shadow-glow"
      }`}
    >
      {loading ? <Loader2 className="size-4 animate-spin" /> :
        following ? <UserCheck className="size-4" /> : <UserPlus className="size-4" />}
      {following ? "Following" : "Follow"}
    </button>
  );
}
