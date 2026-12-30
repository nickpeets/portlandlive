-- ============================================================================
-- Photos on Board posts (Dec 30 2026, Nick: "i can't post photos on the board?"). Up to 4 a post, and a post
-- may be photos alone. Files go in the show photos' bucket ("photos", schema-photos.sql: public read, each
-- person writes and deletes only under their own id), at <user_id>/board/<name>.jpg, resized by the page
-- first. Deleting an account already clears that whole folder.
--
-- Run once in the Supabase SQL Editor, AFTER schema-board-cities.sql. Safe to re-run. If either earlier Board
-- file is ever run again, run this one after it.
--   board_posts.photos   [{path, w, h}, ...]
--   board_post(..., photos), board_list and board_thread return photos
--   report_queue         a reported post's photo paths follow its text, so the moderator sees the pictures
-- ============================================================================
begin;

alter table public.board_posts add column if not exists photos jsonb not null default '[]'::jsonb;
alter table public.board_posts drop constraint if exists board_posts_photos_valid;
alter table public.board_posts add constraint board_posts_photos_valid
  check (jsonb_typeof(photos) = 'array' and jsonb_array_length(photos) <= 4);
alter table public.board_posts drop constraint if exists board_posts_body_check;
alter table public.board_posts add constraint board_posts_body_check
  check (char_length(body) <= 2000 and (char_length(body) >= 1 or jsonb_array_length(photos) > 0));

drop function if exists public.board_list(text, timestamptz, integer, text, text);
drop function if exists public.board_post(text, text, text, date, text);

create or replace function public.board_list(p_category text default null, p_before timestamptz default null,
                                             p_limit integer default 30, p_city text default null,
                                             p_except text default null)
returns table (id uuid, author_id uuid, handle text, display_name text, avatar_url text, body text, category text,
               show_slug text, show_date date, created_at timestamptz, edited_at timestamptz, hearts integer,
               replies integer, i_hearted boolean, mine boolean, city text, photos jsonb)
language sql stable security definer set search_path = public as $$
  select p.id, p.author_id, pr.handle, pr.display_name, pr.avatar_url, p.body, p.category, p.show_slug, p.show_date,
         p.created_at, p.edited_at, p.hearts,
         (select count(*)::integer from public.board_replies r
           where r.post_id = p.id and not r.deleted and not public.board_hidden('board_reply', r.id)
             and not public.is_blocked_between(auth.uid(), r.author_id)),
         exists (select 1 from public.board_hearts h where h.post_id = p.id and h.user_id = auth.uid()),
         p.author_id = auth.uid(), p.city, p.photos
    from public.board_posts p
    join public.profiles pr on pr.id = p.author_id
   where not p.deleted
     and p.created_at > now() - interval '30 days'
     and (p_before is null or p.created_at < p_before)
     and (p_category is null or p_category = '' or p_category = 'all'
          or (p_category = 'tonight' and p.show_date = public.board_today())
          or p.category = p_category)
     and (coalesce(p_city, '') = '' or p.city = p_city)
     and (coalesce(p_except, '') = '' or p.city <> p_except)
     and not public.is_blocked_between(auth.uid(), p.author_id)
     and not public.board_hidden('board_post', p.id)
   order by p.created_at desc
   limit greatest(1, least(coalesce(p_limit, 30), 100));
$$;

create or replace function public.board_thread(p_post uuid)
returns jsonb language plpgsql stable security definer set search_path = public as $$
declare
  v_post jsonb;
  v_author uuid;
begin
  select p.author_id,
         jsonb_build_object('id', p.id, 'author_id', p.author_id, 'handle', pr.handle, 'display_name', pr.display_name,
           'avatar_url', pr.avatar_url, 'body', p.body, 'category', p.category, 'show_slug', p.show_slug,
           'show_date', p.show_date, 'created_at', p.created_at, 'edited_at', p.edited_at, 'hearts', p.hearts,
           'i_hearted', exists (select 1 from public.board_hearts h where h.post_id = p.id and h.user_id = auth.uid()),
           'mine', p.author_id = auth.uid(), 'city', p.city, 'photos', p.photos)
    into v_author, v_post
    from public.board_posts p join public.profiles pr on pr.id = p.author_id
   where p.id = p_post and not p.deleted and not public.board_hidden('board_post', p.id);
  if v_post is null or public.is_blocked_between(auth.uid(), v_author) then
    return null;
  end if;
  return jsonb_build_object('post', v_post, 'replies', coalesce((
    select jsonb_agg(jsonb_build_object('id', r.id, 'author_id', r.author_id, 'handle', pr.handle,
             'display_name', pr.display_name, 'avatar_url', pr.avatar_url, 'body', r.body,
             'created_at', r.created_at, 'mine', r.author_id = auth.uid()) order by r.created_at)
      from public.board_replies r join public.profiles pr on pr.id = r.author_id
     where r.post_id = p_post and not r.deleted and not public.board_hidden('board_reply', r.id)
       and not public.is_blocked_between(auth.uid(), r.author_id)), '[]'::jsonb));
end;
$$;

create or replace function public.board_post(p_body text, p_category text default 'chat',
                                             p_show_slug text default null, p_show_date date default null,
                                             p_city text default null, p_photos jsonb default null)
returns uuid language plpgsql security definer set search_path = public as $$
declare v_me uuid := auth.uid(); v_id uuid; v_photos jsonb := '[]'::jsonb;
begin
  if v_me is null then raise exception 'sign_in_required' using errcode = 'P0001'; end if;
  if not exists (select 1 from public.profiles where id = v_me and coalesce(handle, '') <> '') then
    raise exception 'handle_required' using errcode = 'P0001';
  end if;
  if (select count(*) from public.board_posts where author_id = v_me and created_at > now() - interval '1 day') >= 10 then
    raise exception 'rate_limited' using errcode = 'P0001';
  end if;
  if jsonb_typeof(p_photos) = 'array' and jsonb_array_length(p_photos) > 0 then
    if jsonb_array_length(p_photos) > 4 then raise exception 'photo_limit' using errcode = 'P0001'; end if;
    -- Only files in the caller's own folder, and only the three fields the page draws.
    if exists (select 1 from jsonb_array_elements(p_photos) x
                where coalesce(x ->> 'path', '') !~ ('^' || v_me::text || '/board/[a-z0-9-]{1,60}\.jpg$')
                   or coalesce(x ->> 'w', '') !~ '^[1-9][0-9]{0,4}$' or coalesce(x ->> 'h', '') !~ '^[1-9][0-9]{0,4}$') then
      raise exception 'bad_path' using errcode = 'P0001';
    end if;
    select jsonb_agg(jsonb_build_object('path', x ->> 'path', 'w', (x ->> 'w')::integer, 'h', (x ->> 'h')::integer) order by n)
      into v_photos from jsonb_array_elements(p_photos) with ordinality e(x, n);
  end if;
  insert into public.board_posts (author_id, body, category, show_slug, show_date, city, photos)
  values (v_me, trim(coalesce(p_body, '')), coalesce(nullif(p_category, ''), 'chat'), nullif(trim(coalesce(p_show_slug, '')), ''), p_show_date, coalesce(nullif(p_city, ''), 'pdx'), v_photos)
  returning id into v_id;
  return v_id;
end;
$$;

CREATE OR REPLACE FUNCTION public.report_queue()
 RETURNS TABLE(report_id uuid, target_type text, target_id uuid, reason text, created_at timestamp with time zone, body text, author_id uuid, still_exists boolean)
 LANGUAGE sql STABLE SECURITY DEFINER SET search_path TO 'public'
AS $function$
  select r.id, r.target_type, r.target_id, r.reason, r.created_at,
         case r.target_type
           when 'comment'        then (select c.body from public.comments c where c.id = r.target_id)
           when 'ticket_message' then (select m.body from public.ticket_messages m where m.id = r.target_id)
           when 'show_message'   then (select m.body from public.show_messages m where m.id = r.target_id)
           when 'avatar'         then (select p.avatar_url from public.profiles p where p.id = r.target_id)
           when 'photo'          then (select 'photo: ' || ph.path || ' (' || ph.title || ' @ ' || ph.venue || ')' from public.show_photos ph where ph.id = r.target_id)
           when 'profile'        then (select 'profile: @' || p.handle || ' (' || p.display_name || ')' from public.profiles p where p.id = r.target_id)
           when 'dm_message'     then (select 'DM: ' || m.body from public.dm_messages m where md5('dm:' || m.id)::uuid = r.target_id)
           when 'board_post'     then (select 'Board post: ' || b.body || coalesce(
                                         (select E'\n[photos] ' || string_agg(x ->> 'path', ' ') from jsonb_array_elements(b.photos) x), '')
                                         from public.board_posts b where b.id = r.target_id)
           when 'board_reply'    then (select 'Board reply: ' || b.body from public.board_replies b where b.id = r.target_id)
         end,
         case r.target_type
           when 'comment'        then (select c.user_id   from public.comments c where c.id = r.target_id)
           when 'ticket_message' then (select m.sender_id from public.ticket_messages m where m.id = r.target_id)
           when 'show_message'   then (select m.sender_id from public.show_messages m where m.id = r.target_id)
           when 'avatar'         then r.target_id
           when 'photo'          then (select ph.user_id from public.show_photos ph where ph.id = r.target_id)
           when 'profile'        then r.target_id
           when 'dm_message'     then (select m.sender_id from public.dm_messages m where md5('dm:' || m.id)::uuid = r.target_id)
           when 'board_post'     then (select b.author_id from public.board_posts b where b.id = r.target_id)
           when 'board_reply'    then (select b.author_id from public.board_replies b where b.id = r.target_id)
         end,
         case r.target_type
           when 'comment'        then exists (select 1 from public.comments c where c.id = r.target_id)
           when 'ticket_message' then exists (select 1 from public.ticket_messages m where m.id = r.target_id)
           when 'show_message'   then exists (select 1 from public.show_messages m where m.id = r.target_id)
           when 'avatar'         then exists (select 1 from public.profiles p where p.id = r.target_id and p.avatar_url is not null)
           when 'photo'          then exists (select 1 from public.show_photos ph where ph.id = r.target_id)
           when 'profile'        then exists (select 1 from public.profiles p where p.id = r.target_id)
           when 'dm_message'     then exists (select 1 from public.dm_messages m where md5('dm:' || m.id)::uuid = r.target_id)
           when 'board_post'     then exists (select 1 from public.board_posts b where b.id = r.target_id and not b.deleted)
           when 'board_reply'    then exists (select 1 from public.board_replies b where b.id = r.target_id and not b.deleted)
         end
    from public.content_reports r
   where public.is_moderator() and r.status is null
   order by r.created_at
$function$;

revoke all on function public.board_list(text, timestamptz, integer, text, text),
  public.board_post(text, text, text, date, text, jsonb) from public, anon, authenticated;
grant execute on function public.board_list(text, timestamptz, integer, text, text) to anon, authenticated;
grant execute on function public.board_post(text, text, text, date, text, jsonb) to authenticated;

commit;
notify pgrst, 'reload schema';
