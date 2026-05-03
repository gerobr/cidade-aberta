-- Cidade Aberta — Mapa cidadão (community problem reports)
-- Initial schema: reports, updates, engagements + Row Level Security policies.
--
-- Apply in the Supabase SQL editor or via:
--   supabase db push
--
-- Assumes Supabase Auth is already enabled (auth.users table exists).

-- =============================================================================
-- Extensions
-- =============================================================================
create extension if not exists "pgcrypto";  -- gen_random_uuid()

-- =============================================================================
-- Enums (use text + check constraints; cheaper to evolve than pg enums)
-- =============================================================================
-- category: kind of urban-mobility problem
-- status:   moderation/lifecycle state
-- engagement type: upvote OR comment

-- =============================================================================
-- Tables
-- =============================================================================

create table if not exists public.reports (
    id uuid primary key default gen_random_uuid(),
    created_at timestamptz not null default now(),
    user_id uuid not null references auth.users(id) on delete cascade,
    reporter_display_name text not null,

    -- Location (WGS84 lat/lng; we store as plain doubles to avoid PostGIS dep in v0.1)
    lat double precision not null check (lat between -90 and 90),
    lng double precision not null check (lng between -180 and 180),
    region_administrativa text,

    -- Content
    category text not null check (category in (
        'ciclovia', 'calcada', 'onibus', 'semaforo',
        'sinalizacao', 'buraco', 'iluminacao', 'seguranca_viaria', 'outro'
    )),
    title text not null check (char_length(title) between 4 and 120),
    description text not null check (char_length(description) between 10 and 2000),
    photo_url text,

    -- Lifecycle
    status text not null default 'aberto' check (status in (
        'aberto', 'em_verificacao', 'resolvido', 'sem_retorno'
    )),

    -- Outbound social media tracking
    bsky_post_uri text,
    mastodon_post_url text,

    -- Denormalized counters (kept in sync via triggers below)
    upvote_count integer not null default 0,
    comment_count integer not null default 0
);

create index if not exists reports_created_at_idx on public.reports (created_at desc);
create index if not exists reports_category_idx on public.reports (category);
create index if not exists reports_status_idx on public.reports (status);
create index if not exists reports_user_id_idx on public.reports (user_id);


create table if not exists public.report_updates (
    id uuid primary key default gen_random_uuid(),
    report_id uuid not null references public.reports(id) on delete cascade,
    user_id uuid not null references auth.users(id) on delete cascade,
    created_at timestamptz not null default now(),
    body text not null check (char_length(body) between 4 and 2000),
    status_change text check (status_change in (
        'aberto', 'em_verificacao', 'resolvido', 'sem_retorno'
    ))
);

create index if not exists report_updates_report_id_idx
    on public.report_updates (report_id, created_at desc);


create table if not exists public.report_engagements (
    id uuid primary key default gen_random_uuid(),
    report_id uuid not null references public.reports(id) on delete cascade,
    user_id uuid not null references auth.users(id) on delete cascade,
    created_at timestamptz not null default now(),
    type text not null check (type in ('upvote', 'comment')),
    comment_body text check (
        (type = 'comment' and char_length(comment_body) between 1 and 2000)
        or (type = 'upvote' and comment_body is null)
    )
);

-- Each user can upvote a report at most once. Multiple comments are allowed.
create unique index if not exists report_engagements_unique_upvote
    on public.report_engagements (report_id, user_id)
    where type = 'upvote';

create index if not exists report_engagements_report_id_idx
    on public.report_engagements (report_id, created_at desc);


-- =============================================================================
-- Counter sync triggers (keep upvote_count + comment_count denormalized)
-- =============================================================================
create or replace function public._engagement_counters_apply(
    p_report_id uuid, p_type text, p_delta integer
) returns void
language plpgsql
as $$
begin
    if p_type = 'upvote' then
        update public.reports
            set upvote_count = greatest(upvote_count + p_delta, 0)
            where id = p_report_id;
    elsif p_type = 'comment' then
        update public.reports
            set comment_count = greatest(comment_count + p_delta, 0)
            where id = p_report_id;
    end if;
end;
$$;

create or replace function public._engagement_counters_trigger()
returns trigger
language plpgsql
as $$
begin
    if tg_op = 'INSERT' then
        perform public._engagement_counters_apply(new.report_id, new.type, 1);
        return new;
    elsif tg_op = 'DELETE' then
        perform public._engagement_counters_apply(old.report_id, old.type, -1);
        return old;
    end if;
    return null;
end;
$$;

drop trigger if exists report_engagements_counters on public.report_engagements;
create trigger report_engagements_counters
    after insert or delete on public.report_engagements
    for each row execute function public._engagement_counters_trigger();


-- =============================================================================
-- Rate limiting: max 3 reports per user per hour
-- (enforced in DB so it survives client-side bypass)
-- =============================================================================
create or replace function public._reports_rate_limit_check()
returns trigger
language plpgsql
as $$
declare
    v_count integer;
begin
    select count(*) into v_count
        from public.reports
        where user_id = new.user_id
          and created_at > now() - interval '1 hour';
    if v_count >= 3 then
        raise exception 'rate_limit_exceeded: max 3 reports per user per hour';
    end if;
    return new;
end;
$$;

drop trigger if exists reports_rate_limit on public.reports;
create trigger reports_rate_limit
    before insert on public.reports
    for each row execute function public._reports_rate_limit_check();


-- =============================================================================
-- Row Level Security
-- =============================================================================
alter table public.reports enable row level security;
alter table public.report_updates enable row level security;
alter table public.report_engagements enable row level security;

-- Public read for everyone (anonymous map view).
drop policy if exists reports_select on public.reports;
create policy reports_select on public.reports
    for select using (true);

drop policy if exists report_updates_select on public.report_updates;
create policy report_updates_select on public.report_updates
    for select using (true);

drop policy if exists report_engagements_select on public.report_engagements;
create policy report_engagements_select on public.report_engagements
    for select using (true);

-- Authenticated insert: only as themselves.
drop policy if exists reports_insert on public.reports;
create policy reports_insert on public.reports
    for insert with check (auth.uid() = user_id);

drop policy if exists report_updates_insert on public.report_updates;
create policy report_updates_insert on public.report_updates
    for insert with check (
        auth.uid() = user_id
        and exists (
            select 1 from public.reports r
            where r.id = report_id and r.user_id = auth.uid()
        )
    );

drop policy if exists report_engagements_insert on public.report_engagements;
create policy report_engagements_insert on public.report_engagements
    for insert with check (auth.uid() = user_id);

-- Owners (and only owners) update/delete their own rows.
-- Moderation overrides happen via the service role (which bypasses RLS).
drop policy if exists reports_update_own on public.reports;
create policy reports_update_own on public.reports
    for update using (auth.uid() = user_id) with check (auth.uid() = user_id);

drop policy if exists reports_delete_own on public.reports;
create policy reports_delete_own on public.reports
    for delete using (auth.uid() = user_id);

drop policy if exists report_engagements_delete_own on public.report_engagements;
create policy report_engagements_delete_own on public.report_engagements
    for delete using (auth.uid() = user_id);


-- =============================================================================
-- Storage: bucket for report photos.
-- (Supabase Storage policies live in storage schema. Run after creating
--  the 'report-photos' bucket via Supabase dashboard or the CLI.)
-- =============================================================================
-- Recommended bucket config (apply in Supabase dashboard):
--   name: report-photos
--   public: true (read)
--   file size limit: 5 MB
--   allowed mime types: image/jpeg, image/png, image/webp
--
-- Storage policies (bucket-scoped):
--   - select: public read
--   - insert: authenticated, path must start with auth.uid()::text || '/'
--   - delete: authenticated, only own files
