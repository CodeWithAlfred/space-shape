export const CURRENT_MARKET = {
  city: "Nairobi",
  country: "Kenya",
  label: "Nairobi, Kenya",
} as const;

export const marketSubcounties = [
  "Dagoretti North",
  "Dagoretti South",
  "Embakasi Central",
  "Embakasi East",
  "Embakasi North",
  "Embakasi South",
  "Embakasi West",
  "Kamukunji",
  "Kasarani",
  "Kibra",
  "Lang'ata",
  "Makadara",
  "Mathare",
  "Roysambu",
  "Ruaraka",
  "Starehe",
  "Westlands",
] as const;

type LocatedItem = {
  city: string;
  country: string;
};

export function isInCurrentMarket(item: LocatedItem): boolean {
  return item.city === CURRENT_MARKET.city && item.country === CURRENT_MARKET.country;
}

export function filterToCurrentMarket<T extends LocatedItem>(items: readonly T[]): T[] {
  return items.filter(isInCurrentMarket);
}

export function getMarketArea(location: string): string {
  const [area] = location.split(",");
  return area?.trim() || location.trim();
}

export function listMarketAreas<T extends LocatedItem & { location: string }>(items: readonly T[]): string[] {
  return [...new Set(filterToCurrentMarket(items).map((item) => getMarketArea(item.location)))].sort(
    (a, b) => a.localeCompare(b),
  );
}