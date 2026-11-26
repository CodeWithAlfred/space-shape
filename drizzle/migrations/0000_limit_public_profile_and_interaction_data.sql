DROP POLICY IF EXISTS "Follows viewable by everyone" ON public.follows;
CREATE POLICY "Participants can read follow relationships"
ON public.follows
FOR SELECT
TO authenticated
USING (auth.uid() = follower_id OR auth.uid() = followee_id);

DROP POLICY IF EXISTS "Profiles are viewable by everyone" ON public.profiles;
CREATE POLICY "Users can read their own profile"
ON public.profiles
FOR SELECT
TO authenticated
USING (auth.uid() = id);

DROP POLICY IF EXISTS "Comments viewable by everyone" ON public.listing_comments;
CREATE POLICY "Authors can read their own comments"
ON public.listing_comments
FOR SELECT
TO authenticated
USING (auth.uid() = author_id);

REVOKE SELECT ON TABLE public.follows FROM PUBLIC, anon;
GRANT SELECT ON TABLE public.follows TO authenticated;
REVOKE SELECT ON TABLE public.profiles FROM PUBLIC, anon;
GRANT SELECT ON TABLE public.profiles TO authenticated;
REVOKE SELECT ON TABLE public.listing_comments FROM PUBLIC, anon;
GRANT SELECT ON TABLE public.listing_comments TO authenticated;

CREATE OR REPLACE VIEW public.public_profiles WITH (security_barrier = true) AS
SELECT id, full_name, username, avatar_url, headline, bio, career,
       agency_name, agency_slug, location, website
FROM public.profiles;

CREATE OR REPLACE VIEW public.public_follows WITH (security_barrier = true) AS
SELECT follower_id, followee_id
FROM public.follows;

CREATE OR REPLACE VIEW public.public_listing_comments WITH (security_barrier = true) AS
SELECT id, listing_id, author_id, body, created_at
FROM public.listing_comments;

REVOKE ALL ON public.public_profiles FROM PUBLIC, anon, authenticated;
GRANT SELECT ON public.public_profiles TO anon, authenticated;
REVOKE ALL ON public.public_follows FROM PUBLIC, anon, authenticated;
GRANT SELECT ON public.public_follows TO anon, authenticated;
REVOKE ALL ON public.public_listing_comments FROM PUBLIC, anon, authenticated;
GRANT SELECT ON public.public_listing_comments TO anon, authenticated;