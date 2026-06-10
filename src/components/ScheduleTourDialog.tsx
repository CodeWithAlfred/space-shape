import { useState } from "react";
import { format } from "date-fns";
import { CalendarIcon, Loader2, Video, MapPin } from "lucide-react";
import { toast } from "sonner";
import { useNavigate } from "@tanstack/react-router";
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogFooter, DialogDescription,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Calendar } from "@/components/ui/calendar";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { Textarea } from "@/components/ui/textarea";
import { cn } from "@/lib/utils";
import { useAuth } from "@/hooks/use-auth";
import { supabase } from "@/integrations/supabase/client";

const TIMES = ["09:00", "10:00", "11:00", "12:00", "14:00", "15:00", "16:00", "17:00", "18:00"];

export function ScheduleTourDialog({
  listingId,
  ownerUserId,
  propertyTitle,
  trigger,
}: {
  listingId: string;
  ownerUserId?: string | null;
  propertyTitle?: string;
  trigger: React.ReactNode;
}) {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [date, setDate] = useState<Date | undefined>();
  const [time, setTime] = useState<string>("10:00");
  const [mode, setMode] = useState<"in_person" | "video">("in_person");
  const [notes, setNotes] = useState("");
  const [saving, setSaving] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!user) { navigate({ to: "/auth" }); return; }
    if (!date) return toast.error("Pick a date");
    const [h, m] = time.split(":").map(Number);
    const scheduled = new Date(date);
    scheduled.setHours(h, m, 0, 0);
    if (scheduled.getTime() < Date.now()) return toast.error("Pick a future time");

    setSaving(true);
    const { error } = await supabase.from("viewings").insert({
      listing_id: listingId,
      requester_id: user.id,
      owner_id: ownerUserId ?? null,
      scheduled_at: scheduled.toISOString(),
      mode,
      notes: notes.trim() || null,
    });
    setSaving(false);
    if (error) return toast.error(error.message);
    toast.success("Tour requested — we'll confirm shortly");
    setOpen(false);
    setDate(undefined); setNotes("");
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>{trigger}</DialogTrigger>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Schedule a tour</DialogTitle>
          <DialogDescription>
            {propertyTitle ? `Book a viewing for "${propertyTitle}".` : "Pick a date and time that works for you."}
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={submit} className="space-y-4">
          <div className="grid grid-cols-2 gap-2">
            <button type="button" onClick={() => setMode("in_person")}
              className={cn("rounded-xl px-3 py-2 text-sm border inline-flex items-center justify-center gap-2",
                mode === "in_person" ? "border-primary bg-primary/10 text-primary" : "border-border/60")}>
              <MapPin className="size-4" /> In-person
            </button>
            <button type="button" onClick={() => setMode("video")}
              className={cn("rounded-xl px-3 py-2 text-sm border inline-flex items-center justify-center gap-2",
                mode === "video" ? "border-primary bg-primary/10 text-primary" : "border-border/60")}>
              <Video className="size-4" /> Video tour
            </button>
          </div>

          <div className="space-y-1.5">
            <label className="text-xs text-muted-foreground">Date</label>
            <Popover>
              <PopoverTrigger asChild>
                <Button type="button" variant="outline"
                  className={cn("w-full justify-start text-left font-normal", !date && "text-muted-foreground")}>
                  <CalendarIcon className="size-4" />
                  {date ? format(date, "PPP") : "Pick a date"}
                </Button>
              </PopoverTrigger>
              <PopoverContent className="w-auto p-0" align="start">
                <Calendar mode="single" selected={date} onSelect={setDate}
                  initialFocus disabled={(d) => d < new Date(new Date().setHours(0,0,0,0))}
                  className="p-3 pointer-events-auto" />
              </PopoverContent>
            </Popover>
          </div>

          <div className="space-y-1.5">
            <label className="text-xs text-muted-foreground">Time</label>
            <div className="flex flex-wrap gap-1.5">
              {TIMES.map((t) => (
                <button key={t} type="button" onClick={() => setTime(t)}
                  className={cn("px-3 h-8 rounded-full text-xs border",
                    time === t ? "bg-primary text-primary-foreground border-transparent" : "border-border/60 hover:bg-accent")}>
                  {t}
                </button>
              ))}
            </div>
          </div>

          <Textarea rows={3} value={notes} onChange={(e) => setNotes(e.target.value)}
            placeholder="Anything the agent should know? (optional)" />

          <DialogFooter>
            <Button type="submit" disabled={saving} className="w-full">
              {saving ? <Loader2 className="size-4 animate-spin" /> : null}
              Request tour
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
