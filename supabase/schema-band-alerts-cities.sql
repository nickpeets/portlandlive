-- Band alerts for every city (Dec 17 2026, Nick: Seattle should work like Portland, "same every new city").
-- Run once in the Supabase SQL Editor, after schema-band-alerts.sql. Safe to run again.
--
-- Each city's nightly build writes <base>/new-acts.json (Portland keeps og/new-acts.json). A new city is one
-- row in band_alert_cities. Alerts remember their city's base, so the email and the bell link to the right
-- city's show page, and the email subject names the city.

create table if not exists public.band_alert_cities (
  base text primary key,          -- '' for Portland, '/seattle', ...
  name text not null,
  file text not null,             -- path on rainorshows.com
  active boolean not null default true
);
alter table public.band_alert_cities enable row level security;
revoke all on public.band_alert_cities from anon, authenticated;
insert into public.band_alert_cities (base, name, file) values
  ('', 'Portland', '/og/new-acts.json'),
  ('/seattle', 'Seattle', '/seattle/new-acts.json')
on conflict (base) do update set name = excluded.name, file = excluded.file;

alter table public.band_alerts add column if not exists base text not null default '';

-- One run per day per city.
alter table public.band_alert_runs add column if not exists base text not null default '';
do $$ begin
  if exists (select 1 from pg_constraint where conname = 'band_alert_runs_pkey'
             and pg_get_constraintdef(oid) = 'PRIMARY KEY (day)') then
    alter table public.band_alert_runs drop constraint band_alert_runs_pkey;
    alter table public.band_alert_runs add constraint band_alert_runs_pkey primary key (day, base);
  end if;
end $$;

create or replace function public.band_alert_fetch()
returns text language plpgsql security definer set search_path = public as $$
declare v_today date := (now() at time zone 'America/Los_Angeles')::date; v_req bigint; c record; n integer := 0;
begin
  for c in select * from public.band_alert_cities where active loop
    continue when exists (select 1 from public.band_alert_runs
                           where day = v_today and base = c.base and done_at is not null and note like 'ok%');
    v_req := net.http_get(
      url := 'https://rainorshows.com' || c.file || '?v=' || extract(epoch from now())::bigint,
      timeout_milliseconds := 20000);
    insert into public.band_alert_runs (day, base, request_id, asked_at, done_at, note)
    values (v_today, c.base, v_req, now(), null, null)
    on conflict (day, base) do update set request_id = excluded.request_id, asked_at = now(), done_at = null, note = null;
    n := n + 1;
  end loop;
  return case when n = 0 then 'already done today' else 'asked ' || n end;
end; $$;
revoke all on function public.band_alert_fetch() from public, anon, authenticated;

create or replace function public.band_alert_sweep()
returns integer language plpgsql security definer set search_path = public as $$
declare
  v_today date := (now() at time zone 'America/Los_Angeles')::date;
  v_run record; r record; v_json jsonb; v_show jsonb; v_act jsonb; n integer := 0; t integer := 0; m integer;
begin
  for v_run in select * from public.band_alert_runs where day = v_today and done_at is null and request_id is not null loop
    n := 0;
    select * into r from net._http_response where id = v_run.request_id;
    continue when not found;                                -- still waiting
    if r.status_code <> 200 or coalesce(r.content, '') !~ '^\s*\{' then
      update public.band_alert_runs set done_at = now(), note = 'HTTP ' || coalesce(r.status_code::text, '?') || ' ' || coalesce(r.error_msg, '')
       where day = v_today and base = v_run.base;
      continue;
    end if;
    v_json := r.content::jsonb;
    -- The file must be today's build; an older file is left alone and the 22:00 UTC fetch asks again.
    if coalesce(v_json ->> 'day', '') <> v_today::text then
      update public.band_alert_runs set done_at = now(), note = 'stale file: ' || coalesce(v_json ->> 'day', '?')
       where day = v_today and base = v_run.base;
      continue;
    end if;
    -- Go-live guard: a city's first day only records the baseline (Portland went live Dec 11 2026).
    if v_today <= date '2026-12-11'
       or not exists (select 1 from public.band_alert_runs where base = v_run.base and day < v_today and note like 'ok%') then
      update public.band_alert_runs set done_at = now(), note = 'ok (go-live day, no alerts)' where day = v_today and base = v_run.base;
      continue;
    end if;
    for v_show in select * from jsonb_array_elements(coalesce(v_json -> 'shows', '[]'::jsonb)) loop
      continue when coalesce(v_show ->> 'date', '') < v_today::text;
      for v_act in select * from jsonb_array_elements(coalesce(v_show -> 'acts', '[]'::jsonb)) loop
        insert into public.band_alerts (user_id, act_key, act_name, show_slug, title, venue, show_date, show_time, base)
        select distinct f.user_id, v_act ->> 'k', left(coalesce(v_act ->> 'n', v_act ->> 'k'), 120),
               left(v_show ->> 'slug', 300), left(v_show ->> 'title', 200), left(v_show ->> 'venue', 120),
               (v_show ->> 'date')::date, left(v_show ->> 'time', 20), v_run.base
          from public.user_favorites f
         where f.fav_key like 'band::%'
           and public._ros_act_key(substr(f.fav_key, 7)) = v_act ->> 'k'
           and coalesce(v_act ->> 'k', '') <> ''
        on conflict (user_id, show_slug, act_key) do nothing;
        get diagnostics m = row_count; n := n + m;
      end loop;
    end loop;
    update public.band_alert_runs set done_at = now(), note = 'ok: ' || n || ' alerts' where day = v_today and base = v_run.base;
    t := t + n;
  end loop;
  return t;
end; $$;
revoke all on function public.band_alert_sweep() from public, anon, authenticated;

create or replace function public.band_alert_email_sweep()
returns integer language plpgsql security definer set search_path = public as $$
declare
  v_today date := (now() at time zone 'America/Los_Angeles')::date;
  u record; a record; v_sent integer; v_rows text; v_n integer; v_first text; v_subj text; v_city text; n integer := 0;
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
    v_rows := ''; v_n := 0; v_first := null; v_city := null;
    for a in select * from public.band_alerts
              where user_id = u.user_id and emailed_at is null and created_at > now() - interval '2 days'
              order by show_date, act_name loop
      v_n := v_n + 1;
      v_first := coalesce(v_first, a.act_name);
      v_city := coalesce(v_city, (select c.name from public.band_alert_cities c where c.base = coalesce(a.base, '')), 'Portland');
      v_rows := v_rows
        || '<tr><td style="padding:10px 0;border-top:1px solid #eee">'
        || '<div style="font-size:17px;font-weight:700;color:#3d574a">' || public._ros_esc(a.act_name) || '</div>'
        || '<div style="color:#555">' || public._ros_esc(coalesce(a.venue, '')) || ' &middot; '
        || to_char(a.show_date, 'FMDay, Mon FMDD') || coalesce(' &middot; ' || public._ros_esc(nullif(a.show_time, '')), '') || '</div>'
        || '<div style="margin-top:6px"><a href="https://rainorshows.com' || coalesce(a.base, '') || '/show/' || a.show_slug || '/?ref=band-alert" '
        || 'style="color:#b5562b;font-weight:600;text-decoration:none">See the show &rarr;</a></div></td></tr>';
    end loop;
    update public.band_alerts set emailed_at = now()
     where user_id = u.user_id and emailed_at is null and created_at > now() - interval '2 days';
    continue when v_n = 0;
    v_subj := case when v_n = 1 then v_first || ' has a new show in ' || v_city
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

-- The bell: now says which city each alert is for.
drop function if exists public.my_band_alerts(integer);
create or replace function public.my_band_alerts(p_limit integer default 40)
returns table (id bigint, act_name text, act_key text, show_slug text, title text, venue text,
               show_date date, show_time text, created_at timestamptz, base text)
language sql security definer set search_path = public stable as $$
  select b.id, b.act_name, b.act_key, b.show_slug, b.title, b.venue, b.show_date, b.show_time, b.created_at, b.base
    from public.band_alerts b
   where b.user_id = auth.uid()
     and b.created_at > now() - interval '45 days'
   order by b.created_at desc, b.show_date
   limit least(greatest(coalesce(p_limit, 40), 1), 100);
$$;
revoke all on function public.my_band_alerts(integer) from public, anon;
grant execute on function public.my_band_alerts(integer) to authenticated;

select 'band alerts: cities ready' as status;
