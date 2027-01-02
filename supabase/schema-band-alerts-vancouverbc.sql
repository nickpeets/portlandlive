-- Band alerts for Vancouver BC. Run once in the Supabase SQL Editor the day Vancouver BC goes live, after
-- schema-band-alerts-cities.sql. Safe to run again. The first day only records a baseline, so nobody gets a flood.
insert into public.band_alert_cities (base, name, file) values
  ('/vancouverbc', 'Vancouver BC', '/vancouverbc/new-acts.json')
on conflict (base) do update set name = excluded.name, file = excluded.file;
