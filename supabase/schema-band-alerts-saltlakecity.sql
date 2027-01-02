-- Band alerts for Salt Lake City. Run once in the Supabase SQL Editor the day Salt Lake City goes live, after
-- schema-band-alerts-cities.sql. Safe to run again. The first day only records a baseline, so nobody gets a flood.
insert into public.band_alert_cities (base, name, file) values
  ('/saltlakecity', 'Salt Lake City', '/saltlakecity/new-acts.json')
on conflict (base) do update set name = excluded.name, file = excluded.file;
