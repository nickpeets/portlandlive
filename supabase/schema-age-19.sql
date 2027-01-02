-- British Columbia's bars are 19+ (Vancouver BC). Run once, when Vancouver BC opens: lets the submit form and a
-- moderator's Edit details save "19+". Nothing else changes, and running it twice is harmless.
do $$
declare c record; f record; d text;
begin
  for c in select conrelid::regclass as t, conname, pg_get_constraintdef(oid) as def from pg_constraint
            where contype = 'c' and connamespace = 'public'::regnamespace
              and pg_get_constraintdef(oid) like '%18+%' and pg_get_constraintdef(oid) not like '%19+%' loop
    execute format('alter table %s drop constraint %I', c.t, c.conname);
    execute format('alter table %s add constraint %I %s', c.t, c.conname, replace(c.def, '''18+''::text', '''18+''::text, ''19+''::text'));
  end loop;
  for f in select p.oid from pg_proc p where p.pronamespace = 'public'::regnamespace and p.prokind = 'f'
            and p.prosrc like '%''18+''%' and p.prosrc not like '%19+%' loop
    d := pg_get_functiondef(f.oid);
    d := replace(replace(d, '''18+''', '''18+'', ''19+'''), 'Age must be all-ages, 21+, or 18+.', 'Pick an age from the list.');
    execute d;
  end loop;
end $$;
