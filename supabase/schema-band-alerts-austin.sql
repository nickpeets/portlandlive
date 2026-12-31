-- Band alerts for Austin (Dec 30 2026). Run once in the Supabase SQL Editor the day Austin goes live, after
-- schema-band-alerts-cities.sql. Safe to run again. The first day only records a baseline, so nobody gets a flood.
-- The daily run keeps Pacific dates: Austin's nightly build (11:20 UTC) lands on the same calendar day in both zones.
insert into public.band_alert_cities (base, name, file) values
  ('/austin', 'Austin', '/austin/new-acts.json')
on conflict (base) do update set name = excluded.name, file = excluded.file;
