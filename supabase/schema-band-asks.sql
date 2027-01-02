-- "Bring them to Seattle" (Jan 1 2027, Nick, on regional bands touring: "I think it needs to be a feature").
--
-- A member asks for a band to come play the city they live in. One per person per band, and it counts only for their
-- own home city, so "12 people in Seattle asked" is 12 members who call Seattle home. It's interest, not attendance:
-- never word it as "would go". The tour game (assets/tour-game.js) and band pages both use it. Playing the game saves nothing.
--
-- Nobody sees who asked, only how many. Deleting an account takes its rows.
-- Run once, in full, in the Supabase SQL Editor, BEFORE the site code goes out. Re-running is safe.

create table if not exists public.band_asks (
  act_key    text not null check (char_length(act_key) between 1 and 200),
  user_id    uuid not null references auth.users (id) on delete cascade,
  city       text not null check (city ~ '^[a-z]{2,4}$'),          -- a key of CITIES in index.html
  band_name  text not null check (char_length(band_name) between 1 and 120),
  created_at timestamptz not null default now(),
  primary key (act_key, user_id)
);
create index if not exists band_asks_user_idx on public.band_asks (user_id);
alter table public.band_asks enable row level security;
revoke all on public.band_asks from anon, authenticated;

-- True when it was saved (or taken back), false when it couldn't be.
create or replace function public.band_ask_set(p_key text, p_band text, p_city text, p_on boolean)
returns boolean language plpgsql security definer set search_path = public as $$
declare v_uid uuid := auth.uid(); v_key text := lower(btrim(coalesce(p_key, ''))); v_band text := btrim(coalesce(p_band, ''));
begin
  if v_uid is null then return false; end if;
  if not coalesce(p_on, false) then
    delete from public.band_asks where act_key = v_key and user_id = v_uid;
    return true;
  end if;
  if char_length(v_key) not between 1 and 200 or char_length(v_band) not between 1 and 120 or coalesce(p_city, '') !~ '^[a-z]{2,4}$' then return false; end if;
  if (select count(*) from public.band_asks where user_id = v_uid and act_key <> v_key) >= 200 then return false; end if;
  insert into public.band_asks (act_key, user_id, city, band_name) values (v_key, v_uid, p_city, v_band)
    on conflict (act_key, user_id) do update set city = excluded.city, band_name = excluded.band_name;
  return true;
end; $$;
revoke all on function public.band_ask_set(text, text, text, boolean) from public, anon;
grant execute on function public.band_ask_set(text, text, text, boolean) to authenticated;

-- How many asked, by city. mine: the city the caller asked from, if they did.
create or replace function public.band_asks_for(p_key text)
returns table (city text, n integer, mine boolean) language sql stable security definer set search_path = public as $$
  select a.city, count(*)::int, coalesce(bool_or(a.user_id = auth.uid()), false)
    from public.band_asks a where a.act_key = lower(btrim(p_key)) group by a.city order by 2 desc, 1;
$$;
revoke all on function public.band_asks_for(text) from public;
grant execute on function public.band_asks_for(text) to anon, authenticated;
