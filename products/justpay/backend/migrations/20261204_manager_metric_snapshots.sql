-- Phase 4: owner-only aggregate KPI snapshots for JustPay Manager.
-- No individual purchase or consumer-level records are stored in this table.
create table if not exists public.manager_metric_snapshots (
  id uuid primary key default gen_random_uuid(),
  metric_key text not null,
  metric_label text not null,
  metric_value numeric(20,4) not null,
  unit text not null default 'count',
  period_start date,
  period_end date,
  source text not null,
  status text not null default 'observed' check (status in ('observed','estimated','target')),
  notes text,
  recorded_at timestamptz not null default now(),
  recorded_by uuid references auth.users(id) on delete set null,
  constraint manager_metric_period_valid check (period_start is null or period_end is null or period_end >= period_start)
);
create index if not exists idx_manager_metric_snapshots_key_time
  on public.manager_metric_snapshots(metric_key, recorded_at desc);
alter table public.manager_metric_snapshots enable row level security;
drop policy if exists manager_metric_snapshots_owner_read on public.manager_metric_snapshots;
create policy manager_metric_snapshots_owner_read
  on public.manager_metric_snapshots for select to authenticated
  using (exists (
    select 1 from public.manager_memberships m
    where m.auth_user_id = (select auth.uid())
      and m.active = true and m.role = 'owner'
  ));
revoke all privileges on table public.manager_metric_snapshots from anon;
revoke insert, update, delete, truncate, references, trigger
  on table public.manager_metric_snapshots from authenticated;
grant select on table public.manager_metric_snapshots to authenticated;
