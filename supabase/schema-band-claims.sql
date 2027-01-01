-- Band claims, and shirts saved at the merch table (Jan 1 2027).
--
-- Nick: "the save one is brilliant because that helps merch directors ... know how much to bring", "in conjunction
-- with the I'm going", and "overkill unless we know the band has merch ... verify when we are verifying the band".
--
--   band_claims      a claim sent from a band page. Nick gets an email with a link; Approve verifies the band.
--   band_merch       what a verified band sells. 'shirts' here is what makes the site ask "Want a shirt?".
--                    Its token is the band's private link to the counts (#/merch/<token>); no sign-in.
--   show_merch_wants one size per person, band and show. Tied to that person's "I'm going": taking that back (or
--                    deleting the account) removes it. The band only ever sees how many of each size.
--
-- Nothing is paid here: a fan pays at the merch table.
--
-- Run AFTER schema-band-edits.sql, schema-submissions-email.sql and schema-miracle-alerts.sql (_ros_send_email,
-- _ros_esc, _ros_slug_date). Run once, in full, in the Supabase SQL Editor, BEFORE the site code goes out.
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
  size       text not null check (size in ('S', 'M', 'L', 'XL', '2X')),
  created_at timestamptz not null default now(),
  primary key (show_slug, user_id, act_key),
  foreign key (show_slug, user_id) references public.show_attendees (show_slug, user_id)
    on update cascade on delete cascade
);
create index if not exists show_merch_wants_act_idx on public.show_merch_wants (act_key, show_slug);
alter table public.show_merch_wants enable row level security;
revoke all on public.show_merch_wants from anon, authenticated;

-- Only the kinds the form offers, each once.
create or replace function public._merch_items(p text[])
returns text[] language sql immutable set search_path = public as $$
  select coalesce(array_agg(k order by k), '{}') from unnest(array['posters', 'records', 'shirts']) k where k = any (coalesce(p, '{}'));
$$;
revoke all on function public._merch_items(text[]) from public, anon, authenticated;

-- The form. 'ok' | 'bad' (something missing or malformed) | 'busy' (too many today)
create or replace function public.band_claim_send(p_key text, p_band text, p_slug text, p_base text,
  p_name text, p_email text, p_proof text, p_merch text[])
returns text language plpgsql security definer set search_path = public as $$
declare
  v_email text := lower(btrim(coalesce(p_email, ''))); v_ip text := md5('ros-claim:' || coalesce(public.request_ip(), ''));
  v_band text := btrim(regexp_replace(coalesce(p_band, ''), '\s+', ' ', 'g')); v_name text := btrim(regexp_replace(coalesce(p_name, ''), '\s+', ' ', 'g'));
  v_proof text := btrim(regexp_replace(coalesce(p_proof, ''), '\s+', ' ', 'g')); v_key text := btrim(coalesce(p_key, '')); r public.band_claims;
  v_box text := '<div style="font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif;font-size:16px;line-height:1.5;color:#222;max-width:560px">';
begin
  if v_email !~ '^[a-z0-9][a-z0-9._+-]*@([a-z0-9-]+\.)+[a-z]{2,}$' or char_length(v_email) > 254
     or char_length(v_key) not between 1 and 200 or char_length(v_band) not between 1 and 120
     or char_length(v_name) not between 1 and 80 or char_length(v_proof) not between 3 and 300
     or coalesce(p_slug, '') !~ '^[a-z0-9-]{1,200}$' or coalesce(p_base, '') !~ '^(/[a-z-]{1,30})?$' then return 'bad'; end if;

  perform pg_advisory_xact_lock(hashtext('band_claim_send'));      -- so the counts below hold
  -- Sent twice: the first one is already in Nick's inbox.
  if exists (select 1 from public.band_claims where act_key = v_key and email = v_email and status = 'pending') then return 'ok'; end if;
  -- Two emails a claim, and Resend's free plan sends 100 a day, most of them needed for sign-in.
  if (select count(*) from public.band_claims where created_at > now() - interval '1 day') >= 15
     or (select count(*) from public.band_claims where ip_hash = v_ip and created_at > now() - interval '1 day') >= 5
  then return 'busy'; end if;

  insert into public.band_claims (act_key, band_name, slug, base, contact_name, email, proof, merch, ip_hash)
  values (v_key, v_band, p_slug, coalesce(p_base, ''), v_name, v_email, v_proof, public._merch_items(p_merch), v_ip) returning * into r;

  perform public._ros_send_email('nickpeets@gmail.com', '[ROS] Claim band page: ' || r.band_name, v_box
    || '<p style="font-size:22px;font-weight:700;margin:0 0 10px">' || public._ros_esc(r.band_name) || '</p>'
    || '<p style="margin:0 0 4px"><b>Who:</b> ' || public._ros_esc(r.contact_name) || ', ' || public._ros_esc(r.email) || '</p>'
    || '<p style="margin:0 0 4px"><b>Proof:</b> ' || public._ros_esc(r.proof) || '</p>'
    || '<p style="margin:0 0 20px"><b>Merch:</b> ' || coalesce(nullif(array_to_string(r.merch, ', '), ''), 'not yet') || '</p>'
    || '<p><a href="https://rainorshows.com/#/claim/' || r.id || '/' || r.token || '" style="background:#b5562b;color:#fff;text-decoration:none;padding:12px 22px;border-radius:999px;display:inline-block;font-weight:700">Approve or say no</a></p></div>');
  -- Nobody has checked this yet, so it repeats nothing the sender typed.
  perform public._ros_send_email(r.email, 'We got your claim', v_box
    || '<p style="font-size:20px;font-weight:700;margin:0 0 8px">Thanks, we got it</p>'
    || '<p>You asked to claim <a href="https://rainorshows.com' || r.base || '/band/' || r.slug || '/">this band page</a>. We check each one by hand and will email you either way.</p>'
    || '<p style="font-size:13px;color:#767676">Didn''t ask for this? Ignore it.<br>Rain Or Shows</p></div>');
  return 'ok';
end; $$;
revoke all on function public.band_claim_send(text, text, text, text, text, text, text, text[]) from public;
grant execute on function public.band_claim_send(text, text, text, text, text, text, text, text[]) to anon, authenticated;

-- The link in Nick's email. The token is the key. Opening it changes nothing; the buttons there do.
create or replace function public.band_claim_get(p_id uuid, p_token uuid)
returns table (band_name text, slug text, base text, contact_name text, email text, proof text, merch text[], status text)
language sql stable security definer set search_path = public as $$
  select c.band_name, c.slug, c.base, c.contact_name, c.email, c.proof, c.merch, c.status
    from public.band_claims c where c.id = p_id and c.token = p_token;
$$;
revoke all on function public.band_claim_get(uuid, uuid) from public;
grant execute on function public.band_claim_get(uuid, uuid) to anon, authenticated;

-- Approve or say no, once. Returns the claim's status after it, or null for a link we don't know.
create or replace function public.band_claim_review(p_id uuid, p_token uuid, p_yes boolean)
returns text language plpgsql security definer set search_path = public as $$
declare r public.band_claims; v_token uuid; v_shirts boolean; v_subj text; v_body text;
begin
  select * into r from public.band_claims where id = p_id and token = p_token for update;
  if not found or p_yes is null then return null; end if;
  if r.status <> 'pending' then return r.status; end if;
  update public.band_claims set status = case when p_yes then 'approved' else 'rejected' end, reviewed_at = now(), ip_hash = null
   where id = r.id returning * into r;
  if p_yes then
    insert into public.band_edits (act_key, verified, updated_at) values (r.act_key, true, now())
    on conflict (act_key) do update set verified = true, updated_at = now();
    insert into public.band_merch (act_key, band_name, items) values (r.act_key, r.band_name, r.merch)
    on conflict (act_key) do update set band_name = excluded.band_name, items = excluded.items, updated_at = now()
    returning token, 'shirts' = any (items) into v_token, v_shirts;
    v_subj := 'You''re verified: ' || r.band_name;
    v_body := '<p style="font-size:20px;font-weight:700;margin:0 0 8px">' || public._ros_esc(r.band_name) || ' is verified</p>'
      || '<p><a href="https://rainorshows.com' || r.base || '/band/' || r.slug || '/">Your page</a> now has the blue raindrop.</p>'
      || case when v_shirts then '<p>When fans say they''re going to your show, we''ll ask if they want a shirt and what size. This is your private link to the count:</p>'
              else '<p>Got shirts to sell later? Turn on the shirt question here and we''ll ask fans who are going what size they want:</p>' end
      || '<p><a href="https://rainorshows.com/#/merch/' || v_token || '" style="background:#b5562b;color:#fff;text-decoration:none;padding:12px 22px;border-radius:999px;display:inline-block;font-weight:700">Your merch table</a></p>'
      || '<p>Something on your page wrong or missing? Write to corrections@rainorshows.com.</p>';
  else
    v_subj := 'About your claim on Rain Or Shows';
    v_body := '<p>We couldn''t confirm this one from what you sent. Write to corrections@rainorshows.com from an address the band lists, and we''ll look again.</p>';
  end if;
  perform public._ros_send_email(r.email, v_subj,
    '<div style="font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif;font-size:16px;line-height:1.5;color:#222;max-width:560px">' || v_body || '<p style="font-size:13px;color:#767676">Rain Or Shows</p></div>');
  return r.status;
end; $$;
revoke all on function public.band_claim_review(uuid, uuid, boolean) from public;
grant execute on function public.band_claim_review(uuid, uuid, boolean) to anon, authenticated;

-- Which bands the site asks about shirts for. A row here comes only from an approved claim or a moderator.
create or replace function public.merch_bands()
returns table (act_key text) language sql stable security definer set search_path = public as $$
  select m.act_key from public.band_merch m where 'shirts' = any (m.items);
$$;
revoke all on function public.merch_bands() from public;
grant execute on function public.merch_bands() to anon, authenticated;

-- "Save me one". A null size takes it back. Only for a show you're going to that hasn't passed.
create or replace function public.merch_want_set(p_slug text, p_key text, p_size text)
returns boolean language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'not signed in' using errcode = 'insufficient_privilege'; end if;
  if p_size is null then
    delete from public.show_merch_wants where show_slug = p_slug and user_id = auth.uid() and act_key = p_key;
    return true;
  end if;
  if p_size not in ('S', 'M', 'L', 'XL', '2X')
     or coalesce(public._ros_slug_date(p_slug) < (now() at time zone 'America/Los_Angeles')::date, true)
     or not exists (select 1 from public.merch_bands() b where b.act_key = p_key)
     or not exists (select 1 from public.show_attendees a where a.show_slug = p_slug and a.user_id = auth.uid()) then return false; end if;
  insert into public.show_merch_wants (show_slug, user_id, act_key, size) values (p_slug, auth.uid(), p_key, p_size)
  on conflict (show_slug, user_id, act_key) do update set size = excluded.size;
  return true;
end; $$;
revoke all on function public.merch_want_set(text, text, text) from public, anon;
grant execute on function public.merch_want_set(text, text, text) to authenticated;

-- Your own saved sizes for one show.
create or replace function public.merch_want_mine(p_slug text)
returns table (act_key text, size text) language sql stable security definer set search_path = public as $$
  select w.act_key, w.size from public.show_merch_wants w where w.show_slug = p_slug and w.user_id = auth.uid();
$$;
revoke all on function public.merch_want_mine(text) from public, anon;
grant execute on function public.merch_want_mine(text) to authenticated;

-- The band's private page: counts by show and size, never who. Null for a link we don't know.
create or replace function public.merch_table(p_token uuid)
returns json language sql stable security definer set search_path = public as $$
  select json_build_object('key', m.act_key, 'band', m.band_name, 'items', m.items, 'wants', coalesce((
      select json_agg(x) from (select w.show_slug as slug, w.size, count(*)::int as n from public.show_merch_wants w
        where w.act_key = m.act_key group by 1, 2) x), '[]'::json))
    from public.band_merch m where m.token = p_token;
$$;
revoke all on function public.merch_table(uuid) from public;
grant execute on function public.merch_table(uuid) to anon, authenticated;

-- The band's own switch for the shirt question.
create or replace function public.merch_table_shirts(p_token uuid, p_on boolean)
returns boolean language plpgsql security definer set search_path = public as $$
begin
  update public.band_merch set updated_at = now(),
         items = case when p_on then public._merch_items(items || 'shirts'::text) else array_remove(items, 'shirts') end
   where token = p_token;
  return found;
end; $$;
revoke all on function public.merch_table_shirts(uuid, boolean) from public;
grant execute on function public.merch_table_shirts(uuid, boolean) to anon, authenticated;

-- For a band verified by hand, never through the form: a moderator gets its merch link, made on first ask with the
-- shirt question off.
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

select (select count(*) from public.band_claims) as claims, (select count(*) from public.merch_bands()) as shirt_bands;
