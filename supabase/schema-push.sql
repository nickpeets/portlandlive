-- Phone (push) notifications for the iPhone app — Dec 13 2026.
-- Nick: "phone notifications on following and everything on app store version".
--
-- How it works:
--   * The app registers its APNs device token with register_push_token() after sign-in.
--   * Triggers on the tables that already drive the bell/email put one row per alert in push_outbox:
--       band_alerts (a band you follow booked a show), comment_mentions (@you in a comment),
--       dm_messages (a message to you), follows (a follow / follow request),
--       miracle_alerts (a free ticket was posted — the existing sweep already limits these).
--   * Each outbox insert pokes the push-send Edge Function (pg_net), which signs an APNs request
--     and sends it to every token that user has. A cron sweep every minute retries anything unsent.
--   * A trigger NEVER blocks the insert it hangs off: every body is wrapped in an exception handler.
--
-- Safe to re-run.

create extension if not exists pg_net;

-- ---------- tokens ----------
create table if not exists public.push_tokens (
  token text primary key,
  user_id uuid not null references auth.users (id) on delete cascade,
  platform text not null default 'ios',
  created_at timestamptz not null default now(),
  last_seen timestamptz not null default now()
);
create index if not exists push_tokens_user on public.push_tokens (user_id);
alter table public.push_tokens enable row level security;
revoke all on public.push_tokens from anon, authenticated;

create or replace function public.register_push_token(p_token text, p_platform text default 'ios')
returns void language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'not signed in'; end if;
  if p_token is null or length(p_token) not between 32 and 300 then raise exception 'bad token'; end if;
  insert into public.push_tokens (token, user_id, platform)
  values (p_token, auth.uid(), coalesce(p_platform, 'ios'))
  on conflict (token) do update set user_id = excluded.user_id, last_seen = now();
end $$;
revoke all on function public.register_push_token(text, text) from public, anon;
grant execute on function public.register_push_token(text, text) to authenticated;

create or replace function public.unregister_push_token(p_token text)
returns void language sql security definer set search_path = public as $$
  delete from public.push_tokens where token = p_token and user_id = auth.uid();
$$;
revoke all on function public.unregister_push_token(text) from public, anon;
grant execute on function public.unregister_push_token(text) to authenticated;

-- ---------- outbox ----------
create table if not exists public.push_outbox (
  id bigserial primary key,
  user_id uuid not null references auth.users (id) on delete cascade,
  kind text not null,
  title text not null,
  body text not null,
  url text,
  created_at timestamptz not null default now(),
  sent_at timestamptz,
  tries int not null default 0,
  last_error text
);
create index if not exists push_outbox_unsent on public.push_outbox (id) where sent_at is null;
alter table public.push_outbox enable row level security;
revoke all on public.push_outbox from anon, authenticated;

-- Poke the sender. The function URL is the project's; the bearer is the public anon key
-- (the function only drains this table, so it needs nothing secret from the caller).
create or replace function public.push_poke()
returns void language plpgsql security definer set search_path = public as $$
declare v_anon text := 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im1oZHlzZmRxb3Fyb2hsbHRnc2lnIiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODczMjg4OTgsImV4cCI6MjEwMjkwNDg5OH0.8-U0mRC32n1oGL0JaK3iK54L3pJDoDhuXRmOXQih-h0';  -- the public anon key (same one the site ships in auth.js)
begin
  perform net.http_post(
    url := 'https://mhdysfdqoqrohlltgsig.supabase.co/functions/v1/push-send',
    headers := jsonb_build_object('Content-Type', 'application/json',
                                  'Authorization', 'Bearer ' || coalesce(v_anon, '')),
    body := '{}'::jsonb);
exception when others then null;
end $$;

create or replace function public.push_enqueue(p_user uuid, p_kind text, p_title text, p_body text, p_url text)
returns void language plpgsql security definer set search_path = public as $$
begin
  if p_user is null then return; end if;
  if not exists (select 1 from public.push_tokens where user_id = p_user) then return; end if;
  insert into public.push_outbox (user_id, kind, title, body, url)
  values (p_user, p_kind, left(p_title, 120), left(p_body, 240), p_url);
exception when others then null;
end $$;

create or replace function public.push_outbox_poke_trg()
returns trigger language plpgsql security definer set search_path = public as $$
begin perform public.push_poke(); return null;
exception when others then return null; end $$;
do $g$ begin
  if to_regclass('public.push_outbox') is not null then
    execute $x$drop trigger if exists push_outbox_poke on public.push_outbox$x$;
    execute $x$create trigger push_outbox_poke after insert on public.push_outbox
  for each statement execute function public.push_outbox_poke_trg()$x$;
  end if;
end $g$;

-- ---------- sources ----------
-- A band you follow booked a show.
create or replace function public.push_band_alert_trg()
returns trigger language plpgsql security definer set search_path = public as $$
begin
  perform public.push_enqueue(new.user_id, 'band',
    new.act_name || ' just booked a show',
    coalesce(new.venue, '') || coalesce(' · ' || to_char(new.show_date, 'Dy Mon FMDD'), '') || coalesce(' · ' || new.show_time, ''),
    '/show/' || new.show_slug || '/');
  return null;
exception when others then return null; end $$;
do $g$ begin
  if to_regclass('public.band_alerts') is not null then
    execute $x$drop trigger if exists push_band_alert on public.band_alerts$x$;
    execute $x$create trigger push_band_alert after insert on public.band_alerts
  for each row execute function public.push_band_alert_trg()$x$;
  end if;
end $g$;

-- Someone @mentioned you in a comment.
create or replace function public.push_mention_trg()
returns trigger language plpgsql security definer set search_path = public as $$
declare c record;
begin
  select show_slug, display_name, body, user_id into c from public.comments where id = new.comment_id;
  if c.user_id = new.user_id then return null; end if;
  perform public.push_enqueue(new.user_id, 'mention',
    coalesce(c.display_name, 'Someone') || ' mentioned you', coalesce(c.body, ''),
    '/show/' || c.show_slug || '/');
  return null;
exception when others then return null; end $$;
do $g$ begin
  if to_regclass('public.comment_mentions') is not null then
    execute $x$drop trigger if exists push_mention on public.comment_mentions$x$;
    execute $x$create trigger push_mention after insert on public.comment_mentions
  for each row execute function public.push_mention_trg()$x$;
  end if;
end $g$;

-- A message to you.
create or replace function public.push_dm_trg()
returns trigger language plpgsql security definer set search_path = public as $$
declare t record; v_to uuid; v_name text; v_handle text;
begin
  select user_a, user_b into t from public.dm_threads where id = new.thread_id;
  v_to := case when t.user_a = new.sender_id then t.user_b else t.user_a end;
  select display_name, handle into v_name, v_handle from public.profiles where id = new.sender_id;
  perform public.push_enqueue(v_to, 'message', coalesce(v_name, 'New message'), new.body,
    case when v_handle is not null then '/#/messages/' || v_handle else '/#/messages' end);
  return null;
exception when others then return null; end $$;
do $g$ begin
  if to_regclass('public.dm_messages') is not null then
    execute $x$drop trigger if exists push_dm on public.dm_messages$x$;
    execute $x$create trigger push_dm after insert on public.dm_messages
  for each row execute function public.push_dm_trg()$x$;
  end if;
end $g$;

-- A follow (or a follow request waiting on you).
create or replace function public.push_follow_trg()
returns trigger language plpgsql security definer set search_path = public as $$
declare v_name text; v_handle text; v_pending boolean := false;
begin
  begin v_pending := (to_jsonb(new) ->> 'status') = 'pending'; exception when others then v_pending := false; end;
  select display_name, handle into v_name, v_handle from public.profiles where id = new.follower_id;
  perform public.push_enqueue(new.followee_id, 'follow',
    coalesce(v_name, 'Someone') || case when v_pending then ' wants to follow you' else ' followed you' end,
    case when v_pending then 'Tap to allow or decline' else 'See their profile' end,
    case when v_handle is not null then '/#/u/' || v_handle else '/' end);
  return null;
exception when others then return null; end $$;
do $g$ begin
  if to_regclass('public.follows') is not null then
    execute $x$drop trigger if exists push_follow on public.follows$x$;
    execute $x$create trigger push_follow after insert on public.follows
  for each row execute function public.push_follow_trg()$x$;
  end if;
end $g$;

-- A free ticket (Miracle). miracle_alerts gets one row per show from the existing sweep
-- (one per show, three a day, accounts older than a day) — reuse those limits.
create or replace function public.push_miracle_trg()
returns trigger language plpgsql security definer set search_path = public as $$
begin
  insert into public.push_outbox (user_id, kind, title, body, url)
  select distinct user_id, 'miracle', 'Free ticket posted', 'Someone is giving away a ticket. First come, first served.',
         '/show/' || new.show_slug || '/'
  from public.push_tokens;
  return null;
exception when others then return null; end $$;
do $g$ begin
  if to_regclass('public.miracle_alerts') is not null then
    execute $x$drop trigger if exists push_miracle on public.miracle_alerts$x$;
    execute $x$create trigger push_miracle after insert on public.miracle_alerts
  for each row execute function public.push_miracle_trg()$x$;
  end if;
end $g$;

-- ---------- sweep: retry anything unsent every minute ----------
create extension if not exists pg_cron;
select cron.unschedule('push-sweep') where exists (select 1 from cron.job where jobname = 'push-sweep');
select cron.schedule('push-sweep', '* * * * *',
  $$select public.push_poke() where exists (select 1 from public.push_outbox where sent_at is null and tries < 5)$$);

-- Read-back
select
  (select count(*) from information_schema.tables where table_schema='public' and table_name in ('push_tokens','push_outbox')) as tables_2,
  (select string_agg(tgname, ', ' order by tgname) from pg_trigger where tgname like 'push\_%') as triggers,
  (select count(*) from cron.job where jobname='push-sweep') as cron_1;

-- The push-send function runs as service_role; it needs these (added Dec 13 after a "permission denied" on first test).
grant select, insert, update, delete on public.push_outbox, public.push_tokens to service_role;
grant usage, select on all sequences in schema public to service_role;
