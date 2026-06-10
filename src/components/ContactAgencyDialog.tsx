import { useState } from "react";
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogFooter, DialogDescription,
} from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";
import { Phone, Mail, MessageCircle, BadgeCheck, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { useNavigate } from "@tanstack/react-router";
import type { Agent } from "@/lib/properties";
import { useAuth } from "@/hooks/use-auth";
import { supabase } from "@/integrations/supabase/client";

export function ContactAgencyDialog({
  agent,
  propertyTitle,
  propertyId,
  ownerUserId,
  trigger,
}: {
  agent: Agent;
  propertyTitle?: string;
  propertyId?: string;
  ownerUserId?: string | null;
  trigger: React.ReactNode;
}) {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [sending, setSending] = useState(false);
  const [body, setBody] = useState(
    propertyTitle ? `Hi ${agent.name}, I'm interested in "${propertyTitle}". Could we schedule a viewing?` : ""
  );

  async function send(e: React.FormEvent) {
    e.preventDefault();
    if (!user) { navigate({ to: "/auth" }); return; }
    if (!body.trim()) return;
    setSending(true);

    // If listing has a real owner account, open a DM thread.
    if (ownerUserId && ownerUserId !== user.id) {
      const { error } = await supabase.from("direct_messages").insert({
        sender_id: user.id, recipient_id: ownerUserId, body: body.trim(),
      });
      setSending(false);
      if (error) return toast.error(error.message);
      setOpen(false);
      navigate({ to: "/inbox/$userId", params: { userId: ownerUserId } });
      return;
    }

    // Otherwise queue a contact request the agent can pick up later.
    const { error } = await supabase.from("contact_requests").insert({
      listing_id: propertyId ?? agent.slug,
      requester_id: user.id,
      agent_name: agent.name,
      agent_email: agent.email,
      agent_slug: agent.slug,
      property_title: propertyTitle,
      body: body.trim(),
    });
    setSending(false);
    if (error) return toast.error(error.message);
    toast.success(`Message sent to ${agent.agency}`);
    setOpen(false);
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>{trigger}</DialogTrigger>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            Contact {agent.agency}
            <span className="inline-flex items-center gap-1 text-xs text-primary font-medium">
              <BadgeCheck className="size-3.5" /> Verified
            </span>
          </DialogTitle>
          <DialogDescription>
            Reach {agent.name} ({agent.title}){propertyTitle ? ` about "${propertyTitle}"` : ""}.
          </DialogDescription>
        </DialogHeader>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 text-sm">
          <a href={`tel:${agent.phone}`} className="rounded-xl border border-border/60 px-3 py-2 flex items-center gap-2 hover:bg-accent">
            <Phone className="size-4 text-primary" /> Call
          </a>
          <a href={`mailto:${agent.email}`} className="rounded-xl border border-border/60 px-3 py-2 flex items-center gap-2 hover:bg-accent">
            <Mail className="size-4 text-primary" /> Email
          </a>
          <a href={`https://wa.me/${agent.phone.replace(/\D/g, "")}`} target="_blank" rel="noreferrer" className="rounded-xl border border-border/60 px-3 py-2 flex items-center gap-2 hover:bg-accent">
            <MessageCircle className="size-4 text-primary" /> WhatsApp
          </a>
        </div>

        <form onSubmit={send} className="space-y-3">
          <Textarea
            rows={5}
            required
            value={body}
            onChange={(e) => setBody(e.target.value)}
            placeholder="Write a short message…"
          />
          <DialogFooter>
            <Button type="submit" disabled={sending} className="w-full sm:w-auto">
              {sending ? <Loader2 className="size-4 animate-spin" /> : null}
              {ownerUserId ? "Send & open chat" : "Send message"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
