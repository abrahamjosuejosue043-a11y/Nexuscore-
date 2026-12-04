-- One-time bootstrap for the JustPay Manager owner.
-- Run only after products/justpay/backend/schema.sql has been applied
-- to the dedicated JustPay Supabase project and the Auth user exists.
-- This script never creates or changes a password.
do $$
declare
  owner_user_id uuid := 'b1a2e7f8-4599-4392-a459-4d9311940777';
begin
  if not exists (select 1 from auth.users where id = owner_user_id) then
    raise exception 'Supabase Auth user % does not exist; create the Auth user first.', owner_user_id;
  end if;

  insert into public.manager_memberships (auth_user_id, role, active)
  values (owner_user_id, 'owner', true)
  on conflict (auth_user_id) do update
    set role = 'owner', active = true, updated_at = now();
end
$$;

-- Verification: must return exactly one active owner row.
select auth_user_id, role, active, created_at
from public.manager_memberships
where auth_user_id = 'b1a2e7f8-4599-4392-a459-4d9311940777'
  and role = 'owner'
  and active = true;
