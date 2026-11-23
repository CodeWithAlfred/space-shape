import { createFileRoute, useNavigate, Link } from "@tanstack/react-router";
import { useState } from "react";
import { Sparkles, Mail, Lock, Loader2, Building2, ArrowLeft } from "lucide-react";
import { supabase } from "@/integrations/supabase/client";
import { lovable } from "@/integrations/lovable/index";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { toast } from "sonner";

export const Route = createFileRoute("/auth")({
  component: AuthPage,
  head: () => ({
    meta: [
      { title: "Sign in to SpaCfy — Nairobi property network" },
      { name: "description", content: "Join SpaCfy to explore Nairobi properties, contact local agencies, and connect with the real estate community." },
      { property: "og:title", content: "Sign in to SpaCfy — Nairobi property network" },
      { property: "og:description", content: "Explore Nairobi properties and connect with local agencies on SpaCfy." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
});

type Mode = "signin" | "signup";

function AuthPage() {
  const navigate = useNavigate();
  const [mode, setMode] = useState<Mode>("signup");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [loading, setLoading] = useState(false);
  const [oauthLoading, setOauthLoading] = useState<"google" | "apple" | null>(null);

  const handleEmail = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      if (mode === "signup") {
        const { error } = await supabase.auth.signUp({
          email,
          password,
          options: {
            emailRedirectTo: `${window.location.origin}/`,
            data: { full_name: name },
          },
        });
        if (error) throw error;
        toast.success("Welcome to SpaCfy", { description: "Account created — you can now browse and list." });
        navigate({ to: "/" });
      } else {
        const { error } = await supabase.auth.signInWithPassword({ email, password });
        if (error) throw error;
        toast.success("Signed in");
        navigate({ to: "/" });
      }
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setLoading(false);
    }
  };

  const handleOAuth = async (provider: "google" | "apple") => {
    setOauthLoading(provider);
    try {
      const result = await lovable.auth.signInWithOAuth(provider, {
        redirect_uri: window.location.origin,
      });
      if (result.error) {
        toast.error(result.error instanceof Error ? result.error.message : "Sign-in failed");
        setOauthLoading(null);
        return;
      }
      if (result.redirected) return;
      toast.success("Signed in");
      navigate({ to: "/" });
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Sign-in failed");
      setOauthLoading(null);
    }
  };

  return (
    <div className="min-h-screen bg-background grid lg:grid-cols-2">
      {/* Visual side */}
      <div className="relative hidden lg:flex flex-col justify-between p-10 overflow-hidden bg-[image:var(--gradient-indigo)] text-primary-foreground">
        <div className="absolute inset-0 opacity-30 bg-[radial-gradient(circle_at_30%_20%,white,transparent_50%)]" />
        <Link to="/" className="relative flex items-center gap-2 font-display font-semibold text-lg">
          <span className="size-8 rounded-lg bg-white/15 grid place-items-center backdrop-blur">
            <Sparkles className="size-4" />
          </span>
          SpaCfy
        </Link>
        <div className="relative space-y-6 max-w-md">
          <h1 className="font-display text-4xl leading-tight">
            The property network for Nairobi.
          </h1>
          <p className="text-white/85 text-base leading-relaxed">
            Join agents, agencies, and property seekers exploring homes and workspaces
            across Nairobi neighborhoods. Unlock full listings, contact agencies directly,
            and post your own space.
          </p>
          <ul className="space-y-3 text-sm text-white/90">
            <li className="flex items-center gap-3"><span className="size-1.5 rounded-full bg-white" /> View full property profiles & analytics</li>
            <li className="flex items-center gap-3"><span className="size-1.5 rounded-full bg-white" /> Message agencies & schedule viewings</li>
            <li className="flex items-center gap-3"><span className="size-1.5 rounded-full bg-white" /> Post listings tied to your verified profile</li>
          </ul>
        </div>
        <p className="relative text-xs text-white/60">© SpaCfy · Real estate, reimagined.</p>
      </div>

      {/* Form side */}
      <div className="flex flex-col p-6 sm:p-10">
        <Link to="/" className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground transition w-fit">
          <ArrowLeft className="size-4" /> Back to listings
        </Link>

        <div className="flex-1 grid place-items-center py-10">
          <div className="w-full max-w-sm space-y-6">
            <div className="space-y-2 text-center lg:text-left">
              <h2 className="font-display text-2xl font-semibold">
                {mode === "signup" ? "Create your SpaCfy account" : "Welcome back"}
              </h2>
              <p className="text-sm text-muted-foreground">
                {mode === "signup"
                  ? "Sign up to message agencies, save properties, and post listings."
                  : "Sign in to continue browsing and managing your listings."}
              </p>
            </div>

            {/* OAuth */}
            <div className="grid gap-2">
              <Button
                type="button"
                variant="outline"
                className="h-11"
                disabled={!!oauthLoading}
                onClick={() => handleOAuth("google")}
              >
                {oauthLoading === "google" ? (
                  <Loader2 className="size-4 animate-spin" />
                ) : (
                  <svg className="size-4" viewBox="0 0 24 24"><path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92a5.06 5.06 0 0 1-2.2 3.32v2.76h3.56c2.08-1.92 3.28-4.74 3.28-8.09z"/><path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.56-2.76c-.99.66-2.25 1.06-3.72 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84A11 11 0 0 0 12 23z"/><path fill="#FBBC05" d="M5.84 14.11A6.6 6.6 0 0 1 5.48 12c0-.73.13-1.44.36-2.11V7.05H2.18a11 11 0 0 0 0 9.9l3.66-2.84z"/><path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.05l3.66 2.84C6.71 7.31 9.14 5.38 12 5.38z"/></svg>
                )}
                Continue with Google
              </Button>
              <Button
                type="button"
                variant="outline"
                className="h-11"
                disabled={!!oauthLoading}
                onClick={() => handleOAuth("apple")}
              >
                {oauthLoading === "apple" ? (
                  <Loader2 className="size-4 animate-spin" />
                ) : (
                  <svg className="size-4" viewBox="0 0 24 24" fill="currentColor"><path d="M17.05 12.04a4.7 4.7 0 0 1 2.24-3.94 4.83 4.83 0 0 0-3.8-2.05c-1.6-.17-3.15.94-3.97.94-.83 0-2.1-.92-3.46-.9a5.07 5.07 0 0 0-4.27 2.6c-1.83 3.18-.47 7.87 1.3 10.45.87 1.26 1.9 2.68 3.25 2.63 1.31-.05 1.8-.84 3.39-.84 1.58 0 2.03.84 3.42.81 1.41-.02 2.3-1.28 3.16-2.55a11.3 11.3 0 0 0 1.43-2.97 4.55 4.55 0 0 1-2.69-4.18zM14.4 4.4a4.6 4.6 0 0 0 1.05-3.3 4.66 4.66 0 0 0-3.04 1.58 4.34 4.34 0 0 0-1.08 3.18c1.18.09 2.4-.6 3.07-1.46z"/></svg>
                )}
                Continue with Apple
              </Button>
            </div>

            <div className="relative flex items-center gap-3">
              <div className="flex-1 h-px bg-border" />
              <span className="text-xs uppercase tracking-wider text-muted-foreground">or</span>
              <div className="flex-1 h-px bg-border" />
            </div>

            {/* Email form */}
            <form onSubmit={handleEmail} className="space-y-3">
              {mode === "signup" && (
                <div className="space-y-1.5">
                  <Label htmlFor="name">Full name or company</Label>
                  <div className="relative">
                    <Building2 className="absolute left-3 top-1/2 -translate-y-1/2 size-4 text-muted-foreground" />
                    <Input id="name" value={name} onChange={(e) => setName(e.target.value)} placeholder="Jane Doe / Acme Realty" className="pl-9 h-11" required />
                  </div>
                </div>
              )}
              <div className="space-y-1.5">
                <Label htmlFor="email">Email (Gmail, company, or Apple ID)</Label>
                <div className="relative">
                  <Mail className="absolute left-3 top-1/2 -translate-y-1/2 size-4 text-muted-foreground" />
                  <Input id="email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@company.com" className="pl-9 h-11" required />
                </div>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="password">Password</Label>
                <div className="relative">
                  <Lock className="absolute left-3 top-1/2 -translate-y-1/2 size-4 text-muted-foreground" />
                  <Input id="password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="••••••••" className="pl-9 h-11" minLength={6} required />
                </div>
              </div>
              <Button type="submit" className="w-full h-11" disabled={loading}>
                {loading ? <Loader2 className="size-4 animate-spin" /> : mode === "signup" ? "Create account" : "Sign in"}
              </Button>
            </form>

            <p className="text-center text-sm text-muted-foreground">
              {mode === "signup" ? "Already have an account?" : "New to SpaCfy?"}{" "}
              <button
                type="button"
                onClick={() => setMode(mode === "signup" ? "signin" : "signup")}
                className="text-primary font-medium hover:underline"
              >
                {mode === "signup" ? "Sign in" : "Create one"}
              </button>
            </p>

            <p className="text-center text-xs text-muted-foreground">
              By continuing you agree to SpaCfy's Terms & Privacy.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
