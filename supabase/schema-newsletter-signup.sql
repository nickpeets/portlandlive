-- Get the Thursday newsletter without an account (Dec 31 2026). Nick approved the box in the show list the same day.
--
-- The box takes an email address and mails a link; nothing is sent to an address until its owner taps that link.
-- A confirmed address goes on that city's Resend list, so it gets what members get: the Thursday letter and the
-- free-ticket emails. Unsubscribe is Resend's own link at the bottom of every one.
--
-- Run AFTER schema-newsletter-cities.sql (and again after any re-run of it: this replaces _city_members and
-- resend_contact_enqueue). Run once, in full, BEFORE the site code goes out. Safe to re-run.

create table if not exists public.newsletter_subs (
  email        text primary key check (email = lower(email)),
  cities       text[] not null default '{}',          -- confirmed
  want         text not null,                          -- the city last asked for
  token        uuid not null default gen_random_uuid() unique,
  sends        int not null default 0,                 -- link emails in the current day
  sent_at      timestamptz,
  ip_hash      text,                                   -- cleared once confirmed
  created_at   timestamptz not null default now(),
  confirmed_at timestamptz
);
alter table public.newsletter_subs enable row level security;
revoke all on public.newsletter_subs from anon, authenticated;

-- What the box calls. Never says whether an address is already known.
-- 'ok' (look in your email) | 'bad' (not an address, or no such city) | 'busy' (too many today)
create or replace function public.newsletter_join(p_email text, p_city text)
returns text language plpgsql security definer set search_path = public as $$
declare
  v_email text := lower(trim(coalesce(p_email, '')));
  v_name text; v_base text; v_ip text := md5('ros-nl:' || coalesce(public.request_ip(), '')); v_row public.newsletter_subs; v_url text;
begin
  if length(v_email) > 254 or v_email !~ '^[a-z0-9][a-z0-9._+-]*@([a-z0-9-]+\.)+[a-z]{2,}$' then return 'bad'; end if;
  select name, base into v_name, v_base from public.newsletter_cities where city = p_city and segment_id is not null;
  if v_name is null then return 'bad'; end if;

  perform pg_advisory_xact_lock(hashtext('newsletter_join'));      -- so the counts below hold
  delete from public.newsletter_subs where confirmed_at is null and created_at < now() - interval '30 days';
  select * into v_row from public.newsletter_subs where email = v_email;

  -- The same address again within two minutes, or a fourth time in a day: the link is already in their inbox.
  if v_row.sent_at > now() - interval '2 minutes'
     or (v_row.sent_at > now() - interval '1 day' and v_row.sends >= 3) then return 'ok'; end if;
  -- Resend's free plan sends 100 single emails a day, and sign-in emails need most of them.
  if (select coalesce(sum(sends), 0) from public.newsletter_subs where sent_at > now() - interval '1 day') >= 40
     or (select count(*) from public.newsletter_subs where ip_hash = v_ip and sent_at > now() - interval '1 hour') >= 10
  then return 'busy'; end if;

  insert into public.newsletter_subs (email, want, sends, sent_at, ip_hash) values (v_email, p_city, 1, now(), v_ip)
  on conflict (email) do update set want = excluded.want, ip_hash = excluded.ip_hash, sent_at = now(),
    sends = case when newsletter_subs.sent_at > now() - interval '1 day' then newsletter_subs.sends + 1 else 1 end
  returning * into v_row;

  v_url := 'https://rainorshows.com' || v_base || '/#/newsletter/confirm/' || v_row.token;
  perform public._ros_send_email(v_email, 'Confirm: ' || v_name || '''s shows, every Thursday',
    '<div style="font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif;font-size:16px;line-height:1.5;color:#222;max-width:560px">'
    || '<p style="font-size:20px;font-weight:700;margin:0 0 8px">One tap and you''re in</p>'
    || '<p style="margin:0 0 18px">You asked for ' || public._ros_esc(v_name) || '''s music and comedy by email, every Thursday morning. We''ll also tell you when someone gives away free tickets.</p>'
    || '<p style="margin:0 0 18px"><a href="' || v_url || '" style="background:#b5562b;color:#fff;text-decoration:none;padding:12px 22px;border-radius:999px;display:inline-block;font-weight:700">Yes, email me</a></p>'
    || '<p style="font-size:13px;color:#767676">Didn''t ask for this? Ignore it and you won''t hear from us.<br>Rain Or Shows &middot; 4822 SW Scholls Ferry Rd, Portland, OR 97225</p></div>');
  return 'ok';
end; $$;
revoke all on function public.newsletter_join(text, text) from public;
grant execute on function public.newsletter_join(text, text) to anon, authenticated;

-- The link in that email. Returns the city's name, or null for a link we don't know. Tapping twice is fine.
create or replace function public.newsletter_confirm(p_token uuid)
returns text language plpgsql security definer set search_path = public as $$
declare r public.newsletter_subs; v_user uuid; v_cities text[]; v_name text;
begin
  select * into r from public.newsletter_subs where token = p_token for update;
  if not found then return null; end if;
  select name into v_name from public.newsletter_cities where city = r.want and segment_id is not null;
  if v_name is null then return null; end if;
  if r.want = any (r.cities) and r.confirmed_at > coalesce(r.sent_at, r.created_at) then return v_name; end if;

  -- An account with this address keeps the cities it has and gains this one.
  select id into v_user from auth.users where lower(email) = r.email limit 1;
  v_cities := case when v_user is null then r.cities else public._member_cities(v_user) end;
  if not (r.want = any (v_cities)) then v_cities := v_cities || r.want; end if;
  if v_user is not null then
    insert into public.member_cities (user_id, cities) values (v_user, v_cities)
    on conflict (user_id) do update set cities = excluded.cities, updated_at = now();
  end if;
  update public.newsletter_subs set cities = v_cities, confirmed_at = now(), ip_hash = null where email = r.email;

  -- Made afresh, so someone who once unsubscribed and has now asked again gets mail again. The queue does one
  -- step per address a minute.
  insert into public.resend_contact_queue (email, action) values (r.email, 'remove');
  insert into public.resend_contact_queue (email, action, city) values (r.email, 'add', r.want);
  insert into public.resend_contact_queue (email, action, city)
  select r.email, 'join', c from unnest(v_cities) c where c <> r.want;
  return v_name;
end; $$;
revoke all on function public.newsletter_confirm(uuid) from public;
grant execute on function public.newsletter_confirm(uuid) to anon, authenticated;

-- A city's letter goes out when anyone wants it, with an account or without.
create or replace function public._city_members(p_city text)
returns bigint language sql stable security definer set search_path = public as $$
  select (select count(*) from auth.users u where coalesce(u.email, '') <> '' and p_city = any (public._member_cities(u.id)))
       + (select count(*) from public.newsletter_subs s where s.confirmed_at is not null and p_city = any (s.cities)
            and not exists (select 1 from auth.users u where lower(u.email) = s.email));
$$;
revoke all on function public._city_members(text) from public, anon, authenticated;

-- As in schema-newsletter-cities.sql, plus: someone already getting the letter who then makes an account keeps the
-- cities they chose, and deleting the account takes the address off everything.
create or replace function public.resend_contact_enqueue()
returns trigger language plpgsql security definer set search_path = public as $$
declare v_cities text[];
begin
  if tg_op = 'INSERT' and coalesce(new.email, '') <> '' then
    select cities into v_cities from public.newsletter_subs where email = lower(new.email) and confirmed_at is not null;
    if v_cities is not null then
      insert into public.member_cities (user_id, cities) values (new.id, v_cities) on conflict (user_id) do nothing;
      return null;                                     -- already on the right lists
    end if;
    insert into public.resend_contact_queue (email, action) values (lower(new.email), 'add');
  elsif tg_op = 'UPDATE' and coalesce(new.email, '') <> '' and new.email is distinct from old.email then
    if coalesce(old.email, '') <> '' then
      insert into public.resend_contact_queue (email, action) values (lower(old.email), 'remove');
      delete from public.newsletter_subs where email = lower(old.email);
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
    delete from public.newsletter_subs where email = lower(old.email);
  end if;
  return null;
exception when others then return null;  -- never block a sign-up
end; $$;

-- The free-ticket email's footer no longer says everyone who gets it has an account.
do $$
declare d text := pg_get_functiondef('public.miracle_alert_sweep()'::regprocedure);
begin
  if position('because you have a Rain Or Shows account' in d) > 0 then
    execute replace(d, 'because you have a Rain Or Shows account', 'because you signed up on Rain Or Shows');
  end if;
end $$;

select city, public._city_members(city) as gets_it from public.newsletter_cities order by sort;
