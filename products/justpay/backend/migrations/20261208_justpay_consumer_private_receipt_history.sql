create table if not exists public.justpay_consumer_receipts (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  access_key text not null check (access_key ~ '^[0-9]{44}$'),
  qr_host text not null,
  issuer_name text,
  issued_at timestamptz,
  total_amount numeric(14,2),
  items jsonb not null default '[]'::jsonb,
  shelf_items jsonb not null default '[]'::jsonb,
  reconciliation jsonb not null default '[]'::jsonb,
  parse_status text not null default 'pending'
    check (parse_status in ('parsed','partial','manual_review','unavailable')),
  status_message text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (user_id, access_key)
);

create index if not exists justpay_consumer_receipts_user_created_idx
  on public.justpay_consumer_receipts (user_id, created_at desc);

alter table public.justpay_consumer_receipts enable row level security;
revoke all on table public.justpay_consumer_receipts from anon, authenticated;
grant all on table public.justpay_consumer_receipts to service_role;
