create table if not exists public.manager_copilot_conversations (
  id uuid primary key default gen_random_uuid(),
  owner_user_id uuid not null references auth.users(id) on delete cascade,
  conversation_id uuid not null,
  role text not null check (role in ('user','assistant')),
  content text not null check (char_length(content) between 1 and 12000),
  provider text,
  model text,
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
create index if not exists idx_manager_copilot_conversations_owner_created
  on public.manager_copilot_conversations (owner_user_id, conversation_id, created_at desc);
alter table public.manager_copilot_conversations enable row level security;
revoke all on public.manager_copilot_conversations from anon, authenticated;
grant all on public.manager_copilot_conversations to service_role;
comment on table public.manager_copilot_conversations is
  'Persistent JustPay Manager Copilot conversation history; access only through owner-verified backend.';