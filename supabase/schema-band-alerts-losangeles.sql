-- Band alerts for Los Angeles. Run once in the Supabase SQL Editor the day Los Angeles goes live, after
-- schema-band-alerts-cities.sql. Safe to run again. The first day only records a baseline, so nobody gets a flood.
insert into public.band_alert_cities (base, name, file) values
  ('/losangeles', 'Los Angeles', '/losangeles/new-acts.json')
on conflict (base) do update set name = excluded.name, file = excluded.file;
