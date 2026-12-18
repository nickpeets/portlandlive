# Seattle venues: research table (phase 1, Dec 14 2026)

Nick: "expansion minded — start working on getting Seattle." Data only. The build is `build_city.py seattle`, the city file is `city_seattle.py`, the nightly job is `.github/workflows/seattle.yml`, and the output is `seattle/shows.json` + `seattle/venues.json`.

**How this was checked.** The dev sandbox can't reach venue sites, Ticketmaster or AEG, so "status" comes from news coverage found by web search on Dec 14 2026. "Platform" is marked **verified** only where a search result showed it. Everything else is a lead to confirm from the page captures. The Seattle workflow's probe step saves each room's page to `seattle/captures/` on the GitHub runner and lists the platform it finds in each one (`seattle/probe.json` → `captures.<room>.hints`). Readers get written against those copies, the same rule as Portland ("built against a saved copy of the real HTML").

**Coverage plan, cheapest first**
1. **Ticketmaster Discovery** (`tm_fetch`, latlong 47.6062,-122.3321, 25 mi). This covers every room that sells through Ticketmaster or TicketWeb, plus the arenas, theatres and amphitheatres.
2. **AEG JSON feeds** (`_aeg_rows`, the Stumptown Music Hall reader). These cover the Showbox rooms, and any other room whose site loads the `aegwebprod` blob. The probe pulls the venue IDs out of the captured pages, and the build picks them up from there.
3. **Shared readers** (`_tribe_rows`, `_sqs_json_rows`, `_spothopper_rows`, `_crowdwork_rows`, Wix, RHP, Opendate, TicketWeb) for rooms whose capture shows one of those platforms.
4. **Venue-built calendars**: one reader each, written last.

Legend:
- **TM**: covered by the Ticketmaster pull.
- **AEG**: AEG blob feed.
- **AXS**: sells on AXS. There's no public AXS API, so these come from AEG blobs where the site has one, otherwise from the venue page.
- **capture**: needs its runner capture before a reader can be written.
- ✔: confirmed.
- ?: still to confirm.

| Venue | Neighborhood | Address | Status | Tickets / calendar platform | Reader | Plan |
|---|---|---|---|---|---|---|
| The Showbox | Downtown | 1426 1st Ave | open ✔ | AXS ✔ (AEG venue) | AEG blob | covered once probe finds the venue id |
| Showbox SoDo | SoDo | 1700 1st Ave S | open ✔ | AXS ✔ (AEG venue) | AEG blob | same |
| Paramount Theatre | Downtown | 911 Pine St | open | Ticketmaster (STG) ? | TM | covered |
| The Moore Theatre | Belltown | 1932 2nd Ave | open | Ticketmaster (STG) ? | TM | covered |
| The Neptune Theatre | U District | 1303 NE 45th St | open ✔ (AXS listings show Neptune shows) | STG; seen on AXS ✔ | TM / capture | check which seller the STG feed uses |
| Climate Pledge Arena | Queen Anne | 334 1st Ave N | open ✔ | Ticketmaster ? (AXS lists Storm games) | TM | covered |
| WaMu Theater | SoDo | 800 Occidental Ave S | open | Ticketmaster ? | TM | covered |
| Benaroya Hall | Downtown | 200 University St | open ✔ | Seattle Symphony's own box office (on AXS ✔) | capture | buildable later (symphony calendar) |
| Town Hall Seattle | First Hill | 1119 8th Ave | open | own site ? | capture | many talks, few shows: filter like Portland's not-a-show gate |
| Neumos | Capitol Hill | 925 E Pike St | open ✔ | AXS ✔ (no AEG feed) | `parse_neumos` ✔ (/events, first 12) | built; the list's later pages load by script, TM covers the rest |
| Barboza | Capitol Hill | 925 E Pike St | open ✔ ("New Venue" on AXS) | AXS ✔ | AEG blob? / capture | capture decides |
| Chop Suey | Capitol Hill | 1325 E Madison St | open ✔ | AXS ✔ | AEG blob? / capture | capture decides |
| The Crocodile | Belltown | 2505 1st Ave | open ✔ (main room; new owners Jun 2026) | Squarespace site; calendar at calendar.thecrocodile.com (Webflow) ✔ | `parse_crocodile` ✔ | built: 82 shows incl. Bottlerocket Social Hall (now open downstairs), Hotel Crocodile and Croc-presented shows at other rooms |
| Madame Lou's | Belltown | (Crocodile basement) | **closed** Dec 27 2025 ✔ | n/a | n/a | becomes Bottlerocket Social Hall (2027) |
| Here-After | Belltown | (Crocodile basement) | **closed** Dec 20 2025 ✔ | n/a | n/a | same |
| Tractor Tavern | Ballard | 5213 Ballard Ave NW | open ✔ | Ticketmaster ✔ (TM venue 123019 "Tractor") | TM | covered |
| Sunset Tavern | Ballard | 5433 Ballard Ave NW | open ✔ (took ex-Madame Lou's bookings) | Tractor-presented nights on TM ✔; own nights ? | TM + capture | TM first, then the capture |
| Clock-Out Lounge | Beacon Hill | 4864 Beacon Ave S | open ✔ | ? | capture | |
| El Corazon / The Funhouse | Eastlake | 109 Eastlake Ave E | open ✔ (setlists Oct 2026; demolition planned, owner says it keeps operating) | Webflow site + Opendate ✔ | `parse_elcorazon` ✔ | built: both rooms |
| Nectar Lounge | Fremont | 412 N 36th St | open ✔ | Tixr ✔ | `parse_nectar` ✔ (calendar JSON-LD) | built: covers Hidden Hall too |
| High Dive | Fremont | 513 N 36th St | **closed** 2025 (owners moved to Hidden Hall) | n/a | n/a | |
| Hidden Hall | Fremont | 400 N 35th St | open ✔ | Tixr ✔ | `parse_nectar` ✔ | built |
| Add-a-Ball | Fremont | 315 N 36th St | open | arcade bar, occasional shows | capture | likely skip |
| Fremont Abbey | Fremont | 4272 Fremont Ave N | open | ? (arts nonprofit) | capture | |
| Sea Monster Lounge | Wallingford | 2202 N 45th St | open | free nightly funk/jazz, site calendar ? | capture | |
| Little Red Hen | Green Lake | 7115 Woodlawn Ave NE | **open** ✔ (eviction case dismissed) | hand-made monthly table, pages/cal.html + cal_next.html | `parse_littleredhen` ✔ | built: bands, bluegrass jam, showcase, open-mic jam |
| Egan's Ballard Jam House | Ballard | 1707 NW Market St | open | ? | capture | |
| Substation | Ballard | 645 NW 45th St | open | ? | capture | |
| The Royal Room | Columbia City | 5000 Rainier Ave S | open | ? | capture | |
| Columbia City Theater | Columbia City | 4916 Rainier Ave S | ? (Dec 17 2026: its domain now serves a casino spam page) | n/a | n/a | find a working calendar or ask the venue |
| Skylark Cafe | West Seattle | 3803 Delridge Way SW | open | ? | capture | |
| Central Saloon | Pioneer Square | 207 1st Ave S | open | ? | capture | |
| Comedy Underground | Pioneer Square | 109 S Washington St | **likely closed** (site's host account suspended, Dec 14 2026 capture; listings say permanently closed) | n/a | n/a | confirm with Nick before dropping; Emerald City Comedy Club is the new room (on TM) |
| Laughs Comedy Club | U District | 5220 Roosevelt Way NE | open ✔ | AXS ✔ | capture | comedy |
| Dimitriou's Jazz Alley | Belltown | 2033 6th Ave | open | own box office (calendar.jsp) ? | capture | venue-built |
| The Triple Door | Downtown | 216 Union St | open | ? | capture | |
| The Vera Project | Queen Anne | 305 Harrison St | open | ? (all-ages nonprofit) | capture | |
| Q Nightclub | Capitol Hill | 1426 Broadway | open | ? (club nights: mostly DJ) | capture | |
| Kremwerk | Downtown | 1809 Minor Ave | open | Squarespace events ✔ (/upcoming) | `_sqs_json_rows` ✔ | built: club/drag nights |
| Washington Hall | Central District | 153 14th Ave | open (rental hall, run by Historic Seattle) | no public calendar (home page and /events/ have none) | n/a | **submit form / ask the venue** |
| Belltown Yacht Club | Belltown | address to confirm | ? | ? | capture | not in the capture list yet (site URL unknown) |
| Baba Yaga | Pioneer Square | address to confirm | open ✔ (AXS listings) | AXS ✔ | TM? / capture | |
| Cafe Racer | (Capitol Hill, last) | — | **closed** ✔ (2024, after the 11th Ave move) | n/a | n/a | |
| Shingletown | — | — | **closed** (per Nick; not re-checked) | n/a | n/a | |
| Marymoor Park | Redmond | 6046 W Lake Sammamish Pkwy NE | seasonal | ? | TM | in the 25-mile radius |
| Chateau Ste. Michelle | Woodinville | 14111 NE 145th St | seasonal ✔ (AXS lists Wynonna Judd) | AXS ✔ | capture | |
| White River Amphitheatre | Auburn | 40601 Auburn Enumclaw Rd | seasonal | Ticketmaster (Live Nation) ? | TM | ~30 mi: only inside a 35-mile radius |

**Summary right now**
- **Covered by Ticketmaster** (from the first keyed run): Tractor, the STG theatres, the arenas, plus every TicketWeb room the pull turns up.
- **Covered by AEG**: The Showbox and Showbox SoDo, as soon as the probe's capture of showboxpresents.com yields their venue IDs.
- **Waiting on captures**, about 25 rooms (marked "capture" in the table). Most should land on a shared reader. The AXS-only rooms (Neumos, Barboza, Chop Suey, Hidden Hall, Laughs, Baba Yaga) are the main gap if their sites don't load an AEG blob.
- **Closed** (excluded): Madame Lou's, Here-After, Cafe Racer, Shingletown.

**Neighborhoods.** The rule is city table first, then the Seattle ZIP, then the town.
- `city_seattle.VENUES` names each known room.
- An unknown Seattle room gets its neighborhood from `ZIP_HOODS` by ZIP. Each ZIP maps to the one area most of its rooms sit in, for example 98122 Capitol Hill, 98121 Belltown, 98107 Ballard, 98103 Fremont, 98105 U District, 98134 SoDo, 98118 Columbia City, 98108 Georgetown, 98104 Pioneer Square, 98101 Downtown, 98109/98119 Queen Anne, 98115 Green Lake, and 98116/98126/98136/98106 West Seattle.
- A room outside the city is labelled with its town (Bellevue, Redmond, Woodinville, Tacoma…).

## Round 3 (Dec 17 2026)

Readers added: Central Saloon (JSON-LD), Substation (Astro EventFeed props), Dimitriou's Jazz Alley (runs -> one row a night, dark Mondays, 7:30 PM guess), The Triple Door (month grid), Skylark Cafe (Webflow list). Captures queued for: Royal Room (event_listing REST), Vera (My Calendar REST), Laughs (eventbrite_event REST), Tractor shows page, Clock-Out and Chop Suey events pages, Sunset on DICE, Sea Monster, Fremont Abbey, Triple Door's next month, Jazz Alley page 2, and rooms new to the list: Conor Byrne Pub (5140 Ballard Ave NW, co-op since May 2024), Blue Moon Tavern (712 NE 45th St), Darrell's Tavern (Shoreline), Tim's Tavern, Slim's Last Chance, Baba Yaga, The Chapel Lounge, Egan's schedule.

Festivals: no Seattle festival had a 2027 lineup out as of Dec 17 2026 (Capitol Hill Block Party 2026 announced Feb 24, Bumbershoot 2026 Mar 31). Same rule as Portland: add each when its lineup is announced. Watch list: Bumbershoot (Labor Day, Seattle Center), Capitol Hill Block Party (Aug, 21+), Northwest Folklife (Memorial Day), Timber! (Carnation), Earshot Jazz Festival (fall), Freakout Fest (Nov), Doe Bay Fest (Orcas).
