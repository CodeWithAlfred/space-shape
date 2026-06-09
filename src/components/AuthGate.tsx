import { useEffect } from "react";
import { useNavigate, useRouterState } from "@tanstack/react-router";
import { useAuth } from "@/hooks/use-auth";
import { supabase } from "@/integrations/supabase/client";

// Public-only paths (never gated)
const PUBLIC = ["/", "/auth", "/onboarding"];

export function AuthGate() {
  const { user, loading } = useAuth();
  const navigate = useNavigate();
  const pathname = useRouterState({ select: (s) => s.location.pathname });

  useEffect(() => {
    if (loading || !user) return;
    let cancelled = false;
    (async () => {
      const { data } = await supabase
        .from("profiles")
        .select("onboarded_at")
        .eq("id", user.id)
        .maybeSingle();
      if (cancelled) return;
      const onboarded = !!data?.onboarded_at;
      if (!onboarded && pathname !== "/onboarding") {
        navigate({ to: "/onboarding" });
      }
    })();
    return () => { cancelled = true; };
  }, [user, loading, pathname, navigate]);

  return null;
}

export { PUBLIC };
