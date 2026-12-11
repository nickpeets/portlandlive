-- ============================================================================
-- New-show alerts for followed bands (Dec 11 2026).
--
-- Nick: follow a band and get told -- in the bell, and by email -- when it
-- has a new show coming up.
--
-- How it runs:
--   * The nightly build writes og/new-acts.json: the upcoming shows whose act
--     was first seen on that date at that room today, with each act's key
--     (same resolver the site uses: sampler/artist-resolver.js actKey).
--   * band_alert_fetch()  (cron, daily) asks for that file.
--   * band_alert_sweep()  (cron, every 10 min) reads the answer once it is
--     in, and adds one band_alerts row per (person, show, act) for everyone
--     whose ★ follows include that act (user_favorites 'band::<name>').
--   * band_alert_email_sweep() (cron, every 10 min) sends each person ONE
--     email listing their new shows, if they have email alerts on (default
--     on; switch on any band page you follow).
--   * my_band_alerts() feeds the bell.
--
-- Guardrails: one alert per person/show/act ever; nothing before go-live;
-- at most 60 alert emails a day (Resend's free plan allows 100 transactional
-- emails a day, shared with sign-in, DM and follow emails).
--
-- Run once, in full, in the Supabase SQL Editor. Re-running is safe.
-- ============================================================================

create extension if not exists pg_net with schema extensions;
create extension if not exists pg_cron;

-- Same identity as actKey() in sampler/artist-resolver.js.
create or replace function public._ros_act_key(p text)
returns text language sql immutable as $$
  select btrim(regexp_replace(
           regexp_replace(
             regexp_replace(
               regexp_replace(
                 regexp_replace(lower(coalesce(p, '')), '[‘’'']', '', 'g'),
               '\s+(&|and)\s+(the|her|his|their)\s+.*$', ''),
             '\s+(&|and)\s+friends$', ''),
           '^the\s+', ''),
         '[^0-9a-z]+', ' ', 'g'));
$$;

create table if not exists public.band_alerts (
  id bigserial primary key,
  user_id uuid not null references auth.users (id) on delete cascade,
  act_key text not null,
  act_name text not null,
  show_slug text not null,
  title text,
  venue text,
  show_date date,
  show_time text,
  created_at timestamptz not null default now(),
  emailed_at timestamptz,
  unique (user_id, show_slug, act_key)
);
alter table public.band_alerts enable row level security;
revoke all on public.band_alerts from anon, authenticated;
create index if not exists band_alerts_user_idx on public.band_alerts (user_id, created_at desc);
create index if not exists band_alerts_unmailed_idx on public.band_alerts (user_id) where emailed_at is null;

create table if not exists public.band_alert_prefs (
  user_id uuid primary key references auth.users (id) on delete cascade,
  email boolean not null default true,
  updated_at timestamptz not null default now()
);
alter table public.band_alert_prefs enable row level security;
revoke all on public.band_alert_prefs from anon, authenticated;

create table if not exists public.band_alert_runs (
  day date primary key,
  request_id bigint,
  asked_at timestamptz not null default now(),
  done_at timestamptz,
  note text
);
alter table public.band_alert_runs enable row level security;
revoke all on public.band_alert_runs from anon, authenticated;

-- Ask for today's file (Portland date). Safe to call more than once a day:
-- a later call re-asks only if the earlier one found nothing usable.
create or replace function public.band_alert_fetch()
returns text language plpgsql security definer set search_path = public as $$
declare v_today date := (now() at time zone 'America/Los_Angeles')::date; v_req bigint;
begin
  if exists (select 1 from public.band_alert_runs where day = v_today and done_at is not null and note like 'ok%') then
    return 'already done today';
  end if;
  v_req := net.http_get(
    url := 'https://rainorshows.com/og/new-acts.json?v=' || extract(epoch from now())::bigint,
    timeout_milliseconds := 20000);
  insert into public.band_alert_runs (day, request_id, asked_at, done_at, note)
  values (v_today, v_req, now(), null, null)
  on conflict (day) do update set request_id = excluded.request_id, asked_at = now(), done_at = null, note = null;
  return 'asked';
end; $$;
revoke all on function public.band_alert_fetch() from public, anon, authenticated;

create or replace function public.band_alert_sweep()
returns integer language plpgsql security definer set search_path = public as $$
declare
  v_today date := (now() at time zone 'America/Los_Angeles')::date;
  v_run record; r record; v_json jsonb; v_show jsonb; v_act jsonb; n integer := 0; m integer;
begin
  select * into v_run from public.band_alert_runs where day = v_today and done_at is null;
  if not found or v_run.request_id is null then return 0; end if;
  select * into r from net._http_response where id = v_run.request_id;
  if not found then return 0; end if;                    -- still waiting
  if r.status_code <> 200 or coalesce(r.content, '') !~ '^\s*\{' then
    update public.band_alert_runs set done_at = now(), note = 'HTTP ' || coalesce(r.status_code::text, '?') || ' ' || coalesce(r.error_msg, '') where day = v_today;
    return 0;
  end if;
  v_json := r.content::jsonb;
  -- The file must be today's build; yesterday's file (build not run yet)
  -- is left alone and the 22:00 UTC fetch asks again.
  if coalesce(v_json ->> 'day', '') <> v_today::text then
    update public.band_alert_runs set done_at = now(), note = 'stale file: ' || coalesce(v_json ->> 'day', '?') where day = v_today;
    return 0;
  end if;
  -- Go-live guard: nothing for days before band alerts existed.
  if v_today <= date '2026-12-11' then
    update public.band_alert_runs set done_at = now(), note = 'ok (go-live day, no alerts)' where day = v_today;
    return 0;
  end if;
  for v_show in select * from jsonb_array_elements(coalesce(v_json -> 'shows', '[]'::jsonb)) loop
    continue when coalesce(v_show ->> 'date', '') < v_today::text;
    for v_act in select * from jsonb_array_elements(coalesce(v_show -> 'acts', '[]'::jsonb)) loop
      insert into public.band_alerts (user_id, act_key, act_name, show_slug, title, venue, show_date, show_time)
      select distinct f.user_id, v_act ->> 'k', left(coalesce(v_act ->> 'n', v_act ->> 'k'), 120),
             left(v_show ->> 'slug', 300), left(v_show ->> 'title', 200), left(v_show ->> 'venue', 120),
             (v_show ->> 'date')::date, left(v_show ->> 'time', 20)
        from public.user_favorites f
       where f.fav_key like 'band::%'
         and public._ros_act_key(substr(f.fav_key, 7)) = v_act ->> 'k'
         and coalesce(v_act ->> 'k', '') <> ''
      on conflict (user_id, show_slug, act_key) do nothing;
      get diagnostics m = row_count; n := n + m;
    end loop;
  end loop;
  update public.band_alert_runs set done_at = now(), note = 'ok: ' || n || ' alerts' where day = v_today;
  return n;
end; $$;
revoke all on function public.band_alert_sweep() from public, anon, authenticated;

create or replace function public.band_alert_email_sweep()
returns integer language plpgsql security definer set search_path = public as $$
declare
  v_today date := (now() at time zone 'America/Los_Angeles')::date;
  u record; a record; v_sent integer; v_rows text; v_n integer; v_first text; v_subj text; n integer := 0;
begin
  select count(distinct user_id) into v_sent from public.band_alerts
   where (emailed_at at time zone 'America/Los_Angeles')::date = v_today;
  for u in
    select b.user_id, au.email
      from public.band_alerts b
      join auth.users au on au.id = b.user_id
      left join public.band_alert_prefs p on p.user_id = b.user_id
     where b.emailed_at is null
       and b.created_at > now() - interval '2 days'
       and coalesce(p.email, true)
       and coalesce(au.email, '') <> ''
     group by b.user_id, au.email
     limit 20
  loop
    exit when v_sent >= 60;
    v_rows := ''; v_n := 0; v_first := null;
    for a in select * from public.band_alerts
              where user_id = u.user_id and emailed_at is null and created_at > now() - interval '2 days'
              order by show_date, act_name loop
      v_n := v_n + 1;
      v_first := coalesce(v_first, a.act_name);
      v_rows := v_rows
        || '<tr><td style="padding:10px 0;border-top:1px solid #eee">'
        || '<div style="font-size:17px;font-weight:700;color:#3d574a">' || public._ros_esc(a.act_name) || '</div>'
        || '<div style="color:#555">' || public._ros_esc(coalesce(a.venue, '')) || ' &middot; '
        || to_char(a.show_date, 'FMDay, Mon FMDD') || coalesce(' &middot; ' || public._ros_esc(nullif(a.show_time, '')), '') || '</div>'
        || '<div style="margin-top:6px"><a href="https://rainorshows.com/show/' || a.show_slug || '/?ref=band-alert" '
        || 'style="color:#b5562b;font-weight:600;text-decoration:none">See the show &rarr;</a></div></td></tr>';
    end loop;
    update public.band_alerts set emailed_at = now()
     where user_id = u.user_id and emailed_at is null and created_at > now() - interval '2 days';
    continue when v_n = 0;
    v_subj := case when v_n = 1 then v_first || ' has a new show in Portland'
                   else v_n || ' new shows from bands you follow' end;
    perform public._ros_send_email(u.email, v_subj,
      '<div style="font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif;font-size:15px;line-height:1.5;color:#222;max-width:560px">'
      || '<p style="margin:0 0 4px;font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:#b5562b;font-weight:700">New show' || case when v_n = 1 then '' else 's' end || '</p>'
      || '<p style="margin:0 0 10px">A band you follow on Rain Or Shows just landed on the calendar.</p>'
      || '<table style="width:100%;border-collapse:collapse">' || v_rows || '</table>'
      || '<p style="font-size:12px;color:#999;margin-top:22px">You get these because you follow these bands on <a href="https://rainorshows.com" style="color:#999">rainorshows.com</a>. '
      || 'Turn these emails off on any band page you follow.</p></div>');
    v_sent := v_sent + 1; n := n + 1;
  end loop;
  return n;
end; $$;
revoke all on function public.band_alert_email_sweep() from public, anon, authenticated;

-- The bell.
create or replace function public.my_band_alerts(p_limit integer default 40)
returns table (id bigint, act_name text, act_key text, show_slug text, title text, venue text,
               show_date date, show_time text, created_at timestamptz)
language sql security definer set search_path = public stable as $$
  select b.id, b.act_name, b.act_key, b.show_slug, b.title, b.venue, b.show_date, b.show_time, b.created_at
    from public.band_alerts b
   where b.user_id = auth.uid()
     and b.created_at > now() - interval '45 days'
   order by b.created_at desc, b.show_date
   limit least(greatest(coalesce(p_limit, 40), 1), 100);
$$;
revoke all on function public.my_band_alerts(integer) from public, anon;
grant execute on function public.my_band_alerts(integer) to authenticated;

-- The email switch (on band pages).
create or replace function public.band_alert_email_get()
returns boolean language sql security definer set search_path = public stable as $$
  select coalesce((select email from public.band_alert_prefs where user_id = auth.uid()), true);
$$;
revoke all on function public.band_alert_email_get() from public, anon;
grant execute on function public.band_alert_email_get() to authenticated;

create or replace function public.band_alert_email_set(p_on boolean)
returns boolean language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then return null; end if;
  insert into public.band_alert_prefs (user_id, email, updated_at) values (auth.uid(), coalesce(p_on, true), now())
  on conflict (user_id) do update set email = excluded.email, updated_at = now();
  return coalesce(p_on, true);
end; $$;
revoke all on function public.band_alert_email_set(boolean) from public, anon;
grant execute on function public.band_alert_email_set(boolean) to authenticated;

-- Schedules (UTC). The build runs at 14:00 UTC and takes ~20-40 minutes,
-- then GitHub Pages publishes; 16:00 asks, 22:00 asks again if 16:00 got
-- yesterday's file. Sweeps run every 10 minutes and do nothing when idle.
select cron.unschedule(jobid) from cron.job where jobname in ('band-alert-fetch', 'band-alert-fetch-late', 'band-alert-sweep', 'band-alert-email');
select cron.schedule('band-alert-fetch',      '0 16 * * *',   'select public.band_alert_fetch()');
select cron.schedule('band-alert-fetch-late', '0 22 * * *',   'select public.band_alert_fetch()');
select cron.schedule('band-alert-sweep',      '*/10 * * * *', 'select public.band_alert_sweep()');
select cron.schedule('band-alert-email',      '5-59/10 * * * *', 'select public.band_alert_email_sweep()');

select 'band alerts ready' as status;
