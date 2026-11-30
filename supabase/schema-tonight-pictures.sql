-- TONIGHT posts: one picture per platform + no double Instagram posts (Nov 30 2026).
--
-- What went wrong on Nov 30:
--   1. Facebook went out with the Instagram show's picture (caption: Pink
--      Martini at Revolution Hall, picture: The Kilans at Polaris Hall).
--      posts.json had ONE "image" -- the Instagram show's card -- and both
--      platforms used it. Now (tonight_post.py) "image" is the Facebook
--      show's card and "ig_image" is the Instagram show's card.
--   2. Instagram posted the same picture twice (12:05 and 12:20). The
--      publish call's answer came back without an id even though the post
--      went up, and the tick started over from a fresh container. Now a
--      publish with no answer asks Instagram whether that container is
--      already PUBLISHED before trying again, and it only ever re-publishes
--      the SAME container (Instagram won't publish one container twice).
--
-- Run once in the SQL Editor after schema-fb-tonight.sql and
-- schema-ig-tonight.sql. Safe to re-run.

alter table public.fb_tonight add column if not exists ig_image text;

-- Keep both pictures when the Facebook tick reads posts.json:
-- image = Facebook show's card, ig_image = Instagram show's card.
create or replace function public._fb_tonight_image() returns trigger
language plpgsql security definer set search_path = public as $$
declare r record; v_post jsonb;
begin
  if new.status = 'ready' and old.status = 'fetching' and new.image is null then
    select * into r from net._http_response where id = new.fetch_req;
    if found and r.content ~ '^\s*\{' then
      select p into v_post from jsonb_array_elements(r.content::jsonb -> 'posts') p
        where p ->> 'date' = new.day::text limit 1;
      new.image := v_post ->> 'image';
      new.ig_image := v_post ->> 'ig_image';  -- no fallback: never reuse Facebook's picture
      new.ig_message := v_post ->> 'ig_message';
    end if;
  end if;
  return new;
end; $$;
drop trigger if exists fb_tonight_image on public.fb_tonight;
create trigger fb_tonight_image before update on public.fb_tonight
  for each row execute function public._fb_tonight_image();

create or replace function public.ig_tonight_tick() returns void
language plpgsql security definer set search_path = public as $$
declare
  v_now  timestamp := now() at time zone 'America/Los_Angeles';
  v_day  date := v_now::date;
  v_mins int := extract(hour from v_now)::int * 60 + extract(minute from v_now)::int;
  v_token text := public._fb_secret('fb_page_token');
  v_ig   text := public._fb_get('ig_user_id');
  v_row  public.fb_tonight;
  r record; v_json jsonb; v_caption text;
begin
  if v_mins < 12 * 60 or v_mins >= 14 * 60 or v_token is null or v_ig is null then return; end if;
  select * into v_row from public.fb_tonight where day = v_day;
  if not found or v_row.ig_message is null or v_row.ig_image is null then return; end if;
  if v_row.ig_status in ('posted', 'failed') then return; end if;

  if (v_mins >= 13 * 60 or v_row.ig_tries >= 4) and not v_row.ig_alerted then
    update public.fb_tonight set ig_alerted = true, ig_status = 'failed' where day = v_day;
    perform public._fb_alert('Instagram TONIGHT post did NOT go up (' || v_day || ')',
      'Today''s Instagram post failed: ' || coalesce(v_row.ig_note, 'no reason given') || E'\n\n'
      || 'Picture: ' || v_row.ig_image || E'\nCaption: ' || v_row.ig_message);
    return;
  end if;

  -- 1. Make the container (only if we don't already have one).
  if v_row.ig_status is null then
    v_caption := v_row.ig_message || E'\n\nTickets + every Portland show: link in bio → rainorshows.com'
                 || E'\n\n#portlandmusic #pdxmusic #livemusic #portlandoregon #pdx';
    update public.fb_tonight set ig_status = 'container', ig_tries = ig_tries + 1,
      ig_req = net.http_post(url := 'https://graph.facebook.com/v25.0/' || v_ig || '/media',
        body := jsonb_build_object('image_url', v_row.ig_image, 'caption', v_caption, 'access_token', v_token),
        timeout_milliseconds := 30000)
      where day = v_day;
    return;
  end if;

  select * into r from net._http_response where id = v_row.ig_req;
  if not found then return; end if;
  v_json := case when r.content ~ '^\s*\{' then r.content::jsonb else '{}'::jsonb end;

  if v_row.ig_status = 'container' then
    if not (v_json ? 'id') then  -- container failed: safe to start over
      update public.fb_tonight set ig_status = null,
        ig_note = coalesce(v_json #>> '{error,message}', r.error_msg, 'HTTP ' || r.status_code) where day = v_day;
      return;
    end if;
    update public.fb_tonight set ig_status = 'publishing', ig_container = v_json ->> 'id',
      ig_req = net.http_post(url := 'https://graph.facebook.com/v25.0/' || v_ig || '/media_publish',
        body := jsonb_build_object('creation_id', v_json ->> 'id', 'access_token', v_token),
        timeout_milliseconds := 60000)
      where day = v_day;

  elsif v_row.ig_status = 'publishing' then
    if v_json ? 'id' then
      update public.fb_tonight set ig_status = 'posted', ig_media = v_json ->> 'id', ig_note = null where day = v_day;
    else
      -- No id back. It may have gone up anyway -- ask before doing anything.
      update public.fb_tonight set ig_status = 'checking', ig_tries = ig_tries + 1,
        ig_note = coalesce(v_json #>> '{error,message}', r.error_msg, 'HTTP ' || r.status_code),
        ig_req = net.http_get(url := 'https://graph.facebook.com/v25.0/' || v_row.ig_container,
          params := jsonb_build_object('fields', 'status_code', 'access_token', v_token),
          timeout_milliseconds := 30000)
        where day = v_day;
    end if;

  elsif v_row.ig_status = 'checking' then
    if v_json ->> 'status_code' = 'PUBLISHED' then
      update public.fb_tonight set ig_status = 'posted', ig_note = null where day = v_day;
    elsif v_json ->> 'status_code' in ('ERROR', 'EXPIRED') then
      update public.fb_tonight set ig_status = null, ig_container = null,
        ig_note = 'container ' || (v_json ->> 'status_code') where day = v_day;
    else
      -- Not published yet: publish the SAME container again (never a new one).
      update public.fb_tonight set ig_status = 'publishing',
        ig_req = net.http_post(url := 'https://graph.facebook.com/v25.0/' || v_ig || '/media_publish',
          body := jsonb_build_object('creation_id', v_row.ig_container, 'access_token', v_token),
          timeout_milliseconds := 60000)
        where day = v_day;
    end if;
  end if;
end; $$;
revoke all on function public.ig_tonight_tick() from public, anon, authenticated;
