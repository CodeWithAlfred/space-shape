import { useState } from "react";
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogFooter, DialogDescription,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";
import { Phone, Mail, MessageCircle, BadgeCheck } from "lucide-react";
import type { Agent } from "@/lib/properties";

export function ContactAgencyDialog({
  agent,
  propertyTitle,
  trigger,
}: {
  agent: Agent;
  propertyTitle?: string;
  trigger: React.ReactNode;
}) {
  const [sent, setSent] = useState(false);
  return (
    <Dialog onOpenChange={(o) => !o && setSent(false)}>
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

        {sent ? (
          <div className="rounded-xl bg-primary/10 text-primary px-4 py-6 text-center text-sm">
            ✓ Message sent. {agent.name} will reply within 24h.
          </div>
        ) : (
          <form
            onSubmit={(e) => { e.preventDefault(); setSent(true); }}
            className="space-y-3"
          >
            <div className="grid grid-cols-2 gap-2">
              <Input placeholder="Your name" required />
              <Input type="email" placeholder="Email" required />
            </div>
            <Input type="tel" placeholder="Phone (optional)" />
            <Textarea
              rows={4}
              required
              defaultValue={propertyTitle ? `Hi ${agent.name}, I'm interested in "${propertyTitle}". Could we schedule a viewing?` : ""}
            />
            <DialogFooter>
              <Button type="submit" className="w-full sm:w-auto">Send message</Button>
            </DialogFooter>
          </form>
        )}
      </DialogContent>
    </Dialog>
  );
}
