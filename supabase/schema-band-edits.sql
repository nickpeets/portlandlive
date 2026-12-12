-- Band edits, set from a band page by a moderator (Dec 11 2026).
--
-- Nick: "we need to be more selective in naming band pages and I need a way
-- to edit as administrator". Band pages come from show titles (the resolver in
-- sampler/artist-resolver.js); this table corrects what it gets wrong:
--   new_name  -- show the act under this name. A name another act already
--                uses merges the two ("Steve Wilkinson & Grant Cumpston" ->
--                "Steve Wilkinson").
--   hidden    -- not a band: no page, no "On the bill" chip, no alerts.
-- Keyed by the act key (actKey(): lower case, no leading "The", no "& The ..."
-- tail, punctuation as spaces). The site reads these on load and the nightly
-- build applies them to the act keys behind follows and new-show alerts.
--
-- Run once, in full, in the Supabase SQL Editor.

create table if not exists public.band_edits (
  act_key text primary key,
  new_name text,
  hidden boolean not null default false,
  set_by uuid references auth.users (id) on delete set null,
  updated_at timestamptz not null default now(),
  constraint band_edits_key_length check (char_length(act_key) between 1 and 200),
  constraint band_edits_name_length check (new_name is null or char_length(new_name) between 1 and 120)
);
alter table public.band_edits enable row level security;
revoke all on public.band_edits from anon, authenticated;

-- Set an edit; a blank name and hidden = false clears it. Moderators only.
create or replace function public.set_band_edit(p_key text, p_name text, p_hidden boolean)
returns void language plpgsql security definer set search_path = public as $$
begin
  if not public.is_moderator() then raise exception 'not a moderator' using errcode = 'insufficient_privilege'; end if;
  p_key := btrim(coalesce(p_key, ''));
  if p_key = '' then raise exception 'no act key'; end if;
  p_name := nullif(btrim(coalesce(p_name, '')), '');
  if p_name is null and not coalesce(p_hidden, false) then
    delete from public.band_edits where act_key = p_key;
    return;
  end if;
  insert into public.band_edits (act_key, new_name, hidden, set_by, updated_at)
  values (p_key, p_name, coalesce(p_hidden, false), auth.uid(), now())
  on conflict (act_key) do update
    set new_name = excluded.new_name, hidden = excluded.hidden, set_by = excluded.set_by, updated_at = now();
end; $$;
revoke all on function public.set_band_edit(text, text, boolean) from public;
grant execute on function public.set_band_edit(text, text, boolean) to authenticated;

-- Everyone reads them: the site on load, the build nightly.
create or replace function public.band_edits_all()
returns table (act_key text, new_name text, hidden boolean)
language sql security definer set search_path = public stable as $$
  select e.act_key, e.new_name, e.hidden from public.band_edits e;
$$;
revoke all on function public.band_edits_all() from public;
grant execute on function public.band_edits_all() to anon, authenticated;

-- First two, from Nick (Dec 11 2026).
insert into public.band_edits (act_key, new_name, hidden) values
  ('nick peets opening', 'Nick Peets', false),                      -- old address -> Nick Peets
  ('steve wilkinson grant cumpston', 'Steve Wilkinson', false)      -- Grant is a sideman
on conflict (act_key) do update set new_name = excluded.new_name, hidden = excluded.hidden, updated_at = now();

select * from public.band_edits_all();

-- ===== Part 2 (Dec 11 2026): verified by hand =====
-- Nick: "you can verify me". A moderator marks a band verified after it
-- claims its page (or is Nick's own); the band page and its On the bill chip
-- get the Crater Lake raindrop. Ticketmaster-verified acts get it already.
alter table public.band_edits add column if not exists verified boolean not null default false;

create or replace function public.set_band_edit(p_key text, p_name text, p_hidden boolean)
returns void language plpgsql security definer set search_path = public as $$
begin
  if not public.is_moderator() then raise exception 'not a moderator' using errcode = 'insufficient_privilege'; end if;
  p_key := btrim(coalesce(p_key, ''));
  if p_key = '' then raise exception 'no act key'; end if;
  p_name := nullif(btrim(coalesce(p_name, '')), '');
  insert into public.band_edits (act_key, new_name, hidden, set_by, updated_at)
  values (p_key, p_name, coalesce(p_hidden, false), auth.uid(), now())
  on conflict (act_key) do update
    set new_name = excluded.new_name, hidden = excluded.hidden, set_by = excluded.set_by, updated_at = now();
  delete from public.band_edits where act_key = p_key and new_name is null and not hidden and not verified;
end; $$;

create or replace function public.set_band_verified(p_key text, p_on boolean)
returns void language plpgsql security definer set search_path = public as $$
begin
  if not public.is_moderator() then raise exception 'not a moderator' using errcode = 'insufficient_privilege'; end if;
  p_key := btrim(coalesce(p_key, ''));
  if p_key = '' then raise exception 'no act key'; end if;
  insert into public.band_edits (act_key, verified, set_by, updated_at)
  values (p_key, coalesce(p_on, false), auth.uid(), now())
  on conflict (act_key) do update set verified = excluded.verified, set_by = excluded.set_by, updated_at = now();
  delete from public.band_edits where act_key = p_key and new_name is null and not hidden and not verified;
end; $$;
revoke all on function public.set_band_verified(text, boolean) from public;
grant execute on function public.set_band_verified(text, boolean) to authenticated;

drop function if exists public.band_edits_all();
create function public.band_edits_all()
returns table (act_key text, new_name text, hidden boolean, verified boolean)
language sql security definer set search_path = public stable as $$
  select e.act_key, e.new_name, e.hidden, e.verified from public.band_edits e;
$$;
revoke all on function public.band_edits_all() from public;
grant execute on function public.band_edits_all() to anon, authenticated;

-- Nick Peets, verified by Nick (Dec 11 2026).
insert into public.band_edits (act_key, verified) values ('nick peets', true)
on conflict (act_key) do update set verified = true, updated_at = now();

select * from public.band_edits_all();

-- ===== Part 3 (Dec 11 2026): split edits =====
-- A new_name with " + " splits one billed name into separate bands.
-- Nick: "there are 3 bands here" (Willy Vlautin & Wonderly accompanied by
-- 45th Parallel String Quartet; "accompanied by" now splits in the resolver).
insert into public.band_edits (act_key, new_name, hidden) values
  ('willy vlautin wonderly', 'Willy Vlautin + Wonderly', false),
  ('black belt eagle scout nick jaina', 'Black Belt Eagle Scout + Nick Jaina', false)
on conflict (act_key) do update set new_name = excluded.new_name, hidden = excluded.hidden, updated_at = now();
select * from public.band_edits_all();
