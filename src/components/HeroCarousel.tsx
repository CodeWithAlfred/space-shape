import { useEffect, useState } from "react";
import { Link } from "@tanstack/react-router";
import { ArrowUpRight, Sparkles } from "lucide-react";
import slide1 from "@/assets/hero-slide-1.jpg";
import slide2 from "@/assets/hero-slide-2.jpg";
import slide3 from "@/assets/hero-slide-3.jpg";
import slide4 from "@/assets/hero-slide-4.jpg";

type Slide = {
  image: string;
  eyebrow: string;
  title: string;
  highlight: string;
  body: string;
  cta: { label: string; to: string };
};

const slides: Slide[] = [
  {
    image: slide1,
    eyebrow: "Nairobi, Kenya",
    title: "Specify your space.",
    highlight: "Shape your future.",
    body: "Explore homes and workspaces across Nairobi, with local insights to help you choose what comes next.",
    cta: { label: "Explore Nairobi", to: "/fyp" },
  },
  {
    image: slide2,
    eyebrow: "Immersive discovery",
    title: "A feed that learns",
    highlight: "what home means to you.",
    body: "Kilimani, Westlands, Karen and beyond — find spaces that fit your budget, neighborhood, and lifestyle.",
    cta: { label: "Open your feed", to: "/fyp" },
  },
  {
    image: slide3,
    eyebrow: "Data-rich decisions",
    title: "Compare, forecast,",
    highlight: "then decide with proof.",
    body: "Compare yields, prices, safety scores, and nearby amenities across residential, office, and commercial listings.",
    cta: { label: "Search & compare", to: "/search" },
  },
  {
    image: slide4,
    eyebrow: "Nairobi property network",
    title: "Meet the people",
    highlight: "behind every listing.",
    body: "Follow agents and agencies serving Nairobi, message them directly, and schedule local viewings.",
    cta: { label: "Browse listings", to: "/search" },
  },
];

export function HeroCarousel() {
  const [index, setIndex] = useState(0);

  useEffect(() => {
    const id = window.setInterval(() => setIndex((i) => (i + 1) % slides.length), 5000);
    return () => window.clearInterval(id);
  }, []);

  return (
    <section
      className="relative overflow-hidden rounded-3xl border border-border/60 mb-8 transition-[height] duration-500 ease-out"
      style={{ height: "clamp(320px, 50vh, 760px)" }}
    >
      <div
        className="flex h-full w-full transition-transform duration-1000 ease-in-out"
        style={{ transform: `translateX(-${index * 100}%)` }}
      >
        {slides.map((s, i) => (
          <div key={s.image} className="relative h-full w-full shrink-0 grow-0 basis-full">
            <img
              src={s.image}
              alt=""
              width={1920}
              height={1088}
              loading={i === 0 ? "eager" : "lazy"}
              sizes="100vw"
              decoding="async"
              className="absolute inset-0 size-full object-cover object-center will-change-transform"
              style={{ transition: "object-position 400ms ease-out" }}
            />
            <div className="absolute inset-0" style={{ background: "var(--gradient-media-scrim)" }} />

            <div className="relative flex h-full max-w-2xl flex-col justify-center px-8 md:px-14 py-10">
              <span className="inline-flex w-fit items-center gap-1.5 text-xs px-3 py-1 rounded-full glass-media mb-5">
                <Sparkles className="size-3" /> {s.eyebrow}
              </span>
              <h1 className="text-3xl md:text-5xl font-display font-semibold leading-[1.05] on-media">
                {s.title}
                <br />
                <span className="on-media-muted">{s.highlight}</span>
              </h1>
              <p className="mt-4 max-w-md on-media-muted">{s.body}</p>
              <div className="mt-6 flex flex-wrap gap-3">
                <Link
                  to={s.cta.to}
                  className="inline-flex items-center gap-2 px-5 h-11 rounded-full bg-primary text-primary-foreground font-medium hover:opacity-90 transition"
                >
                  {s.cta.label} <ArrowUpRight className="size-4" />
                </Link>
                <Link
                  to="/search"
                  className="inline-flex items-center gap-2 px-5 h-11 rounded-full glass-media hover:opacity-90 transition"
                >
                  Open search
                </Link>
              </div>
            </div>
          </div>
        ))}
      </div>

      <div className="absolute bottom-6 left-8 md:left-14 flex items-center gap-2">
        {slides.map((s, i) => (
          <button
            key={s.image}
            type="button"
            aria-label={`Show slide ${i + 1}`}
            onClick={() => setIndex(i)}
            className={`h-1.5 rounded-full transition-all ${i === index ? "w-8 bg-primary" : "w-3 bg-[color-mix(in_srgb,#f5f5f7_50%,transparent)]"}`}
          />
        ))}
      </div>
    </section>
  );
}
