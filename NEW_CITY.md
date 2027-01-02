# Opening a new city

Copied from what Seattle and Austin needed (Dec 31 2026). The site, app, nightly build, sorting check, feed alarm, venue
hunt, resale links and On This Day page already work for any city; this is what a city adds. Everything stays private until
the last part. Work on a branch named `<key>-private`: `main` is the live site, and the repo is public, so a branch is
unlisted, not secret.

## 1. Start it (minutes)

    python3 new_city.py start denver "Denver" CO Colorado DEN America/Denver 39.7392,-104.9903 800,801,802

Key, name, state, state name, three-letter app code, clock, downtown, and the first three digits of its ZIP codes (for
resale links). Commit and push the branch. The first build runs by itself and brings in every Ticketmaster show within 25
miles, with show pages, venue pages and paid links. `<key>/probe.json` lists the busiest rooms.
Tried for real on Denver, Dec 31 2026: 949 shows at 48 rooms, 232 Ticketmaster and 373 resale links, 77 seconds after the push.

## 2. The rooms (most of the work)

1. List the city's rooms: probe.json, the local alt-weekly, the city's own subreddits. Don't copy a rival's guide; use it
   only to learn that a room exists. Check each address on the room's own site.
2. Put each in `VENUES` (neighborhood, address, home page) and the big ones in `PICK_ROOMS`.
3. Put each room's calendar page in `CAPTURE` and push. The build saves a copy of each page.
4. `python3 new_city.py readers <key>` writes the `SOURCES` line for each room on a common system (Squarespace, Google
   Calendar, Tribe, SpotHopper, RHP, SeatEngine, Prekindle, Turntable, Bandzoogle). The rest need a reader of their own.
   A site that refuses our reader is left alone.
5. In the build log: fix names under "Vivid venues we don't carry" (`VIVID_ALIASES`) and doubled rooms (`TM_ALIASES`).
   A room stuck at exactly 10 to 12 shows usually has a Load More button or a separate calendar page.
6. `python3 sort_check.py --city <key>`: judge the odd titles. Comedy, bands and other events must be sorted right.
7. Add a saved page and a test for every new reader (test_parsers.py). Set `MIN_SHOWS` to about half a normal night.

8. `python3 same_names.py`: every room name this city shares with another (Nick, Jan 1 2027, after Austin's Paramount showed
   Portland's photo and address). Each must have its own address. Open those venue pages and look at the picture too. A
   name that really is one place goes in `ONE_ROOM` there and `VENUE_ONE_ROOM` in index.html. Every build repeats the check.

## 3. Its look

- Masthead: `python3 new_city.py lettering <key> font.ttf "#color"`. Tall, thin, a different style per city, never script
  or western. Show Nick before it goes live.
- Search pages (`/<key>/show/`, `/<key>/venue/`) share one stylesheet, `show/assets/site.css`, which only Portland's build writes. After adding the city's line to CSS in seo_pages.py run `python3 -c "import seo_pages as s; open('show/assets/site.css','w').write(s.CSS)"`, or the new city's venue pages come up in Portland's green with Portland's raindrop (Bay Area, Jan 1 2027).
- Link picture: `python3 new_city.py cards <key>`, then put the best-known rooms in og/<key>/make_cards.py and run it again.
- Raindrop scene for On This Day: copy og/austin/raindrop_scene.js, draw the city's own scene (no trademarked landmarks),
  save it as og/<key>/raindrop-bg.jpg, and add the city's colors to `TICKET` and `looks` in history/day_page.py and to
  `.hs-new[data-city=...]` in index.html. The layout stays the same for every city (Nick's standing rule).
- The moving raindrop on shows with no picture: the city's colors and scene in `CITY` in assets/live-drop.js, its color in `DROP_BG`
  in index.html, and the still drop, assets/drop-<key>.png. Without them the app keeps its plain colored stand-in.
- Stars in place of rain (Austin, Jan 1 2027; ask Nick per city): add the code to `{aus:'stars',den:'snow',bay:'fog'}` where `data-sky` is set at the top of index.html,
  give the city `--sun-page` and `--px-bg` there, a `sky:` in assets/live-drop.js, and its own line beside Austin's in CSS in seo_pages.py.
  assets/page-stars.js draws them. Denver has light snow instead (Nick's pick, Jan 1 2027): assets/page-snow.js, and `snow: 1` in live-drop.js.
  The Bay Area has fog drifting through (Nick's pick, Jan 1 2027): assets/page-fog.js, and `fog:` with its sunset in live-drop.js.
  Since Jan 2 2027 the site and app show each city's REAL weather (assets/page-sky.js draws every sky; those looks are what shows when the
  weather isn't known, and what posts and newsletters use). Give a new city its airport, with its latitude and longitude, in `PLACE` there,
  and its own sunny day in `DAY` (Seattle has sun on the water, Portland rose petals); without one it gets soft circles of light.
  Try any weather on the city's page with ?wx=sun, clouds, stars, rain, storm, hail, snow or fog.
- Swap the dot color in `.city-dot-<code>` to match.
- Photo listings (phones and member pages): the city's dark color, ticket and tape in the `html[data-px=...]` lines of index.html (and `--rp-tk` and `--rp-rain`, the ticket color on the app's Following, Board and You pages, at the top of RAIN PAGES),
  its name in the city list and `theme-color` map of `rosLook` at the top of index.html, and assets/drop-<key>.png (og/<key>/drop.png,
  248 px wide), used when a show has no picture. The same colors go in `CSS`, `PX` and `theme-color` in seo_pages.py (the search pages). Without them the city gets Portland's green.
- The whole site and app wear the city's color (Nick, Dec 31 2026: the best-known university's color; Seattle purple, Austin burnt orange). Add the code to
  the color script and an `html[data-city="<code>"]` line at the top of index.html, a tinted `water_bg-<key>.png`, a line in `CSS` and `THEME` in seo_pages.py,
  and the bar color in <key>/index.html. Never write a fixed green or orange in new CSS: use --forest, --water-dd, --rust and the rest. If the color is close to
  orange, change --rust too, so ticket buttons still stand out (Austin's are teal). Show Nick pictures first.

## 4. Check it

    python3 new_city.py check <key>

says what is ready and what is missing. Then try it by hand on the website and in the app view (`/?app=1`): tap a show,
reload, share link, Back, a venue page, a past show, the big ticket button, the resale link.

**Every room's pictures** (Nick, Jan 1 2027, after Los Angeles opened with no pictures at Flappers: "check each and every
one of these venues"). Run the **Poster audit** workflow with `["<key>"]`. It opens the site of every room that has shows
without a picture and writes og/poster-audit/<key>.json: has it, pictures we miss, no match found, site says no, could not open.
`check` fails until every room with a gap has been looked at and no room with 5 or more shows is blank while its site has pictures.
Fix a miss in the room's reader, or with `CARD_PAGES` or `BROWSER_ROOMS` in posters.py. A room whose robots.txt says no is left
alone: tell Nick, and ask the room.

**The walk-through** (Nick, Dec 31 2026, after Portland's ticket giveaway turned up on Seattle: "these are the kind of
things that need to get worked out when we're opening a new city"). `check` ends with it and `open` refuses without it:

    node city_walk.js <key> /tmp/walk        the files here, with a picture of every screen
    node city_walk.js <key> /tmp/walk --live after it opens

It opens every section, menu, popup and page on the website and in the app and lists anything that names another city,
its rooms or its festivals, and any button that opens on nothing. Then look at the pictures yourself, and check by hand:

- The home page has no giveaway banner, and `/<key>/#/giveaway` lands on the giveaway's own city.
- The orange bar at the top: this city's rooms and news only. The welcome to new members is shared by every city.
- Liner Notes and Latest photos are hidden until this city has its own.
- Signed in: the bookmark menu, messages, and the emails and alerts (band alerts name the right city and link to it).

## 5. Socials first

Nick, Dec 31 2026: "don't open a city unless the socials are set up." Prepare the Facebook Page and Instagram kit (name,
handle, bio, picture, cover, first posts); Nick creates the accounts and approves the posts. Say **live music
and comedy** in the cover, both bios and the first post (Nick, Dec 31 2026: Austin's cover "doesn't say anything about
comedy"). Leave the website link and the app line off until the city is open. Bio wording: "Live music & comedy in
<City>, every night / <room> to <room>, N+ rooms / GO SEE LIVE MUSIC!" The website link goes on the
accounts, and the first post goes out, only once the city is live.

**New installs open on their own city** (Nick, Jan 1 2027: "it should already be on Denver"). The phone's clock picks it near the top of
index.html ('America/Denver':'den'): add the city there if it is the only one in its time zone; if a second city opens in a zone, take
that line out and those phones get the one question, "Where do you go to shows?". A launch post never says "tap PDX".

## 5b. The launch campaign, planned before the city opens

Nick, Dec 31 2026: "whenever we open up a new city ... we need to schedule a marketing campaign full of social posts and
liking prominent people in the city or organizations in the city that are music or comedy related, and really make a push
to have a presence." Every city gets one, and Nick approves it as one batch.

1. Copy og/campaign/austin.js to og/campaign/<key>.js and write eight posts over two weeks, noon city time, at least half
   with comedy: Now in <City>, comedy, the app, one post only that city could have, What room are we missing?, weekend
   picks on both Thursdays, and one more local theme (comedy open mics, jazz, neighborhoods).
   `node og/campaign/cards.js og/campaign/<key>.js <folder>` draws them and names any that run too long.
   The large drop: `node og/<key>/raindrop_scene.js big.png big`, saved as og/<key>/raindrop-big.jpg.
2. List about 24 local Instagram accounts: rooms, comedy clubs, radio, press, promoters, bands and comics, some of them
   well known. Open each one first: right place, still posting. A room's own site links to its account; don't guess.
3. Post only once the city is live. Date a post that names rooms or neighborhoods on a day when they all have a show
   (Seattle's neighborhood post was first set for a Tuesday when four of its five had none). Recheck each show, room count and app step the day before, and tap the link after.
4. Follow three a day, by hand, from the day after the first post, and like two show posts from each. The city's Facebook
   Page likes the same names' Pages. Stop for two days at any warning. No bulk tools, comments, messages, ads or boosts.
5. Day 15: count followers, visits and rooms people suggested, and keep what worked.

## 6. Open it (only after Nick says yes)

1. `python3 new_city.py open <key>` on the branch: search engines, footer, app links, sitemap line.
2. Just before the merge, add the city to the Thursday email (the newsletter_city_add line in section 7). A new member
   starts on the city they joined from, already ticked, only if that city has its row; without it they land on Portland's.
   Nobody who is already a member is added (Nick, Jan 1 2027). Then squash-merge the branch into main (the saved pages
   would bloat its history).
3. Run supabase/schema-band-alerts-<key>.sql in Supabase.
4. Run the city's listings job once, then repeat the hand check on the real site.
5. On This Day: the first stories in history/<key>.json (rules: history/MEDIA.md), then a daily task like Seattle's (section 7).
6. Put the city's address on both accounts, check it opens, then start the launch campaign (5b).
7. Later: closed rooms to find (`GHOSTS_<CODE>` in index.html).

## 7. What every open city runs (Nick, Dec 31 2026: "we should have the same operating structure in any city")

Set all of this up as part of opening. Don't ask Nick city by city whether to have it, but show him the first posts.

| What | How often | How a new city gets it |
|---|---|---|
| Listings build | nightly | `.github/workflows/<key>.yml`, made by `new_city.py start` |
| Feed health, repair, stale-site alarm | daily | by itself (cities.py finds the city) |
| New-venue hunt | Tue and Fri, one city a run | by itself |
| Band, comedy and event sorting check | daily | by itself |
| Corrections and new-show emails | every 2 hours, 8 AM to 10 PM | by itself: TITLE_RENAMES and DROP_SHOWS in build_shows.py work in every city; a show added by hand goes in `<key>/hand_shows.json`; then run that city's workflow |
| On This Day, Facebook and Instagram | daily | its own daily task, copied from Seattle's or Austin's. Facebook gets the raindrop card as a picture with no web address (see "Facebook's 8 links a month" below) |
| TONIGHT post, Facebook and Instagram, with tags | daily | `TONIGHT_ROOMS` in city_<key>.py: the build writes `<key>/tonight/posts.json` and both pictures (`<date>.jpg` for Facebook, `<date>-ig.jpg` for Instagram; attach them, the same look on both). They need og/<key>/drop.png (the raindrop alone) and og/<key>/tonight-bg.jpg (the background without it). A daily task posts them; add the city to it. Check with `python3 postcheck.py --tonight --city <key>` |
| Thursday newsletter | weekly | a line in LOOKS (newsletter.py), a header picture, its moving version (`node og/newsletter/make_moving.js <city>`, after a line for the city there; without it the letter uses the still one), a line in NL_BOX (index.html), then one line of SQL: `select public.newsletter_city_add('den', 'Denver', '/denver', 'denver', 5);` (supabase/schema-newsletter-topics.sql; re-run schema-newsletter-signup-city.sql last after any newsletter schema: new cities share Austin's Resend list, each with its own Topic; free, no limit on letters, 1,000 people over all cities. Nick won't pay $40 a month, Jan 1 2027) |
| Band alerts | as shows are added | the SQL in section 6 |
| Board, ticker news, resale links | always | by itself |
| Tonight map (app, Swipe) | nightly | by itself: the build writes `<key>/venue_geo.json`. The log's "Map:" line names rooms with no spot: give them an address in VENUES, or a spot in VENUE_SPOTS |
| Festival pages | when one is announced | `<key>/festivals.json`, same fields as Portland's. Dates and names from the festival's own site only |
| Further Out | nightly | the city's own suburbs and nearby spots, never another big city (Nick, Dec 31 2026: San Antonio and Houston are "major metropolises", "Tacoma and Everett are suburbs"); none needed if nothing fits, as in Austin. `FAR_AREAS` (those towns) and `FAR_ROOMS` in city_<key>.py; `FAR_NEAR` for small rooms 20 miles or more out that are already read; `FAR_MAIN` for big stages that stay on the main page. The log's "rooms we don't carry" is the list to pick from |
| Launch campaign | once | section 5b |

### Facebook's 8 links a month

Facebook lets a new Page post 8 links a month (seen Jan 1 2027 on Austin, Seattle and the Bay Area; Portland's Page shows no
limit). Any web address counts, even a plain rainorshows.com/<key>, and so do the app store links. Posts, reels and comments
all count, and a scheduled post uses its link up on the day it is scheduled. It starts over on the 1st. Instagram is not limited.
Never buy more without Nick's yes. To see what is left: type a link in the city's composer, read "N links remaining", discard.

- Daily posts (On This Day, TONIGHT) carry a picture and no web address. The address is printed on the picture (Nick, Jan 1 2027).
- Launch month: at most 6 of the eight launch posts carry an address: Now in <City>, the app, comedy, the local theme and the
  two weekend picks. The app post's two store links sit in one post. That leaves 2.
- Every other month: 4 for the weekend picks (one a week), 2 for a giveaway, 2 kept back for news or a correction.

Portland only for now: Liner Notes (they're Tim's). A ticket giveaway runs in one city at a
time (`GIVEAWAY_CITY` in index.html).

TONIGHT differs in one way: Portland's posts go out through Supabase; other cities' are scheduled in Business Suite.
