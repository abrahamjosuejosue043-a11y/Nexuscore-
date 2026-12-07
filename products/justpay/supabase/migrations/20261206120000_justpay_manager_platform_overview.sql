-- Aggregate-only operational overview for the JustPay Manager.
-- Excludes Manager team accounts and never returns consumer-level identities.

create or replace function public.justpay_manager_platform_overview()
returns jsonb
language sql
security definer
set search_path = public, auth, pg_temp
as $$
select jsonb_build_object(
  'consumer_accounts', (
    select count(*)::integer
    from auth.users u
    where not exists (
      select 1 from public.manager_memberships m where m.auth_user_id = u.id
    )
  ),
  'consenting_consumers', (
    select count(*)::integer
    from public.justpay_user_consents c
    where c.aggregate_analytics = true and c.revoked_at is null
      and not exists (
        select 1 from public.manager_memberships m where m.auth_user_id = c.user_id
      )
  ),
  'purchase_events_total', (select count(*)::integer from public.justpay_purchase_events),
  'purchase_events_pending', (
    select count(*)::integer from public.justpay_purchase_events
    where validation_status in ('pending', 'needs_review')
  ),
  'purchase_events_validated', (
    select count(*)::integer from public.justpay_purchase_events
    where validation_status = 'validated'
  ),
  'purchase_events_rejected', (
    select count(*)::integer from public.justpay_purchase_events
    where validation_status = 'rejected'
  ),
  'purchase_items_total', (select count(*)::integer from public.justpay_purchase_items),
  'stores_total', (select count(*)::integer from public.justpay_stores),
  'stores_verified', (
    select count(*)::integer from public.justpay_stores
    where active = true and verification_status = 'verified'
  ),
  'stores_pending', (
    select count(*)::integer from public.justpay_stores
    where active = true and verification_status = 'pending'
  ),
  'catalog_products', (
    select count(*)::integer from public.manager_catalog_items where status = 'active'
  ),
  'data_as_of', now()
);
$$;

revoke all on function public.justpay_manager_platform_overview() from public, anon, authenticated;
grant execute on function public.justpay_manager_platform_overview() to service_role;
