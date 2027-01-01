-- Any number of cities on one Resend list (Jan 1 2027). Nick: no $40 plan, and "I don't want any throttling. Find me
-- a truly free option." Resend's free plan has three lists (segments), all used, but its letters (broadcasts) are
-- unlimited and a list can be split by Topic. So Austin's list now also holds every later city, and each of those
-- cities has its own Topic: a letter with a Topic reaches only the people on the list who were opted in to it.
-- Unsubscribe is still Resend's own link. The one free limit left is 1,000 people over all cities.
--
-- Portland and Seattle keep a list each and no Topic; nothing about their letters changes.
-- A new city is one line:
--   select public.newsletter_city_add('den', 'Denver', '/denver', 'denver', 5);
--
-- Run AFTER schema-newsletter-cities.sql and schema-newsletter-signup.sql (and again after any re-run of either).
-- Safe to re-run.

create extension if not exists http with schema extensions;
alter table public.newsletter_cities add column if not exists topic_id text;

-- Resend, answer awaited: {"status": 200, "body": {...}}. Topics are set with PATCH, which pg_net can't send.
create or replace function public._ros_resend_now(p_method text, p_path text, p_body jsonb default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare v_key text; r record;
begin
  select decrypted_secret into v_key from vault.decrypted_secrets where name = 'resend_full_key' limit 1;
  if v_key is null then return jsonb_build_object('status', 0, 'body', 'no key'); end if;
  perform extensions.http_set_curlopt('CURLOPT_TIMEOUT_MS', '8000');
  select * into r from extensions.http((p_method, 'https://api.resend.com' || p_path,
    array[extensions.http_header('Authorization', 'Bearer ' || trim(v_key))], 'application/json', coalesce(p_body::text, ''))::extensions.http_request);
  return jsonb_build_object('status', r.status, 'body', case when r.content ~ '^\s*[\{\[]' then r.content::jsonb else to_jsonb(r.content) end);
exception when others then return jsonb_build_object('status', 0, 'body', sqlerrm);
end; $$;
revoke all on function public._ros_resend_now(text, text, jsonb) from public, anon, authenticated;

-- One address in or out of one city's Topic. False = try again.
create or replace function public._topic_set(p_email text, p_topic text, p_on boolean)
returns boolean language plpgsql security definer set search_path = public as $$
declare v_st int := (public._ros_resend_now('PATCH', '/contacts/' || p_email || '/topics', jsonb_build_array(
  jsonb_build_object('id', p_topic, 'subscription', case when p_on then 'opt_in' else 'opt_out' end))) ->> 'status')::int;
begin
  return v_st between 200 and 299 or (not p_on and v_st = 404);     -- not a contact: already out
end; $$;
revoke all on function public._topic_set(text, text, boolean) from public, anon, authenticated;

-- As in schema-newsletter-cities.sql, plus Topics. In: the Topic first, then the list. Out: the Topic only, because
-- the list is shared.
create or replace function public.resend_contact_drain()
returns integer language plpgsql security definer set search_path = public as $$
declare r record; v_seg text; v_topic text; n integer := 0;
begin
  update public.resend_contact_queue q set sent_at = null, request_id = null
    from net._http_response h
   where q.request_id = h.id and q.action in ('join', 'leave') and q.tries < 5
     and q.sent_at > now() - interval '30 minutes'
     and not (coalesce(h.status_code, 0) between 200 and 299)
     and not (q.action = 'leave' and coalesce(h.status_code, 0) = 404);   -- already off that list

  for r in
    select q.* from public.resend_contact_queue q
     where q.sent_at is null
       and not exists (select 1 from public.resend_contact_queue p where p.email = q.email and p.id < q.id
                        and (p.sent_at is null or p.sent_at > now() - interval '45 seconds'))
       and (q.city is null or exists (select 1 from public.newsletter_cities c where c.city = q.city and c.segment_id is not null))
     order by q.id limit 8 for update skip locked
  loop
    select trim(segment_id), topic_id into v_seg, v_topic from public.newsletter_cities where city = coalesce(r.city, 'pdx');
    continue when v_seg is null;
    if v_topic is not null and r.action in ('join', 'leave') then
      if not public._topic_set(r.email, v_topic, r.action = 'join') then
        -- Given up after 5 tries, so the address's next steps aren't held up.
        update public.resend_contact_queue set tries = tries + 1, sent_at = case when tries >= 4 then now() end where id = r.id;
        continue;
      end if;
      if r.action = 'leave' then
        update public.resend_contact_queue set sent_at = now(), tries = tries + 1 where id = r.id;
        n := n + 1;
        continue;
      end if;
    elsif v_topic is not null and r.action = 'add' then
      insert into public.resend_contact_queue (email, action, city) values (r.email, 'join', r.city);   -- its Topic, once the contact exists
    end if;
    update public.resend_contact_queue
       set sent_at = now(), tries = tries + 1,
           request_id = case r.action
             when 'add' then public._ros_resend('POST', '/contacts',
               jsonb_build_object('email', r.email, 'unsubscribed', false,
                                  'segments', jsonb_build_array(jsonb_build_object('id', v_seg))))
             when 'join' then public._ros_resend('POST', '/contacts/' || r.email || '/segments/' || v_seg)
             when 'leave' then public._ros_resend('DELETE', '/contacts/' || r.email || '/segments/' || v_seg)
             else public._ros_resend('DELETE', '/contacts/' || r.email) end
     where id = r.id;
    n := n + 1;
  end loop;
  return n;
end; $$;
revoke all on function public.resend_contact_drain() from public, anon, authenticated;

-- The Thursday letter and the free-ticket email carry the city's Topic when it has one. Changed in place, so
-- schema-newsletter-cities.sql stays the one copy of the rest.
do $$
declare d text;
begin
  d := pg_get_functiondef('public._newsletter_city_tick(public.newsletter_cities,date,int)'::regprocedure);
  if position('topic_id' in d) = 0 then
    if position('''Weekly '' || c.name || '' '' || v_day, ''send'', true))' in d) = 0 then raise exception '_newsletter_city_tick is not the version this file expects'; end if;
    execute replace(d, '''Weekly '' || c.name || '' '' || v_day, ''send'', true))',
      '''Weekly '' || c.name || '' '' || v_day, ''send'', true) || case when c.topic_id is null then ''{}''::jsonb else jsonb_build_object(''topic_id'', c.topic_id) end)');
  end if;
  -- Everyone who picked the city has since unsubscribed: Resend refuses the letter, and that is fine, not a failure.
  d := pg_get_functiondef('public._newsletter_city_tick(public.newsletter_cities,date,int)'::regprocedure);
  if position('no contacts' in d) = 0 then
    if position('if r.status_code between 200 and 299 and v_json ? ''id'' then' in d) = 0 then raise exception '_newsletter_city_tick: sending step not found'; end if;
    execute replace(d, 'if r.status_code between 200 and 299 and v_json ? ''id'' then',
      'if (r.status_code between 200 and 299 and v_json ? ''id'') or v_json ->> ''message'' ilike ''%no contacts%'' then');
  end if;
  d := pg_get_functiondef('public.miracle_alert_sweep()'::regprocedure);
  if position('topic_id' in d) = 0 then
    if position('''Miracle: '' || r.show_slug, ''send'', true))' in d) = 0 or position('trim(c.segment_id) as seg' in d) = 0
      then raise exception 'miracle_alert_sweep is not the version this file expects'; end if;
    d := replace(d, 'trim(c.segment_id) as seg', 'trim(c.segment_id) as seg, c.topic_id as topic');
    execute replace(d, '''Miracle: '' || r.show_slug, ''send'', true))',
      '''Miracle: '' || r.show_slug, ''send'', true) || case when r.topic is null then ''{}''::jsonb else jsonb_build_object(''topic_id'', r.topic) end)');
  end if;
end $$;

-- Gives a city its Topic on the shared list. Nobody is in a new Topic until they pick the city. Everyone who already
-- gets the city is put in first; if any of that fails, nothing here changes.
create or replace function public.newsletter_city_add(p_city text, p_name text, p_base text, p_key text, p_sort int)
returns text language plpgsql security definer set search_path = public as $$
declare v_seg text; v_topic text; v jsonb; e text;
begin
  select trim(segment_id) into v_seg from public.newsletter_cities where city = 'aus';
  if v_seg is null then raise exception 'no shared list'; end if;
  select topic_id into v_topic from public.newsletter_cities where city = p_city;
  if v_topic is not null then return v_topic; end if;
  v := public._ros_resend_now('POST', '/topics', jsonb_build_object('name', p_name || ' shows', 'default_subscription', 'opt_out',
         'visibility', 'private', 'description', p_name || ': the Thursday letter and free-ticket emails.'));
  v_topic := v #>> '{body,id}';
  if v_topic is null then raise exception 'topic not made: %', v; end if;
  for e in select lower(u.email) from auth.users u where coalesce(u.email, '') <> '' and p_city = any (public._member_cities(u.id))
           union select s.email from public.newsletter_subs s where s.confirmed_at is not null and p_city = any (s.cities) loop
    if not public._topic_set(e, v_topic, true) then raise exception 'could not put a member in topic %', v_topic; end if;
  end loop;
  insert into public.newsletter_cities (city, name, base, site_key, page, sort, segment_id, topic_id)
  values (p_city, p_name, p_base, p_key, p_key || '/newsletter/latest.html', p_sort, v_seg, v_topic)
  on conflict (city) do update set segment_id = excluded.segment_id, topic_id = excluded.topic_id;
  return v_topic;
end; $$;
revoke all on function public.newsletter_city_add(text, text, text, text, int) from public, anon, authenticated;

-- The free plan stops at 1,000 people over all cities. Nick (Jan 1 2027): "be cognizant of when we're reaching 1,000
-- that we're going to have to make some moves, and we have no income coming in." One email at 500, 700 and 900.
create or replace function public._newsletter_people()
returns bigint language sql stable security definer set search_path = public as $$
  select count(*) from (select lower(email) from auth.users where coalesce(email, '') <> ''
                        union select email from public.newsletter_subs where confirmed_at is not null) x;
$$;
revoke all on function public._newsletter_people() from public, anon, authenticated;
create table if not exists public.newsletter_marks (people int primary key, told_at timestamptz not null default now());
alter table public.newsletter_marks enable row level security;
revoke all on public.newsletter_marks from anon, authenticated;
create or replace function public.newsletter_people_watch()
returns void language plpgsql security definer set search_path = public as $$
declare v_n bigint := public._newsletter_people(); v_mark int;
begin
  select max(m) into v_mark from unnest(array[500, 700, 900]) m where m <= v_n;
  if v_mark is null or exists (select 1 from public.newsletter_marks where people >= v_mark) then return; end if;
  insert into public.newsletter_marks (people) values (v_mark);
  perform public._fb_alert('Rain Or Shows newsletter: ' || v_n || ' people of 1,000 free',
    'The free plan covers 1,000 people over all cities, and you have ' || v_n || E'.\n\nBefore it fills: take people who never open the letter off the list, '
    || 'compare other free services, or have the newsletter pay for itself. Ask Claude to bring you the options.');
end; $$;
revoke all on function public.newsletter_people_watch() from public, anon, authenticated;
select cron.schedule('newsletter-people-watch', '17 18 * * *', 'select public.newsletter_people_watch()');

-- Austin first: once others share its list, its letter must carry a Topic.
select public.newsletter_city_add('aus', 'Austin', '/austin', 'austin', 3);
select public.newsletter_city_add('bay', 'Bay Area', '/bayarea', 'bayarea', 4);

select city, name, segment_id is not null as has_list, topic_id is not null as has_topic, public._city_members(city) as gets_it
  from public.newsletter_cities order by sort;
