import { MapPin } from "lucide-react";
import { cn } from "@/lib/utils";

type GoogleMapEmbedProps = {
  location: string;
  title: string;
  className?: string;
};

export function GoogleMapEmbed({ location, title, className }: GoogleMapEmbedProps) {
  const browserKey = import.meta.env["VITE_LOVABLE_CONNECTOR_GOOGLE_MAPS_BROWSER_KEY"];
  const mapUrl = browserKey
    ? `https://www.google.com/maps/embed/v1/place?key=${encodeURIComponent(browserKey)}&q=${encodeURIComponent(location)}`
    : null;

  return (
    <div className={cn("relative min-h-64 w-full overflow-hidden rounded-xl border border-border bg-muted", className)}>
      {mapUrl ? (
        <iframe
          title={title}
          src={mapUrl}
          loading="lazy"
          allowFullScreen
          className="absolute inset-0 size-full border-0"
        />
      ) : (
        <div className="absolute inset-0 grid place-items-center gap-2 px-5 text-center text-sm text-muted-foreground">
          <MapPin className="size-5 text-primary" />
          <span>Map preview for {location}</span>
        </div>
      )}
    </div>
  );
}