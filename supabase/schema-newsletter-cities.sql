-- One newsletter per city (Dec 31 2026). Nick: "somebody in Austin is not going to want to get shows from
-- Portland"; he approved the plan the same day: new members get the city they sign up in, anyone can change it or
-- pick more than one, free-ticket alerts follow the same rule, everyone from before stays on Portland.
--
-- Replaces the sending parts of schema-newsletter.sql, schema-miracle-alerts.sql and push_miracle_trg in
-- schema-push.sql (run those first). Run once, in full, BEFORE the site code that uses it goes out. Safe to re-run,
-- but run schema-newsletter-signup.sql again after it.
--
-- A city is a row in newsletter_cities plus a Resend segment (its mailing list). Portland's list is the original
-- "Members" segment, so nobody was moved. A city with no segment_id, or nobody signed up for it, sends nothing.
-- New city: insert its row, make a segment in Resend, put the segment's id in segment_id.

create table if not exists public.newsletter_cities (
  city       text primary key check (city ~ '^[a-z]{2,8}$'),   -- keyed like CITIES in index.html
  name       text not null,
  base       text not null default '',      -- its path on the site
  site_key   text not null,                 -- the page's <meta name="ros-city">
  page       text not null,
  segment_id text,
  sort       int not null default 100
);
alter table public.newsletter_cities enable row level security;
revoke all on public.newsletter_cities from anon, authenticated;
insert into public.newsletter_cities (city, name, base, site_key, page, sort) values
  ('pdx', 'Portland', '', 'portland', 'og/newsletter/latest.html', 1),
  ('sea', 'Seattle', '/seattle', 'seattle', 'seattle/newsletter/latest.html', 2)
on conflict (city) do nothing;
update public.newsletter_cities set segment_id =
  (select trim(decrypted_secret) from vault.decrypted_secrets where name = 'resend_members_segment' limit 1)
where city = 'pdx' and segment_id is null;

-- Who gets which. No row = Portland only (every member from before Dec 31 2026).
create table if not exists public.member_cities (
  user_id    uuid primary key references auth.users (id) on delete cascade,
  cities     text[] not null check (cardinality(cities) between 1 and 20),
  updated_at timestamptz not null default now()
);
alter table public.member_cities enable row level security;
revoke all on public.member_cities from anon, authenticated;

create or replace function public._member_cities(p_user uuid)
returns text[] language sql stable security definer set search_path = public as $$
  select coalesce((select cities from public.member_cities where user_id = p_user), array['pdx']);
$$;
revoke all on function public._member_cities(uuid) from public, anon, authenticated;

-- ---------- keeping Resend's lists in step ----------
alter table public.resend_contact_queue add column if not exists city text;
alter table public.resend_contact_queue add column if not exists tries int not null default 0;
alter table public.resend_contact_queue drop constraint if exists resend_contact_queue_action_check;
alter table public.resend_contact_queue add constraint resend_contact_queue_action_check
  check (action in ('add', 'remove', 'join', 'leave'));

create or replace function public._member_cities_save(p_user uuid, p_new text[])
returns void language plpgsql security definer set search_path = public as $$
declare v_old text[] := public._member_cities(p_user); v_email text;
begin
  insert into public.member_cities (user_id, cities) values (p_user, p_new)
  on conflict (user_id) do update set cities = excluded.cities, updated_at = now();
  select lower(email) into v_email from auth.users where id = p_user;
  if coalesce(v_email, '') = '' then return; end if;
  insert into public.resend_contact_queue (email, action, city)
  select v_email, 'join', c from unnest(p_new) c where c <> all (v_old);
  insert into public.resend_contact_queue (email, action, city)
  select v_email, 'leave', c from unnest(v_old) c where c <> all (p_new);
end; $$;
revoke all on function public._member_cities_save(uuid, text[]) from public, anon, authenticated;

-- A new or changed address goes on Portland's list first ("add" makes the contact); a member with other cities is
-- then moved to theirs.
create or replace function public.resend_contact_enqueue()
returns trigger language plpgsql security definer set search_path = public as $$
declare v_cities text[];
begin
  if tg_op = 'INSERT' and coalesce(new.email, '') <> '' then
    insert into public.resend_contact_queue (email, action) values (lower(new.email), 'add');
  elsif tg_op = 'UPDATE' and coalesce(new.email, '') <> '' and new.email is distinct from old.email then
    if coalesce(old.email, '') <> '' then
      insert into public.resend_contact_queue (email, action) values (lower(old.email), 'remove');
    end if;
    insert into public.resend_contact_queue (email, action) values (lower(new.email), 'add');
    v_cities := public._member_cities(new.id);
    insert into public.resend_contact_queue (email, action, city)
    select lower(new.email), 'join', c from unnest(v_cities) c where c <> 'pdx';
    if not ('pdx' = any (v_cities)) then
      insert into public.resend_contact_queue (email, action, city) values (lower(new.email), 'leave', 'pdx');
    end if;
  elsif tg_op = 'DELETE' and coalesce(old.email, '') <> '' then
    insert into public.resend_contact_queue (email, action) values (lower(old.email), 'remove');
  end if;
  return null;
exception when others then return null;  -- never block a sign-up
end; $$;

-- Every minute. One step per address at a time (a list can't be joined before the contact exists), and a step
-- Resend turned away is tried again, up to 5 times.
create or replace function public.resend_contact_drain()
returns integer language plpgsql security definer set search_path = public as $$
declare r record; v_seg text; n integer := 0;
begin
  update public.resend_contact_queue q set sent_at = null, request_id = null
    from net._http_response h
   where q.request_id = h.id and q.action in ('join', 'leave') and q.tries < 5
     and q.sent_at > now() - interval '30 minutes'
     and not (coalesce(h.status_code, 0) between 200 and 299)
     and not (q.action = 'leave' and coalesce(h.status_code, 0) = 404);   -- already off that list

  for r in
    select q.* from public.resend_contact_queue q
     where q.sent_at is null
       and not exists (select 1 from public.resend_contact_queue p where p.email = q.email and p.id < q.id
                        and (p.sent_at is null or p.sent_at > now() - interval '45 seconds'))
       and (q.city is null or exists (select 1 from public.newsletter_cities c where c.city = q.city and c.segment_id is not null))
     order by q.id limit 8 for update skip locked
  loop
    select trim(segment_id) into v_seg from public.newsletter_cities where city = coalesce(r.city, 'pdx');
    continue when v_seg is null;
    update public.resend_contact_queue
       set sent_at = now(), tries = tries + 1,
           request_id = case r.action
             when 'add' then public._ros_resend('POST', '/contacts',
               jsonb_build_object('email', r.email, 'unsubscribed', false,
                                  'segments', jsonb_build_array(jsonb_build_object('id', v_seg))))
             when 'join' then public._ros_resend('POST', '/contacts/' || r.email || '/segments/' || v_seg)
             when 'leave' then public._ros_resend('DELETE', '/contacts/' || r.email || '/segments/' || v_seg)
             else public._ros_resend('DELETE', '/contacts/' || r.email) end
     where id = r.id;
    n := n + 1;
  end loop;
  return n;
end; $$;
revoke all on function public.resend_contact_drain() from public, anon, authenticated;

-- ---------- what the site calls ----------
-- The member's choice, with every city on offer: [{"city":"pdx","name":"Portland","on":true}, ...]
create or replace function public.newsletter_cities_get()
returns jsonb language sql stable security definer set search_path = public as $$
  select case when auth.uid() is null then null else
    (select jsonb_agg(jsonb_build_object('city', city, 'name', name, 'on', city = any (public._member_cities(auth.uid())))
                      order by sort, name) from public.newsletter_cities) end;
$$;
revoke all on function public.newsletter_cities_get() from public, anon;
grant execute on function public.newsletter_cities_get() to authenticated;

create or replace function public.newsletter_cities_set(p_cities text[])
returns boolean language plpgsql security definer set search_path = public as $$
declare v text[];
begin
  if auth.uid() is null then raise exception 'not signed in' using errcode = 'insufficient_privilege'; end if;
  select array_agg(city order by sort) into v from public.newsletter_cities where city = any (p_cities);
  if v is null then return false; end if;      -- none picked: the email's own Unsubscribe link stops it
  perform public._member_cities_save(auth.uid(), v);
  return true;
end; $$;
revoke all on function public.newsletter_cities_set(text[]) from public, anon;
grant execute on function public.newsletter_cities_set(text[]) to authenticated;

-- The city a new member signed up in. Only for accounts made in the last day that haven't chosen, so an old member
-- looking at another city is never moved.
create or replace function public.newsletter_city_signup(p_city text)
returns boolean language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null
     or not exists (select 1 from auth.users where id = auth.uid() and created_at > now() - interval '1 day')
     or exists (select 1 from public.member_cities where user_id = auth.uid())
     or not exists (select 1 from public.newsletter_cities where city = p_city) then return false; end if;
  perform public._member_cities_save(auth.uid(), array[p_city]);
  return true;
end; $$;
revoke all on function public.newsletter_city_signup(text) from public, anon;
grant execute on function public.newsletter_city_signup(text) to authenticated;

-- How many members get a city's mail.
create or replace function public._city_members(p_city text)
returns bigint language sql stable security definer set search_path = public as $$
  select count(*) from auth.users u where coalesce(u.email, '') <> '' and p_city = any (public._member_cities(u.id));
$$;
revoke all on function public._city_members(text) from public, anon, authenticated;

-- ---------- Thursday's letter, one per city ----------
alter table public.newsletter_sends add column if not exists city text not null default 'pdx';
alter table public.newsletter_sends drop constraint if exists newsletter_sends_pkey;
alter table public.newsletter_sends add primary key (week, city);

create or replace function public.newsletter_tick() returns void
language plpgsql security definer set search_path = public as $$
declare
  v_now  timestamp := now() at time zone 'America/Los_Angeles';
  v_mins int := extract(hour from v_now)::int * 60 + extract(minute from v_now)::int;
  c record;
begin
  if extract(dow from v_now) <> 4 or v_mins < 9 * 60 or v_mins >= 11 * 60 then return; end if;
  for c in select * from public.newsletter_cities where segment_id is not null order by sort loop
    continue when public._city_members(c.city) = 0;
    begin
      perform public._newsletter_city_tick(c, v_now::date, v_mins);
    exception when others then raise warning 'newsletter %: %', c.city, sqlerrm;   -- one city never stops another
    end;
  end loop;
end; $$;
revoke all on function public.newsletter_tick() from public, anon, authenticated;

create or replace function public._newsletter_city_tick(c public.newsletter_cities, v_day date, v_mins int)
returns void language plpgsql security definer set search_path = public as $$
declare
  v_url text := 'https://rainorshows.com/' || c.page;
  v_row public.newsletter_sends;
  r record; v_html text; v_subj text; v_week text; v_json jsonb; v_bad text;
begin
  select * into v_row from public.newsletter_sends s where s.week = v_day and s.city = c.city;
  if not found then
    insert into public.newsletter_sends (week, city, status, fetch_req) values (v_day, c.city, 'fetching',
      net.http_get(url := v_url, params := jsonb_build_object('cb', extract(epoch from now())::bigint::text), timeout_milliseconds := 20000));
    return;
  end if;

  -- Not out by 10:30, or out of tries: tell Nick once.
  if v_row.status in ('fetching', 'sending', 'failed') and (v_mins >= 10 * 60 + 30 or v_row.tries >= 4) and not v_row.alerted then
    update public.newsletter_sends s set alerted = true where s.week = v_day and s.city = c.city;
    perform public._fb_alert(c.name || ' newsletter did NOT go out (' || v_day || ')',
      'The Thursday newsletter for ' || c.name || ' failed: ' || coalesce(v_row.note, 'no reason given') || E'\n\nPreview: ' || v_url);
    return;
  end if;

  if v_row.status = 'fetching' then
    select * into r from net._http_response where id = v_row.fetch_req;
    if not found then return; end if;
    v_html := r.content;
    v_week := substring(coalesce(v_html, '') from 'name="ros-week" content="([0-9-]+)"');
    v_bad := case
      when r.status_code is distinct from 200 then 'page fetch: ' || coalesce(r.error_msg, 'HTTP ' || r.status_code, 'no answer')
      when v_week is distinct from v_day::text then 'page is from ' || coalesce(v_week, '?') || ', not today -- the nightly build may not have run'
      when substring(v_html from 'name="ros-city" content="([a-z-]+)"') is distinct from c.site_key then 'the page is another city''s' end;
    if v_bad is not null then
      update public.newsletter_sends s set tries = s.tries + 1, note = v_bad, updated_at = now(),
        status = case when s.tries + 1 >= 4 then 'failed' else 'fetching' end,
        fetch_req = net.http_get(url := v_url, params := jsonb_build_object('cb', extract(epoch from now())::bigint::text), timeout_milliseconds := 20000)
      where s.week = v_day and s.city = c.city;
      return;
    end if;
    v_subj := coalesce(substring(v_html from '<title>(.*?)</title>'), c.name || ' shows this week');
    v_subj := replace(replace(replace(replace(v_subj, '&#x27;', ''''), '&quot;', '"'), '&lt;', '<'), '&amp;', '&');
    update public.newsletter_sends s set status = 'sending', subject = v_subj, tries = s.tries + 1, updated_at = now(),
      send_req = public._ros_resend('POST', '/broadcasts', jsonb_build_object(
        'segment_id', trim(c.segment_id), 'from', 'Rain Or Shows <noreply@rainorshows.com>', 'subject', v_subj,
        'html', v_html, 'name', 'Weekly ' || c.name || ' ' || v_day, 'send', true))
    where s.week = v_day and s.city = c.city;
    return;
  end if;

  if v_row.status = 'sending' then
    select * into r from net._http_response where id = v_row.send_req;
    if not found then return; end if;
    v_json := case when r.content ~ '^\s*\{' then r.content::jsonb else '{}'::jsonb end;
    if r.status_code between 200 and 299 and v_json ? 'id' then
      update public.newsletter_sends s set status = 'sent', broadcast = v_json ->> 'id', note = null, updated_at = now()
       where s.week = v_day and s.city = c.city;
    else
      update public.newsletter_sends s set status = case when s.tries >= 4 then 'failed' else 'fetching' end, updated_at = now(),
        note = 'send: ' || coalesce(v_json ->> 'message', r.error_msg, 'HTTP ' || r.status_code),
        fetch_req = net.http_get(url := v_url, params := jsonb_build_object('cb', extract(epoch from now())::bigint::text), timeout_milliseconds := 20000)
      where s.week = v_day and s.city = c.city;
    end if;
  end if;
end; $$;
revoke all on function public._newsletter_city_tick(public.newsletter_cities, date, int) from public, anon, authenticated;

-- ---------- free-ticket alerts: only the show's city ----------
alter table public.ticket_posts add column if not exists city text not null default 'pdx';
alter table public.ticket_posts drop constraint if exists ticket_posts_city_valid;
alter table public.ticket_posts add constraint ticket_posts_city_valid check (city ~ '^[a-z]{2,8}$');
alter table public.miracle_alerts add column if not exists city text not null default 'pdx';

create or replace function public.miracle_alert_sweep()
returns integer language plpgsql security definer set search_path = public as $$
declare
  r record; v_today date; v_sent_today integer;
  v_title text; v_venue text; v_when text; v_url text; v_subj text; v_html text; v_n integer := 0;
begin
  v_today := (now() at time zone 'America/Los_Angeles')::date;
  for r in
    select distinct on (p.show_slug) p.*, c.name as city_name, c.base as city_base, trim(c.segment_id) as seg
      from public.ticket_posts p
      join auth.users u on u.id = p.user_id
      join public.newsletter_cities c on c.city = p.city and c.segment_id is not null
     where p.price_type = 'free'
       and p.created_at <= now() - interval '10 minutes'
       and p.created_at >  now() - interval '24 hours'
       and u.created_at <= p.created_at - interval '24 hours'
       and public._ros_slug_date(p.show_slug) >= v_today
       and not exists (select 1 from public.miracle_alerts a where a.show_slug = p.show_slug)
       and public._city_members(p.city) > 0
     order by p.show_slug, p.created_at
  loop
    select count(*) into v_sent_today from public.miracle_alerts
     where (sent_at at time zone 'America/Los_Angeles')::date = v_today;
    exit when v_sent_today >= 3;

    v_title := nullif(trim(r.show_title), '');
    v_venue := nullif(trim(r.show_venue), '');
    v_when  := to_char(public._ros_slug_date(r.show_slug), 'FMDay, Mon FMDD');
    v_url   := 'https://rainorshows.com' || r.city_base || '/show/' || r.show_slug || '/?ref=miracle-email';
    v_subj  := 'A miracle on Rain Or Shows: free tickets' || coalesce(' to ' || v_title, '');
    v_html  :=
      '<div style="font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif;font-size:15px;line-height:1.5;color:#222;max-width:560px">'
      || '<p style="display:inline-block;background:#e3b23c;color:#3a2a10;font-weight:700;padding:4px 12px;border-radius:999px;margin:0 0 14px">&#10024; A miracle</p>'
      || '<p style="margin:0 0 6px">Someone on Rain Or Shows is giving away '
      || case when r.quantity = 1 then 'a free ticket' else r.quantity || ' free tickets' end || ' in ' || public._ros_esc(r.city_name) || '.</p>'
      || coalesce('<p style="font-size:20px;font-weight:700;margin:10px 0 2px">' || public._ros_esc(v_title) || '</p>', '')
      || '<p style="margin:0 0 18px;color:#555">' || coalesce(public._ros_esc(v_venue) || ' &middot; ', '') || v_when || '</p>'
      || '<p style="margin:0 0 18px"><a href="' || v_url || '" '
      || 'style="background:#b5562b;color:#fff;text-decoration:none;padding:10px 18px;border-radius:999px;display:inline-block">See the miracle</a></p>'
      || '<p>First to message the giver usually gets them.</p>'
      || '<p style="font-size:12px;color:#999;margin-top:28px">You get ' || public._ros_esc(r.city_name) || ' emails because you signed up on Rain Or Shows. '
      || '<a href="https://rainorshows.com/#/newsletter" style="color:#999">Change city</a> &middot; '
      || '<a href="{{{RESEND_UNSUBSCRIBE_URL}}}" style="color:#999">Unsubscribe</a><br>'
      || 'Rain Or Shows &middot; 4822 SW Scholls Ferry Rd, Portland, OR 97225</p></div>';

    insert into public.miracle_alerts (show_slug, ticket_post_id, city, request_id)
    values (r.show_slug, r.id, r.city,
            public._ros_resend('POST', '/broadcasts', jsonb_build_object(
              'segment_id', r.seg, 'from', 'Rain Or Shows <noreply@rainorshows.com>', 'subject', v_subj,
              'html', v_html, 'name', 'Miracle: ' || r.show_slug, 'send', true)));
    v_n := v_n + 1;
  end loop;
  return v_n;
end; $$;
revoke all on function public.miracle_alert_sweep() from public, anon, authenticated;

-- The phone notification for the same alert.
create or replace function public.push_miracle_trg()
returns trigger language plpgsql security definer set search_path = public as $$
begin
  insert into public.push_outbox (user_id, kind, title, body, url)
  select distinct t.user_id, 'miracle', 'Free ticket posted', 'Someone is giving away a ticket. First come, first served.',
         coalesce((select base from public.newsletter_cities where city = new.city), '') || '/show/' || new.show_slug || '/'
  from public.push_tokens t
  where new.city = any (public._member_cities(t.user_id));
  return null;
exception when others then return null; end $$;

select city, name, segment_id is not null as has_list, public._city_members(city) as members from public.newsletter_cities order by sort;
