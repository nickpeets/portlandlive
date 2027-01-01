-- A new member gets the letter of the city they joined from, and only that one (Jan 1 2027). Nick: "I just don't want
-- them to be getting a bunch of different cities newsletters", and the city's box "checked ... which they can uncheck".
--
-- Before this, an account whose city we didn't know got Portland's letter. Anyone who joined by email did: the link in
-- the confirmation email opens rainorshows.com, which is Portland. Now the sign-up itself carries the city (email), or
-- the site reports it a moment after (Google, Apple), and an account whose city we don't know gets no letter at all.
-- A member may also pick no city. member_cities.signup_city keeps the city they joined from, for good; it is null for
-- everyone who joined before Jan 1 2027.
--
-- Run AFTER schema-newsletter-cities.sql, schema-newsletter-signup.sql and schema-newsletter-topics.sql (and again after
-- any re-run of them: this replaces some of their functions). Run once, in full, BEFORE the site code goes out.
-- Safe to re-run.

alter table public.member_cities add column if not exists signup_city text;
alter table public.newsletter_subs add column if not exists signup_city text;
update public.newsletter_subs set signup_city = coalesce(cities[1], want) where signup_city is null;
create or replace function public._newsletter_subs_city() returns trigger language plpgsql as $$
begin new.signup_city := coalesce(new.signup_city, new.want); return new; end; $$;
drop trigger if exists newsletter_subs_city on public.newsletter_subs;
create trigger newsletter_subs_city before insert on public.newsletter_subs for each row execute function public._newsletter_subs_city();

-- Everyone here already stays on Portland, now written down rather than assumed. First run only: later, no row means
-- "city not known yet".
do $$
begin
  if position('array[''pdx''' in pg_get_functiondef('public._member_cities(uuid)'::regprocedure)) > 0 then
    insert into public.member_cities (user_id, cities)
    select id, array['pdx'] from auth.users on conflict (user_id) do nothing;
  end if;
end $$;

create or replace function public._member_cities(p_user uuid)
returns text[] language sql stable security definer set search_path = public as $$
  select coalesce((select cities from public.member_cities where user_id = p_user), '{}'::text[]);
$$;
revoke all on function public._member_cities(uuid) from public, anon, authenticated;

-- Puts an address on exactly these cities' lists, from nothing. The first "add" makes the contact.
create or replace function public._newsletter_start(p_email text, p_cities text[])
returns void language sql security definer set search_path = public as $$
  insert into public.resend_contact_queue (email, action, city)
  select lower(p_email), case when n = 1 then 'add' else 'join' end, c from unnest(p_cities) with ordinality x(c, n) order by n;
$$;
revoke all on function public._newsletter_start(text, text[]) from public, anon, authenticated;

create or replace function public._member_cities_save(p_user uuid, p_new text[])
returns void language plpgsql security definer set search_path = public as $$
declare v_old text[] := public._member_cities(p_user); v_email text;
begin
  insert into public.member_cities (user_id, cities) values (p_user, p_new)
  on conflict (user_id) do update set cities = excluded.cities, updated_at = now();
  select lower(email) into v_email from auth.users where id = p_user;
  if coalesce(v_email, '') = '' then return; end if;
  if cardinality(p_new) = 0 then                            -- no city: off everything
    if cardinality(v_old) > 0 then insert into public.resend_contact_queue (email, action) values (v_email, 'remove'); end if;
    return;
  end if;
  if cardinality(v_old) = 0 then perform public._newsletter_start(v_email, p_new); return; end if;
  insert into public.resend_contact_queue (email, action, city)
  select v_email, 'join', c from unnest(p_new) c where c <> all (v_old);
  insert into public.resend_contact_queue (email, action, city)
  select v_email, 'leave', c from unnest(v_old) c where c <> all (p_new);
end; $$;
revoke all on function public._member_cities_save(uuid, text[]) from public, anon, authenticated;

-- A new account: {"city": "aus", "letter": true} from the sign-up form. Google and Apple can't carry it, so those wait
-- for newsletter_city_signup below.
create or replace function public.resend_contact_enqueue()
returns trigger language plpgsql security definer set search_path = public as $$
declare v_cities text[]; v_city text; v_first text;
begin
  if tg_op = 'INSERT' and coalesce(new.email, '') <> '' then
    select city into v_city from public.newsletter_cities where city = new.raw_user_meta_data ->> 'city';
    select cities, signup_city into v_cities, v_first from public.newsletter_subs where email = lower(new.email) and confirmed_at is not null;
    if v_cities is not null then                       -- already gets the letter by email: keeps the cities they chose
      insert into public.member_cities (user_id, cities, signup_city) values (new.id, v_cities, coalesce(v_city, v_first)) on conflict (user_id) do nothing;
      return null;
    end if;
    if v_city is null then return null; end if;
    v_cities := case when new.raw_user_meta_data ->> 'letter' = 'false' then '{}'::text[] else array[v_city] end;
    insert into public.member_cities (user_id, cities, signup_city) values (new.id, v_cities, v_city) on conflict (user_id) do nothing;
    perform public._newsletter_start(new.email, v_cities);
  elsif tg_op = 'UPDATE' and coalesce(new.email, '') <> '' and new.email is distinct from old.email then
    if coalesce(old.email, '') <> '' then
      insert into public.resend_contact_queue (email, action) values (lower(old.email), 'remove');
      delete from public.newsletter_subs where email = lower(old.email);
    end if;
    perform public._newsletter_start(new.email, public._member_cities(new.id));
  elsif tg_op = 'DELETE' and coalesce(old.email, '') <> '' then
    insert into public.resend_contact_queue (email, action) values (lower(old.email), 'remove');
    delete from public.newsletter_subs where email = lower(old.email);
  end if;
  return null;
exception when others then return null;  -- never block a sign-up
end; $$;

-- The city a new member joined from, and whether its box was still checked. Only for an account made in the last week
-- that has no city on file, so a member looking at another city is never moved.
drop function if exists public.newsletter_city_signup(text);
create or replace function public.newsletter_city_signup(p_city text, p_letter boolean default true)
returns boolean language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null
     or not exists (select 1 from auth.users where id = auth.uid() and created_at > now() - interval '7 days')
     or exists (select 1 from public.member_cities where user_id = auth.uid())
     or not exists (select 1 from public.newsletter_cities where city = p_city) then return false; end if;
  perform public._member_cities_save(auth.uid(), case when coalesce(p_letter, true) then array[p_city] else '{}'::text[] end);
  update public.member_cities set signup_city = p_city where user_id = auth.uid();
  return true;
end; $$;
revoke all on function public.newsletter_city_signup(text, boolean) from public, anon;
grant execute on function public.newsletter_city_signup(text, boolean) to authenticated;

-- The member's own choice. An empty list is a choice too: no letters.
create or replace function public.newsletter_cities_set(p_cities text[])
returns boolean language plpgsql security definer set search_path = public as $$
declare v text[];
begin
  if auth.uid() is null then raise exception 'not signed in' using errcode = 'insufficient_privilege'; end if;
  select coalesce(array_agg(city order by sort), '{}') into v from public.newsletter_cities where city = any (p_cities);
  if cardinality(v) = 0 and cardinality(coalesce(p_cities, '{x}')) > 0 then return false; end if;      -- no such city
  perform public._member_cities_save(auth.uid(), v);
  return true;
end; $$;
revoke all on function public.newsletter_cities_set(text[]) from public, anon;
grant execute on function public.newsletter_cities_set(text[]) to authenticated;

select c.city, public._city_members(c.city) as gets_it,
       (select count(*) from public.member_cities m where m.signup_city = c.city) as joined_here
  from public.newsletter_cities c order by sort;
