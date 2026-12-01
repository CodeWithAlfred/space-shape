import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useEffect, useState, type FormEvent } from "react";
import { ArrowLeft, Building2, Check, ImagePlus, MapPin, Plus, Sparkles } from "lucide-react";
import { toast } from "sonner";
import { TopNav } from "@/components/TopNav";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { useAuth } from "@/hooks/use-auth";
import { marketSubcounties } from "@/lib/market-scope";
import { supabase } from "@/integrations/supabase/client";

export const Route = createFileRoute("/post-listing")({
  head: () => ({
    meta: [
      { title: "Post a Nairobi Property · SpaCfy" },
      { name: "description", content: "Publish a property for sale, rent, or lease across Nairobi on SpaCfy." },
      { property: "og:title", content: "Post a Nairobi Property · SpaCfy" },
      { property: "og:description", content: "Share your Nairobi property listing with the SpaCfy community." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: PostListingPage,
});

const PROPERTY_SUBTYPES = {
  residential: ["Apartment", "Bedsitter", "Studio", "Maisonette", "Townhouse", "Bungalow", "Villa", "Penthouse", "Duplex", "Cottage", "Other residential"],
  office: ["Private office", "Co-working suite", "Office floor", "Office tower", "Other office"],
  commercial: ["Retail storefront", "Warehouse", "Restaurant", "Mixed-use", "Industrial space", "Other commercial"],
} as const;

const AMENITIES = [
  "Parking", "24-hour security", "Backup generator", "Borehole water", "Elevator", "Swimming pool", "Gym",
  "Garden", "Fibre internet", "Balcony", "In-unit laundry", "Conference room", "Loading bay", "Air conditioning",
] as const;

type PropertyCategory = keyof typeof PROPERTY_SUBTYPES;
type ListingForm = {
  title: string;
  propertyType: PropertyCategory;
  propertySubtype: string;
  listingType: "sale" | "rent" | "lease";
  price: string;
  currency: "KES" | "USD";
  neighborhood: string;
  subcounty: string;
  bedrooms: string;
  bathrooms: string;
  floorArea: string;
  areaUnit: "m²" | "ft²";
  description: string;
  photoLinks: string;
  amenities: string[];
};

const INITIAL_FORM: ListingForm = {
  title: "",
  propertyType: "residential",
  propertySubtype: "Apartment",
  listingType: "sale",
  price: "",
  currency: "KES",
  neighborhood: "",
  subcounty: "Westlands",
  bedrooms: "",
  bathrooms: "",
  floorArea: "",
  areaUnit: "m²",
  description: "",
  photoLinks: "",
  amenities: [],
};

function PostListingPage() {
  const { user, loading: authLoading } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState(INITIAL_FORM);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!authLoading && !user) navigate({ to: "/auth" });
  }, [authLoading, user, navigate]);

  function update<K extends keyof ListingForm>(key: K, value: ListingForm[K]) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  async function publish(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!user) {
      navigate({ to: "/auth" });
      return;
    }

    const photoLinks = form.photoLinks.split(/\r?\n/).map((link) => link.trim()).filter(Boolean);
    if (photoLinks.length > 6) return toast.error("Add no more than six photo links.");
    if (photoLinks.some((link) => !/^https:\/\/[^\s]+$/i.test(link))) {
      return toast.error("Photo links must use secure HTTPS addresses.");
    }
    if (/[\u0000-\u001f\u007f,]/.test(form.neighborhood)) {
      return toast.error("Enter one Nairobi neighborhood without commas.");
    }

    setSaving(true);
    try {
      const { error } = await supabase.from("listings").insert({
        owner_id: user.id,
        title: form.title.trim(),
        property_type: form.propertyType,
        property_subtype: form.propertySubtype,
        listing_type: form.listingType,
        price: Number(form.price),
        currency: form.currency,
        neighborhood: form.neighborhood.trim(),
        subcounty: form.subcounty,
        bedrooms: form.bedrooms ? Number(form.bedrooms) : null,
        bathrooms: form.bathrooms ? Number(form.bathrooms) : null,
        floor_area: Number(form.floorArea),
        area_unit: form.areaUnit,
        amenities: form.amenities,
        gallery_urls: photoLinks,
        description: form.description.trim(),
        status: "active",
      });
      if (error) throw error;
      toast.success("Your property is published.");
      await navigate({ to: "/profile" });
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Unable to publish this property.");
    } finally {
      setSaving(false);
    }
  }

  if (authLoading) {
    return <div className="min-h-screen"><TopNav /><main className="px-6 py-16 text-center text-muted-foreground">Preparing your listing form…</main></div>;
  }
  if (!user) return null;

  return (
    <div className="min-h-screen">
      <TopNav />
      <main className="px-[clamp(1rem,3vw,3rem)] py-8">
        <Link to="/profile" className="inline-flex items-center gap-2 text-sm text-muted-foreground transition-colors hover:text-foreground">
          <ArrowLeft className="size-4" /> Back to your profile
        </Link>

        <div className="mt-6 flex flex-wrap items-end justify-between gap-4 border-b border-border/60 pb-6">
          <div>
            <div className="flex items-center gap-2 text-xs uppercase text-muted-foreground">
              <Building2 className="size-4 text-primary" /> Nairobi property listing
            </div>
            <h1 className="mt-2 font-display text-3xl font-semibold md:text-4xl">Post a property</h1>
            <p className="mt-2 max-w-2xl text-sm text-muted-foreground">List a home, workspace, or commercial property in Nairobi.</p>
          </div>
          <div className="inline-flex items-center gap-2 text-sm text-muted-foreground">
            <MapPin className="size-4 text-primary" /> Nairobi, Kenya
          </div>
        </div>

        <form onSubmit={publish} className="mt-8 grid gap-x-12 gap-y-10 lg:grid-cols-2">
          <section className="space-y-5">
            <SectionHeading number="01" title="Property details" />
            <Field id="listing-title" label="Listing title">
              <Input id="listing-title" required minLength={4} maxLength={120} value={form.title} onChange={(event) => update("title", event.target.value)} placeholder="e.g. Bright two-bedroom apartment in Westlands" />
            </Field>
            <div className="grid gap-4 sm:grid-cols-2">
              <SelectField id="property-category" label="Property category" value={form.propertyType} onChange={(value) => {
                const propertyType = value as PropertyCategory;
                update("propertyType", propertyType);
                update("propertySubtype", PROPERTY_SUBTYPES[propertyType][0]);
              }} options={["residential", "office", "commercial"]} />
              <SelectField id="property-subtype" label="Property type" value={form.propertySubtype} onChange={(value) => update("propertySubtype", value)} options={PROPERTY_SUBTYPES[form.propertyType]} />
            </div>
            <Field id="listing-description" label="Description">
              <Textarea id="listing-description" required minLength={30} maxLength={5000} rows={6} value={form.description} onChange={(event) => update("description", event.target.value)} placeholder="Describe the property, its condition, and what makes it stand out." />
            </Field>
          </section>

          <section className="space-y-5">
            <SectionHeading number="02" title="Location" />
            <div className="grid gap-4 sm:grid-cols-2">
              <SelectField id="subcounty" label="Nairobi sub-county" value={form.subcounty} onChange={(value) => update("subcounty", value)} options={marketSubcounties} />
              <Field id="neighborhood" label="Neighborhood">
                <Input id="neighborhood" required minLength={2} maxLength={100} value={form.neighborhood} onChange={(event) => update("neighborhood", event.target.value)} placeholder="e.g. Parklands" />
              </Field>
            </div>
            <p className="flex items-center gap-2 text-xs text-muted-foreground">
              <MapPin className="size-3.5 shrink-0" /> Address will appear as neighborhood, sub-county, Nairobi, Kenya.
            </p>
          </section>

          <section className="space-y-5">
            <SectionHeading number="03" title="Price & size" />
            <div className="grid gap-4 sm:grid-cols-3">
              <SelectField id="listing-type" label="Offer" value={form.listingType} onChange={(value) => update("listingType", value as ListingForm["listingType"])} options={["sale", "rent", "lease"]} />
              <SelectField id="currency" label="Currency" value={form.currency} onChange={(value) => update("currency", value as ListingForm["currency"])} options={["KES", "USD"]} />
              <Field id="price" label="Price">
                <Input id="price" type="number" required min="0.01" max="1000000000000" step="any" value={form.price} onChange={(event) => update("price", event.target.value)} placeholder="Amount" />
              </Field>
            </div>
            <div className="grid gap-4 sm:grid-cols-3">
              <Field id="floor-area" label="Floor area">
                <Input id="floor-area" type="number" required min="0.01" max="1000000" step="any" value={form.floorArea} onChange={(event) => update("floorArea", event.target.value)} placeholder="Area" />
              </Field>
              <SelectField id="area-unit" label="Unit" value={form.areaUnit} onChange={(value) => update("areaUnit", value as ListingForm["areaUnit"])} options={["m²", "ft²"]} />
              <div className="grid grid-cols-2 gap-3">
                <Field id="bedrooms" label="Bedrooms">
                  <Input id="bedrooms" type="number" min="0" max="30" step="1" value={form.bedrooms} onChange={(event) => update("bedrooms", event.target.value)} placeholder="—" />
                </Field>
                <Field id="bathrooms" label="Bathrooms">
                  <Input id="bathrooms" type="number" min="0" max="30" step="1" value={form.bathrooms} onChange={(event) => update("bathrooms", event.target.value)} placeholder="—" />
                </Field>
              </div>
            </div>
          </section>

          <section className="space-y-5">
            <SectionHeading number="04" title="Features & photos" />
            <div className="grid grid-cols-2 gap-x-5 gap-y-3 sm:grid-cols-3">
              {AMENITIES.map((amenity) => {
                const selected = form.amenities.includes(amenity);
                return (
                  <label key={amenity} className="flex min-w-0 items-center gap-2 text-sm text-foreground">
                    <input
                      type="checkbox"
                      checked={selected}
                      onChange={() => update("amenities", selected ? form.amenities.filter((item) => item !== amenity) : [...form.amenities, amenity])}
                      className="size-4 shrink-0 accent-primary"
                    />
                    <span className="min-w-0">{amenity}</span>
                  </label>
                );
              })}
            </div>
            <Field id="photo-links" label="Photo links" hint="Up to six HTTPS links, one per line">
              <Textarea id="photo-links" rows={4} value={form.photoLinks} onChange={(event) => update("photoLinks", event.target.value)} placeholder="https://…" />
            </Field>
            <div className="flex items-center gap-2 text-xs text-muted-foreground">
              <ImagePlus className="size-4" /> Photos will appear in the listing gallery.
            </div>
          </section>

          <div className="flex flex-wrap items-center justify-between gap-4 border-t border-border/60 pt-6 lg:col-span-2">
            <p className="text-sm text-muted-foreground">Your listing will be published under your account.</p>
            <Button type="submit" size="lg" disabled={saving} className="min-w-44 rounded-full">
              {saving ? <Sparkles className="animate-pulse" /> : <><Plus /> Publish listing</>}
            </Button>
          </div>
        </form>
      </main>
    </div>
  );
}

function SectionHeading({ number, title }: { number: string; title: string }) {
  return (
    <h2 className="flex items-center gap-3 font-display text-xl font-semibold">
      <span className="text-sm text-muted-foreground">{number}</span>{title}
    </h2>
  );
}

function Field({ id, label, hint, children }: { id: string; label: string; hint?: string; children: React.ReactNode }) {
  return (
    <div className="min-w-0 space-y-2">
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
        <Label htmlFor={id}>{label}</Label>
        {hint && <span className="text-xs text-muted-foreground">{hint}</span>}
      </div>
      {children}
    </div>
  );
}

function SelectField({ id, label, value, onChange, options }: { id: string; label: string; value: string; onChange: (value: string) => void; options: readonly string[] }) {
  return (
    <div className="min-w-0 space-y-2">
      <Label htmlFor={id}>{label}</Label>
      <Select value={value} onValueChange={onChange}>
        <SelectTrigger id={id} className="h-10">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          {options.map((option) => (
            <SelectItem key={option} value={option}>{option.charAt(0).toUpperCase() + option.slice(1)}</SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );
}