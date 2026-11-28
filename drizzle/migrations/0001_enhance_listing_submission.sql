ALTER TABLE public.listings
  ADD COLUMN IF NOT EXISTS neighborhood text,
  ADD COLUMN IF NOT EXISTS subcounty text,
  ADD COLUMN IF NOT EXISTS property_subtype text,
  ADD COLUMN IF NOT EXISTS bedrooms integer,
  ADD COLUMN IF NOT EXISTS bathrooms integer,
  ADD COLUMN IF NOT EXISTS floor_area numeric(12, 2),
  ADD COLUMN IF NOT EXISTS area_unit text,
  ADD COLUMN IF NOT EXISTS amenities text[] NOT NULL DEFAULT ARRAY[]::text[],
  ADD COLUMN IF NOT EXISTS gallery_urls text[] NOT NULL DEFAULT ARRAY[]::text[];

CREATE OR REPLACE FUNCTION public.validate_listing_submission()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = public
AS $$
DECLARE
  image_url text;
  allowed_amenities text[] := ARRAY['Parking', '24-hour security', 'Backup generator', 'Borehole water', 'Elevator', 'Swimming pool', 'Gym', 'Garden', 'Fibre internet', 'Balcony', 'In-unit laundry', 'Conference room', 'Loading bay', 'Air conditioning'];
BEGIN
  -- Preserve older records if a later status-only edit touches a listing created before this form existed.
  IF TG_OP = 'UPDATE'
    AND OLD.neighborhood IS NULL
    AND OLD.subcounty IS NULL
    AND NEW.neighborhood IS NULL
    AND NEW.subcounty IS NULL THEN
    RETURN NEW;
  END IF;

  IF NEW.title IS NULL OR length(btrim(NEW.title)) < 4 OR length(btrim(NEW.title)) > 120 THEN
    RAISE EXCEPTION 'Listing title must contain 4 to 120 characters';
  END IF;
  IF NEW.description IS NULL OR length(btrim(NEW.description)) < 30 OR length(NEW.description) > 5000 THEN
    RAISE EXCEPTION 'Listing description must contain 30 to 5000 characters';
  END IF;
  IF NEW.property_type NOT IN ('residential', 'office', 'commercial') THEN
    RAISE EXCEPTION 'Choose a supported property category';
  END IF;
  IF NOT (
    (NEW.property_type = 'residential' AND NEW.property_subtype = ANY(ARRAY['Apartment', 'Bedsitter', 'Studio', 'Maisonette', 'Townhouse', 'Bungalow', 'Villa', 'Penthouse', 'Duplex', 'Cottage', 'Other residential']))
    OR (NEW.property_type = 'office' AND NEW.property_subtype = ANY(ARRAY['Private office', 'Co-working suite', 'Office floor', 'Office tower', 'Other office']))
    OR (NEW.property_type = 'commercial' AND NEW.property_subtype = ANY(ARRAY['Retail storefront', 'Warehouse', 'Restaurant', 'Mixed-use', 'Industrial space', 'Other commercial']))
  ) THEN
    RAISE EXCEPTION 'Choose a property subtype that matches its category';
  END IF;
  IF NEW.listing_type NOT IN ('sale', 'rent', 'lease') THEN
    RAISE EXCEPTION 'Choose sale, rent, or lease';
  END IF;
  IF NEW.price IS NULL OR NEW.price <= 0 OR NEW.price > 1000000000000 THEN
    RAISE EXCEPTION 'Price must be greater than zero and within the supported range';
  END IF;
  IF NEW.currency NOT IN ('KES', 'USD') THEN
    RAISE EXCEPTION 'Choose KES or USD';
  END IF;
  IF NEW.neighborhood IS NULL OR length(btrim(NEW.neighborhood)) < 2 OR length(NEW.neighborhood) > 100 OR NEW.neighborhood ~ '[[:cntrl:]]' THEN
    RAISE EXCEPTION 'Enter a valid Nairobi neighborhood';
  END IF;
  IF NEW.subcounty NOT IN ('Dagoretti North', 'Dagoretti South', 'Embakasi Central', 'Embakasi East', 'Embakasi North', 'Embakasi South', 'Embakasi West', 'Kamukunji', 'Kasarani', 'Kibra', 'Lang''ata', 'Makadara', 'Mathare', 'Roysambu', 'Ruaraka', 'Starehe', 'Westlands') THEN
    RAISE EXCEPTION 'Choose one of Nairobi County''s 17 sub-counties';
  END IF;
  IF NEW.floor_area IS NULL OR NEW.floor_area <= 0 OR NEW.floor_area > 1000000 THEN
    RAISE EXCEPTION 'Floor area must be greater than zero and within the supported range';
  END IF;
  IF NEW.area_unit NOT IN ('m²', 'ft²') THEN
    RAISE EXCEPTION 'Choose square metres or square feet';
  END IF;
  IF NEW.bedrooms IS NOT NULL AND (NEW.bedrooms < 0 OR NEW.bedrooms > 30) THEN
    RAISE EXCEPTION 'Bedroom count must be between 0 and 30';
  END IF;
  IF NEW.bathrooms IS NOT NULL AND (NEW.bathrooms < 0 OR NEW.bathrooms > 30) THEN
    RAISE EXCEPTION 'Bathroom count must be between 0 and 30';
  END IF;
  IF coalesce(cardinality(NEW.amenities), 0) > 14 OR EXISTS (
    SELECT 1 FROM unnest(coalesce(NEW.amenities, ARRAY[]::text[])) AS item
    WHERE item <> ALL(allowed_amenities)
  ) THEN
    RAISE EXCEPTION 'Choose from the supported property features';
  END IF;
  IF coalesce(cardinality(NEW.gallery_urls), 0) > 6 THEN
    RAISE EXCEPTION 'A listing can include up to six photo links';
  END IF;
  FOREACH image_url IN ARRAY coalesce(NEW.gallery_urls, ARRAY[]::text[]) LOOP
    IF length(image_url) > 2048 OR image_url !~* '^https://[^[:space:]]+$' THEN
      RAISE EXCEPTION 'Photo links must be secure HTTPS URLs';
    END IF;
  END LOOP;

  NEW.title := btrim(NEW.title);
  NEW.description := btrim(NEW.description);
  NEW.neighborhood := btrim(NEW.neighborhood);
  NEW.location := NEW.neighborhood || ', ' || NEW.subcounty || ', Nairobi, Kenya';
  NEW.cover_url := CASE WHEN coalesce(cardinality(NEW.gallery_urls), 0) > 0 THEN NEW.gallery_urls[1] ELSE NULL END;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS validate_listing_submission ON public.listings;
CREATE TRIGGER validate_listing_submission
BEFORE INSERT OR UPDATE ON public.listings
FOR EACH ROW
EXECUTE FUNCTION public.validate_listing_submission();