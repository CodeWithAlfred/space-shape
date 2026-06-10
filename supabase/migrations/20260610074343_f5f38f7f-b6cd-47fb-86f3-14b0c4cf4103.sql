
CREATE TABLE public.viewings (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  listing_id text NOT NULL,
  requester_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  owner_id uuid REFERENCES auth.users(id) ON DELETE SET NULL,
  scheduled_at timestamptz NOT NULL,
  mode text NOT NULL DEFAULT 'in_person',
  notes text,
  status text NOT NULL DEFAULT 'requested',
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
GRANT SELECT, INSERT, UPDATE, DELETE ON public.viewings TO authenticated;
GRANT ALL ON public.viewings TO service_role;
ALTER TABLE public.viewings ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Requester or owner can view" ON public.viewings FOR SELECT
  USING (auth.uid() = requester_id OR auth.uid() = owner_id);
CREATE POLICY "Authenticated can request a viewing" ON public.viewings FOR INSERT
  WITH CHECK (auth.uid() = requester_id);
CREATE POLICY "Requester or owner can update" ON public.viewings FOR UPDATE
  USING (auth.uid() = requester_id OR auth.uid() = owner_id);
CREATE POLICY "Requester can cancel" ON public.viewings FOR DELETE
  USING (auth.uid() = requester_id);
CREATE TRIGGER viewings_set_updated_at BEFORE UPDATE ON public.viewings
  FOR EACH ROW EXECUTE FUNCTION public.update_updated_at_column();

CREATE TABLE public.contact_requests (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  listing_id text NOT NULL,
  requester_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  agent_name text,
  agent_email text,
  agent_slug text,
  property_title text,
  body text NOT NULL,
  status text NOT NULL DEFAULT 'new',
  created_at timestamptz NOT NULL DEFAULT now()
);
GRANT SELECT, INSERT, UPDATE, DELETE ON public.contact_requests TO authenticated;
GRANT ALL ON public.contact_requests TO service_role;
ALTER TABLE public.contact_requests ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Requester sees own contact requests" ON public.contact_requests FOR SELECT
  USING (auth.uid() = requester_id);
CREATE POLICY "Authenticated can send a contact request" ON public.contact_requests FOR INSERT
  WITH CHECK (auth.uid() = requester_id);
