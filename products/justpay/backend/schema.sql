-- JustPay.AI initial Supabase schema.
-- Apply only to a dedicated development Supabase project after review.
-- Do NOT apply to the existing Nexuscore database.
-- Supabase Auth owns credentials; this schema never stores passwords.

create extension if not exists pgcrypto;

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  public_id text not null unique default ('JP-' || upper(substr(replace(gen_random_uuid()::text, '-', ''), 1, 12))),
  display_name text,
  locale text not null default 'pt-BR',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.user_consents (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  purpose text not null check (purpose in (
    'terms_acceptance',
    'privacy_notice',
    'collective_price_analytics',
    'commercial_aggregates',
    'voluntary_funding_information'
  )),
  document_version text not null,
  granted boolean not null,
  captured_at timestamptz not null default now(),
  capture_channel text not null default 'app_registration',
  evidence jsonb not null default '{}'::jsonb
);

create index if not exists idx_user_consents_user_purpose_time
  on public.user_consents(user_id, purpose, captured_at desc);

create table if not exists public.manager_memberships (
  id uuid primary key default gen_random_uuid(),
  auth_user_id uuid not null unique references auth.users(id) on delete cascade,
  role text not null check (role in ('owner', 'admin', 'finance', 'analyst', 'support')),
  active boolean not null default true,
  invited_by uuid references auth.users(id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- Immutable aggregate KPI snapshots. Personal or household purchase data is not stored here.
create table if not exists public.manager_metric_snapshots (
  id uuid primary key default gen_random_uuid(),
  metric_key text not null,
  metric_label text not null,
  metric_value numeric not null,
  unit text not null default 'count',
  period_start date,
  period_end date,
  source text not null,
  status text not null default 'observed'
    check (status in ('observed', 'estimated', 'target')),
  notes text,
  recorded_at timestamptz not null default now(),
  recorded_by uuid references auth.users(id) on delete set null,
  check (period_start is null or period_end is null or period_start <= period_end)
);

create index if not exists idx_manager_metric_snapshots_key_time
  on public.manager_metric_snapshots(metric_key, recorded_at desc);

create unique index if not exists idx_one_active_manager_owner
  on public.manager_memberships(role) where role = 'owner' and active = true;

create or replace function public.current_manager_role()
returns text
language sql
stable
security definer
set search_path = public
as $$
  select role
  from public.manager_memberships
  where auth_user_id = auth.uid() and active = true
  limit 1;
$$;

create or replace function public.is_manager()
returns boolean
language sql
stable
security definer
set search_path = public
as $$
  select public.current_manager_role() is not null;
$$;

create or replace function public.is_owner()
returns boolean
language sql
stable
security definer
set search_path = public
as $$
  select public.current_manager_role() = 'owner';
$$;

create table if not exists public.products (
  id uuid primary key default gen_random_uuid(),
  barcode text,
  brand text,
  name text not null,
  normalized_name text not null,
  package_quantity numeric(12,3),
  package_unit text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create unique index if not exists idx_products_barcode_unique
  on public.products(barcode) where barcode is not null;
create index if not exists idx_products_normalized_name
  on public.products(normalized_name);

create table if not exists public.stores (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  cnpj text,
  address text,
  city text,
  state text,
  country text not null default 'BR',
  latitude numeric(10,7),
  longitude numeric(10,7),
  created_at timestamptz not null default now()
);

create index if not exists idx_stores_city_state on public.stores(city, state);

create table if not exists public.price_observations (
  id uuid primary key default gen_random_uuid(),
  product_id uuid not null references public.products(id),
  store_id uuid not null references public.stores(id),
  observed_by uuid references auth.users(id) on delete set null,
  price numeric(12,2) not null check (price > 0),
  currency char(3) not null default 'BRL',
  observed_at timestamptz not null default now(),
  expires_at timestamptz,
  source text not null check (source in ('camera_ocr', 'manual', 'receipt')),
  confidence numeric(4,3) check (confidence between 0 and 1),
  evidence_storage_path text,
  status text not null default 'pending' check (status in ('pending', 'verified', 'rejected', 'expired')),
  created_at timestamptz not null default now()
);

create index if not exists idx_price_observations_product_store_time
  on public.price_observations(product_id, store_id, observed_at desc);
create index if not exists idx_price_observations_status_expiry
  on public.price_observations(status, expires_at);

create table if not exists public.shopping_lists (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null default 'Minha lista',
  target_budget numeric(12,2) check (target_budget is null or target_budget >= 0),
  currency char(3) not null default 'BRL',
  status text not null default 'active' check (status in ('active', 'completed', 'archived')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.shopping_items (
  id uuid primary key default gen_random_uuid(),
  list_id uuid not null references public.shopping_lists(id) on delete cascade,
  product_id uuid references public.products(id),
  item_name text not null,
  quantity numeric(12,3) not null default 1 check (quantity > 0),
  expected_unit_price numeric(12,2) check (expected_unit_price is null or expected_unit_price >= 0),
  collected boolean not null default false,
  created_at timestamptz not null default now()
);

create table if not exists public.shopping_sessions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  store_id uuid references public.stores(id),
  list_id uuid references public.shopping_lists(id),
  budget numeric(12,2) check (budget is null or budget >= 0),
  running_total numeric(12,2) not null default 0 check (running_total >= 0),
  status text not null default 'open' check (status in ('open', 'checkout', 'completed', 'cancelled')),
  started_at timestamptz not null default now(),
  completed_at timestamptz
);

create table if not exists public.receipts (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  store_id uuid references public.stores(id),
  shopping_session_id uuid references public.shopping_sessions(id),
  storage_path text not null,
  document_hash text,
  total_amount numeric(12,2) check (total_amount is null or total_amount >= 0),
  currency char(3) not null default 'BRL',
  captured_at timestamptz not null default now(),
  processing_status text not null default 'pending' check (processing_status in ('pending', 'processing', 'review_required', 'completed', 'failed')),
  created_at timestamptz not null default now()
);

create table if not exists public.receipt_items (
  id uuid primary key default gen_random_uuid(),
  receipt_id uuid not null references public.receipts(id) on delete cascade,
  product_id uuid references public.products(id),
  description_raw text not null,
  quantity numeric(12,3) not null default 1,
  unit_price numeric(12,2),
  line_total numeric(12,2),
  created_at timestamptz not null default now()
);

create table if not exists public.price_discrepancies (
  id uuid primary key default gen_random_uuid(),
  receipt_id uuid not null references public.receipts(id) on delete cascade,
  receipt_item_id uuid references public.receipt_items(id) on delete set null,
  expected_price numeric(12,2) not null,
  charged_price numeric(12,2) not null,
  difference numeric(12,2) generated always as (charged_price - expected_price) stored,
  confidence numeric(4,3) check (confidence between 0 and 1),
  review_status text not null default 'needs_user_review' check (review_status in ('needs_user_review', 'confirmed_by_user', 'dismissed')),
  evidence jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create table if not exists public.voluntary_contributions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete restrict,
  amount numeric(12,2) not null check (amount > 0),
  currency char(3) not null default 'BRL',
  status text not null default 'initiated' check (status in ('initiated', 'pending', 'confirmed', 'failed', 'refunded')),
  payment_provider text,
  provider_reference text,
  user_confirmed_at timestamptz,
  created_at timestamptz not null default now()
);

create table if not exists public.financial_ledger (
  id uuid primary key default gen_random_uuid(),
  entry_type text not null check (entry_type in ('income', 'expense')),
  category text not null,
  amount numeric(12,2) not null check (amount > 0),
  currency char(3) not null default 'BRL',
  source_reference text,
  description text,
  occurred_at timestamptz not null default now(),
  created_at timestamptz not null default now()
);

create table if not exists public.manager_audit_logs (
  id uuid primary key default gen_random_uuid(),
  manager_user_id uuid references auth.users(id) on delete set null,
  action text not null,
  target_type text,
  target_id text,
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

-- Create a profile for every new Supabase Auth user.
create or replace function public.handle_new_justpay_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  insert into public.profiles(id, display_name)
  values (new.id, coalesce(new.raw_user_meta_data ->> 'display_name', ''))
  on conflict (id) do nothing;
  return new;
end;
$$;

drop trigger if exists on_auth_user_created_justpay on auth.users;
create trigger on_auth_user_created_justpay
  after insert on auth.users
  for each row execute procedure public.handle_new_justpay_user();

-- Row Level Security: default-deny unless a policy below grants access.
alter table public.profiles enable row level security;
alter table public.user_consents enable row level security;
alter table public.manager_memberships enable row level security;
alter table public.manager_metric_snapshots enable row level security;
alter table public.products enable row level security;
alter table public.stores enable row level security;
alter table public.price_observations enable row level security;
alter table public.shopping_lists enable row level security;
alter table public.shopping_items enable row level security;
alter table public.shopping_sessions enable row level security;
alter table public.receipts enable row level security;
alter table public.receipt_items enable row level security;
alter table public.price_discrepancies enable row level security;
alter table public.voluntary_contributions enable row level security;
alter table public.financial_ledger enable row level security;
alter table public.manager_audit_logs enable row level security;

create policy "profiles_select_own" on public.profiles
  for select to authenticated using (id = auth.uid());
create policy "profiles_update_own" on public.profiles
  for update to authenticated using (id = auth.uid()) with check (id = auth.uid());
revoke update on public.profiles from authenticated;
grant update (display_name, locale) on public.profiles to authenticated;

create policy "consents_select_own" on public.user_consents
  for select to authenticated using (user_id = auth.uid());
create policy "consents_insert_own" on public.user_consents
  for insert to authenticated with check (user_id = auth.uid());

create policy "manager_membership_select_self_or_owner" on public.manager_memberships
  for select to authenticated using (auth_user_id = auth.uid() or public.is_owner());
create policy "manager_metric_snapshots_owner_read" on public.manager_metric_snapshots
  for select to authenticated using (public.is_owner());
-- The owner can manage team accounts but cannot accidentally revoke or demote
-- the sole owner account from the client. Ownership transfer is an audited
-- operator-only procedure to be designed separately.
create policy "manager_membership_owner_insert" on public.manager_memberships
  for insert to authenticated
  with check (public.is_owner() and auth_user_id <> auth.uid() and role <> 'owner');
create policy "manager_membership_owner_update" on public.manager_memberships
  for update to authenticated
  using (public.is_owner() and auth_user_id <> auth.uid() and role <> 'owner')
  with check (public.is_owner() and auth_user_id <> auth.uid() and role <> 'owner');
create policy "manager_membership_owner_delete" on public.manager_memberships
  for delete to authenticated
  using (public.is_owner() and auth_user_id <> auth.uid() and role <> 'owner');

create policy "products_read_authenticated" on public.products
  for select to authenticated using (true);
create policy "products_manager_write" on public.products
  for all to authenticated
  using (public.current_manager_role() in ('owner', 'admin', 'analyst'))
  with check (public.current_manager_role() in ('owner', 'admin', 'analyst'));

create policy "stores_read_authenticated" on public.stores
  for select to authenticated using (true);
create policy "stores_manager_write" on public.stores
  for all to authenticated
  using (public.current_manager_role() in ('owner', 'admin', 'analyst'))
  with check (public.current_manager_role() in ('owner', 'admin', 'analyst'));

create policy "price_observations_read_verified_or_own" on public.price_observations
  for select to authenticated using (status = 'verified' or observed_by = auth.uid());
create policy "price_observations_manager_read" on public.price_observations
  for select to authenticated
  using (public.current_manager_role() in ('owner', 'admin', 'analyst'));
create policy "price_observations_insert_with_analytics_consent" on public.price_observations
  for insert to authenticated with check (
    observed_by = auth.uid()
    and status = 'pending'
    and exists (
      select 1 from public.user_consents c
      where c.user_id = auth.uid()
        and c.purpose = 'collective_price_analytics'
        and c.granted = true
        and not exists (
          select 1 from public.user_consents r
          where r.user_id = auth.uid()
            and r.purpose = c.purpose
            and r.granted = false
            and r.captured_at > c.captured_at
        )
    )
  );
create policy "price_observations_manager_review" on public.price_observations
  for update to authenticated
  using (public.current_manager_role() in ('owner', 'admin', 'analyst'))
  with check (public.current_manager_role() in ('owner', 'admin', 'analyst'));

create policy "shopping_lists_own" on public.shopping_lists
  for all to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid());
create policy "shopping_items_own" on public.shopping_items
  for all to authenticated using (
    exists (select 1 from public.shopping_lists l where l.id = list_id and l.user_id = auth.uid())
  ) with check (
    exists (select 1 from public.shopping_lists l where l.id = list_id and l.user_id = auth.uid())
  );
create policy "shopping_sessions_own" on public.shopping_sessions
  for all to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid());

create policy "receipts_select_own" on public.receipts
  for select to authenticated using (user_id = auth.uid());
create policy "receipts_insert_pending_own" on public.receipts
  for insert to authenticated
  with check (user_id = auth.uid() and processing_status = 'pending');
-- Receipt OCR lines and processing state are written by the trusted backend.
create policy "receipt_items_select_own" on public.receipt_items
  for select to authenticated using (
    exists (select 1 from public.receipts r where r.id = receipt_id and r.user_id = auth.uid())
  );
create policy "price_discrepancies_select_own" on public.price_discrepancies
  for select to authenticated using (
    exists (select 1 from public.receipts r where r.id = receipt_id and r.user_id = auth.uid())
  );
create policy "price_discrepancies_review_own" on public.price_discrepancies
  for update to authenticated
  using (
    exists (select 1 from public.receipts r where r.id = receipt_id and r.user_id = auth.uid())
  )
  with check (
    review_status in ('confirmed_by_user', 'dismissed')
    and exists (select 1 from public.receipts r where r.id = receipt_id and r.user_id = auth.uid())
  );

create policy "contributions_read_own" on public.voluntary_contributions
  for select to authenticated using (user_id = auth.uid());
create policy "contributions_start_own" on public.voluntary_contributions
  for insert to authenticated with check (user_id = auth.uid() and status = 'initiated');

create policy "ledger_finance_read" on public.financial_ledger
  for select to authenticated using (public.current_manager_role() in ('owner', 'finance'));
create policy "ledger_owner_write" on public.financial_ledger
  for all to authenticated using (public.is_owner()) with check (public.is_owner());

create policy "manager_audit_read_owner_admin" on public.manager_audit_logs
  for select to authenticated using (public.current_manager_role() in ('owner', 'admin'));

-- No client policy allows changing contribution status, writing ledger entries as a
-- consumer, or reading another consumer's receipt/profile. Service-role operations
-- must run only in a trusted backend and must never ship to client apps.

-- Explicit client grants. RLS policies above remain the authorization boundary.
grant select on public.profiles to authenticated;
grant select, insert on public.user_consents to authenticated;
grant select on public.manager_memberships to authenticated;
grant select on public.manager_metric_snapshots to authenticated;
grant select, insert, update, delete on public.products, public.stores to authenticated;
grant select, insert, update on public.price_observations to authenticated;
grant select, insert, update, delete on public.shopping_lists, public.shopping_items, public.shopping_sessions to authenticated;
grant select, insert on public.receipts to authenticated;
grant select on public.receipt_items to authenticated;
grant select, update (review_status) on public.price_discrepancies to authenticated;
grant select, insert on public.voluntary_contributions to authenticated;
grant select, insert, update, delete on public.financial_ledger to authenticated;
grant select on public.manager_audit_logs to authenticated;

-- The app clients must never receive service_role. Trusted backend jobs use it
-- only for OCR results, payment-provider webhooks and audit/ledger writes.
