-- Enforce the Shopper Insights minimum disclosure cohort of 30 unique consumers.
alter table public.manager_commercial_history
  drop constraint if exists manager_commercial_history_minimum_distinct_users_check;

alter table public.manager_commercial_history
  add constraint manager_commercial_history_minimum_distinct_users_check
  check (minimum_distinct_users >= 30);

create or replace function public.justpay_manager_commercial_intelligence(
  p_minimum_users integer default 30,
  p_period_start timestamp with time zone default (now() - interval '90 days'),
  p_period_end timestamp with time zone default now()
)
returns jsonb
language sql
security definer
set search_path to ''
as $function$
with settings as (
  select greatest(coalesce(p_minimum_users, 30), 30) as min_users,
         coalesce(p_period_start, now() - interval '90 days') as period_start,
         coalesce(p_period_end, now()) as period_end
),
eligible_events as (
  select e.id, e.user_id, e.store_id, e.occurred_at, e.total_amount
  from public.justpay_purchase_events e
  join public.justpay_user_consents c on c.user_id = e.user_id
  cross join settings s
  where e.validation_status = 'validated'
    and e.sharing_scope in ('aggregate', 'detailed')
    and c.aggregate_analytics = true
    and c.granted_at is not null
    and c.revoked_at is null
    and e.occurred_at >= s.period_start
    and e.occurred_at < s.period_end
),
eligible_store_events as (
  select e.*
  from eligible_events e
  join public.justpay_stores st on st.id = e.store_id
  where st.active = true and st.verification_status = 'verified'
),
cohort as (
  select count(distinct user_id)::integer as distinct_users,
         count(*)::integer as validated_purchase_events
  from eligible_events
),
store_stats as (
  select e.store_id,
         count(distinct e.user_id)::integer as distinct_users,
         count(*)::integer as validated_purchase_events,
         round(coalesce(sum(e.total_amount), 0), 2) as aggregate_sales_total_brl,
         max(e.occurred_at) as last_purchase_at
  from eligible_store_events e
  group by e.store_id
  having count(distinct e.user_id) >= (select min_users from settings)
),
store_rows as (
  select coalesce(jsonb_agg(jsonb_build_object(
    'store_id', st.id,
    'store_name', st.name,
    'brand', st.brand,
    'city', st.city,
    'state', st.state,
    'latitude', st.latitude,
    'longitude', st.longitude,
    'distinct_users', ss.distinct_users,
    'validated_purchase_events', ss.validated_purchase_events,
    'aggregate_sales_total_brl', ss.aggregate_sales_total_brl,
    'last_purchase_at', ss.last_purchase_at
  ) order by ss.validated_purchase_events desc), '[]'::jsonb) as items
  from store_stats ss
  join public.justpay_stores st on st.id = ss.store_id
),
region_stats as (
  select st.state,
         case
           when upper(st.state) in ('AC','AP','AM','PA','RO','RR','TO') then 'Norte'
           when upper(st.state) in ('AL','BA','CE','MA','PB','PE','PI','RN','SE') then 'Nordeste'
           when upper(st.state) in ('DF','GO','MT','MS') then 'Centro-Oeste'
           when upper(st.state) in ('ES','MG','RJ','SP') then 'Sudeste'
           when upper(st.state) in ('PR','RS','SC') then 'Sul'
           else 'Não identificado'
         end as region,
         count(distinct e.user_id)::integer as distinct_users,
         count(*)::integer as validated_purchase_events,
         count(distinct e.store_id)::integer as stores_with_data
  from eligible_store_events e
  join public.justpay_stores st on st.id = e.store_id
  group by st.state
  having count(distinct e.user_id) >= (select min_users from settings)
),
region_rows as (
  select coalesce(jsonb_agg(jsonb_build_object(
    'state', state,
    'region', region,
    'distinct_users', distinct_users,
    'validated_purchase_events', validated_purchase_events,
    'stores_with_data', stores_with_data
  ) order by validated_purchase_events desc), '[]'::jsonb) as items
  from region_stats
),
city_stats as (
   select st.city, st.state,
          count(distinct e.user_id)::integer as distinct_users,
          count(*)::integer as validated_purchase_events,
          count(distinct e.store_id)::integer as stores_with_data,
          round(coalesce(sum(e.total_amount), 0), 2) as aggregate_sales_total_brl
   from eligible_store_events e
   join public.justpay_stores st on st.id = e.store_id
   where nullif(trim(st.city), '') is not null
   group by st.city, st.state
   having count(distinct e.user_id) >= (select min_users from settings)
 ),
 city_rows as (
   select coalesce(jsonb_agg(jsonb_build_object(
     'city', city, 'state', state, 'distinct_users', distinct_users,
     'validated_purchase_events', validated_purchase_events,
     'stores_with_data', stores_with_data,
     'aggregate_sales_total_brl', aggregate_sales_total_brl
   ) order by validated_purchase_events desc), '[]'::jsonb) as items
   from city_stats
 ),
 city_brand_stats as (
   select st.city, st.state, st.brand,
          count(distinct e.user_id)::integer as distinct_users,
          count(*)::integer as validated_purchase_events,
          count(distinct e.store_id)::integer as stores_with_data,
          round(coalesce(sum(e.total_amount), 0), 2) as aggregate_sales_total_brl
   from eligible_store_events e
   join public.justpay_stores st on st.id = e.store_id
   where nullif(trim(st.city), '') is not null and nullif(trim(st.brand), '') is not null
   group by st.city, st.state, st.brand
   having count(distinct e.user_id) >= (select min_users from settings)
 ),
 city_brand_rows as (
   select coalesce(jsonb_agg(jsonb_build_object(
     'city', city, 'state', state, 'brand', brand, 'distinct_users', distinct_users,
     'validated_purchase_events', validated_purchase_events,
     'stores_with_data', stores_with_data,
     'aggregate_sales_total_brl', aggregate_sales_total_brl
   ) order by validated_purchase_events desc), '[]'::jsonb) as items
   from city_brand_stats
 ),
 product_stats as (
  select e.store_id,
         i.product_name_snapshot,
         i.category_snapshot,
         count(distinct e.user_id)::integer as distinct_users,
         round(sum(i.quantity), 3) as quantity_total,
         round(avg(i.unit_price), 2) as average_unit_price_brl,
         round(percentile_disc(0.25) within group (order by i.unit_price)::numeric, 2) as price_band_low_brl,
         round(percentile_disc(0.75) within group (order by i.unit_price)::numeric, 2) as price_band_high_brl
  from eligible_store_events e
  join public.justpay_purchase_items i on i.event_id = e.id
  where i.unit_price >= 0
  group by e.store_id, i.product_name_snapshot, i.category_snapshot
  having count(distinct e.user_id) >= (select min_users from settings)
),
product_rows as (
  select coalesce(jsonb_agg(jsonb_build_object(
    'store_id', st.id,
    'store_name', st.name,
    'product_name', ps.product_name_snapshot,
    'category', ps.category_snapshot,
    'distinct_users', ps.distinct_users,
    'quantity_total', ps.quantity_total,
    'average_unit_price_brl', ps.average_unit_price_brl,
    'price_band_low_brl', ps.price_band_low_brl,
    'price_band_high_brl', ps.price_band_high_brl
  ) order by ps.distinct_users desc, ps.product_name_snapshot), '[]'::jsonb) as items
  from product_stats ps
  join public.justpay_stores st on st.id = ps.store_id
)
select jsonb_build_object(
  'stores', sr.items,
   'regions', rr.items,
   'cities', cr.items,
   'city_brands', cbr.items,
   'products', pr.items,
  'distinct_consumers', case when c.distinct_users >= s.min_users then c.distinct_users else null end,
  'events_analyzed', case when c.distinct_users >= s.min_users then c.validated_purchase_events else null end,
  'minimum_distinct_users', s.min_users,
  'period_start', s.period_start,
  'period_end', s.period_end,
  'data_status', case
    when jsonb_array_length(sr.items) > 0 or jsonb_array_length(rr.items) > 0 or jsonb_array_length(cr.items) > 0 or jsonb_array_length(cbr.items) > 0 or jsonb_array_length(pr.items) > 0 then 'available'
    when c.validated_purchase_events > 0 then 'suppressed'
    else 'empty'
  end,
  'message', 'Indicadores comerciais agregados. Grupos com menos de 30 consumidores distintos são suprimidos.'
)
from store_rows sr
cross join region_rows rr
cross join city_rows cr
cross join city_brand_rows cbr
cross join product_rows pr
cross join cohort c
cross join settings s;
$function$;

revoke all on function public.justpay_manager_commercial_intelligence(integer, timestamp with time zone, timestamp with time zone) from public, anon, authenticated;
grant execute on function public.justpay_manager_commercial_intelligence(integer, timestamp with time zone, timestamp with time zone) to service_role;
