-- ============================================================================
-- User-generated content safety (Dec 14 2026) -- App Store Guideline 1.2.
--
-- Run once in the Supabase SQL Editor, after schema-reporting.sql and
-- schema-photos.sql (it replaces their report_queue / resolve_report with
-- versions that keep every existing case and add two). Safe to re-run.
--
--   1. Report a PERSON (target_type 'profile', target_id = their user id) and
--      a DIRECT MESSAGE ('dm_message'), next to the existing comment /
--      ticket_message / show_message / avatar / photo reports.
--      dm_messages ids are bigints and content_reports.target_id is a uuid, so
--      a DM report goes through report_dm(), which checks the reporter is in
--      that conversation and files target_id = md5('dm:' || id)::uuid.
--   2. The moderation queue shows both, and upholding a DM report deletes the
--      message. Upholding a profile report changes nothing by itself: a
--      moderator decides (remove their photo, delete their comments, or block
--      / delete the account from the dashboard).
--   3. An objectionable-language filter, enforced in the database so every
--      client gets it:
--        * slurs (racial, ethnic, homophobic, transphobic, ableist) are
--          REFUSED in comments, DMs, show/ticket messages, display names and
--          handles -> error 'objectionable_content';
--        * strong profanity is MASKED in messages and comments (f***), and
--          refused in display names and handles.
--      Existing rows are not touched; the triggers run on new and edited text.
-- ============================================================================

-- 1. Report types --------------------------------------------------------------
alter table public.content_reports drop constraint if exists content_reports_target_type_valid;
alter table public.content_reports add constraint content_reports_target_type_valid
  check (target_type in ('comment', 'ticket_message', 'show_message', 'avatar', 'photo', 'profile', 'dm_message'));

create or replace function public.report_dm(p_message_id bigint, p_reason text)
returns boolean
language plpgsql
security definer
set search_path = public
as $$
declare
  v_me uuid := auth.uid();
  v_ok boolean;
begin
  if v_me is null then
    raise exception 'sign_in_required' using errcode = 'P0001';
  end if;
  select true into v_ok
    from public.dm_messages m
    join public.dm_threads t on t.id = m.thread_id
   where m.id = p_message_id
     and m.sender_id <> v_me
     and v_me in (t.user_a, t.user_b);
  if v_ok is not true then
    raise exception 'not_in_conversation' using errcode = 'P0001';
  end if;
  insert into public.content_reports (target_type, target_id, reporter_id, reason)
  values ('dm_message', md5('dm:' || p_message_id)::uuid, v_me, p_reason)
  on conflict do nothing;
  return true;
end;
$$;
revoke all on function public.report_dm(bigint, text) from public, anon;
grant execute on function public.report_dm(bigint, text) to authenticated;

-- 2. Moderation queue + resolve (all earlier cases kept) ----------------------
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
         end,
         case r.target_type
           when 'comment'        then (select c.user_id   from public.comments c where c.id = r.target_id)
           when 'ticket_message' then (select m.sender_id from public.ticket_messages m where m.id = r.target_id)
           when 'show_message'   then (select m.sender_id from public.show_messages m where m.id = r.target_id)
           when 'avatar'         then r.target_id
           when 'photo'          then (select ph.user_id from public.show_photos ph where ph.id = r.target_id)
           when 'profile'        then r.target_id
           when 'dm_message'     then (select m.sender_id from public.dm_messages m where md5('dm:' || m.id)::uuid = r.target_id)
         end,
         case r.target_type
           when 'comment'        then exists (select 1 from public.comments c where c.id = r.target_id)
           when 'ticket_message' then exists (select 1 from public.ticket_messages m where m.id = r.target_id)
           when 'show_message'   then exists (select 1 from public.show_messages m where m.id = r.target_id)
           when 'avatar'         then exists (select 1 from public.profiles p where p.id = r.target_id and p.avatar_url is not null)
           when 'photo'          then exists (select 1 from public.show_photos ph where ph.id = r.target_id)
           when 'profile'        then exists (select 1 from public.profiles p where p.id = r.target_id)
           when 'dm_message'     then exists (select 1 from public.dm_messages m where md5('dm:' || m.id)::uuid = r.target_id)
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
    end if;
    -- 'profile': no automatic action; the moderator acts on the person.
  end if;
end;
$function$;

-- 3. Objectionable-language filter --------------------------------------------
-- Text is normalized before the slur check: lower case, common digit/symbol
-- swaps (0->o 1->i 3->e 4->a 5->s 7->t @->a $->s !->i), and punctuation
-- inside a word dropped, so "n.1.g" style spellings are caught too.
create or replace function public.ros_ugc_norm(p text)
returns text language sql immutable as $$
  select regexp_replace(translate(lower(coalesce(p, '')), '013457@$!', 'oieastasi'), '[^a-z\s]', '', 'g')
$$;

create or replace function public.ros_ugc_has_slur(p text)
returns boolean language sql immutable as $$
  select public.ros_ugc_norm(p) ~ (
    '\m('
    || 'n+i+g+(e|a)+r+s?\M|n+i+g+g+(a|u)+(s|z|h)?\M|n+i+g+l+e+t+s?'
    || '|f+a+g+s?\M|f+a+g+g+(o|e)+t+s?|f+a+g+g+e+r+s?|f+a+g+g+y\M'
    || '|k+i+k+e+s?\M|k+y+k+e+s?\M|c+h+i+n+k+s?\M|g+o+o+k+s?\M|s+p+i+c+k?s?\M|w+e+t+b+a+c+k+s?'
    || '|b+e+a+n+e+r+s?\M|r+a+g+h+e+a+d+s?|t+o+w+e+l+h+e+a+d+s?|c+o+o+n+s?\M|p+a+k+i+s?\M|j+i+g+a+b+o+o+s?'
    || '|t+r+a+n+n+(y|i+e)+s?\M|s+h+e+m+a+l+e+s?|r+e+t+a+r+d+(s|e+d)?\M'
    || ')'
  )
$$;

-- Strong profanity: masked in messages ("f***"), refused in names.
create or replace function public.ros_ugc_profanity_re()
returns text language sql immutable as $$
  select '\m(mother)?f+u+c+k+\w*|\mf\*+ck\w*|\mbull?shit\w*|\mshit(s|ty|ter|head|heads|show)?\M|\mc+u+n+t+s?\M|\mbitch(es|y)?\M|\massholes?\M|\mcocksuckers?\M|\mwhores?\M|\msluts?\M'
$$;

create or replace function public.ros_ugc_mask(p text)
returns text language plpgsql immutable as $$
declare
  m text[];
  v text := p;
begin
  if p is null then return p; end if;
  for m in select regexp_matches(p, '(' || public.ros_ugc_profanity_re() || ')', 'gi') loop
    v := replace(v, m[1], left(m[1], 1) || repeat('*', greatest(length(m[1]) - 1, 1)));
  end loop;
  return v;
end;
$$;

-- Messages and comments: refuse slurs, mask profanity. The column is named in
-- the trigger's argument so one function serves every table.
create or replace function public.ros_ugc_filter_body()
returns trigger language plpgsql as $$
declare
  col text := tg_argv[0];
  v text := to_jsonb(new) ->> col;
begin
  if v is null then return new; end if;
  if public.ros_ugc_has_slur(v) then
    raise exception 'objectionable_content' using errcode = 'P0001',
      hint = 'This contains language that isn''t allowed on Rain Or Shows (see the Terms).';
  end if;
  return jsonb_populate_record(new, jsonb_build_object(col, public.ros_ugc_mask(v)));
end;
$$;

-- Names and handles: refuse slurs and profanity outright.
create or replace function public.ros_ugc_filter_names()
returns trigger language plpgsql as $$
begin
  if public.ros_ugc_has_slur(new.display_name) or public.ros_ugc_has_slur(new.handle)
     or new.display_name ~* public.ros_ugc_profanity_re()
     or replace(coalesce(new.handle, ''), '_', ' ') ~* public.ros_ugc_profanity_re() then
    raise exception 'objectionable_content' using errcode = 'P0001',
      hint = 'That name contains language that isn''t allowed on Rain Or Shows (see the Terms).';
  end if;
  return new;
end;
$$;

do $$
declare t record;
begin
  for t in select * from (values ('comments', 'body'), ('dm_messages', 'body'),
                                 ('show_messages', 'body'), ('ticket_messages', 'body')) v(tbl, col)
  loop
    if to_regclass('public.' || t.tbl) is not null then
      execute format('drop trigger if exists ros_ugc_filter on public.%I', t.tbl);
      execute format('create trigger ros_ugc_filter before insert or update of %I on public.%I
                      for each row execute function public.ros_ugc_filter_body(%L)', t.col, t.tbl, t.col);
    end if;
  end loop;
end $$;

drop trigger if exists ros_ugc_filter_names on public.profiles;
create trigger ros_ugc_filter_names before insert or update of display_name, handle on public.profiles
  for each row execute function public.ros_ugc_filter_names();

-- Check: one row per filtered table.
select event_object_table as table_name, trigger_name
  from information_schema.triggers
 where trigger_name in ('ros_ugc_filter', 'ros_ugc_filter_names')
 group by 1, 2 order by 1;
