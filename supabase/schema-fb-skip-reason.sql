-- Facebook skip days say why, and Instagram still posts (Dec 14 2026).
--
-- Dec 14 the noon job emailed "There was no music show tonight" when there
-- were 17 shows -- none passed the Facebook rule (band Page + venue Page +
-- picture). tonight_post.py now writes every night into posts.json; a night
-- Facebook skips has "message": null and an "fb_skip" reason, and keeps its
-- Instagram fields so the Instagram post still goes up. This version of
-- fb_tonight_tick() treats message = null as a skip and puts the reason in
-- the email. Otherwise identical to schema-fb-link-posts.sql.
--
-- Run once in the SQL Editor. Safe to re-run.

create or replace function public.fb_tonight_tick() returns void
language plpgsql security definer set search_path = public as $$
declare
  v_now  timestamp := now() at time zone 'America/Los_Angeles';
  v_day  date := v_now::date;
  v_mins int := extract(hour from v_now)::int * 60 + extract(minute from v_now)::int;
  v_row  public.fb_tonight;
  r record; v_json jsonb; v_post jsonb; v_token text; v_page text; v_req bigint;
begin
  if v_mins < 11 * 60 + 30 or v_mins >= 14 * 60 then return; end if;
  v_token := public._fb_secret('fb_page_token');
  v_page  := public._fb_get('page_id');
  if v_token is null or v_page is null then return; end if;  -- setup not finished

  select * into v_row from public.fb_tonight where day = v_day;
  if not found then
    v_req := net.http_get(url := 'https://rainorshows.com/og/tonight/posts.json',
                          params := jsonb_build_object('cb', extract(epoch from now())::bigint::text),
                          timeout_milliseconds := 20000);
    insert into public.fb_tonight(day, status, fetch_req) values (v_day, 'fetching', v_req);
    return;
  end if;

  -- Still not up by 1pm (or out of retries): tell Nick once, so he can post by hand.
  if v_row.status in ('fetching', 'ready', 'posting') and (v_mins >= 13 * 60 or v_row.tries >= 6)
     and not v_row.alerted then
    update public.fb_tonight set alerted = true, status = case when v_row.tries >= 6 then 'failed' else status end
      where day = v_day;
    perform public._fb_alert('TONIGHT post did NOT go up (' || v_day || ')',
      'Today''s Facebook post failed: ' || coalesce(v_row.note, 'no reason given') || E'\n\n'
      || 'Post this by hand: ' || coalesce(v_row.message, '(no show picked)') || ' ' || coalesce(v_row.link, '')
      || E'\n\nhttps://business.facebook.com/latest/composer?asset_id=' || v_page);
  end if;

  if v_row.status = 'fetching' then
    select * into r from net._http_response where id = v_row.fetch_req;
    if not found then return; end if;
    if r.status_code = 200 and r.content ~ '^\s*\{' then
      v_json := r.content::jsonb;
      select p into v_post from jsonb_array_elements(v_json -> 'posts') p
        where p ->> 'date' = v_day::text limit 1;
      if v_post is null or v_post ->> 'message' is null then
        -- Dec 14 2026: the old note said "no music show tonight" even when
        -- there were plenty -- they just didn't pass the Facebook rule. Say why.
        -- A night Facebook skips still has its Instagram show in the entry;
        -- the fb_tonight_image trigger copies it on this update.
        update public.fb_tonight set status = 'skipped',
          note = coalesce(v_post ->> 'fb_skip', case when v_post is null
                   then 'today is missing from posts.json (the nightly build may have failed)'
                   else 'no show passed the Facebook rule' end),
          updated_at = now() where day = v_day;
        perform public._fb_alert('No Facebook TONIGHT post today (' || v_day || ')',
          'Nothing went up on the Facebook Page today: '
          || coalesce(v_post ->> 'fb_skip', case when v_post is null
               then 'today is missing from posts.json (the nightly build may have failed)'
               else 'no show passed the Facebook rule' end)
          || '. The morning keeper task picks one by hand when it can.' || E'\n\n'
          || 'Post one yourself: https://www.facebook.com/rainorshows/');
        update public.fb_tonight set alerted = true where day = v_day;
      else
        update public.fb_tonight set status = 'ready', message = v_post ->> 'message',
          link = v_post ->> 'link', updated_at = now() where day = v_day;
        -- Have Facebook read the show page's picture now, so the link preview
        -- is ready (and fresh) when the post goes up at noon (Nick: the preview
        -- must load -- "fix it, don't post without the image").
        perform net.http_post(url := 'https://graph.facebook.com/v25.0/',
          body := jsonb_build_object('id', v_post ->> 'link', 'scrape', 'true', 'access_token', v_token),
          timeout_milliseconds := 30000);
      end if;
    else
      -- refetch on the next tick
      v_req := net.http_get(url := 'https://rainorshows.com/og/tonight/posts.json',
                            params := jsonb_build_object('cb', extract(epoch from now())::bigint::text),
                            timeout_milliseconds := 20000);
      update public.fb_tonight set fetch_req = v_req, tries = tries + 1,
        note = 'posts.json fetch: ' || coalesce(r.error_msg, 'HTTP ' || r.status_code), updated_at = now()
        where day = v_day;
    end if;
    return;
  end if;

  if v_row.status = 'ready' and v_mins >= 12 * 60 and v_row.tries < 6 then
    v_req := net.http_post(
      url := 'https://graph.facebook.com/v25.0/' || v_page || '/feed',
      body := jsonb_build_object('message', v_row.message, 'link', v_row.link, 'access_token', v_token),
      timeout_milliseconds := 30000);
    update public.fb_tonight set status = 'posting', post_req = v_req, tries = tries + 1, updated_at = now()
      where day = v_day;
    return;
  end if;

  if v_row.status = 'posting' then
    select * into r from net._http_response where id = v_row.post_req;
    if not found then return; end if;
    v_json := case when r.content ~ '^\s*\{' then r.content::jsonb else '{}'::jsonb end;
    if v_json ? 'id' then
      update public.fb_tonight set status = 'posted', post_id = v_json ->> 'id', note = null,
        updated_at = now() where day = v_day;
    else
      update public.fb_tonight set status = 'ready',
        note = coalesce(v_json #>> '{error,message}', r.error_msg, 'HTTP ' || r.status_code),
        updated_at = now() where day = v_day;
    end if;
    return;
  end if;

end; $$;
revoke all on function public.fb_tonight_tick() from public, anon, authenticated;

-- The trigger that copies each night's Instagram show from posts.json only
-- fired when Facebook went ready, so a night Facebook skipped never got an
-- Instagram post either (Dec 14 2026). Fire on skipped too.
create or replace function public._fb_tonight_image() returns trigger
language plpgsql security definer set search_path = public as $$
declare r record; v_post jsonb;
begin
  if new.status in ('ready', 'skipped') and old.status = 'fetching' and new.ig_image is null then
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
