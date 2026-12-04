DROP POLICY IF EXISTS "Authors delete their comments" ON public.listing_comments;
CREATE POLICY "Authors delete their comments"
ON public.listing_comments
FOR DELETE
TO authenticated
USING (auth.uid() = author_id);

DROP POLICY IF EXISTS "Authors update their comments" ON public.listing_comments;
CREATE POLICY "Authors update their comments"
ON public.listing_comments
FOR UPDATE
TO authenticated
USING (auth.uid() = author_id)
WITH CHECK (auth.uid() = author_id);