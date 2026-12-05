-- JustPay consumer intelligence foundation.
-- Consumer location is used only while the app is in use; no background tracking is stored.

create table if not exists public.justpay_user_consents (
  user_id uuid primary key references auth.users(id) on delete cascade,
  consent_version text not null,
  aggregate_analytics boolean not null default false,
  detailed_analytics boolean not null default false,
  location_while_using boolean not null default false,
  granted_at timestamptz,
  revoked_at timestamptz,
  updated_at timestamptz not null default now(),
  constraint justpay_consent_requires_aggregate check (not detailed_analytics or aggregate_analytics)
);

create table if not exists public.justpay_stores (
  id uuid primary key default gen_random_uuid(),
  name text not null check (length(trim(name)) between 2 and 160),
  brand text not null default '',
  address text not null default '',
  city text not null default '',
  state text not null default '',
  postal_code text not null default '',
  latitude double precision,
  longitude double precision,
  verification_status text not null default 'pending'
    check (verification_status in ('pending','verified','rejected')),
  active boolean not null default true,
  created_by uuid references auth.users(id),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint justpay_store_latitude_range check (latitude is null or latitude between -90 and 90),
  constraint justpay_store_longitude_range check (longitude is null or longitude between -180 and 180)
);

create table if not exists public.justpay_purchase_events (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  store_id uuid references public.justpay_stores(id),
  occurred_at timestamptz not null,
  source text not null check (source in ('receipt','manual','barcode')),
  currency char(3) not null default 'BRL' check (currency = 'BRL'),
  total_amount numeric(12,2) check (total_amount is null or total_amount >= 0),
  receipt_fingerprint text,
  sharing_scope text not null check (sharing_scope in ('aggregate','detailed')),
  consent_version text not null,
  validation_status text not null default 'pending'
    check (validation_status in ('pending','validated','rejected','needs_review')),
  created_at timestamptz not null default now(),
  constraint justpay_purchase_fingerprint_length check (receipt_fingerprint is null or length(receipt_fingerprint) <= 128)
);

create table if not exists public.justpay_purchase_items (
  id uuid primary key default gen_random_uuid(),
  event_id uuid not null references public.justpay_purchase_events(id) on delete cascade,
  product_id uuid references public.manager_catalog_items(id),
  product_name_snapshot text not null check (length(trim(product_name_snapshot)) between 1 and 160),
  category_snapshot text not null default 'Geral',
  quantity numeric(12,3) not null check (quantity > 0),
  unit text not null default 'un',
  unit_price numeric(12,2) not null check (unit_price >= 0),
  line_total numeric(12,2) not null check (line_total >= 0),
  created_at timestamptz not null default now()
);

create index if not exists justpay_stores_geo_idx
  on public.justpay_stores (latitude, longitude) where active and verification_status = 'verified';
create index if not exists justpay_stores_city_idx
  on public.justpay_stores (state, city) where active;
create index if not exists justpay_purchase_events_store_time_idx
  on public.justpay_purchase_events (store_id, occurred_at desc) where validation_status = 'validated';
create index if not exists justpay_purchase_events_user_time_idx
  on public.justpay_purchase_events (user_id, occurred_at desc);
create index if not exists justpay_purchase_items_event_idx
  on public.justpay_purchase_items (event_id);
create index if not exists justpay_purchase_items_product_idx
  on public.justpay_purchase_items (product_id);

alter table public.justpay_user_consents enable row level security;
alter table public.justpay_stores enable row level security;
alter table public.justpay_purchase_events enable row level security;
alter table public.justpay_purchase_items enable row level security;

drop policy if exists "users manage own JustPay consent" on public.justpay_user_consents;
create policy "users manage own JustPay consent"
  on public.justpay_user_consents for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

drop policy if exists "authenticated users read verified active stores" on public.justpay_stores;
create policy "authenticated users read verified active stores"
  on public.justpay_stores for select to authenticated
  using (active = true and verification_status = 'verified');

drop policy if exists "active Manager owners manage JustPay stores" on public.justpay_stores;
create policy "active Manager owners manage JustPay stores"
  on public.justpay_stores for all to authenticated
  using (public.justpay_manager_is_owner())
  with check (public.justpay_manager_is_owner());

drop policy if exists "users read own purchase events" on public.justpay_purchase_events;
create policy "users read own purchase events"
  on public.justpay_purchase_events for select to authenticated
  using (user_id = (select auth.uid()));

drop policy if exists "users read own purchase items" on public.justpay_purchase_items;
create policy "users read own purchase items"
  on public.justpay_purchase_items for select to authenticated
  using (exists (
    select 1 from public.justpay_purchase_events e
    where e.id = event_id and e.user_id = (select auth.uid())
  ));

revoke all on public.justpay_user_consents from anon, authenticated;
grant select, insert, update on public.justpay_user_consents to authenticated;
revoke all on public.justpay_stores from anon, authenticated;
grant select, insert, update, delete on public.justpay_stores to authenticated;
revoke all on public.justpay_purchase_events from anon, authenticated;
grant select on public.justpay_purchase_events to authenticated;
revoke all on public.justpay_purchase_items from anon, authenticated;
grant select on public.justpay_purchase_items to authenticated;
