import p1 from "@/assets/prop-1.jpg";
import p2 from "@/assets/prop-2.jpg";
import p3 from "@/assets/prop-3.jpg";
import p4 from "@/assets/prop-4.jpg";
import p5 from "@/assets/prop-5.jpg";
import p6 from "@/assets/prop-6.jpg";
import p7 from "@/assets/prop-7.jpg";
import p8 from "@/assets/prop-8.jpg";

export type Property = {
  id: string;
  title: string;
  location: string;
  price: string;
  size: string;
  type: "residential" | "office" | "commercial";
  tags: string[];
  yieldPct: number;
  image: string;
  ratio: number; // height / width for masonry sizing
  forecast: number; // yoy %
};

export const properties: Property[] = [
  { id: "azure-loft", title: "Azure Sky Penthouse", location: "Kilimani, Nairobi", price: "$ 480,000", size: "210 m²", type: "residential", tags: ["urban", "skyline", "smart-home"], yieldPct: 8.4, image: p1, ratio: 1.25, forecast: 12 },
  { id: "meridian-tower", title: "Meridian Office Tower", location: "Westlands", price: "$ 1.2M", size: "640 m²", type: "office", tags: ["grade-a", "transit"], yieldPct: 9.1, image: p2, ratio: 0.875, forecast: 9 },
  { id: "garden-villa", title: "Garden Pool Villa", location: "Karen", price: "$ 720,000", size: "385 m²", type: "residential", tags: ["green", "family", "pool"], yieldPct: 6.2, image: p3, ratio: 1.375, forecast: 7 },
  { id: "concrete-loft", title: "Concrete & Light Loft", location: "Industrial Area", price: "$ 295,000", size: "120 m²", type: "residential", tags: ["loft", "creative"], yieldPct: 7.8, image: p4, ratio: 1.125, forecast: 11 },
  { id: "townhouse-row", title: "Modern Townhouse 4B", location: "Lavington", price: "$ 410,000", size: "240 m²", type: "residential", tags: ["family", "near-school"], yieldPct: 6.9, image: p5, ratio: 1, forecast: 8 },
  { id: "skyline-balcony", title: "Skyline Balcony Suite", location: "Upper Hill", price: "$ 365,000", size: "165 m²", type: "residential", tags: ["urban", "view"], yieldPct: 8.1, image: p6, ratio: 1.31, forecast: 13 },
  { id: "nordic-flat", title: "Nordic Garden Flat", location: "Riverside", price: "$ 220,000", size: "98 m²", type: "residential", tags: ["minimal", "starter"], yieldPct: 7.2, image: p7, ratio: 0.94, forecast: 10 },
  { id: "retail-corner", title: "Retail Corner Storefront", location: "CBD", price: "$ 540,000", size: "180 m²", type: "commercial", tags: ["foot-traffic", "investment"], yieldPct: 10.4, image: p8, ratio: 1.19, forecast: 14 },
];

export const getProperty = (id: string) => properties.find((p) => p.id === id);
