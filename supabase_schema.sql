-- AutomaticPlant MVP: memberships controlled by Supabase Auth.
-- Run this script in Supabase SQL Editor.

create table if not exists public.memberships (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users(id) on delete cascade,
    plan text not null default 'trial',
    status text not null default 'active'
        check (status in ('active', 'paused', 'cancelled', 'expired')),
    starts_at timestamptz not null default now(),
    expires_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create index if not exists memberships_user_id_idx
    on public.memberships(user_id);

alter table public.memberships enable row level security;

revoke all on public.memberships from anon;
grant select on public.memberships to authenticated;

drop policy if exists "Users can read their own membership" on public.memberships;
create policy "Users can read their own membership"
    on public.memberships for select
    to authenticated
    using (auth.uid() = user_id);

-- Optional: execute after creating a test user in Authentication > Users.
-- Replace the UUID with the test user's real ID.
-- insert into public.memberships (user_id, plan, status, expires_at)
-- values ('00000000-0000-0000-0000-000000000000', 'pilot', 'active', now() + interval '30 days');
