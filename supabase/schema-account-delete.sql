-- ============================================================================
-- Delete my account (Dec 14 2026) -- App Store Guideline 5.1.1(v).
--
-- Run once in the Supabase SQL Editor. Safe to re-run.
--
-- What "delete" means here: the person's auth user is deleted, and with it
-- every row that belongs to them. Checked against every table in supabase/
-- (applied to a stub database, Dec 14 2026): each foreign key that points at
-- auth.users is ON DELETE CASCADE (their rows go) or ON DELETE SET NULL (rows
-- that belong to the site keep existing without their name on them: a
-- moderator's show edit, a submission they sent, a report they reviewed).
-- So deleting the auth user takes, with no list to keep in step:
--   profiles (name, handle, photo link, settings), follows (both directions)
--   and follow requests, hearts (user_favorites), going (show_attendees),
--   stubs, comments, comment likes and mentions, photos/videos (show_photos)
--   and photo likes, DM threads + messages + read marks, show threads +
--   messages, ticket posts / threads / messages, blocks (both directions),
--   reports they filed, notification state, push tokens and queued pushes,
--   band alerts and prefs, eggs, ghost visits, PYMK prefs, sign-up ref.
-- The auth.users delete also fires ros_resend_contact_sync (schema-miracle-
-- alerts.sql), which queues their email's removal from the Resend contacts.
--
-- Files: their photos, videos and avatar in Storage. The app removes them
-- through the Storage API first (each person may delete their own folder);
-- this function also tries a direct delete, inside its own exception block,
-- because Supabase may refuse direct deletes on storage.objects. Either way the
-- account deletion itself never fails on a file.
--
-- A submission's contact email (show_submissions.submitter_email) is cleared
-- too: the row stays (it is the venue's show), the person's address does not.
-- ============================================================================

create or replace function public.delete_my_account()
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
  v_uid uuid := auth.uid();
  v_files integer := 0;
begin
  if v_uid is null then
    raise exception 'sign_in_required' using errcode = 'P0001';
  end if;

  -- Their contact address on shows they sent in (the row itself stays).
  update public.show_submissions set submitter_email = '' where submitter_id = v_uid;

  -- Files under their id: photos/<uid>/..., videos/<uid>/..., avatars/<uid>.<ext>
  begin
    delete from storage.objects
     where (bucket_id in ('photos', 'videos') and (storage.foldername(name))[1] = v_uid::text)
        or (bucket_id = 'avatars' and (name like v_uid::text || '.%' or (storage.foldername(name))[1] = v_uid::text));
    get diagnostics v_files = row_count;
  exception when others then
    v_files := -1;   -- Storage refused a direct delete; the app already removed them via the API
  end;

  -- Everything else goes with the auth user (cascade / set null, see above).
  delete from auth.users where id = v_uid;

  return jsonb_build_object('deleted', true, 'files', v_files);
end;
$$;

revoke all on function public.delete_my_account() from public, anon;
grant execute on function public.delete_my_account() to authenticated;

-- No new Storage policies needed: "avatars delete own" (schema-avatars.sql), "photos delete own"
-- (schema-photos.sql) and "videos delete own" (schema-video.sql) already let a person remove their own files.

-- Check: the function exists and only signed-in callers may run it.
select p.proname, has_function_privilege('anon', p.oid, 'execute') as anon_can,
       has_function_privilege('authenticated', p.oid, 'execute') as signed_in_can
  from pg_proc p where p.proname = 'delete_my_account';
