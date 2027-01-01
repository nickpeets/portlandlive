-- A city's letter without a Resend list (Jan 1 2027). Resend's free plan has three lists (Portland, Seattle, Austin);
-- a fourth is $40 a month. Nick asked for the Bay Area on the Newsletter city page, so it gets its letter as single
-- emails instead, which are free up to 100 a day (sign-in emails included) and 3,000 a month.
--
-- newsletter_cities.direct = true: the Thursday letter and the free-ticket emails go to each person by themselves,
-- with our own Unsubscribe link (#/newsletter/stop/<token>). It works for any number of new cities: a row with direct
-- = true is all a city needs. They share 60 emails a day; Nick gets an email at 40 people in all. Nick won't pay the
-- $40 (Jan 1 2027). A direct city can also move to a real list if one frees up:
--   1. make the segment, put its id in segment_id, set direct = false
--   2. insert into resend_contact_queue (email, action) select e, 'add' ... (see the note at the end of this file)
--
-- Run AFTER schema-newsletter-cities.sql and schema-newsletter-signup.sql (and again after any re-run of either: it
-- replaces functions from both). Run once, in full, BEFORE the site code goes out. Safe to re-run.

alter table public.newsletter_cities add column if not exists direct boolean not null default false;

-- One row per address and city once something has been sent: its Unsubscribe link, and whether it was used.
create table if not exists public.newsletter_links (
  email   text not null check (email = lower(email)),
  city    text not null,
  token   uuid not null default gen_random_uuid() unique,
  off_at  timestamptz,
  primary key (email, city)
);
alter table public.newsletter_links enable row level security;
revoke all on public.newsletter_links from anon, authenticated;

create table if not exists public.newsletter_direct_log (
  id bigserial primary key, city text not null, what text not null, n int not null, at timestamptz not null default now()
);
alter table public.newsletter_direct_log enable row level security;
revoke all on public.newsletter_direct_log from anon, authenticated;

-- Who gets a direct city's mail: confirmed members and confirmed addresses, minus everyone who unsubscribed.
create or replace function public._direct_emails(p_city text)
returns setof text language sql stable security definer set search_path = public as $$
  select e from (
    select lower(u.email) e from auth.users u
     where coalesce(u.email, '') <> '' and u.email_confirmed_at is not null and p_city = any (public._member_cities(u.id))
    union
    select s.email from public.newsletter_subs s
     where s.confirmed_at is not null and p_city = any (s.cities)
       and not exists (select 1 from auth.users u where lower(u.email) = s.email)
  ) x
  where not exists (select 1 from public.newsletter_links l where l.email = x.e and l.city = p_city and l.off_at is not null);
$$;
revoke all on function public._direct_emails(text) from public, anon, authenticated;

create or replace function public._city_members(p_city text)
returns bigint language sql stable security definer set search_path = public as $$
  select case when exists (select 1 from public.newsletter_cities where city = p_city and direct and segment_id is null)
    then (select count(*) from public._direct_emails(p_city))
    else (select count(*) from auth.users u where coalesce(u.email, '') <> '' and p_city = any (public._member_cities(u.id)))
       + (select count(*) from public.newsletter_subs s where s.confirmed_at is not null and p_city = any (s.cities)
            and not exists (select 1 from auth.users u where lower(u.email) = s.email)) end;
$$;
revoke all on function public._city_members(text) from public, anon, authenticated;

-- How many more single emails today's share allows.
create or replace function public._direct_room()
returns int language sql stable security definer set search_path = public as $$
  select greatest(0, 60 - coalesce((select sum(n) from public.newsletter_direct_log where at > now() - interval '24 hours'), 0))::int;
$$;
revoke all on function public._direct_room() from public, anon, authenticated;

-- One email each, in one call to Resend. p_key makes a second try of the same letter harmless. Null = nothing sent.
create or replace function public._direct_send(p_city text, p_subject text, p_html text, p_key text)
returns bigint language plpgsql security definer set search_path = public as $$
declare v_key text; v_n int; v_base text; v_body jsonb; v_id bigint; v_again boolean;
begin
  select base into v_base from public.newsletter_cities where city = p_city;
  select count(*) into v_n from public._direct_emails(p_city);
  select exists (select 1 from public.newsletter_direct_log where what = p_key) into v_again;
  if v_n = 0 or v_n > 60 or (not v_again and v_n > public._direct_room()) then return null; end if;
  select decrypted_secret into v_key from vault.decrypted_secrets where name = 'resend_full_key' limit 1;
  if v_key is null then select decrypted_secret into v_key from vault.decrypted_secrets where name = 'resend_api_key' limit 1; end if;
  if v_key is null then return null; end if;

  insert into public.newsletter_links (email, city) select e, p_city from public._direct_emails(p_city) e on conflict do nothing;
  select jsonb_agg(jsonb_build_object(
           'from', 'Rain Or Shows <noreply@rainorshows.com>', 'to', jsonb_build_array(l.email), 'subject', p_subject,
           'html', replace(p_html, '{{{RESEND_UNSUBSCRIBE_URL}}}', u.url),
           'headers', jsonb_build_object('List-Unsubscribe', '<' || u.url || '>')) order by l.email)
    into v_body
    from public._direct_emails(p_city) e
    join public.newsletter_links l on l.email = e and l.city = p_city
    cross join lateral (select 'https://rainorshows.com' || v_base || '/#/newsletter/stop/' || l.token as url) u;

  select net.http_post(url := 'https://api.resend.com/emails/batch',
           headers := jsonb_build_object('Authorization', 'Bearer ' || trim(v_key), 'Content-Type', 'application/json', 'Idempotency-Key', p_key),
           body := v_body, timeout_milliseconds := 20000) into v_id;
  if not v_again then insert into public.newsletter_direct_log (city, what, n) values (p_city, p_key, v_n); end if;
  return v_id;
end; $$;
revoke all on function public._direct_send(text, text, text, text) from public, anon, authenticated;

-- ---------- choosing ----------
-- Resend's lists only hear about cities that have one.
create or replace function public._member_cities_save(p_user uuid, p_new text[])
returns void language plpgsql security definer set search_path = public as $$
declare v_old text[] := public._member_cities(p_user); v_email text;
begin
  insert into public.member_cities (user_id, cities) values (p_user, p_new)
  on conflict (user_id) do update set cities = excluded.cities, updated_at = now();
  select lower(email) into v_email from auth.users where id = p_user;
  if coalesce(v_email, '') = '' then return; end if;
  update public.newsletter_links set off_at = null where email = v_email and city = any (p_new);   -- picked again
  insert into public.resend_contact_queue (email, action, city)
  select v_email, 'join', c from unnest(p_new) c join public.newsletter_cities n on n.city = c and not n.direct where c <> all (v_old);
  insert into public.resend_contact_queue (email, action, city)
  select v_email, 'leave', c from unnest(v_old) c join public.newsletter_cities n on n.city = c and not n.direct where c <> all (p_new);
end; $$;
revoke all on function public._member_cities_save(uuid, text[]) from public, anon, authenticated;

-- Unticked when they used the Unsubscribe link; ticking it again starts it again. Only cities that can really send.
create or replace function public.newsletter_cities_get()
returns jsonb language sql stable security definer set search_path = public as $$
  select case when auth.uid() is null then null else
    (select jsonb_agg(jsonb_build_object('city', c.city, 'name', c.name, 'on',
               c.city = any (public._member_cities(auth.uid())) and not exists (
                 select 1 from public.newsletter_links l join auth.users u on lower(u.email) = l.email
                  where u.id = auth.uid() and l.city = c.city and l.off_at is not null))
             order by c.sort, c.name)
       from public.newsletter_cities c where c.segment_id is not null or c.direct) end;
$$;
revoke all on function public.newsletter_cities_get() from public, anon;
grant execute on function public.newsletter_cities_get() to authenticated;

-- The Unsubscribe link in a direct city's emails. Returns the city's name, or null for a link we don't know.
create or replace function public.newsletter_stop(p_token uuid)
returns text language plpgsql security definer set search_path = public as $$
declare v_city text; v_name text;
begin
  update public.newsletter_links set off_at = coalesce(off_at, now()) where token = p_token returning city into v_city;
  select name into v_name from public.newsletter_cities where city = v_city;
  return v_name;
end; $$;
revoke all on function public.newsletter_stop(uuid) from public;
grant execute on function public.newsletter_stop(uuid) to anon, authenticated;

-- ---------- the email box, for a direct city ----------
-- Both functions are changed in place, so the originals stay the one copy of everything else.
do $$
declare d text;
begin
  d := pg_get_functiondef('public.newsletter_join(text,text)'::regprocedure);
  if position('or direct' in d) = 0 then
    if position('and segment_id is not null' in d) = 0 then raise exception 'newsletter_join is not the version this file expects'; end if;
    execute replace(d, 'and segment_id is not null', 'and (segment_id is not null or direct)');
  end if;

  d := pg_get_functiondef('public.newsletter_confirm(uuid)'::regprocedure);
  if position('or direct' in d) = 0 then
    if position('and segment_id is not null' in d) = 0 or position('  -- Made afresh' in d) = 0 or position('where c <> r.want;' in d) = 0
      then raise exception 'newsletter_confirm is not the version this file expects'; end if;
    d := replace(d, 'and segment_id is not null', 'and (segment_id is not null or direct)');
    d := replace(d, '  -- Made afresh',
      E'  update public.newsletter_links set off_at = null where email = r.email and city = r.want;\n'
      || E'  -- No list to join; any other city they have already has them.\n'
      || E'  if exists (select 1 from public.newsletter_cities where city = r.want and direct) then return v_name; end if;\n\n  -- Made afresh');
    d := replace(d, 'where c <> r.want;', 'join public.newsletter_cities n on n.city = c and not n.direct where c <> r.want;');
    execute d;
  end if;

  d := pg_get_functiondef('public.resend_contact_enqueue()'::regprocedure);
  if position('newsletter_links' in d) = 0 then
    if position('where c <> ''pdx'';' in d) = 0 or position('delete from public.newsletter_subs where email = lower(old.email);' in d) = 0
      then raise exception 'resend_contact_enqueue is not the version this file expects'; end if;
    d := replace(d, 'where c <> ''pdx'';', 'join public.newsletter_cities n on n.city = c and not n.direct where c <> ''pdx'';');
    d := replace(d, 'delete from public.newsletter_subs where email = lower(old.email);',
      'delete from public.newsletter_subs where email = lower(old.email); delete from public.newsletter_links where email = lower(old.email);');
    execute d;
  end if;

  -- ---------- sending ----------
  d := pg_get_functiondef('public.newsletter_tick()'::regprocedure);
  if position('or direct' in d) = 0 then
    if position('where segment_id is not null' in d) = 0 then raise exception 'newsletter_tick is not the version this file expects'; end if;
    execute replace(d, 'where segment_id is not null', 'where (segment_id is not null or direct)');
  end if;

  d := pg_get_functiondef('public._newsletter_city_tick(public.newsletter_cities,date,int)'::regprocedure);
  if position('_direct_send' in d) = 0 then
    if position('send_req = public._ros_resend(' in d) = 0 or position('''send'', true))' in d) = 0
       or position('v_json ? ''id'' then' in d) = 0 or position('broadcast = v_json ->> ''id''' in d) = 0
      then raise exception '_newsletter_city_tick is not the version this file expects'; end if;
    d := replace(d, 'send_req = public._ros_resend(',
      'send_req = case when c.direct and c.segment_id is null then public._direct_send(c.city, v_subj, v_html, ''letter-'' || c.city || ''-'' || v_day) else public._ros_resend(');
    d := replace(d, '''send'', true))', '''send'', true)) end');
    d := replace(d, 'v_json ? ''id'' then', '(v_json ? ''id'' or v_json ? ''data'') then');
    d := replace(d, 'broadcast = v_json ->> ''id''', 'broadcast = coalesce(v_json ->> ''id'', v_json #>> ''{data,0,id}'')');
    -- Nothing was sent: say why, and let the 10:30 alert tell Nick.
    d := replace(d, E'if v_row.status = ''sending'' then\n',
      E'if v_row.status = ''sending'' then\n    if c.direct and v_row.send_req is null then\n'
      || E'      update public.newsletter_sends s set status = ''failed'', tries = 4, updated_at = now(),\n'
      || E'        note = ''too many people for the free plan: '' || public._city_members(c.city) || '' get this letter'' where s.week = v_day and s.city = c.city;\n'
      || E'      return;\n    end if;\n');
    if position('too many people' in d) = 0 then raise exception '_newsletter_city_tick: sending step not found'; end if;
    execute d;
  end if;

  d := pg_get_functiondef('public.miracle_alert_sweep()'::regprocedure);
  if position('_direct_send' in d) = 0 then
    if position('c.segment_id is not null' in d) = 0 or position('public._ros_resend(' in d) = 0 or position('''send'', true)));' in d) = 0
       or position('and public._city_members(p.city) > 0' in d) = 0
      then raise exception 'miracle_alert_sweep is not the version this file expects'; end if;
    d := replace(d, 'c.segment_id is not null', '(c.segment_id is not null or c.direct)');
    -- The Thursday letter comes first: on a full day a direct city's free-ticket email waits (phones still get theirs).
    d := replace(d, 'and public._city_members(p.city) > 0',
      'and public._city_members(p.city) > 0 and (c.segment_id is not null or public._city_members(p.city) <= public._direct_room())');
    d := replace(d, 'public._ros_resend(',
      'case when r.seg is null then public._direct_send(r.city, v_subj, v_html, ''miracle-'' || r.show_slug) else public._ros_resend(');
    d := replace(d, '''send'', true)));', '''send'', true)) end);');
    execute d;
  end if;
end $$;

-- Once a day: tell Nick, one time, when the direct cities together have outgrown this (they share the 60 a day).
create or replace function public.newsletter_direct_watch()
returns void language plpgsql security definer set search_path = public as $$
declare v_n bigint; v_who text;
begin
  select sum(public._city_members(city)), string_agg(name || ' ' || public._city_members(city), ', ' order by sort)
    into v_n, v_who from public.newsletter_cities where direct and segment_id is null;
  if v_n > 40 and not exists (select 1 from public.newsletter_direct_log where what = 'grown') then
    insert into public.newsletter_direct_log (city, what, n) values ('all', 'grown', 0);
    perform public._fb_alert('City newsletters: over 40 people sent one by one',
      'The free way of sending these letters stops at 60 a day. Now: ' || v_who || '. Time to pick the next free step.');
  end if;
end; $$;
revoke all on function public.newsletter_direct_watch() from public, anon, authenticated;
select cron.schedule('newsletter-direct-watch', '17 18 * * *', 'select public.newsletter_direct_watch()');

-- The Bay Area.
insert into public.newsletter_cities (city, name, base, site_key, page, sort, direct)
values ('bay', 'Bay Area', '/bayarea', 'bayarea', 'bayarea/newsletter/latest.html', 4, true)
on conflict (city) do update set direct = excluded.direct;

-- Moving a direct city to a real list later (<seg> = the segment's id):
--   update newsletter_cities set segment_id = '<seg>', direct = false where city = 'bay';
--   insert into resend_contact_queue (email, action, city) select e, 'add', 'bay' from _direct_emails('bay') e;
-- and check that everyone with off_at set in newsletter_links stays off it (_direct_emails already leaves them out).

select city, name, segment_id is not null as has_list, direct, public._city_members(city) as gets_it from public.newsletter_cities order by sort;
