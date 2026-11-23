import { describe, expect, test } from "bun:test";
import { filterToCurrentMarket, listMarketAreas } from "./market-scope";

const sampleListings = [
  { id: "kilimani", city: "Nairobi", country: "Kenya", location: "Kilimani, Nairobi" },
  { id: "westlands", city: "Nairobi", country: "Kenya", location: "Westlands, Nairobi" },
  { id: "mombasa", city: "Mombasa", country: "Kenya", location: "Nyali, Mombasa" },
  { id: "kampala", city: "Nairobi", country: "Uganda", location: "Kampala" },
];

describe("Nairobi market scope", () => {
  test("keeps property discovery limited to Nairobi, Kenya", () => {
    expect(filterToCurrentMarket(sampleListings).map((listing) => listing.id)).toEqual([
      "kilimani",
      "westlands",
    ]);
  });

  test("offers neighborhood filters only from Nairobi listings", () => {
    expect(listMarketAreas(sampleListings)).toEqual(["Kilimani", "Westlands"]);
  });
});