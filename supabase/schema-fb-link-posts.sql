-- Facebook TONIGHT posts go back to link posts (Dec 1 2026).
--
-- Nick's rule (Dec 1): no generated or uploaded cards on Facebook -- post the
-- rainorshows.com link so the preview shows the show's own picture, as it was
-- originally done. The live fb_tonight_tick had been changed to upload a
-- photo (the TONIGHT card); this puts back the link post from
-- schema-fb-tonight.sql and adds one step: when the day's post is read at
-- 11:30, Facebook is asked to re-read the show page so the preview picture
-- is loaded before noon. Instagram keeps its card (allowed by Nick).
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
      if v_post is null then
        update public.fb_tonight set status = 'skipped', note = 'no music show tonight in posts.json',
          updated_at = now() where day = v_day;
        perform public._fb_alert('No TONIGHT post today (' || v_day || ')',
          'There was no music show tonight in the listings, so nothing went up on the Page. Post one by hand if you want: https://business.facebook.com/latest/composer?asset_id=' || v_page);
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
