import { useState } from "react";
import { X, ChevronLeft, ChevronRight, Play } from "lucide-react";

type Media = { type: "image"; src: string } | { type: "video"; src: string; poster: string };

export function PropertyGallery({ images, videoUrl }: { images: string[]; videoUrl: string }) {
  const media: Media[] = [
    ...images.map((src) => ({ type: "image" as const, src })),
    { type: "video" as const, src: videoUrl, poster: images[0] },
  ];
  const [open, setOpen] = useState(false);
  const [idx, setIdx] = useState(0);

  const next = () => setIdx((i) => (i + 1) % media.length);
  const prev = () => setIdx((i) => (i - 1 + media.length) % media.length);
  const launch = (i: number) => { setIdx(i); setOpen(true); };

  return (
    <>
      <section className="grid md:grid-cols-[1.6fr_1fr] gap-3 rounded-3xl overflow-hidden border border-border/60 shadow-card">
        <button onClick={() => launch(0)} className="relative aspect-[4/3] group">
          <img src={images[0]} alt="" className="absolute inset-0 size-full object-cover" />
          <div className="absolute inset-0 bg-gradient-to-t from-background/60 to-transparent" />
          <span className="absolute bottom-3 left-3 px-2.5 py-1 rounded-full text-xs glass">
            1 / {media.length}
          </span>
        </button>
        <div className="grid grid-cols-2 grid-rows-2 gap-3 p-3 bg-surface/40">
          {images.slice(1, 4).map((src, i) => (
            <button key={i} onClick={() => launch(i + 1)} className="relative aspect-square overflow-hidden rounded-2xl group">
              <img src={src} alt="" className="absolute inset-0 size-full object-cover transition-transform group-hover:scale-105" />
            </button>
          ))}
          <button onClick={() => launch(media.length - 1)} className="relative aspect-square overflow-hidden rounded-2xl group">
            <img src={images[0]} alt="" className="absolute inset-0 size-full object-cover opacity-60" />
            <div className="absolute inset-0 grid place-items-center bg-background/40">
              <span className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-primary text-primary-foreground text-xs font-medium shadow-glow">
                <Play className="size-3.5" /> Play tour video
              </span>
            </div>
          </button>
        </div>
      </section>


      {open && (
        <div className="fixed inset-0 z-[100] bg-background/95 backdrop-blur-sm grid place-items-center p-4 animate-in fade-in">
          <button
            onClick={() => setOpen(false)}
            className="absolute top-4 right-4 size-10 grid place-items-center rounded-full glass hover:bg-secondary z-10"
            aria-label="Close"
          >
            <X className="size-5" />
          </button>
          <button onClick={prev} className="absolute left-4 top-1/2 -translate-y-1/2 size-12 grid place-items-center rounded-full glass hover:bg-secondary">
            <ChevronLeft className="size-6" />
          </button>
          <button onClick={next} className="absolute right-4 top-1/2 -translate-y-1/2 size-12 grid place-items-center rounded-full glass hover:bg-secondary">
            <ChevronRight className="size-6" />
          </button>
          <div className="w-full max-w-5xl aspect-video grid place-items-center">
            {media[idx].type === "image" ? (
              <img src={media[idx].src} alt="" className="max-h-full max-w-full object-contain rounded-2xl" />
            ) : (
              <video
                src={media[idx].src}
                poster={(media[idx] as Extract<Media, { type: "video" }>).poster}
                controls
                autoPlay
                className="max-h-full max-w-full rounded-2xl"
              />
            )}
          </div>
          <div className="absolute bottom-4 left-1/2 -translate-x-1/2 text-xs text-muted-foreground">
            {idx + 1} / {media.length}
          </div>
        </div>
      )}
    </>
  );
}
