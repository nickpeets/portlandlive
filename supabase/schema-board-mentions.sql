-- Rain Or Shows: @mentions on the Board (Dec 15 2026, Nick: "the @ isn't working on the message board").
--
-- Run after schema-board.sql (and schema-mentions.sql, whose extract_mention_handles() this reuses,
-- and schema-push.sql for the push). Safe to re-run.
--
-- Same shape as comment mentions: the database parses the body after insert (same regex, both
-- boundaries), resolves handles straight from profiles, and stores ids, never names. Unresolved
-- @foo stays plain text. Up to 10 people per post or reply. Not stored or notified:
--   * yourself
--   * anyone you've blocked or who has blocked you
--   * on a reply, the post's author (they already get "replied to your post")
-- Each stored mention gets a push ("<name> mentioned you on the Board") that opens /#/board/<post>,
-- and shows in the bell through board_mentions_mine().

create table if not exists public.board_mentions (
  id uuid primary key default gen_random_uuid(),
  post_id uuid not null references public.board_posts (id) on delete cascade,
  reply_id uuid references public.board_replies (id) on delete cascade,
  src_id uuid not null,                      -- the post or reply the @ is in
  user_id uuid not null references auth.users (id) on delete cascade,
  author_id uuid not null references auth.users (id) on delete cascade,
  created_at timestamptz not null default now(),
  constraint board_mentions_src_user_unique unique (src_id, user_id)
);
create index if not exists board_mentions_user_idx on public.board_mentions (user_id, created_at desc);
create index if not exists board_mentions_src_idx on public.board_mentions (src_id);

alter table public.board_mentions enable row level security;
revoke all on public.board_mentions from public, anon, authenticated;

-- ---------- the trigger ----------
create or replace function public.board_set_mentions()
returns trigger language plpgsql security definer set search_path = public as $$
declare
  h text; target uuid; n integer := 0; v_post uuid; v_reply uuid; v_skip uuid; v_name text;
begin
  if tg_table_name = 'board_replies' then
    v_post := new.post_id; v_reply := new.id;
    select author_id into v_skip from public.board_posts where id = new.post_id;
  else
    v_post := new.id; v_reply := null; v_skip := null;
  end if;
  foreach h in array public.extract_mention_handles(new.body) loop
    exit when n >= 10;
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
  return null;
end;
$$;
revoke all on function public.board_set_mentions() from public, anon, authenticated;

drop trigger if exists board_posts_mentions on public.board_posts;
create trigger board_posts_mentions after insert on public.board_posts
  for each row execute function public.board_set_mentions();
drop trigger if exists board_replies_mentions on public.board_replies;
create trigger board_replies_mentions after insert on public.board_replies
  for each row execute function public.board_set_mentions();

-- ---------- reads ----------
-- Which @handles in THESE posts/replies resolved (ids the caller already has), with the current
-- handle, so the page links exactly those. Public, like the Board.
create or replace function public.board_mentions_for(p_ids uuid[])
returns table (src_id uuid, handle text)
language sql security definer set search_path = public stable as $$
  select m.src_id, p.handle
    from public.board_mentions m
    join public.profiles p on p.id = m.user_id
   where m.src_id = any (coalesce(p_ids, '{}'::uuid[]))
     and p.handle is not null;
$$;

-- The bell: where I was mentioned, newest first. Deleted, reported and blocked ones drop out.
create or replace function public.board_mentions_mine(p_limit integer default 30)
returns table (mention_id uuid, post_id uuid, author_id uuid, display_name text, handle text, body text, created_at timestamptz)
language sql security definer set search_path = public stable as $$
  select m.id, m.post_id, m.author_id, a.display_name, a.handle,
         coalesce(r.body, p.body), m.created_at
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

revoke all on function public.board_mentions_for(uuid[]), public.board_mentions_mine(integer) from public;
grant execute on function public.board_mentions_for(uuid[]) to anon, authenticated;
grant execute on function public.board_mentions_mine(integer) to authenticated;

-- ---------- the @ autocomplete leaves out blocked people (both ways) ----------
-- search_profiles from schema-people.sql, unchanged except the is_blocked_between line. It feeds the
-- autocomplete in comments, the Board, and people search.
create or replace function public.search_profiles(p_q text, p_limit integer default 10)
returns table (id uuid, handle text, display_name text, avatar_url text)
language plpgsql
security definer
set search_path = public
as $$
declare v_q text;
begin
  if auth.uid() is null then raise exception 'sign_in_required' using errcode = 'P0001'; end if;
  if not public.rate_limit_take('search_profiles', 120) then raise exception 'rate_limited' using errcode = 'P0001'; end if;
  v_q := lower(trim(both from regexp_replace(coalesce(p_q, ''), '^@', '')));
  if length(v_q) < 2 then return; end if;
  return query
    select p.id, p.handle, p.display_name, p.avatar_url
      from public.profiles p
     where p.handle is not null
       and (lower(p.handle) like v_q || '%' or lower(coalesce(p.display_name, '')) like '%' || v_q || '%')
       and not public.is_blocked_between(auth.uid(), p.id)
     order by (lower(p.handle) like v_q || '%') desc, lower(p.handle)
     limit greatest(1, least(coalesce(p_limit, 10), 25));
end;
$$;
revoke all on function public.search_profiles(text, integer) from public;
grant execute on function public.search_profiles(text, integer) to authenticated;
