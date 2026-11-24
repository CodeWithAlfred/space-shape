import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { filterToCurrentMarket, listMarketAreas } from "./market-scope";

const sampleListings = [
  { id: "kilimani", city: "Nairobi", country: "Kenya", location: "Kilimani, Nairobi" },
  { id: "westlands", city: "Nairobi", country: "Kenya", location: "Westlands, Nairobi" },
  { id: "mombasa", city: "Mombasa", country: "Kenya", location: "Nyali, Mombasa" },
  { id: "kampala", city: "Nairobi", country: "Uganda", location: "Kampala" },
];

describe("Nairobi market scope", () => {
  it("keeps property discovery limited to Nairobi, Kenya", () => {
    assert.deepEqual(filterToCurrentMarket(sampleListings).map((listing) => listing.id), [
      "kilimani",
      "westlands",
    ]);
  });

  it("offers neighborhood filters only from Nairobi listings", () => {
    assert.deepEqual(listMarketAreas(sampleListings), ["Kilimani", "Westlands"]);
  });
});