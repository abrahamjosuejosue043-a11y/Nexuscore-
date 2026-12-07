create or replace function public.justpay_manager_specific_indicators(
  p_minimum_users integer default 30,
  p_period_start timestamptz default (now() - interval '90 days'),
  p_period_end timestamptz default now(),
  p_state text default null,
  p_city text default null,
  p_brand text default null,
  p_store_id uuid default null,
  p_category text default null,
  p_region text default null
)
returns jsonb
language sql
security definer
set search_path = ''
as $function$
with settings as (
  select greatest(coalesce(p_minimum_users, 30), 30) as min_users,
         coalesce(p_period_start, now() - interval '90 days') as period_start,
         coalesce(p_period_end, now()) as period_end,
         nullif(upper(trim(p_state)), '') as state_filter,
         nullif(trim(p_city), '') as city_filter,
         nullif(trim(p_brand), '') as brand_filter,
         p_store_id as store_filter,
         nullif(trim(p_category), '') as category_filter,
         nullif(trim(p_region), '') as region_filter
),
eligible as (
  select e.id, e.user_id, e.store_id, e.occurred_at,
         i.product_name_snapshot, i.category_snapshot, i.quantity, i.unit,
         i.unit_price, i.line_total, st.city, st.state, st.brand
  from public.justpay_purchase_events e
  join public.justpay_user_consents c on c.user_id = e.user_id
  join public.justpay_stores st on st.id = e.store_id
  join public.justpay_purchase_items i on i.event_id = e.id
  cross join settings s
  where e.validation_status = 'validated'
    and e.sharing_scope in ('aggregate', 'detailed')
    and c.aggregate_analytics = true and c.granted_at is not null and c.revoked_at is null
    and st.active = true and st.verification_status = 'verified'
    and e.occurred_at >= s.period_start and e.occurred_at < s.period_end
    and (s.state_filter is null or upper(st.state) = s.state_filter)
    and (s.city_filter is null or lower(trim(st.city)) = lower(s.city_filter))
    and (s.brand_filter is null or lower(trim(st.brand)) = lower(s.brand_filter))
    and (s.store_filter is null or st.id = s.store_filter)
    and (s.category_filter is null or lower(trim(i.category_snapshot)) = lower(s.category_filter))
    and (s.region_filter is null or
      case
        when upper(st.state) in ('AC','AP','AM','PA','RO','RR','TO') then 'Norte'
        when upper(st.state) in ('AL','BA','CE','MA','PB','PE','PI','RN','SE') then 'Nordeste'
        when upper(st.state) in ('DF','GO','MT','MS') then 'Centro-Oeste'
        when upper(st.state) in ('ES','MG','RJ','SP') then 'Sudeste'
        when upper(st.state) in ('PR','RS','SC') then 'Sul'
        else 'Não identificado'
      end = s.region_filter)
),
cohort as (
  select count(distinct user_id)::integer as distinct_users,
         count(distinct id)::integer as purchase_events from eligible
),
category_stats as (
  select coalesce(category_snapshot, 'Geral') as category,
         count(distinct user_id)::integer as distinct_users,
         count(distinct id)::integer as purchase_events,
         round(sum(line_total), 2) as sales_total_brl,
         round(sum(quantity), 3) as quantity_total,
         round(avg(unit_price), 2) as average_unit_price_brl,
         round(percentile_disc(0.25) within group (order by unit_price)::numeric, 2) as price_p25_brl,
         round(percentile_disc(0.75) within group (order by unit_price)::numeric, 2) as price_p75_brl
  from eligible group by coalesce(category_snapshot, 'Geral')
  having count(distinct user_id) >= (select min_users from settings)
),
category_rows as (
  select coalesce(jsonb_agg(jsonb_build_object(
    'category', category, 'distinct_users', distinct_users, 'purchase_events', purchase_events,
    'sales_total_brl', sales_total_brl, 'quantity_total', quantity_total,
    'average_unit_price_brl', average_unit_price_brl, 'price_p25_brl', price_p25_brl,
    'price_p75_brl', price_p75_brl
  ) order by sales_total_brl desc), '[]'::jsonb) as items from category_stats
),
product_stats as (
  select coalesce(category_snapshot, 'Geral') as category,
         product_name_snapshot as product_name,
         count(distinct user_id)::integer as distinct_users,
         count(distinct id)::integer as purchase_events,
         round(sum(line_total), 2) as sales_total_brl,
         round(sum(quantity), 3) as quantity_total,
         round(avg(unit_price), 2) as average_unit_price_brl,
         round(percentile_disc(0.25) within group (order by unit_price)::numeric, 2) as price_p25_brl,
         round(percentile_disc(0.75) within group (order by unit_price)::numeric, 2) as price_p75_brl
  from eligible group by coalesce(category_snapshot, 'Geral'), product_name_snapshot
  having count(distinct user_id) >= (select min_users from settings)
),
product_rows as (
  select coalesce(jsonb_agg(jsonb_build_object(
    'category', category, 'product_name', product_name, 'distinct_users', distinct_users,
    'purchase_events', purchase_events, 'sales_total_brl', sales_total_brl,
    'quantity_total', quantity_total, 'average_unit_price_brl', average_unit_price_brl,
    'price_p25_brl', price_p25_brl, 'price_p75_brl', price_p75_brl
  ) order by sales_total_brl desc), '[]'::jsonb) as items from product_stats
)
select jsonb_build_object(
  'data_status', case
    when c.distinct_users < s.min_users and c.purchase_events = 0 then 'empty'
    when c.distinct_users < s.min_users then 'suppressed'
    when jsonb_array_length(cr.items) > 0 or jsonb_array_length(pr.items) > 0 then 'available'
    else 'suppressed' end,
  'minimum_distinct_users', s.min_users,
  'distinct_consumers', case when c.distinct_users >= s.min_users then c.distinct_users else null end,
  'purchase_events', case when c.distinct_users >= s.min_users then c.purchase_events else null end,
  'period_start', s.period_start, 'period_end', s.period_end,
  'categories', case when c.distinct_users >= s.min_users then cr.items else '[]'::jsonb end,
  'products', case when c.distinct_users >= s.min_users then pr.items else '[]'::jsonb end,
  'filters', jsonb_build_object('state', s.state_filter, 'city', s.city_filter, 'brand', s.brand_filter,
    'store_id', s.store_filter, 'category', s.category_filter, 'region', s.region_filter),
  'message', 'Indicadores agregados de compras validadas e consentidas. Grupos com menos de 30 consumidores distintos são suprimidos.'
)
from cohort c cross join settings s cross join category_rows cr cross join product_rows pr;
$function$;
revoke all on function public.justpay_manager_specific_indicators(integer, timestamptz, timestamptz, text, text, text, uuid, text, text) from public, anon, authenticated;
grant execute on function public.justpay_manager_specific_indicators(integer, timestamptz, timestamptz, text, text, text, uuid, text, text) to service_role;