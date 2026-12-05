-- Scale privacy-preserving Manager intelligence aggregation in PostgreSQL.
-- Minimum cohort size is enforced inside the database and cannot be lowered below 10.

create or replace function public.justpay_manager_commercial_intelligence(
  p_minimum_users integer default 10,
  p_period_start timestamptz default now() - interval '90 days',
  p_period_end timestamptz default now()
)
returns jsonb
language sql
security definer
set search_path = public, pg_temp
as $$
with settings as (
  select greatest(coalesce(p_minimum_users, 10), 10) as min_users,
         coalesce(p_period_start, now() - interval '90 days') as period_start,
         coalesce(p_period_end, now()) as period_end
),
eligible_events as (
  select e.id, e.user_id, e.store_id, e.occurred_at, e.total_amount
  from public.justpay_purchase_events e
  join public.justpay_user_consents c on c.user_id = e.user_id
  cross join settings s
  where e.validation_status = 'validated'
    and c.aggregate_analytics = true
    and c.revoked_at is null
    and e.occurred_at >= s.period_start
    and e.occurred_at < s.period_end
),
store_stats as (
  select e.store_id, count(distinct e.user_id)::integer as distinct_users,
         count(*)::integer as validated_purchase_events,
         round(coalesce(sum(e.total_amount), 0), 2) as aggregate_sales_total_brl,
         max(e.occurred_at) as last_purchase_at
  from eligible_events e
  where e.store_id is not null
  group by e.store_id
  having count(distinct e.user_id) >= (select min_users from settings)
),
store_rows as (
  select coalesce(jsonb_agg(jsonb_build_object(
    'store_id', st.id, 'store_name', st.name, 'city', st.city, 'state', st.state,
    'latitude', st.latitude, 'longitude', st.longitude,
    'distinct_users', ss.distinct_users, 'validated_purchase_events', ss.validated_purchase_events,
    'aggregate_sales_total_brl', ss.aggregate_sales_total_brl, 'last_purchase_at', ss.last_purchase_at
  ) order by ss.validated_purchase_events desc), '[]'::jsonb) as items
  from store_stats ss join public.justpay_stores st on st.id = ss.store_id
  where st.active = true and st.verification_status = 'verified'
),
product_stats as (
  select e.store_id, i.product_name_snapshot, i.category_snapshot,
         count(distinct e.user_id)::integer as distinct_users,
         round(sum(i.quantity), 3) as quantity_total, round(avg(i.unit_price), 2) as average_unit_price_brl
  from eligible_events e join public.justpay_purchase_items i on i.event_id = e.id
  where e.store_id is not null
  group by e.store_id, i.product_name_snapshot, i.category_snapshot
  having count(distinct e.user_id) >= (select min_users from settings)
),
product_rows as (
  select coalesce(jsonb_agg(jsonb_build_object(
    'store_id', st.id, 'store_name', st.name, 'product_name', ps.product_name_snapshot,
    'category', ps.category_snapshot, 'distinct_users', ps.distinct_users,
    'quantity_total', ps.quantity_total, 'average_unit_price_brl', ps.average_unit_price_brl
  ) order by ps.distinct_users desc), '[]'::jsonb) as items
  from product_stats ps join public.justpay_stores st on st.id = ps.store_id
  where st.active = true and st.verification_status = 'verified'
)
select jsonb_build_object(
  'stores', sr.items, 'products', pr.items,
  'events_analyzed', (select count(*)::integer from eligible_events),
  'minimum_distinct_users', (select min_users from settings),
  'period_start', (select period_start from settings),
  'period_end', (select period_end from settings),
  'data_status', case when jsonb_array_length(sr.items) > 0 or jsonb_array_length(pr.items) > 0 then 'available'
                      when exists (select 1 from eligible_events) then 'suppressed' else 'empty' end,
  'message', 'Resultados comerciais agregados; grupos com menos de 10 consumidores distintos são suprimidos.'
)
from store_rows sr cross join product_rows pr;
$$;

revoke all on function public.justpay_manager_commercial_intelligence(integer, timestamptz, timestamptz) from public, anon, authenticated;
grant execute on function public.justpay_manager_commercial_intelligence(integer, timestamptz, timestamptz) to service_role;
