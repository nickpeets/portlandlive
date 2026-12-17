-- Hearts on Board comments (Dec 17 2026, Nick: "hearts on board comments aren't a thing yet").
-- Same idea as hearts on show comments: counts are public, who hearted is never listed.
-- Run once in the Supabase SQL Editor, AFTER schema-board.sql. Safe to re-run.
--   board_reply_heart(reply)        toggle; returns { on, hearts }
--   board_reply_hearts_for(ids[])   counts + whether I hearted, for the comments on screen

create table if not exists public.board_reply_hearts (
  reply_id uuid not null references public.board_replies (id) on delete cascade,
  user_id uuid not null references auth.users (id) on delete cascade,
  created_at timestamptz not null default now(),
  primary key (reply_id, user_id)
);
alter table public.board_reply_hearts enable row level security;
revoke all on public.board_reply_hearts from anon, authenticated;

create or replace function public.board_reply_heart(p_reply uuid)
returns jsonb language plpgsql security definer set search_path = public as $$
declare v_me uuid := auth.uid(); v_author uuid; v_on boolean; v_n integer;
begin
  if v_me is null then raise exception 'sign_in_required' using errcode = 'P0001'; end if;
  if not public.rate_limit_take('board_reply_heart', 300) then raise exception 'rate_limited' using errcode = 'P0001'; end if;
  select r.author_id into v_author from public.board_replies r where r.id = p_reply and not r.deleted;
  if v_author is null then raise exception 'not_found' using errcode = 'P0001'; end if;
  if public.is_blocked_between(v_me, v_author) then raise exception 'blocked' using errcode = 'P0001'; end if;
  delete from public.board_reply_hearts where reply_id = p_reply and user_id = v_me;
  if found then v_on := false;
  else insert into public.board_reply_hearts (reply_id, user_id) values (p_reply, v_me); v_on := true;
  end if;
  select count(*)::integer into v_n from public.board_reply_hearts where reply_id = p_reply;
  return jsonb_build_object('on', v_on, 'hearts', v_n);
end;
$$;

create or replace function public.board_reply_hearts_for(p_ids uuid[])
returns table (reply_id uuid, hearts integer, i_hearted boolean)
language sql stable security definer set search_path = public as $$
  select h.reply_id, count(*)::integer, bool_or(h.user_id = auth.uid())
    from public.board_reply_hearts h
   where h.reply_id = any (p_ids[1:200])
   group by h.reply_id
$$;

revoke all on function public.board_reply_heart(uuid), public.board_reply_hearts_for(uuid[]) from public;
grant execute on function public.board_reply_heart(uuid) to authenticated;
grant execute on function public.board_reply_hearts_for(uuid[]) to anon, authenticated;

-- Check: should list both functions.
select proname from pg_proc where proname in ('board_reply_heart', 'board_reply_hearts_for') order by 1;
