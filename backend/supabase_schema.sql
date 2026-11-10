create table if not exists public.video_catalog (
    id text primary key,
    data jsonb not null check (jsonb_typeof(data) = 'object')
);

alter table public.video_catalog enable row level security;

revoke all on table public.video_catalog from public, anon, authenticated;
grant all on table public.video_catalog to service_role;
