-- Short-lived precise consumer location shared only during an explicitly consented app session.
-- The API accesses this table with the service role; client roles receive no direct access.
CREATE TABLE IF NOT EXISTS public.justpay_consumer_location_sessions (
    user_id uuid PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    latitude double precision NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude double precision NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    accuracy_m double precision CHECK (accuracy_m IS NULL OR accuracy_m BETWEEN 0 AND 100000),
    captured_at timestamptz NOT NULL,
    expires_at timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT justpay_consumer_location_expiry_after_capture
        CHECK (expires_at > captured_at)
);

CREATE INDEX IF NOT EXISTS justpay_consumer_location_expiry_idx
    ON public.justpay_consumer_location_sessions (expires_at);

ALTER TABLE public.justpay_consumer_location_sessions ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.justpay_consumer_location_sessions FROM anon, authenticated;
GRANT ALL ON TABLE public.justpay_consumer_location_sessions TO service_role;

COMMENT ON TABLE public.justpay_consumer_location_sessions IS
'Precise consumer location for owner-only operational view; expires from Manager visibility after 10 minutes, is purged on subsequent location API activity, and is deleted immediately when location consent is revoked.';
