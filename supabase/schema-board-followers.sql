-- ============================================================================
-- @followers on the Board (Dec 30 2026, Nick: "is there an @followers function ... like on Facebook",
-- "add it, i'm the admin there"). A moderator's POST with @followers in it alerts everyone who follows
-- that moderator: the bell, and the phone for those with the app's alerts on. Not replies.
--
-- Run once in the Supabase SQL Editor, AFTER schema-board-mentions.sql (and if that one is ever run again,
-- run this one after it). Safe to re-run.
--   * Moderators only (public.is_moderator()). From anyone else it stays plain text and alerts nobody.
--   * Once a day per person, by the Portland day. A later @followers that day posts as plain text.
--   * Accepted followers only; never yourself, blocked people (either way), or someone the same post
--     already @mentions by name (they get that alert instead).
--   * Who hears about it is one function, board_blast_people(). To reach every member instead, change it.
--   * If the alerting fails for any reason the post still goes up.
-- ============================================================================
begin;

-- One row per @followers post that went out: the once-a-day rule, and what the page highlights.
create table if not exists public.board_blasts (
  post_id uuid primary key references public.board_posts (id) on delete cascade,
  author_id uuid not null references auth.users (id) on delete cascade,
  day date not null default public.board_today(),
  reached integer not null default 0,
  created_at timestamptz not null default now(),
  constraint board_blasts_once_a_day unique (author_id, day)
);
alter table public.board_blasts enable row level security;
revoke all on public.board_blasts from public, anon, authenticated;

-- 'mention' = named with @handle; 'followers' = reached by @followers.
alter table public.board_mentions add column if not exists via text not null default 'mention';
alter table public.board_mentions drop constraint if exists board_mentions_via_valid;
alter table public.board_mentions add constraint board_mentions_via_valid check (via in ('mention', 'followers'));

create or replace function public.board_blast_people(p_author uuid)
returns table (user_id uuid)
language sql stable security definer set search_path = public as $$
  select f.follower_id
    from public.follows f
   where f.followee_id = p_author and f.status = 'accepted'
     and f.follower_id <> p_author
     and not public.is_blocked_between(p_author, f.follower_id);
$$;
revoke all on function public.board_blast_people(uuid) from public, anon, authenticated;

create or replace function public.board_set_mentions()
returns trigger language plpgsql security definer set search_path = public as $$
declare
  h text; target uuid; n integer := 0; v_post uuid; v_reply uuid; v_skip uuid; v_name text; v_reached integer;
  hs text[] := public.extract_mention_handles(new.body);
begin
  if tg_table_name = 'board_replies' then
    v_post := new.post_id; v_reply := new.id;
    select author_id into v_skip from public.board_posts where id = new.post_id;
  else
    v_post := new.id; v_reply := null; v_skip := null;
  end if;
  foreach h in array hs loop
    exit when n >= 10;
    continue when lower(h) = 'followers';
    target := null;
    select p.id into target from public.profiles p where lower(p.handle) = lower(h);
    if target is null or target = new.author_id or target = v_skip
       or public.is_blocked_between(new.author_id, target) then
      continue;
    end if;
    insert into public.board_mentions (post_id, reply_id, src_id, user_id, author_id)
    values (v_post, v_reply, new.id, target, new.author_id)
    on conflict (src_id, user_id) do nothing;
    if found then
      n := n + 1;
      if v_name is null then select coalesce(display_name, handle, 'Someone') into v_name from public.profiles where id = new.author_id; end if;
      begin
        perform public.push_enqueue(target, 'board_mention', coalesce(v_name, 'Someone') || ' mentioned you on the Board',
                                    new.body, '/#/board/' || v_post::text);
      exception when undefined_function then null;   -- schema-push.sql not run yet
      end;
    end if;
  end loop;

  -- @followers: posts only, moderators only, once a day.
  if tg_table_name = 'board_posts' and new.author_id = auth.uid() and public.is_moderator()
     and exists (select 1 from unnest(hs) x where lower(x) = 'followers') then
    begin
      insert into public.board_blasts (post_id, author_id) values (new.id, new.author_id)
      on conflict (author_id, day) do nothing;
      if found then
        select coalesce(display_name, handle, 'Someone') into v_name from public.profiles where id = new.author_id;
        with told as (
          insert into public.board_mentions (post_id, reply_id, src_id, user_id, author_id, via)
          select new.id, null, new.id, b.user_id, new.author_id, 'followers' from public.board_blast_people(new.author_id) b
          on conflict (src_id, user_id) do nothing
          returning user_id
        ), rung as (
          insert into public.push_outbox (user_id, kind, title, body, url)
          select t.user_id, 'board_mention', left(coalesce(v_name, 'Someone') || ' posted to followers on the Board', 120),
                 left(new.body, 240), '/#/board/' || new.id::text
            from told t where exists (select 1 from public.push_tokens k where k.user_id = t.user_id)
        )
        select count(*) into v_reached from told;
        update public.board_blasts set reached = v_reached where post_id = new.id;
      end if;
    exception when others then
      raise warning '[board] @followers: %', sqlerrm;
    end;
  end if;
  return null;
end;
$$;
revoke all on function public.board_set_mentions() from public, anon, authenticated;

-- Which @handles in these posts/replies to light up. Followers reached by @followers are never listed here:
-- a post that went out returns the word 'followers' instead of anyone's name.
create or replace function public.board_mentions_for(p_ids uuid[])
returns table (src_id uuid, handle text)
language sql security definer set search_path = public stable as $$
  select m.src_id, p.handle
    from public.board_mentions m
    join public.profiles p on p.id = m.user_id
   where m.src_id = any (coalesce(p_ids, '{}'::uuid[]))
     and m.via = 'mention'
     and p.handle is not null
  union all
  select b.post_id, 'followers' from public.board_blasts b
   where b.post_id = any (coalesce(p_ids, '{}'::uuid[]));
$$;

-- The bell, now saying which kind it was.
drop function if exists public.board_mentions_mine(integer);
create function public.board_mentions_mine(p_limit integer default 30)
returns table (mention_id uuid, post_id uuid, author_id uuid, display_name text, handle text, body text, created_at timestamptz, via text)
language sql security definer set search_path = public stable as $$
  select m.id, m.post_id, m.author_id, a.display_name, a.handle,
         coalesce(r.body, p.body), m.created_at, m.via
    from public.board_mentions m
    join public.board_posts p on p.id = m.post_id
    left join public.board_replies r on r.id = m.reply_id
    left join public.profiles a on a.id = m.author_id
   where m.user_id = auth.uid()
     and not p.deleted and not public.board_hidden('board_post', p.id)
     and (r.id is null or (not r.deleted and not public.board_hidden('board_reply', r.id)))
     and not public.is_blocked_between(auth.uid(), m.author_id)
   order by m.created_at desc
   limit least(greatest(coalesce(p_limit, 30), 1), 100);
$$;

-- For the new-post sheet: may I use it, how many people it reaches, and is today's still unused.
create or replace function public.board_followers_status()
returns jsonb language sql stable security definer set search_path = public as $$
  select case when auth.uid() is null or not public.is_moderator() then jsonb_build_object('allowed', false)
    else jsonb_build_object('allowed', true,
      'people', (select count(*) from public.board_blast_people(auth.uid())),
      'used', exists (select 1 from public.board_blasts b where b.author_id = auth.uid() and b.day = public.board_today())) end;
$$;

revoke all on function public.board_mentions_for(uuid[]), public.board_mentions_mine(integer),
  public.board_followers_status() from public, anon, authenticated;
grant execute on function public.board_mentions_for(uuid[]) to anon, authenticated;
grant execute on function public.board_mentions_mine(integer), public.board_followers_status() to authenticated;

commit;
notify pgrst, 'reload schema';
