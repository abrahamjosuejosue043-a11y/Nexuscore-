-- Keep the Manager overview aligned with actual JustPay consumer profiles.
-- A person may use both the consumer app and the Manager; Manager membership
-- must not cause their consumer profile or consent to disappear from counts.
CREATE OR REPLACE FUNCTION public.justpay_manager_platform_overview()
RETURNS jsonb
LANGUAGE sql
SECURITY DEFINER
SET search_path TO 'public', 'auth', 'pg_temp'
AS $function$
SELECT jsonb_build_object(
  'consumer_accounts', (
    SELECT count(*)::integer FROM public.justpay_consumer_profiles
  ),
  'consenting_consumers', (
    SELECT count(DISTINCT c.user_id)::integer
    FROM public.justpay_user_consents c
    WHERE c.aggregate_analytics = true AND c.revoked_at IS NULL
  ),
  'purchase_events_total', (
    SELECT count(*)::integer FROM public.justpay_purchase_events
  ),
  'purchase_events_pending', (
    SELECT count(*)::integer FROM public.justpay_purchase_events
    WHERE validation_status IN ('pending', 'needs_review')
  ),
  'purchase_events_validated', (
    SELECT count(*)::integer FROM public.justpay_purchase_events
    WHERE validation_status = 'validated'
  ),
  'purchase_events_rejected', (
    SELECT count(*)::integer FROM public.justpay_purchase_events
    WHERE validation_status = 'rejected'
  ),
  'purchase_items_total', (
    SELECT count(*)::integer FROM public.justpay_purchase_items
  ),
  'stores_total', (
    SELECT count(*)::integer FROM public.justpay_stores
  ),
  'stores_verified', (
    SELECT count(*)::integer FROM public.justpay_stores
    WHERE active = true AND verification_status = 'verified'
  ),
  'stores_pending', (
    SELECT count(*)::integer FROM public.justpay_stores
    WHERE active = true AND verification_status = 'pending'
  ),
  'catalog_products', (
    SELECT count(*)::integer FROM public.manager_catalog_items
    WHERE status = 'active'
  ),
  'data_as_of', now()
);
$function$;
