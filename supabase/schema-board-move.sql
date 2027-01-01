-- ============================================================================
-- Move your own Board post to another city (Jan 1 2027: Nick's Seattle news had gone to Portland's Board).
-- Only the city changes. The @mention and @followers alerts fire on insert alone, so nobody is alerted again.
-- A post with a show tagged stays put: the show belongs to its city.
--
-- Run once in the Supabase SQL Editor, AFTER schema-board-cities.sql. Safe to re-run.
-- ============================================================================
begin;

create or replace function public.board_move_own(p_post uuid, p_city text)
returns boolean language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign_in_required' using errcode = 'P0001'; end if;
  update public.board_posts set city = p_city
   where id = p_post and author_id = auth.uid() and not deleted and show_slug is null;
  return found;
end;
$$;

revoke all on function public.board_move_own(uuid, text) from public, anon, authenticated;
grant execute on function public.board_move_own(uuid, text) to authenticated;

commit;
notify pgrst, 'reload schema';
