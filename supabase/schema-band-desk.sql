-- The band's own dashboard (Jan 2 2027, Nick: "fans shouldn't plan a band's tour"; "how does a band have a different
-- dashboard?"). A band has no account of its own: its members do, and a verified band shows up in their menu.
--
--   band_members   who can open it. The first one in is the lead, and only the lead can take others out.
--   band_invites   a link for one bandmate: works once, for seven days.
--   band_towns     cities the band wants to play. Public: fans there see the band at the end of Swipe.
--   band_dates     the tour calendar. Pay, notes of a venue and anything not booked stay with the band; a booked night's
--                  date, city and venue are public (band_tour).
--   band_homes     where the drive starts. No row: somewhere we don't cover, so no drive there or back is counted.
--
-- Everything hangs off band_merch, which exists once a band is verified and goes when the mark is taken away.
-- Run AFTER schema-band-claims.sql and schema-band-asks.sql. Run once, in full, in the Supabase SQL Editor, BEFORE the
-- site code goes out. Re-running is safe.

create table if not exists public.band_members (
  act_key   text not null references public.band_merch (act_key) on delete cascade,
  user_id   uuid not null references auth.users (id) on delete cascade,
  lead      boolean not null default false,
  joined_at timestamptz not null default now(),
  primary key (act_key, user_id)
);
create index if not exists band_members_user_idx on public.band_members (user_id);
create unique index if not exists band_members_lead_idx on public.band_members (act_key) where lead;
create table if not exists public.band_invites (
  token      uuid primary key default gen_random_uuid(),
  act_key    text not null references public.band_merch (act_key) on delete cascade,
  created_at timestamptz not null default now()
);
create table if not exists public.band_towns (
  act_key text not null references public.band_merch (act_key) on delete cascade,
  city    text not null check (city ~ '^[a-z]{2,4}$'),
  primary key (act_key, city)
);
create table if not exists public.band_dates (
  act_key text not null references public.band_merch (act_key) on delete cascade,
  day     date not null,
  city    text not null check (city ~ '^[a-z]{2,4}$'),
  venue   text not null default '' check (char_length(venue) <= 80),
  pay     integer not null default 0 check (pay between 0 and 999999),
  booked  boolean not null default false,
  primary key (act_key, day)
);
create table if not exists public.band_homes (
  act_key text primary key references public.band_merch (act_key) on delete cascade,
  city    text not null check (city ~ '^[a-z]{2,4}$')
);
alter table public.band_members enable row level security;
alter table public.band_invites enable row level security;
alter table public.band_towns enable row level security;
alter table public.band_dates enable row level security;
alter table public.band_homes enable row level security;
revoke all on public.band_members, public.band_invites, public.band_towns, public.band_dates, public.band_homes from anon, authenticated;

-- Which bands have it. Nick, Jan 2 2027: "just for me. And if I want to turn it on for another band, I'll let you know."
-- To turn one on: insert into public.band_desks values ('<its act_key in band_merch>');
create table if not exists public.band_desks (act_key text primary key);
alter table public.band_desks enable row level security;
revoke all on public.band_desks from anon, authenticated;
insert into public.band_desks values ('jester brown') on conflict do nothing;
create or replace function public.band_desk_on(p_key text)
returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.band_desks where act_key = p_key);
$$;
revoke all on function public.band_desk_on(text) from public;
grant execute on function public.band_desk_on(text) to anon, authenticated;

create or replace function public._in_band(p_key text)
returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.band_members where act_key = p_key and user_id = auth.uid());
$$;
revoke all on function public._in_band(text) from public, anon, authenticated;

create or replace function public.my_bands()
returns table (act_key text, band_name text) language sql stable security definer set search_path = public as $$
  select b.act_key, b.band_name from public.band_members m join public.band_merch b using (act_key) where m.user_id = auth.uid() order by m.joined_at;
$$;
revoke all on function public.my_bands() from public, anon;
grant execute on function public.my_bands() to authenticated;

-- Opens the door with an invite, or with the band's private merch link while nobody has used it for this yet.
-- The band's key | 'asked' (the merch link, but someone is already in: they can invite you) | null (a link we don't know)
create or replace function public.band_join(p_token uuid)
returns text language plpgsql security definer set search_path = public as $$
declare v_key text; v_uid uuid := auth.uid();
begin
  if v_uid is null then raise exception 'not signed in' using errcode = 'insufficient_privilege'; end if;
  delete from public.band_invites where created_at < now() - interval '7 days';
  select act_key into v_key from public.band_merch where token = p_token and public.band_desk_on(act_key) for update;
  if found then
    if public._in_band(v_key) then return v_key; end if;
    if exists (select 1 from public.band_members where act_key = v_key) then return 'asked'; end if;
    insert into public.band_members (act_key, user_id, lead) values (v_key, v_uid, true);
    return v_key;
  end if;
  select act_key into v_key from public.band_invites where token = p_token for update;
  if not found then return null; end if;
  if public._in_band(v_key) then return v_key; end if;           -- the sender trying their own link doesn't use it up
  delete from public.band_invites where token = p_token;
  insert into public.band_members (act_key, user_id) values (v_key, v_uid);
  return v_key;
end; $$;
revoke all on function public.band_join(uuid) from public, anon;
grant execute on function public.band_join(uuid) to authenticated;

create or replace function public.band_invite(p_key text)
returns uuid language plpgsql security definer set search_path = public as $$
declare v uuid;
begin
  if not public._in_band(p_key) then return null; end if;
  delete from public.band_invites where created_at < now() - interval '7 days';
  if (select count(*) from public.band_invites where act_key = p_key) >= 20 then return null; end if;
  insert into public.band_invites (act_key) values (p_key) returning token into v;
  return v;
end; $$;
revoke all on function public.band_invite(text) from public, anon;
grant execute on function public.band_invite(text) to authenticated;

-- Leave, or (the lead) take someone out. If the lead leaves, whoever has been there longest takes over.
create or replace function public.band_member_out(p_key text, p_user uuid)
returns boolean language plpgsql security definer set search_path = public as $$
declare v_lead boolean;
begin
  perform 1 from public.band_merch where act_key = p_key for update;
  select lead or not exists (select 1 from public.band_members l where l.act_key = p_key and l.lead) into v_lead   -- the lead may have deleted their account
    from public.band_members where act_key = p_key and user_id = auth.uid();
  if not found or (p_user is distinct from auth.uid() and not v_lead) then return false; end if;
  delete from public.band_members where act_key = p_key and user_id = p_user;
  if not found then return false; end if;
  if not exists (select 1 from public.band_members where act_key = p_key and lead) then
    update public.band_members set lead = true where act_key = p_key and user_id =
      (select user_id from public.band_members where act_key = p_key order by joined_at, user_id limit 1);
  end if;
  return true;
end; $$;
revoke all on function public.band_member_out(text, uuid) from public, anon;
grant execute on function public.band_member_out(text, uuid) to authenticated;

-- Everything on the dashboard. Fans only ever as counts. Null if it isn't your band.
-- p_slugs: the band's own upcoming shows, which live in the site's files and not here.
create or replace function public.band_desk(p_key text, p_slugs text[] default '{}')
returns json language plpgsql stable security definer set search_path = public as $$
begin
  if not public._in_band(p_key) then return null; end if;
  return (select json_build_object('key', b.act_key, 'band', b.band_name, 'merch', b.token, 'items', b.items,
    'home', (select h.city from public.band_homes h where h.act_key = p_key),
    'asks', coalesce((select json_object_agg(x.city, x.n) from (select a.city, count(*)::int as n from public.band_asks a where a.act_key = p_key group by 1) x), '{}'::json),
    'towns', coalesce((select json_agg(t.city) from public.band_towns t where t.act_key = p_key), '[]'::json),
    'dates', coalesce((select json_agg(json_build_object('day', d.day, 'city', d.city, 'venue', d.venue, 'pay', d.pay, 'booked', d.booked) order by d.day)
                         from public.band_dates d where d.act_key = p_key), '[]'::json),
    'going', coalesce((select json_object_agg(x.show_slug, x.n) from (select g.show_slug, count(*)::int as n from public.show_attendees g where g.show_slug = any (p_slugs[1:60]) group by 1) x), '{}'::json),
    'wants', coalesce((select json_object_agg(x.show_slug, x.n) from (select w.show_slug, count(distinct w.user_id)::int as n from public.show_merch_wants w where w.act_key = p_key group by 1) x), '{}'::json),
    'members', (select json_agg(json_build_object('id', m.user_id, 'name', coalesce(p.display_name, 'Someone'), 'lead', m.lead or not exists (select 1 from public.band_members l where l.act_key = p_key and l.lead), 'me', m.user_id = auth.uid()) order by m.joined_at)
                  from public.band_members m left join public.profiles p on p.id = m.user_id where m.act_key = p_key))
    from public.band_merch b where b.act_key = p_key);
end; $$;
revoke all on function public.band_desk(text, text[]) from public, anon;
grant execute on function public.band_desk(text, text[]) to authenticated;

create or replace function public.band_town_set(p_key text, p_city text, p_on boolean)
returns boolean language plpgsql security definer set search_path = public as $$
begin
  if not public._in_band(p_key) or coalesce(p_city, '') !~ '^[a-z]{2,4}$' then return false; end if;
  if not coalesce(p_on, false) then delete from public.band_towns where act_key = p_key and city = p_city; return true; end if;
  if (select count(*) from public.band_towns where act_key = p_key) >= 40 then return false; end if;
  insert into public.band_towns (act_key, city) values (p_key, p_city) on conflict do nothing;
  return true;
end; $$;
revoke all on function public.band_town_set(text, text, boolean) from public, anon;
grant execute on function public.band_town_set(text, text, boolean) to authenticated;

create or replace function public.band_home_set(p_key text, p_city text)
returns boolean language plpgsql security definer set search_path = public as $$
begin
  if not public._in_band(p_key) then return false; end if;
  if coalesce(p_city, '') = '' then delete from public.band_homes where act_key = p_key; return true; end if;
  if p_city !~ '^[a-z]{2,4}$' then return false; end if;
  insert into public.band_homes (act_key, city) values (p_key, p_city) on conflict (act_key) do update set city = excluded.city;
  return true;
end; $$;
revoke all on function public.band_home_set(text, text) from public, anon;
grant execute on function public.band_home_set(text, text) to authenticated;

-- One night. p_city null takes it off the calendar.
create or replace function public.band_date_set(p_key text, p_day date, p_city text, p_venue text, p_pay integer, p_booked boolean)
returns boolean language plpgsql security definer set search_path = public as $$
declare v_venue text := btrim(regexp_replace(coalesce(p_venue, ''), '\s+', ' ', 'g'));
begin
  if not public._in_band(p_key) or p_day is null then return false; end if;
  if p_city is null then delete from public.band_dates where act_key = p_key and day = p_day; return true; end if;
  if p_city !~ '^[a-z]{2,4}$' or char_length(v_venue) > 80 or coalesce(p_pay, 0) not between 0 and 999999
     or p_day < current_date - 1 or p_day > current_date + 730
     or (select count(*) from public.band_dates where act_key = p_key and day <> p_day) >= 400 then return false; end if;
  insert into public.band_dates (act_key, day, city, venue, pay, booked) values (p_key, p_day, p_city, v_venue, coalesce(p_pay, 0), coalesce(p_booked, false))
  on conflict (act_key, day) do update set city = excluded.city, venue = excluded.venue, pay = excluded.pay, booked = excluded.booked;
  return true;
end; $$;
revoke all on function public.band_date_set(text, date, text, text, integer, boolean) from public, anon;
grant execute on function public.band_date_set(text, date, text, text, integer, boolean) to authenticated;

-- The band's public page: booked nights still to come. Never the pay, never a maybe.
create or replace function public.band_tour(p_key text)
returns table (day date, city text, venue text) language sql stable security definer set search_path = public as $$
  select d.day, d.city, d.venue from public.band_dates d
   where d.act_key = lower(btrim(p_key)) and d.booked and d.day >= (now() at time zone 'America/Los_Angeles')::date order by 1 limit 60;
$$;
revoke all on function public.band_tour(text) from public;
grant execute on function public.band_tour(text) to anon, authenticated;

-- Bands that want to play a city, for the last card in Swipe there. asked: you already did.
create or replace function public.bands_wanting(p_city text)
returns table (act_key text, band_name text, asked boolean) language sql stable security definer set search_path = public as $$
  select b.act_key, b.band_name, exists (select 1 from public.band_asks a where a.act_key = b.act_key and a.user_id = auth.uid())
    from public.band_towns t join public.band_merch b using (act_key) where t.city = p_city order by 1 limit 200;
$$;
revoke all on function public.bands_wanting(text) from public;
grant execute on function public.bands_wanting(text) to anon, authenticated;
