-- ============================================================================
-- The Board by city (Dec 30 2026, Nick: "are the message boards specific to which city you're in"; he
-- approved the mockup). Every post carries a city, keyed like CITIES in index.html ('pdx', 'sea').
-- Posts from before this are Portland's. A new city needs nothing here.
--
-- Run once in the Supabase SQL Editor, AFTER schema-board.sql. Safe to re-run. If schema-board.sql is ever
-- run again, run this one after it.
--   board_list(..., city, except)   one city's posts, or every city's but one; neither = all cities
--   board_post(..., city)           no city given (a page loaded before this) = Portland
-- The old three- and four-argument versions are dropped, so a page still calling them reaches these.
-- ============================================================================
begin;

alter table public.board_posts add column if not exists city text not null default 'pdx';
alter table public.board_posts drop constraint if exists board_posts_city_valid;
alter table public.board_posts add constraint board_posts_city_valid check (city ~ '^[a-z]{2,8}$');
create index if not exists board_posts_city_idx on public.board_posts (city, created_at desc) where not deleted;

drop function if exists public.board_list(text, timestamptz, integer);
drop function if exists public.board_post(text, text, text, date);

create or replace function public.board_list(p_category text default null, p_before timestamptz default null,
                                             p_limit integer default 30, p_city text default null,
                                             p_except text default null)
returns table (id uuid, author_id uuid, handle text, display_name text, avatar_url text, body text, category text,
               show_slug text, show_date date, created_at timestamptz, edited_at timestamptz, hearts integer,
               replies integer, i_hearted boolean, mine boolean, city text)
language sql stable security definer set search_path = public as $$
  select p.id, p.author_id, pr.handle, pr.display_name, pr.avatar_url, p.body, p.category, p.show_slug, p.show_date,
         p.created_at, p.edited_at, p.hearts,
         (select count(*)::integer from public.board_replies r
           where r.post_id = p.id and not r.deleted and not public.board_hidden('board_reply', r.id)
             and not public.is_blocked_between(auth.uid(), r.author_id)),
         exists (select 1 from public.board_hearts h where h.post_id = p.id and h.user_id = auth.uid()),
         p.author_id = auth.uid(), p.city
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
           'mine', p.author_id = auth.uid(), 'city', p.city)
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
                                             p_city text default null)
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
  insert into public.board_posts (author_id, body, category, show_slug, show_date, city)
  values (v_me, trim(p_body), coalesce(nullif(p_category, ''), 'chat'), nullif(trim(coalesce(p_show_slug, '')), ''), p_show_date, coalesce(nullif(p_city, ''), 'pdx'))
  returning id into v_id;
  return v_id;
end;
$$;

revoke all on function public.board_list(text, timestamptz, integer, text, text),
  public.board_post(text, text, text, date, text) from public, anon, authenticated;
grant execute on function public.board_list(text, timestamptz, integer, text, text) to anon, authenticated;
grant execute on function public.board_post(text, text, text, date, text) to authenticated;

commit;
notify pgrst, 'reload schema';
