create table if not exists public.manager_commercial_reports (
  id uuid primary key default gen_random_uuid(),
  owner_user_id uuid not null references auth.users(id) on delete cascade,
  report_id uuid not null unique,
  report_version text not null default '1.0',
  data_status text not null check (data_status in ('available','empty','suppressed','insufficient_coverage','not_supported')),
  period_start timestamptz not null,
  period_end timestamptz not null,
  filters jsonb not null default '{}'::jsonb,
  report_payload jsonb not null check (jsonb_typeof(report_payload) = 'object'),
  created_at timestamptz not null default now(),
  constraint manager_commercial_reports_period_check check (period_end > period_start)
);
create index if not exists idx_manager_commercial_reports_owner_created
  on public.manager_commercial_reports (owner_user_id, created_at desc);
create index if not exists idx_manager_commercial_reports_owner_status
  on public.manager_commercial_reports (owner_user_id, data_status, created_at desc);
alter table public.manager_commercial_reports enable row level security;
revoke all on public.manager_commercial_reports from anon, authenticated;
grant all on public.manager_commercial_reports to service_role;
comment on table public.manager_commercial_reports is
  'Owner-scoped JustPay Manager Shopper Insights B2B reports. Access only through owner-verified backend; payloads contain aggregate-only, privacy-suppressed data.';