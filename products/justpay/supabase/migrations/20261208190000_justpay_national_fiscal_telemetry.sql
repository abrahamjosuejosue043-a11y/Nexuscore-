-- National fiscal extraction telemetry. No receipt content or consumer identifiers are stored.
create table if not exists public.justpay_fiscal_extraction_events (
  id bigint generated always as identity primary key,
  uf char(2),
  fiscal_model char(2),
  document_type text,
  extraction_status text not null,
  failure_reason text,
  items_count integer not null default 0 check (items_count >= 0),
  created_at timestamptz not null default now()
);

create index if not exists justpay_fiscal_extraction_events_uf_created_idx
  on public.justpay_fiscal_extraction_events (uf, created_at desc);

alter table public.justpay_fiscal_extraction_events enable row level security;
revoke all on public.justpay_fiscal_extraction_events from anon, authenticated;
grant select, insert on public.justpay_fiscal_extraction_events to service_role;
grant usage, select on sequence public.justpay_fiscal_extraction_events_id_seq to service_role;
