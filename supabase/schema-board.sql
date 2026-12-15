-- ============================================================================
-- The Board (Dec 15 2026). Anita asked for a message board "like Music Friends on FB"; Nick put it inside
-- Messages (Board | Direct). Locals post about shows: rides, extra tickets (pointing at Miracles, never
-- sold), looking for a crew, recs, chat. A post can link one show.
--
-- Run once in the Supabase SQL Editor, AFTER schema-ugc-safety.sql (it re-uses its language filter and
-- replaces its report_queue / resolve_report with versions that keep every case and add two). Safe to re-run.
--
-- Access: RLS is on and there are no table policies; everything goes through the SECURITY DEFINER
-- functions below. Anyone (signed out too) can read; posting, replying and hearts need an account.
--   board_list(category, before, limit)   last 30 days; 'tonight' = posts whose linked show is today
--   board_thread(post)                    a post and its replies (reachable after the 30 days)
--   board_post(body, category, show_slug, show_date)   10 a day per person
--   board_reply(post, body)               60 a day per person; tells the post's author (bell + phone)
--   board_heart(post)                     toggle
--   board_delete_own(kind, id)            'post' | 'reply'
--   board_activity_mine(limit)            replies to my posts, for the bell
-- Blocks hide each other's posts and replies both ways. A reported post/reply is hidden while it waits
-- (like comments); upholding the report deletes it. Deleting an account deletes its posts, replies and
-- hearts (foreign keys cascade from auth.users).
-- ============================================================================

create table if not exists public.board_posts (
  id uuid primary key default gen_random_uuid(),
  author_id uuid not null references auth.users (id) on delete cascade,
  body text not null check (char_length(body) between 1 and 2000),
  category text not null default 'chat'
    check (category in ('rides', 'tickets', 'crew', 'recs', 'chat')),
  show_slug text,
  show_date date,
  created_at timestamptz not null default now(),
  edited_at timestamptz,
  deleted boolean not null default false,
  hearts integer not null default 0
);
create index if not exists board_posts_recent_idx on public.board_posts (created_at desc) where not deleted;
create index if not exists board_posts_author_idx on public.board_posts (author_id, created_at desc);

create table if not exists public.board_replies (
  id uuid primary key default gen_random_uuid(),
  post_id uuid not null references public.board_posts (id) on delete cascade,
  author_id uuid not null references auth.users (id) on delete cascade,
  body text not null check (char_length(body) between 1 and 1000),
  created_at timestamptz not null default now(),
  deleted boolean not null default false
);
create index if not exists board_replies_post_idx on public.board_replies (post_id, created_at);
create index if not exists board_replies_author_idx on public.board_replies (author_id, created_at desc);

create table if not exists public.board_hearts (
  post_id uuid not null references public.board_posts (id) on delete cascade,
  user_id uuid not null references auth.users (id) on delete cascade,
  created_at timestamptz not null default now(),
  primary key (post_id, user_id)
);

alter table public.board_posts enable row level security;
alter table public.board_replies enable row level security;
alter table public.board_hearts enable row level security;
revoke all on public.board_posts, public.board_replies, public.board_hearts from anon, authenticated;

-- The language filter (schema-ugc-safety.sql): slurs refused, strong profanity masked.
do $$
begin
  if to_regprocedure('public.ros_ugc_filter_body()') is not null then
    drop trigger if exists ros_ugc_filter on public.board_posts;
    create trigger ros_ugc_filter before insert or update of body on public.board_posts
      for each row execute function public.ros_ugc_filter_body('body');
    drop trigger if exists ros_ugc_filter on public.board_replies;
    create trigger ros_ugc_filter before insert or update of body on public.board_replies
      for each row execute function public.ros_ugc_filter_body('body');
  else
    raise notice 'Run schema-ugc-safety.sql first: the Board has no language filter until it exists.';
  end if;
end $$;

-- Hidden while a report waits, gone once upheld (upheld rows are deleted, see resolve_report).
create or replace function public.board_hidden(p_type text, p_id uuid)
returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.content_reports r
                  where r.target_type = p_type and r.target_id = p_id and (r.status is null or r.status = 'upheld'));
$$;
revoke all on function public.board_hidden(text, uuid) from public, anon, authenticated;

create or replace function public.board_today()
returns date language sql stable as $$ select (now() at time zone 'America/Los_Angeles')::date $$;

-- ---- Reading ----------------------------------------------------------------
create or replace function public.board_list(p_category text default null, p_before timestamptz default null,
                                             p_limit integer default 30)
returns table (id uuid, author_id uuid, handle text, display_name text, avatar_url text, body text, category text,
               show_slug text, show_date date, created_at timestamptz, edited_at timestamptz, hearts integer,
               replies integer, i_hearted boolean, mine boolean)
language sql stable security definer set search_path = public as $$
  select p.id, p.author_id, pr.handle, pr.display_name, pr.avatar_url, p.body, p.category, p.show_slug, p.show_date,
         p.created_at, p.edited_at, p.hearts,
         (select count(*)::integer from public.board_replies r
           where r.post_id = p.id and not r.deleted and not public.board_hidden('board_reply', r.id)
             and not public.is_blocked_between(auth.uid(), r.author_id)),
         exists (select 1 from public.board_hearts h where h.post_id = p.id and h.user_id = auth.uid()),
         p.author_id = auth.uid()
    from public.board_posts p
    join public.profiles pr on pr.id = p.author_id
   where not p.deleted
     and p.created_at > now() - interval '30 days'
     and (p_before is null or p.created_at < p_before)
     and (p_category is null or p_category = '' or p_category = 'all'
          or (p_category = 'tonight' and p.show_date = public.board_today())
          or p.category = p_category)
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
           'mine', p.author_id = auth.uid())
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

-- ---- Writing ----------------------------------------------------------------
create or replace function public.board_post(p_body text, p_category text default 'chat',
                                             p_show_slug text default null, p_show_date date default null)
returns uuid language plpgsql security definer set search_path = public as $$
declare v_me uuid := auth.uid(); v_id uuid;
begin
  if v_me is null then raise exception 'sign_in_required' using errcode = 'P0001'; end if;
  if not exists (select 1 from public.profiles where id = v_me and coalesce(handle, '') <> '') then
    raise exception 'handle_required' using errcode = 'P0001';
  end if;
  if (select count(*) from public.board_posts where author_id = v_me and created_at > now() - interval '1 day') >= 10 then
    raise exception 'rate_limited' using errcode = 'P0001';
  end if;
  insert into public.board_posts (author_id, body, category, show_slug, show_date)
  values (v_me, trim(p_body), coalesce(nullif(p_category, ''), 'chat'), nullif(trim(coalesce(p_show_slug, '')), ''), p_show_date)
  returning id into v_id;
  return v_id;
end;
$$;

create or replace function public.board_reply(p_post uuid, p_body text)
returns uuid language plpgsql security definer set search_path = public as $$
declare v_me uuid := auth.uid(); v_id uuid; v_author uuid; v_name text; v_body text;
begin
  if v_me is null then raise exception 'sign_in_required' using errcode = 'P0001'; end if;
  if not exists (select 1 from public.profiles where id = v_me and coalesce(handle, '') <> '') then
    raise exception 'handle_required' using errcode = 'P0001';
  end if;
  select author_id into v_author from public.board_posts where id = p_post and not deleted;
  if v_author is null then raise exception 'not_found' using errcode = 'P0001'; end if;
  if public.is_blocked_between(v_me, v_author) then raise exception 'blocked' using errcode = 'P0001'; end if;
  if (select count(*) from public.board_replies where author_id = v_me and created_at > now() - interval '1 day') >= 60 then
    raise exception 'rate_limited' using errcode = 'P0001';
  end if;
  insert into public.board_replies (post_id, author_id, body) values (p_post, v_me, trim(p_body))
  returning id, body into v_id, v_body;
  if v_author <> v_me then
    select display_name into v_name from public.profiles where id = v_me;
    begin
      perform public.push_enqueue(v_author, 'board', coalesce(v_name, 'Someone') || ' replied to your post',
                                  v_body, '/#/board/' || p_post::text);
    exception when undefined_function then null;   -- schema-push.sql not run yet
    end;
  end if;
  return v_id;
end;
$$;

create or replace function public.board_heart(p_post uuid)
returns jsonb language plpgsql security definer set search_path = public as $$
declare v_me uuid := auth.uid(); v_on boolean; v_n integer;
begin
  if v_me is null then raise exception 'sign_in_required' using errcode = 'P0001'; end if;
  if not exists (select 1 from public.board_posts where id = p_post and not deleted) then
    raise exception 'not_found' using errcode = 'P0001';
  end if;
  delete from public.board_hearts where post_id = p_post and user_id = v_me;
  if found then v_on := false;
  else insert into public.board_hearts (post_id, user_id) values (p_post, v_me); v_on := true;
  end if;
  update public.board_posts set hearts = (select count(*) from public.board_hearts where post_id = p_post)
   where id = p_post returning hearts into v_n;
  return jsonb_build_object('on', v_on, 'hearts', v_n);
end;
$$;

create or replace function public.board_delete_own(p_kind text, p_id uuid)
returns boolean language plpgsql security definer set search_path = public as $$
declare v_me uuid := auth.uid();
begin
  if v_me is null then raise exception 'sign_in_required' using errcode = 'P0001'; end if;
  if p_kind = 'post' then
    update public.board_posts set deleted = true where id = p_id and author_id = v_me;
  elsif p_kind = 'reply' then
    update public.board_replies set deleted = true where id = p_id and author_id = v_me;
  else
    raise exception 'bad_kind' using errcode = 'P0001';
  end if;
  return found;
end;
$$;

-- Replies to my posts (the bell).
create or replace function public.board_activity_mine(p_limit integer default 30)
returns table (reply_id uuid, post_id uuid, author_id uuid, display_name text, handle text, body text,
               post_body text, created_at timestamptz)
language sql stable security definer set search_path = public as $$
  select r.id, r.post_id, r.author_id, pr.display_name, pr.handle, r.body, left(p.body, 80), r.created_at
    from public.board_replies r
    join public.board_posts p on p.id = r.post_id
    join public.profiles pr on pr.id = r.author_id
   where p.author_id = auth.uid() and r.author_id <> auth.uid() and not r.deleted and not p.deleted
     and r.created_at > now() - interval '30 days'
     and not public.is_blocked_between(auth.uid(), r.author_id)
     and not public.board_hidden('board_reply', r.id)
   order by r.created_at desc
   limit greatest(1, least(coalesce(p_limit, 30), 100));
$$;

revoke all on function public.board_list(text, timestamptz, integer), public.board_thread(uuid),
  public.board_post(text, text, text, date), public.board_reply(uuid, text), public.board_heart(uuid),
  public.board_delete_own(text, uuid), public.board_activity_mine(integer) from public;
grant execute on function public.board_list(text, timestamptz, integer), public.board_thread(uuid) to anon, authenticated;
grant execute on function public.board_post(text, text, text, date), public.board_reply(uuid, text),
  public.board_heart(uuid), public.board_delete_own(text, uuid), public.board_activity_mine(integer) to authenticated;

-- ---- Reports: board_post and board_reply join every earlier type ---------------------------
alter table public.content_reports drop constraint if exists content_reports_target_type_valid;
alter table public.content_reports add constraint content_reports_target_type_valid
  check (target_type in ('comment', 'ticket_message', 'show_message', 'avatar', 'photo', 'profile', 'dm_message',
                         'board_post', 'board_reply'));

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
           when 'board_post'     then (select 'Board post: ' || b.body from public.board_posts b where b.id = r.target_id)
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

CREATE OR REPLACE FUNCTION public.resolve_report(p_report_id uuid, p_status text)
 RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path TO 'public'
AS $function$
declare
  r public.content_reports%rowtype;
begin
  if not public.is_moderator() then
    raise exception 'not a moderator' using errcode = 'insufficient_privilege';
  end if;
  if p_status not in ('upheld', 'dismissed') then
    raise exception 'invalid status' using errcode = 'check_violation';
  end if;
  select * into r from public.content_reports where id = p_report_id;
  if r.id is null then
    raise exception 'no such report' using errcode = 'no_data_found';
  end if;
  update public.content_reports
     set status = p_status, reviewed_at = now(), reviewed_by = auth.uid()
   where id = p_report_id;
  if p_status = 'upheld' then
    if r.target_type = 'comment' then
      delete from public.comments where id = r.target_id;
    elsif r.target_type = 'ticket_message' then
      delete from public.ticket_messages where id = r.target_id;
    elsif r.target_type = 'show_message' then
      delete from public.show_messages where id = r.target_id;
    elsif r.target_type = 'avatar' then
      update public.profiles set avatar_url = null where id = r.target_id;
    elsif r.target_type = 'photo' then
      delete from public.show_photos where id = r.target_id;
    elsif r.target_type = 'dm_message' then
      delete from public.dm_messages where md5('dm:' || id)::uuid = r.target_id;
    elsif r.target_type = 'board_post' then
      delete from public.board_posts where id = r.target_id;
    elsif r.target_type = 'board_reply' then
      delete from public.board_replies where id = r.target_id;
    end if;
    -- 'profile': no automatic action; the moderator acts on the person.
  end if;
end;
$function$;

-- Check: the three tables and the filter triggers.
select c.relname as table_name, c.relrowsecurity as rls,
       exists (select 1 from pg_trigger t where t.tgrelid = c.oid and t.tgname = 'ros_ugc_filter') as language_filter
  from pg_class c where c.relname in ('board_posts', 'board_replies', 'board_hearts') order by 1;
