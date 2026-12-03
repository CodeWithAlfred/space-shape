ALTER TABLE public.listing_comments
ADD COLUMN parent_id uuid;

ALTER TABLE public.listing_comments
ADD CONSTRAINT listing_comments_parent_id_fkey
FOREIGN KEY (parent_id) REFERENCES public.listing_comments(id) ON DELETE SET NULL;

CREATE INDEX listing_comments_listing_parent_created_idx
ON public.listing_comments (listing_id, parent_id, created_at);

CREATE OR REPLACE FUNCTION public.validate_listing_comment_parent()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
DECLARE
  parent_listing_id text;
  has_cycle boolean;
BEGIN
  IF NEW.parent_id IS NULL THEN
    RETURN NEW;
  END IF;

  SELECT listing_id
  INTO parent_listing_id
  FROM public.listing_comments
  WHERE id = NEW.parent_id;

  IF NOT FOUND OR parent_listing_id IS DISTINCT FROM NEW.listing_id THEN
    RAISE EXCEPTION 'A reply must belong to the same listing as its parent comment.';
  END IF;

  WITH RECURSIVE ancestors(comment_id, parent_id) AS (
    SELECT id, parent_id
    FROM public.listing_comments
    WHERE id = NEW.parent_id
    UNION
    SELECT parent.id, parent.parent_id
    FROM public.listing_comments AS parent
    JOIN ancestors AS child ON parent.id = child.parent_id
  )
  SELECT EXISTS (
    SELECT 1 FROM ancestors WHERE comment_id = NEW.id
  ) INTO has_cycle;

  IF has_cycle THEN
    RAISE EXCEPTION 'A comment cannot be nested beneath one of its own replies.';
  END IF;

  RETURN NEW;
END;
$$;

REVOKE ALL ON FUNCTION public.validate_listing_comment_parent() FROM PUBLIC, anon, authenticated;

CREATE TRIGGER listing_comments_validate_parent
BEFORE INSERT OR UPDATE OF parent_id, listing_id
ON public.listing_comments
FOR EACH ROW
EXECUTE FUNCTION public.validate_listing_comment_parent();

CREATE OR REPLACE VIEW public.public_listing_comments WITH (security_barrier = true) AS
SELECT id, listing_id, author_id, body, created_at, parent_id
FROM public.listing_comments;