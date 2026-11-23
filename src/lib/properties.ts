import p1 from "@/assets/prop-1.jpg";
import p2 from "@/assets/prop-2.jpg";
import p3 from "@/assets/prop-3.jpg";
import p4 from "@/assets/prop-4.jpg";
import p5 from "@/assets/prop-5.jpg";
import p6 from "@/assets/prop-6.jpg";
import p7 from "@/assets/prop-7.jpg";
import p8 from "@/assets/prop-8.jpg";
import { filterToCurrentMarket, listMarketAreas } from "@/lib/market-scope";

export type ListingKind = "buy" | "rent" | "lease";
export type PropertyCategory = "residential" | "office" | "commercial";
export type PropertySubType =
  | "Penthouse" | "Apartment" | "Villa" | "Townhouse" | "Bungalow" | "Maisonette" | "Studio" | "Loft"
  | "Office Tower" | "Co-working Suite" | "Retail Storefront" | "Warehouse" | "Mixed-Use";

export type Amenity = {
  name: string;
  category: "mall" | "school" | "hospital" | "gym" | "transit" | "park" | "restaurant" | "bank";
  distanceKm: number;
};

export type Agent = {
  slug: string;
  name: string;
  initials: string;
  title: string;
  agency: string;
  agencyTag: string; // e.g. "Knight Frank Kenya"
  phone: string;
  email: string;
  website: string;
  hq: string;
  founded: number;
  about: string;
  yearsExp: number;
  deals: number;
  rating: number;
  followers: number;
  specialties: string[];
};


export type Property = {
  id: string;
  title: string;
  location: string;
  city: string;
  country: string;
  price: string;
  priceUSD: number;
  monthlyRentUSD?: number;
  listingKind: ListingKind;
  size: string;
  beds?: number;
  baths?: number;
  type: PropertyCategory;
  subType: PropertySubType;
  tags: string[];
  yieldPct: number;
  image: string;
  ratio: number;
  forecast: number;
  agent: Agent;
  safetyScore: number; // 0-100
  walkScore: number; // 0-100
  crimeIndex: "Very Low" | "Low" | "Moderate" | "High";
  amenities: Amenity[];
};

const agents: Agent[] = [
  { slug: "maya-achieng", name: "Maya Achieng", initials: "MA", title: "Senior Advisor", agency: "Knight Frank Kenya", agencyTag: "KF·KE", phone: "+254 712 884 220", email: "maya@knightfrank.co.ke", website: "knightfrank.co.ke", hq: "Westlands, Nairobi", founded: 2003, about: "Knight Frank Kenya is the local arm of the global property consultancy, advising on prime residential and commercial assets across East Africa.", yearsExp: 12, deals: 138, rating: 4.9, followers: 4820, specialties: ["Prime Residential", "Penthouses", "Investment Advisory"] },
  { slug: "brian-otieno", name: "Brian Otieno", initials: "BO", title: "Commercial Lead", agency: "HassConsult Realty", agencyTag: "HASS", phone: "+254 733 410 902", email: "brian@hassconsult.co.ke", website: "hassconsult.co.ke", hq: "ABC Place, Westlands", founded: 1992, about: "HassConsult is one of Kenya's pioneer real-estate firms — developer of marquee residential estates and Grade-A office space.", yearsExp: 9, deals: 96, rating: 4.8, followers: 3110, specialties: ["Grade-A Office", "Mixed-Use", "Leasing"] },
  { slug: "sasha-kimani", name: "Sasha Kimani", initials: "SK", title: "Luxury Specialist", agency: "Pam Golding Properties", agencyTag: "PGP", phone: "+254 720 552 118", email: "sasha@pamgolding.co.ke", website: "pamgolding.co.ke", hq: "Karen, Nairobi", founded: 1976, about: "Africa's leading luxury property network, representing premium homes and estates across Nairobi, Lagos and Cape Town.", yearsExp: 14, deals: 204, rating: 4.95, followers: 6840, specialties: ["Luxury Villas", "Estates", "International Buyers"] },
  { slug: "jared-mwangi", name: "Jared Mwangi", initials: "JM", title: "Investment Broker", agency: "Cytonn Real Estate", agencyTag: "CYT", phone: "+254 701 339 477", email: "jared@cytonn.com", website: "cytonn.com", hq: "The Chancery, Nairobi", founded: 2014, about: "Cytonn structures yield-driven real-estate investments, from co-working suites to retail storefronts across the EAC region.", yearsExp: 7, deals: 71, rating: 4.7, followers: 2210, specialties: ["Yield Investing", "Retail", "Co-working"] },
];


const amenitySets: Record<string, Amenity[]> = {
  kilimani: [
    { name: "Yaya Centre Mall", category: "mall", distanceKm: 0.6 },
    { name: "Brookhouse School", category: "school", distanceKm: 1.8 },
    { name: "Nairobi Hospital", category: "hospital", distanceKm: 2.1 },
    { name: "Smart Gyms Kilimani", category: "gym", distanceKm: 0.4 },
    { name: "Java House", category: "restaurant", distanceKm: 0.3 },
    { name: "KCB Bank", category: "bank", distanceKm: 0.5 },
  ],
  westlands: [
    { name: "Sarit Centre", category: "mall", distanceKm: 0.5 },
    { name: "Westgate Mall", category: "mall", distanceKm: 0.9 },
    { name: "MP Shah Hospital", category: "hospital", distanceKm: 1.2 },
    { name: "Westlands Primary", category: "school", distanceKm: 1.0 },
    { name: "BRT Line 3 Stop", category: "transit", distanceKm: 0.2 },
    { name: "Colosseum Fitness", category: "gym", distanceKm: 0.6 },
  ],
  karen: [
    { name: "Karen Hub Mall", category: "mall", distanceKm: 1.1 },
    { name: "Hillcrest International School", category: "school", distanceKm: 1.6 },
    { name: "Karen Hospital", category: "hospital", distanceKm: 2.0 },
    { name: "Karen Country Club", category: "park", distanceKm: 1.3 },
    { name: "Talisman Restaurant", category: "restaurant", distanceKm: 0.8 },
  ],
  industrial: [
    { name: "Likoni Road Mall", category: "mall", distanceKm: 1.4 },
    { name: "Mater Hospital", category: "hospital", distanceKm: 1.9 },
    { name: "Industrial Area Stage", category: "transit", distanceKm: 0.3 },
    { name: "Equity Bank", category: "bank", distanceKm: 0.6 },
  ],
  lavington: [
    { name: "Lavington Mall", category: "mall", distanceKm: 0.7 },
    { name: "Strathmore School", category: "school", distanceKm: 1.5 },
    { name: "Aga Khan Hospital", category: "hospital", distanceKm: 2.6 },
    { name: "Smart Gyms Lavington", category: "gym", distanceKm: 0.5 },
  ],
  upperhill: [
    { name: "Prestige Plaza", category: "mall", distanceKm: 1.2 },
    { name: "Kenyatta National Hospital", category: "hospital", distanceKm: 1.0 },
    { name: "Upper Hill School", category: "school", distanceKm: 0.9 },
    { name: "Uhuru Park", category: "park", distanceKm: 1.4 },
  ],
  riverside: [
    { name: "Riverside Square", category: "mall", distanceKm: 0.4 },
    { name: "Aga Khan Academy", category: "school", distanceKm: 1.7 },
    { name: "Avenue Hospital", category: "hospital", distanceKm: 1.1 },
    { name: "Artcaffe Riverside", category: "restaurant", distanceKm: 0.2 },
  ],
  cbd: [
    { name: "Kenyatta Avenue Plaza", category: "mall", distanceKm: 0.3 },
    { name: "Railways Bus Terminal", category: "transit", distanceKm: 0.5 },
    { name: "Nairobi Hospital", category: "hospital", distanceKm: 1.8 },
    { name: "Co-op Bank HQ", category: "bank", distanceKm: 0.2 },
  ],
};

export const properties: Property[] = [
  {
    id: "azure-loft", title: "Azure Sky Penthouse", location: "Kilimani, Nairobi", city: "Nairobi", country: "Kenya",
    price: "$ 480,000", priceUSD: 480000, listingKind: "buy",
    size: "210 m²", beds: 3, baths: 3, type: "residential", subType: "Penthouse",
    tags: ["urban", "skyline", "smart-home"], yieldPct: 8.4, image: p1, ratio: 1.25, forecast: 12,
    agent: agents[2], safetyScore: 82, walkScore: 88, crimeIndex: "Low", amenities: amenitySets.kilimani,
  },
  {
    id: "meridian-tower", title: "Meridian Office Tower", location: "Westlands, Nairobi", city: "Nairobi", country: "Kenya",
    price: "$ 1.2M", priceUSD: 1_200_000, monthlyRentUSD: 9_800, listingKind: "lease",
    size: "640 m²", type: "office", subType: "Office Tower",
    tags: ["grade-a", "transit"], yieldPct: 9.1, image: p2, ratio: 0.875, forecast: 9,
    agent: agents[1], safetyScore: 86, walkScore: 92, crimeIndex: "Low", amenities: amenitySets.westlands,
  },
  {
    id: "garden-villa", title: "Garden Pool Villa", location: "Karen, Nairobi", city: "Nairobi", country: "Kenya",
    price: "$ 720,000", priceUSD: 720_000, listingKind: "buy",
    size: "385 m²", beds: 5, baths: 4, type: "residential", subType: "Villa",
    tags: ["green", "family", "pool"], yieldPct: 6.2, image: p3, ratio: 1.375, forecast: 7,
    agent: agents[2], safetyScore: 91, walkScore: 64, crimeIndex: "Very Low", amenities: amenitySets.karen,
  },
  {
    id: "concrete-loft", title: "Concrete & Light Loft", location: "Industrial Area, Nairobi", city: "Nairobi", country: "Kenya",
    price: "$ 295,000", priceUSD: 295_000, monthlyRentUSD: 1_900, listingKind: "buy",
    size: "120 m²", beds: 1, baths: 1, type: "residential", subType: "Loft",
    tags: ["loft", "creative"], yieldPct: 7.8, image: p4, ratio: 1.125, forecast: 11,
    agent: agents[3], safetyScore: 68, walkScore: 71, crimeIndex: "Moderate", amenities: amenitySets.industrial,
  },
  {
    id: "townhouse-row", title: "Modern Townhouse 4B", location: "Lavington, Nairobi", city: "Nairobi", country: "Kenya",
    price: "$ 410,000", priceUSD: 410_000, listingKind: "buy",
    size: "240 m²", beds: 4, baths: 3, type: "residential", subType: "Townhouse",
    tags: ["family", "near-school"], yieldPct: 6.9, image: p5, ratio: 1, forecast: 8,
    agent: agents[0], safetyScore: 88, walkScore: 78, crimeIndex: "Low", amenities: amenitySets.lavington,
  },
  {
    id: "skyline-balcony", title: "Skyline Balcony Suite", location: "Upper Hill, Nairobi", city: "Nairobi", country: "Kenya",
    price: "$ 2,400 / mo", priceUSD: 365_000, monthlyRentUSD: 2_400, listingKind: "rent",
    size: "165 m²", beds: 2, baths: 2, type: "residential", subType: "Apartment",
    tags: ["urban", "view"], yieldPct: 8.1, image: p6, ratio: 1.31, forecast: 13,
    agent: agents[0], safetyScore: 84, walkScore: 90, crimeIndex: "Low", amenities: amenitySets.upperhill,
  },
  {
    id: "nordic-flat", title: "Nordic Garden Flat", location: "Riverside, Nairobi", city: "Nairobi", country: "Kenya",
    price: "$ 1,450 / mo", priceUSD: 220_000, monthlyRentUSD: 1_450, listingKind: "rent",
    size: "98 m²", beds: 2, baths: 1, type: "residential", subType: "Apartment",
    tags: ["minimal", "starter"], yieldPct: 7.2, image: p7, ratio: 0.94, forecast: 10,
    agent: agents[0], safetyScore: 87, walkScore: 85, crimeIndex: "Low", amenities: amenitySets.riverside,
  },
  {
    id: "retail-corner", title: "Retail Corner Storefront", location: "CBD, Nairobi", city: "Nairobi", country: "Kenya",
    price: "$ 540,000", priceUSD: 540_000, monthlyRentUSD: 4_200, listingKind: "lease",
    size: "180 m²", type: "commercial", subType: "Retail Storefront",
    tags: ["foot-traffic", "investment"], yieldPct: 10.4, image: p8, ratio: 1.19, forecast: 14,
    agent: agents[1], safetyScore: 72, walkScore: 96, crimeIndex: "Moderate", amenities: amenitySets.cbd,
  },
];

export const marketProperties = filterToCurrentMarket(properties);
export const marketAreas = listMarketAreas(marketProperties);

export const getProperty = (id: string) => marketProperties.find((p) => p.id === id);

export const similarProperties = (p: Property, limit = 4) => {
  const min = p.priceUSD * 0.7;
  const max = p.priceUSD * 1.4;
  return marketProperties
    .filter((x) => x.id !== p.id && x.subType === p.subType && x.priceUSD >= min && x.priceUSD <= max)
    .concat(marketProperties.filter((x) => x.id !== p.id && x.type === p.type && x.subType !== p.subType))
    .filter((x, i, arr) => arr.findIndex((y) => y.id === x.id) === i)
    .slice(0, limit);
};

export const DEMO_VIDEO_URL =
  "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4";

const allImages = [p1, p2, p3, p4, p5, p6, p7, p8];

export const propertyGallery = (p: Property): string[] => {
  const startIdx = allImages.indexOf(p.image);
  const rotated = [...allImages.slice(startIdx), ...allImages.slice(0, startIdx)];
  return rotated.slice(0, 6);
};

export const getAgentBySlug = (slug: string) =>
  marketProperties.map((p) => p.agent).find((a) => a.slug === slug);

export const propertiesByAgentSlug = (slug: string) =>
  marketProperties.filter((p) => p.agent.slug === slug);

