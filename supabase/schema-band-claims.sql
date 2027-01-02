-- Band claims, and merch saved at the merch table (Jan 1 2027).
--
-- Nick: "the save one is brilliant because that helps merch directors ... know how much to bring", "in conjunction
-- with the I'm going", and "overkill unless we know the band has merch ... verify when we are verifying the band".
--
--   band_claims      a claim sent from a band page. Nick gets an email with a link; Approve verifies the band.
--   band_merch       what a verified band sells. Fans are asked about these and nothing else: shirts (with a
--                    size), records, posters, other. Nick, same day: "why is specific to shirt?"
--                    Its token is the band's private link to the counts (#/merch/<token>); no sign-in.
--   show_merch_wants one row per person, band, show and kind; only a shirt has a size. Tied to that person's "I'm going": taking that back (or
--                    deleting the account) removes it. The band only ever sees how many of each.
--
-- Nothing is paid here: a fan pays at the merch table.
--
-- Jan 2 2027, Nick: "I want to be able to verify people like quickly, and I should get a notification on my phone
-- whenever a verification request comes in, and ... some way to verify without me having to press buttons all day".
-- Venues use the same form. Every claim also sends a moderator's phone to #/claims, one list with the buttons on it.
--
--   claim_sites      a venue's own web address, from schema-claim-sites.sql. Never taken from what a sender typed.
--   claim_settings   auto: when on, a claim whose email is at that address (or, for a band, at a website named exactly
--                    after the band) verifies itself once the sender presses the button in our email. OFF until Nick
--                    says; the switch is on #/claims. Everything else waits for a moderator.
--   venue_verified   by city and slug, because two cities can have a Paramount Theatre.
--
-- Run AFTER schema-band-edits.sql, schema-submissions-email.sql, schema-miracle-alerts.sql and schema-push.sql
-- (_ros_send_email, _ros_esc, _ros_slug_date, push_enqueue), then run schema-claim-sites.sql. Run once, in full, in the Supabase SQL Editor, BEFORE the site code goes out.
-- Re-running is safe.

create table if not exists public.band_claims (
  id           uuid primary key default gen_random_uuid(),
  act_key      text not null check (char_length(act_key) between 1 and 200),
  band_name    text not null check (char_length(band_name) between 1 and 120),
  slug         text not null check (slug ~ '^[a-z0-9-]{1,200}$'),
  base         text not null default '' check (base ~ '^(/[a-z-]{1,30})?$'),
  contact_name text not null check (char_length(contact_name) between 1 and 80),
  email        text not null check (char_length(email) <= 254),
  proof        text not null check (char_length(proof) between 3 and 300),
  merch        text[] not null default '{}',
  status       text not null default 'pending' check (status in ('pending', 'approved', 'rejected')),
  token        uuid not null default gen_random_uuid(),
  ip_hash      text,                                   -- cleared once reviewed
  created_at   timestamptz not null default now(),
  reviewed_at  timestamptz
);
alter table public.band_claims add column if not exists kind text not null default 'band' check (kind in ('band', 'venue'));
alter table public.band_claims add column if not exists confirm_token uuid;       -- set only while the sender can verify it themselves
alter table public.band_claims add column if not exists auto boolean not null default false;   -- it did verify itself
alter table public.band_claims enable row level security;
revoke all on public.band_claims from anon, authenticated;

create table if not exists public.band_merch (
  act_key    text primary key,
  band_name  text not null,
  items      text[] not null default '{}',
  token      uuid not null default gen_random_uuid() unique,
  updated_at timestamptz not null default now()
);
alter table public.band_merch enable row level security;
revoke all on public.band_merch from anon, authenticated;

create table if not exists public.show_merch_wants (
  show_slug  text not null,
  user_id    uuid not null,
  act_key    text not null references public.band_merch (act_key) on delete cascade,
  item       text not null,
  size       text not null default '',
  created_at timestamptz not null default now(),
  primary key (show_slug, user_id, act_key, item),
  constraint show_merch_wants_item check (case when item = 'shirts' then size in ('S', 'M', 'L', 'XL', '2X')
                                               else item in ('records', 'posters', 'other') and size = '' end),
  foreign key (show_slug, user_id) references public.show_attendees (show_slug, user_id)
    on update cascade on delete cascade
);
-- The first version of this table held shirts only.
do $$ begin
  if not exists (select 1 from information_schema.columns where table_schema = 'public' and table_name = 'show_merch_wants' and column_name = 'item') then
    alter table public.show_merch_wants add column item text not null default 'shirts';
    alter table public.show_merch_wants alter column item drop default, alter column size set default '',
      drop constraint show_merch_wants_pkey, add primary key (show_slug, user_id, act_key, item),
      drop constraint if exists show_merch_wants_size_check,
      add constraint show_merch_wants_item check (case when item = 'shirts' then size in ('S', 'M', 'L', 'XL', '2X')
                                                       else item in ('records', 'posters', 'other') and size = '' end);
  end if;
end $$;
create index if not exists show_merch_wants_act_idx on public.show_merch_wants (act_key, show_slug);
alter table public.show_merch_wants enable row level security;
revoke all on public.show_merch_wants from anon, authenticated;

-- Only the kinds the form offers, each once.
create or replace function public._merch_items(p text[])
returns text[] language sql immutable set search_path = public as $$
  select coalesce(array_agg(k order by n), '{}') from unnest(array['shirts', 'records', 'posters', 'other']) with ordinality u(k, n) where k = any (coalesce(p, '{}'));
$$;
revoke all on function public._merch_items(text[]) from public, anon, authenticated;

-- "a shirt (and what size), vinyl or a CD, or a poster": what we'll ask fans, for the band's email. Null for nothing.
create or replace function public._merch_ask(p text[])
returns text language sql immutable set search_path = public as $$
  with w as (select n, case k when 'shirts' then 'a shirt (and what size)' when 'records' then 'vinyl or a CD' when 'posters' then 'a poster' else 'any other merch' end as x
               from unnest(public._merch_items(p)) with ordinality u(k, n))
  select case count(*) when 0 then null when 1 then max(x)
              when 2 then string_agg(x, ' or ' order by n)
              else string_agg(case when n = (select max(n) from w) then 'or ' || x else x end, ', ' order by n) end from w;
$$;
revoke all on function public._merch_ask(text[]) from public, anon, authenticated;

create table if not exists public.claim_sites (
  base   text not null,
  slug   text not null,
  name   text not null,
  domain text not null check (domain ~ '^([a-z0-9-]+\.)+[a-z]{2,}$'),
  primary key (base, slug)
);
create table if not exists public.claim_settings (
  one  boolean primary key default true check (one),
  auto boolean not null default false
);
insert into public.claim_settings default values on conflict do nothing;
create table if not exists public.venue_verified (
  base        text not null,
  slug        text not null,
  name        text not null,
  verified_at timestamptz not null default now(),
  primary key (base, slug)
);
alter table public.claim_sites enable row level security;
alter table public.claim_settings enable row level security;
alter table public.venue_verified enable row level security;
revoke all on public.claim_sites, public.claim_settings, public.venue_verified from anon, authenticated;

-- The address that proves this claim, or null. A band has none on file, so its name has to BE the website's name:
-- booking@jesterbrown.com for Jester Brown. Judged on act_key, the thing that gets verified, not on the name sent.
create or replace function public._claim_match(r public.band_claims)
returns text language plpgsql stable set search_path = public as $$
declare v_dom text := split_part(r.email, '@', 2); v_key text := regexp_replace(r.act_key, '[^a-z0-9]', '', 'g');
begin
  if r.kind = 'venue' then return (select domain from public.claim_sites s where s.base = r.base and s.slug = r.slug and s.domain = v_dom); end if;
  if char_length(v_key) >= 6
     and regexp_replace(regexp_replace(lower(r.band_name), '^the\s+', ''), '[^a-z0-9]', '', 'g') = v_key
     and v_dom ~ '^[a-z0-9-]+\.(com|net|org|band)$'
     and regexp_replace(split_part(v_dom, '.', 1), '-', '', 'g') in (v_key, 'the' || v_key, v_key || 'band', v_key || 'music', v_key || 'official')
     and split_part(v_dom, '.', 1) not in ('outlook', 'hotmail', 'icloud', 'proton', 'protonmail', 'fastmail', 'comcast', 'verizon', 'hushmail', 'tutanota', 'juno', 'netzero', 'earthlink', 'rocketmail', 'myself', 'musician', 'engineer', 'consultant')
  then return v_dom; end if;
  return null;
end; $$;
revoke all on function public._claim_match(public.band_claims) from public, anon, authenticated;

create or replace function public._claim_verified(p_kind text, p_key text, p_base text, p_slug text)
returns boolean language sql stable set search_path = public as $$
  select case when p_kind = 'venue' then exists (select 1 from public.venue_verified v where v.base = p_base and v.slug = p_slug)
              else exists (select 1 from public.band_edits e where e.act_key = p_key and e.verified) end;
$$;
revoke all on function public._claim_verified(text, text, text, text) from public, anon, authenticated;

-- To every moderator's phone. True if at least one phone is signed up for alerts.
create or replace function public._claim_push(p_title text, p_body text)
returns boolean language plpgsql set search_path = public as $$
begin
  perform public.push_enqueue(m.user_id, 'claim', p_title, p_body, '/#/claims') from public.moderators m;
  return exists (select 1 from public.push_tokens t join public.moderators m on m.user_id = t.user_id);
end; $$;
revoke all on function public._claim_push(text, text) from public, anon, authenticated;

create or replace function public._claim_box(p_body text)
returns text language sql immutable set search_path = public as $$
  select '<div style="font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif;font-size:16px;line-height:1.5;color:#222;max-width:560px">' || p_body || '</div>';
$$;
revoke all on function public._claim_box(text) from public, anon, authenticated;

create or replace function public._claim_button(p_path text, p_label text)
returns text language sql immutable set search_path = public as $$
  select '<p><a href="https://rainorshows.com/#/' || p_path || '" style="background:#b5562b;color:#fff;text-decoration:none;padding:12px 22px;border-radius:999px;display:inline-block;font-weight:700">' || p_label || '</a></p>';
$$;
revoke all on function public._claim_button(text, text) from public, anon, authenticated;

-- The form. 'ok' | 'confirm' (press the button in our email and it's done) | 'bad' (missing or malformed) | 'busy' (too many today)
drop function if exists public.band_claim_send(text, text, text, text, text, text, text, text[]);
create or replace function public.band_claim_send(p_key text, p_band text, p_slug text, p_base text,
  p_name text, p_email text, p_proof text, p_merch text[], p_kind text default 'band')
returns text language plpgsql security definer set search_path = public as $$
declare
  v_email text := lower(btrim(coalesce(p_email, ''))); v_ip text := md5('ros-claim:' || coalesce(public.request_ip(), ''));
  v_band text := btrim(regexp_replace(coalesce(p_band, ''), '\s+', ' ', 'g')); v_name text := btrim(regexp_replace(coalesce(p_name, ''), '\s+', ' ', 'g'));
  v_proof text := btrim(regexp_replace(coalesce(p_proof, ''), '\s+', ' ', 'g')); v_key text := btrim(coalesce(p_key, '')); r public.band_claims; v_match text;
begin
  if v_email !~ '^[a-z0-9][a-z0-9._+-]*@([a-z0-9-]+\.)+[a-z]{2,}$' or char_length(v_email) > 254 or coalesce(p_kind, '') not in ('band', 'venue')
     or char_length(v_key) not between 1 and 200 or char_length(v_band) not between 1 and 120
     or char_length(v_name) not between 1 and 80 or char_length(v_proof) not between 3 and 300
     or coalesce(p_slug, '') !~ '^[a-z0-9-]{1,200}$' or coalesce(p_base, '') !~ '^(/[a-z-]{1,30})?$' then return 'bad'; end if;
  if p_kind = 'venue' then v_key := coalesce(p_base, '') || '/' || p_slug; end if;

  perform pg_advisory_xact_lock(hashtext('band_claim_send'));      -- so the counts below hold
  -- Sent twice: the first one is already on its way.
  select * into r from public.band_claims where kind = p_kind and act_key = v_key and email = v_email and status = 'pending' limit 1;
  if found then return case when r.confirm_token is null then 'ok' else 'confirm' end; end if;
  -- Two or three emails a claim, and Resend's free plan sends 100 a day, most of them needed for sign-in.
  if (select count(*) from public.band_claims where created_at > now() - interval '1 day') >= 15
     or (select count(*) from public.band_claims where ip_hash = v_ip and created_at > now() - interval '1 day') >= 5
  then return 'busy'; end if;

  insert into public.band_claims (kind, act_key, band_name, slug, base, contact_name, email, proof, merch, ip_hash)
  values (p_kind, v_key, v_band, p_slug, coalesce(p_base, ''), v_name, v_email, v_proof,
          case when p_kind = 'band' then public._merch_items(p_merch) else '{}' end, v_ip) returning * into r;
  v_match := public._claim_match(r);

  if v_match is not null and (select auto from public.claim_settings) and not public._claim_verified(r.kind, r.act_key, r.base, r.slug) then
    update public.band_claims set confirm_token = gen_random_uuid() where id = r.id returning * into r;
    perform public._ros_send_email(r.email, 'One tap and your page is verified', public._claim_box(
         '<p style="font-size:20px;font-weight:700;margin:0 0 8px">Is this you?</p>'
      || '<p>Someone using this address asked to claim <a href="https://rainorshows.com' || r.base || '/' || r.kind || '/' || r.slug || '/">this page</a> on Rain Or Shows. If that was you, press the button and it''s verified.</p>'
      || public._claim_button('claim/confirm/' || r.id || '/' || r.confirm_token, 'Yes, that''s me')
      || '<p style="font-size:13px;color:#767676">Didn''t ask for this? Ignore it and nothing happens.<br>Rain Or Shows</p>'));
    return 'confirm';
  end if;

  perform public._claim_push(r.band_name || ' wants to be verified', r.contact_name || ', ' || r.email || coalesce('. That address matches ' || v_match || '.', ''));
  perform public._ros_send_email('nickpeets@gmail.com', '[ROS] Claim ' || r.kind || ' page: ' || r.band_name, public._claim_box(
       '<p style="font-size:22px;font-weight:700;margin:0 0 10px">' || public._ros_esc(r.band_name) || '</p>'
    || '<p style="margin:0 0 4px"><b>Who:</b> ' || public._ros_esc(r.contact_name) || ', ' || public._ros_esc(r.email) || '</p>'
    || coalesce('<p style="margin:0 0 4px"><b>Good sign:</b> the address is at ' || v_match || '</p>', '')
    || '<p style="margin:0 0 20px"><b>Proof:</b> ' || public._ros_esc(r.proof) || '</p>'
    || case when r.kind = 'band' then '<p style="margin:0 0 20px"><b>Merch:</b> ' || coalesce(nullif(array_to_string(r.merch, ', '), ''), 'not yet') || '</p>' else '' end
    || public._claim_button('claim/' || r.id || '/' || r.token, 'Approve or say no')));
  -- Nobody has checked this yet, so it repeats nothing the sender typed.
  perform public._ros_send_email(r.email, 'We got your claim', public._claim_box(
       '<p style="font-size:20px;font-weight:700;margin:0 0 8px">Thanks, we got it</p>'
    || '<p>You asked to claim <a href="https://rainorshows.com' || r.base || '/' || r.kind || '/' || r.slug || '/">this ' || r.kind || ' page</a>. We check each one by hand and will email you either way.</p>'
    || '<p style="font-size:13px;color:#767676">Didn''t ask for this? Ignore it.<br>Rain Or Shows</p>'));
  return 'ok';
end; $$;
revoke all on function public.band_claim_send(text, text, text, text, text, text, text, text[], text) from public;
grant execute on function public.band_claim_send(text, text, text, text, text, text, text, text[], text) to anon, authenticated;

-- The link in Nick's email. The token is the key. Opening it changes nothing; the buttons there do.
drop function if exists public.band_claim_get(uuid, uuid);
create function public.band_claim_get(p_id uuid, p_token uuid)
returns table (band_name text, slug text, base text, contact_name text, email text, proof text, merch text[], status text, kind text, good text)
language sql stable security definer set search_path = public as $$
  select c.band_name, c.slug, c.base, c.contact_name, c.email, c.proof, c.merch, c.status, c.kind, public._claim_match(c)
    from public.band_claims c where c.id = p_id and c.token = p_token;
$$;
revoke all on function public.band_claim_get(uuid, uuid) from public;
grant execute on function public.band_claim_get(uuid, uuid) to anon, authenticated;

-- Says yes or no to a pending claim and emails them. Only the two functions below call it.
create or replace function public._claim_settle(r public.band_claims, p_yes boolean, p_auto boolean)
returns void language plpgsql set search_path = public as $$
declare v_token uuid; v_ask text; v_subj text; v_body text;
begin
  update public.band_claims set status = case when p_yes then 'approved' else 'rejected' end, auto = p_auto, confirm_token = null, reviewed_at = now(), ip_hash = null where id = r.id;
  if p_yes then
    v_subj := 'You''re verified: ' || r.band_name;
    v_body := '<p style="font-size:20px;font-weight:700;margin:0 0 8px">' || public._ros_esc(r.band_name) || ' is verified</p>'
      || '<p><a href="https://rainorshows.com' || r.base || '/' || r.kind || '/' || r.slug || '/">Your page</a> now has the blue raindrop.</p>';
    if r.kind = 'venue' then
      insert into public.venue_verified (base, slug, name) values (r.base, r.slug, r.band_name) on conflict (base, slug) do update set verified_at = now();
      v_body := v_body || '<p>A show missing or wrong? Write to corrections@rainorshows.com from this address.</p>';
    else
      insert into public.band_edits (act_key, verified, updated_at) values (r.act_key, true, now())
      on conflict (act_key) do update set verified = true, updated_at = now();
      insert into public.band_merch (act_key, band_name, items) values (r.act_key, r.band_name, r.merch)
      on conflict (act_key) do update set band_name = excluded.band_name, items = excluded.items, updated_at = now()
      returning token, public._merch_ask(items) into v_token, v_ask;
      v_body := v_body || case when v_ask is not null then '<p>When fans say they''re going to your show, we''ll ask if they want ' || v_ask || '. They pay at your table. This is your private link to the count:</p>'
                else '<p>Got merch to sell later? Pick what you have here, and we''ll ask fans who are going if they want it:</p>' end
        || public._claim_button('merch/' || v_token, 'Your merch table')
        || '<p>Something on your page wrong or missing? Write to corrections@rainorshows.com.</p>';
    end if;
  else
    v_subj := 'About your claim on Rain Or Shows';
    v_body := '<p>We couldn''t confirm this one from what you sent. Write to corrections@rainorshows.com from an address the ' || r.kind || ' lists, and we''ll look again.</p>';
  end if;
  perform public._ros_send_email(r.email, v_subj, public._claim_box(v_body || '<p style="font-size:13px;color:#767676">Rain Or Shows</p>'));
end; $$;
revoke all on function public._claim_settle(public.band_claims, boolean, boolean) from public, anon, authenticated;

-- Approve or say no, once: with the token from Nick's email, or as a signed-in moderator with no token. Returns the
-- claim's status after it, or null for a link we don't know.
create or replace function public.band_claim_review(p_id uuid, p_token uuid, p_yes boolean)
returns text language plpgsql security definer set search_path = public as $$
declare r public.band_claims;
begin
  select * into r from public.band_claims where id = p_id and (token = p_token or (p_token is null and public.is_moderator())) for update;
  if not found or p_yes is null then return null; end if;
  if r.status <> 'pending' then return r.status; end if;
  perform public._claim_settle(r, p_yes, false);
  return case when p_yes then 'approved' else 'rejected' end;
end; $$;
revoke all on function public.band_claim_review(uuid, uuid, boolean) from public;
grant execute on function public.band_claim_review(uuid, uuid, boolean) to anon, authenticated;

-- "Yes, that's me", from the sender's own inbox. 'approved' | 'waiting' (it went to a moderator after all) | null (a link
-- we don't know, or one already used). Everything is checked again: the switch or the page may have changed since.
create or replace function public.claim_confirm(p_id uuid, p_token uuid)
returns text language plpgsql security definer set search_path = public as $$
declare r public.band_claims; v_match text;
begin
  select * into r from public.band_claims where id = p_id and confirm_token = p_token and status = 'pending' for update;
  if not found then return null; end if;
  v_match := public._claim_match(r);
  if v_match is null or not (select auto from public.claim_settings) or public._claim_verified(r.kind, r.act_key, r.base, r.slug) then
    update public.band_claims set confirm_token = null where id = r.id;
    perform public._claim_push(r.band_name || ' wants to be verified', r.contact_name || ', ' || r.email);
    return 'waiting';
  end if;
  perform public._claim_settle(r, true, true);
  if not public._claim_push(r.band_name || ' is verified', r.contact_name || ', ' || r.email || ', matched ' || v_match || '. Not right? Tap to undo.') then
    perform public._ros_send_email('nickpeets@gmail.com', '[ROS] Verified itself: ' || r.band_name, public._claim_box(
      '<p>' || public._ros_esc(r.contact_name) || ', ' || public._ros_esc(r.email) || ', matched ' || v_match || '.</p>' || public._claim_button('claims', 'See claims')));
  end if;
  return 'approved';
end; $$;
revoke all on function public.claim_confirm(uuid, uuid) from public;
grant execute on function public.claim_confirm(uuid, uuid) to anon, authenticated;

-- #/claims, moderators only: everything waiting, then the last month's answers.
create or replace function public.claims_list()
returns json language plpgsql stable security definer set search_path = public as $$
begin
  if not public.is_moderator() then raise exception 'not a moderator' using errcode = 'insufficient_privilege'; end if;
  return json_build_object('auto', (select auto from public.claim_settings), 'claims', coalesce((
    select json_agg(x) from (select c.id, c.kind, c.band_name, c.slug, c.base, c.contact_name, c.email, c.proof, c.merch, c.status, c.auto,
        c.confirm_token is not null as theirs, public._claim_match(c) as good, c.created_at
      from public.band_claims c where c.status = 'pending' or c.reviewed_at > now() - interval '30 days'
      order by (c.status = 'pending') desc, coalesce(c.reviewed_at, c.created_at) desc limit 200) x), '[]'::json));
end; $$;
revoke all on function public.claims_list() from public, anon;
grant execute on function public.claims_list() to authenticated;

-- Takes a yes back: the raindrop goes, and a band's private merch link with it. No email.
create or replace function public.claim_undo(p_id uuid)
returns boolean language plpgsql security definer set search_path = public as $$
declare r public.band_claims;
begin
  if not public.is_moderator() then raise exception 'not a moderator' using errcode = 'insufficient_privilege'; end if;
  update public.band_claims set status = 'rejected', reviewed_at = now() where id = p_id and status = 'approved' returning * into r;
  if not found then return false; end if;
  if r.kind = 'venue' then delete from public.venue_verified where base = r.base and slug = r.slug;
  else update public.band_edits set verified = false, updated_at = now() where act_key = r.act_key; end if;
  return true;
end; $$;
revoke all on function public.claim_undo(uuid) from public, anon;
grant execute on function public.claim_undo(uuid) to authenticated;

create or replace function public.claims_auto_set(p_on boolean)
returns boolean language plpgsql security definer set search_path = public as $$
begin
  if not public.is_moderator() then raise exception 'not a moderator' using errcode = 'insufficient_privilege'; end if;
  update public.claim_settings set auto = coalesce(p_on, false) where one;   -- the API refuses an update with no WHERE
  return coalesce(p_on, false);
end; $$;
revoke all on function public.claims_auto_set(boolean) from public, anon;
grant execute on function public.claims_auto_set(boolean) to authenticated;

create or replace function public.venues_verified()
returns table (base text, slug text) language sql stable security definer set search_path = public as $$
  select v.base, v.slug from public.venue_verified v;
$$;
revoke all on function public.venues_verified() from public;
grant execute on function public.venues_verified() to anon, authenticated;

-- Which bands the site asks fans about, and for what. A row here comes only from an approved claim or a moderator.
drop function if exists public.merch_bands();
create function public.merch_bands()
returns table (act_key text, items text[]) language sql stable security definer set search_path = public as $$
  select m.act_key, m.items from public.band_merch m where m.items <> '{}';
$$;
revoke all on function public.merch_bands() from public;
grant execute on function public.merch_bands() to anon, authenticated;

-- "Save me one". The list is everything you want from this band at this show; an empty one takes it all back. Only for
-- a show you're going to that hasn't passed, and only for what the band sells.
drop function if exists public.merch_want_set(text, text, text);
create or replace function public.merch_want_save(p_slug text, p_key text, p_items text[], p_size text)
returns boolean language plpgsql security definer set search_path = public as $$
declare v text[] := public._merch_items(p_items);
begin
  if auth.uid() is null then raise exception 'not signed in' using errcode = 'insufficient_privilege'; end if;
  if v <> '{}' and (('shirts' = any (v) and coalesce(p_size, '') not in ('S', 'M', 'L', 'XL', '2X'))
     or coalesce(public._ros_slug_date(p_slug) < (now() at time zone 'America/Los_Angeles')::date, true)
     or not exists (select 1 from public.band_merch m where m.act_key = p_key and m.items @> v)
     or not exists (select 1 from public.show_attendees a where a.show_slug = p_slug and a.user_id = auth.uid())) then return false; end if;
  delete from public.show_merch_wants where show_slug = p_slug and user_id = auth.uid() and act_key = p_key and item <> all (v);
  insert into public.show_merch_wants (show_slug, user_id, act_key, item, size)
  select p_slug, auth.uid(), p_key, k, case when k = 'shirts' then p_size else '' end from unnest(v) k
  on conflict (show_slug, user_id, act_key, item) do update set size = excluded.size;
  return true;
end; $$;
revoke all on function public.merch_want_save(text, text, text[], text) from public, anon;
grant execute on function public.merch_want_save(text, text, text[], text) to authenticated;

-- What you asked for at one show.
drop function if exists public.merch_want_mine(text);
create function public.merch_want_mine(p_slug text)
returns table (act_key text, item text, size text) language sql stable security definer set search_path = public as $$
  select w.act_key, w.item, w.size from public.show_merch_wants w where w.show_slug = p_slug and w.user_id = auth.uid();
$$;
revoke all on function public.merch_want_mine(text) from public, anon;
grant execute on function public.merch_want_mine(text) to authenticated;

-- The band's private page: counts by show, kind and size, never who. Null for a link we don't know.
create or replace function public.merch_table(p_token uuid)
returns json language sql stable security definer set search_path = public as $$
  select json_build_object('key', m.act_key, 'band', m.band_name, 'items', m.items, 'wants', coalesce((
      select json_agg(x) from (select w.show_slug as slug, w.item, w.size, count(*)::int as n from public.show_merch_wants w
        where w.act_key = m.act_key group by 1, 2, 3) x), '[]'::json))
    from public.band_merch m where m.token = p_token;
$$;
revoke all on function public.merch_table(uuid) from public;
grant execute on function public.merch_table(uuid) to anon, authenticated;

-- The band's own buttons for what fans are asked about.
drop function if exists public.merch_table_shirts(uuid, boolean);
create or replace function public.merch_table_items(p_token uuid, p_items text[])
returns boolean language plpgsql security definer set search_path = public as $$
begin
  update public.band_merch set updated_at = now(), items = public._merch_items(p_items) where token = p_token;
  return found;
end; $$;
revoke all on function public.merch_table_items(uuid, text[]) from public;
grant execute on function public.merch_table_items(uuid, text[]) to anon, authenticated;

-- For a band verified by hand, never through the form: a moderator gets its merch link, made on first ask with
-- nothing picked yet.
create or replace function public.merch_table_link(p_key text, p_name text)
returns uuid language plpgsql security definer set search_path = public as $$
declare v uuid;
begin
  if not public.is_moderator() then raise exception 'not a moderator' using errcode = 'insufficient_privilege'; end if;
  insert into public.band_merch (act_key, band_name) values (btrim(p_key), left(btrim(p_name), 120)) on conflict (act_key) do nothing;
  select token into v from public.band_merch where act_key = btrim(p_key);
  return v;
end; $$;
revoke all on function public.merch_table_link(text, text) from public, anon;
grant execute on function public.merch_table_link(text, text) to authenticated;

-- "Remove verified mark" takes the band's private link with it.
create or replace function public.band_unverified()
returns trigger language plpgsql security definer set search_path = public as $$
begin
  delete from public.band_merch where act_key = old.act_key;
  return null;
end; $$;
drop trigger if exists band_edits_unverified on public.band_edits;
create trigger band_edits_unverified after update of verified on public.band_edits
  for each row when (old.verified and not new.verified) execute function public.band_unverified();

select (select count(*) from public.band_claims) as claims, (select count(*) from public.merch_bands()) as merch_bands;
