# Build Log

Project history for **portlandlive**, newest first. Append a new entry at the top of the Changelog for each change.

## Changelog

### 2027-01-02 -- Daily sorting check: diary readings are comedy, touring dance parties are out, three rooms get start times
Seven cities, 203 titles judged. **Comedy, was music:** Mortified, Stamptown, Karlous Miller, #IMOMSOHARD, Denver's Colfax Gong Show. **Back in, was hidden:**
Robert Earl Keen, JUST B, the Long Beach Symphony's pops night, Cass Clayton Band, two Club Vinyl headliners, a Tom Petty tribute. **Out:** the touring dance
parties (Gimme Gimme Disco, Earlybirds Club, Electric Feels, Heated Dance Party), line dancing, and Madrone Art Bar's drawing nights (filed as sketch comedy).
Pins: `KIND_PINS`, tests in `sorting/pins.json`. Seventeen band names read right (`VERIFIED_ACTS`).
Rancho Nicasio, HopMonk Novato and Sam First had no start time on any show. Rancho types "Music @7:30" with no pm; the other two print it on each show's own
page, read with Denver's `timed()`. Those two were written from the pages' text, not raw HTML: check their times on the first build.

### 2027-01-02 -- Claims: a phone alert, one list to answer them, venues on the same form, and good matches that verify themselves
Nick: "I want to be able to verify people like quickly, and I should get a notification on my phone whenever a verification request comes in, and then
we'll have to come up with some way to verify without me having to press buttons all day ... Same with bands on Rainer shows and venues."
Every claim sends a push to moderators' phones that opens `#/claims`: everything waiting, with Approve / Not them, and Undo on the month's yeses. Nick's
email stays as a backup. Venues use the bands' form instead of an email to corrections@, and a verified venue gets the raindrop (by city and slug).
Good matches: an email at the venue's own website (`supabase/schema-claim-sites.sql`, 265 venues picked by hand), or at a website named exactly after
the band, can verify itself once the sender presses a button in our email. OFF by default; the switch is on `#/claims`.
Run `supabase/schema-band-claims.sql`, then `supabase/schema-claim-sites.sql`, in full BEFORE the site code goes out. The live site's old call still works.

### 2027-01-01 -- Los Angeles opens
Nick: "Open today. What are we waiting on? Let's go." rainorshows.com/losangeles, website and app: 2,409 shows at 92 rooms within about 15 miles of downtown.
A pink sunset fading to night with blinking stars in place of rain. Gaps: Largo and the Peacock Theater turn our reader away or list elsewhere, the
Groundlings' page lists nothing readable, the Comedy Store's calendar stopped answering on Jan 1 (its kept shows last until Jan 9), UCB's site was down.

### 2027-01-02 -- Fans are asked about everything a band sells, not only shirts
Nick: "why is specific to shirt?" The claim form adds "Other merch". After I'm going, a fan sees one question with only what that band sells: a band with
one thing gets a plain yes or no, shirts ask a size. The band's private page counts each kind and has a button per kind; the email names them.
Nick: not "every time ... you get some lame ass pop up". Never on a heart; one pop-up per show, once ever per band, at most one a week on a phone
(`MERCH_ASK_DAYS`, localStorage `ros_merch_asked`). Otherwise only the line in Who's Going.
`show_merch_wants` has one row per kind (`item`); `merch_want_save` replaces `merch_want_set`, `merch_table_items` replaces `merch_table_shirts`.
Re-run `supabase/schema-band-claims.sql` in full BEFORE this goes out (re-running is safe; no band had merch on yet).

### 2027-01-01 -- "In a band?": a card in the app's Swipe, a note on the website's list
Nick: musicians should see the site is for them too, without fans being "bombarded with ads"; picked the Swipe card, which "should fill the area" and be
"slightly different than the no poster card". App: a paper card after the sixth show of a plain day list, grown over the round buttons. At most three different
days per phone, once a day, never after its button is pressed, never on the map, in a section or a search. In `SW.list` it is an item with `_note` and no
show behind it. Website: one note (`mountBandNote`) after the tenth show. Both lead to search, then the band page's claim form.

### 2027-01-01 -- Record stores with in-store shows: Easy Street (Seattle) and Waterloo (Austin)
Nick asked about Music Millennium; it was already listed and its 8 in-stores match its page. Looking at record stores in the other cities found
**Easy Street Records** (West Seattle; 2 free in-stores posted) and **Waterloo Records** (about 100 in-stores a year, none posted for 2027 yet).
Both readers were written from the pages' text, not raw HTML: check their counts on the first build. Verdicts: `sorting/venues.json`.
Test: `record_stores_check`.

### 2027-01-01 -- Feed health names a venue that never opened
The High Limit Room's ticket list (Afton) answered our build with a bot check (status 202) on its first build, so it showed nothing, and the health
report was silent: the safety net only knows venues that have read at least once. `unread_reports()` now names any source that would not open when its
venue has no show from anywhere else. Test: in `venue_hunt_portland_check`.

### 2027-01-01 -- Band names hidden by a weekday, a release party, or "w/Name"
Deepest Darkest's page said 0 shows though their album release is Jan 15 at the Spare Room ("Friday Night - Deepest Darkest w/ Album Release Party for
..."). The resolver took the title for a themed night. Now a weekday in front, a "w/ Album Release Party" and a bare "Release show" are set aside first, and
the Spare Room's dashless "Friday Night <band>" is read too. Running all 12,465 titles before and after turned up a bigger one: a bill typed "w/Name",
with no space, lost every opener (Tispur, Sush 28, The Vesuvians). Also: Den Tapes is a label, not a band, and a Feinstein's brunch is not a band
called "Show at 12:45 PM". Listing titles and addresses are untouched. 14 new cases in sampler/bill-cases.json.

### 2027-01-01 -- Austin: Batch, Mayfair and Little Longhorn were two hours early
Python loads scrape_venues twice: build_shows keeps a private copy, the city files use the plain import. `set_clock()` gave Austin's zone only to the
first, so readers the Austin file borrows turned UTC stamps into Pacific time. Batch, Mayfair (Squarespace) and Little Longhorn Saloon (Google Calendar)
were all two hours early; San Jac Saloon's calendar types its own zone and was right. Both copies get the zone now. Dates and show addresses do
not change. Seattle and the Bay Area are Pacific, which was already the default. Test: `city_clock_check`.

### 2027-01-01 -- Venue hunt, Portland: four rooms we were missing, and the free music at Edgefield and Grand Lodge
First run of the twice-a-week hunt. New rooms: **Rose City Book Pub** (Sabin; free music most nights, a Squarespace calendar read month by month, only
titles that read as music kept), **McMenamins Rock Creek Tavern** (Hillsboro; McMenamins location 46), **High Limit Room** (Central Eastside; all-ages
hardcore and indie, from the Afton list its own shows page embeds) and **High Water Mark** (Woodlawn; punk and metal, home page plus each night's TreeTix
page). TreeTix asks for 30 seconds between requests, so a build opens four new night pages at most and remembers the rest from shows.json: times,
prices and posters fill in over the first few builds. Edgefield and Grand Lodge had only their big summer concerts; their winery, ballroom and weekend
bands now fill dates no other source has (fill-only, like the Crystal). Also fixed: "6pm doors, 7-9pm show" read as a 9 PM show; it is 7 PM now, at every
room. The live tags inside High Water Mark's links were not seen, so its reader goes by text and the test tries three layouts. Everything else looked at,
and why it was left out, is in sorting/venues.json. Next best: Portland Comedy Theater (ComedySportz), once its Eventbrite series dates can be read.

### 2027-01-01 -- The Bay Area on the Newsletter city page, without a fourth mailing list
Nick: "Bay Area not showing on the newsletter setting", "I'm not going to pay $40" and "I don't want any throttling" (Resend's free plan has three
lists, all used; sending one by one would have been held to a daily limit). Austin's list now also holds every later city, split by Resend Topic: a letter
with a city's Topic reaches only people opted in to it. Letters are unlimited and Unsubscribe is still Resend's; the free limit is 1,000 people over all
cities. Portland and Seattle are untouched. A new city is one line of SQL. Run supabase/schema-newsletter-topics.sql BEFORE this goes out. Also: the
letter skips swear words and a club's own nightly show, knows the Bay's comedy clubs, and the (c) year in the footers keeps itself current.

### 2027-01-01 -- Website: a real top bar when you're signed in, and a better profile page
Nick asked for a better profile page, notifications and messaging at the very top. Signed in on the website (`html.tb-on`), the bar says Messages,
Notifications and you, with your picture; the panels' words are bigger; the account menu is four or five short rows with the forms behind Settings. A
profile (`.pf-page.wy`, `webProfile()`) is laid out like the app's You page: taped photo, the city's raindrop, a ticket of numbers, Going / Hearted /
Stubs / Badges, and shows as tickets. The header's height did not change, since the phone's flick depends on it. The apps see none of this.

### 2027-01-01 -- Jester Brown's July 10 date opens a show page
Nick clicked Jul 10 on the band page and nothing opened: that date was a label without a link. The show is now in archive.json with its
poster and its own page, like every other past show, and band_profiles.json no longer takes shows.

### 2027-01-01 -- Elephant Room's next December back; Donn's Depot waits for its calendar
Second pass on PR 94, after its builds. The year rule took nine real nights off Austin's Elephant Room (Nov 1 to Dec 14, 2027): its calendar types no
year but lists only what is ahead, a year out, so those dates are always the next ones (`_day(..., ahead=True)`). Donn's Depot still read January only:
on the build machine the next month was still loading when the page was read and the arrow pressed again. The browser now waits for the loading
placeholder to go (`"busy"`). The Triple Door's current month is asked for by its own address, since the bare page was still December that morning.

### fd9c6e33a2 — Last December's shows came back as next December; four rooms read past page one
**2027-01-01** (daily auto-repair, Friday). On New Year's Day, 32 nights in Portland and 3 in Austin that had just happened (New Year's Eve at LaVerne's,
Mohawk, Vulcan, all of Beach Hut's and Spare Room's December) were listed again for December 2027: those pages type no year, and "December" in January was
read as the next one. A date with no year that lands ten or more months ahead is now last year's (not McMenamins, whose list only looks ahead), and the saved copies were cleared so the
safety net can't put them back. Seattle's Little Red Hen read zero because its "this month" page was still December on the 1st; its January
address is now the fallback. Checking the "short" rooms on their own sites found three that were cut off: Austin's Cactus Cafe (its page shows ten, the
student union's list has 24, to March 26), Donn's Depot (only the current month; the browser now presses for five more) and Newberg's Wolves & People
(Eventbrite shows 12 of 14). Olsen Run's 403 moves it to the TLS tier. Checked and marked fine: Batch, Broken Spoke, Stoller Newberg; nothing posted
yet: The Cazadero, Evangeline Cafe.

### 2027-01-01 -- December isn't next December; "A x B x C" is three bands
The daily sorting check found 34 shows that had already happened listed again for December 2027 (Mohawk's "NYE: Wolf Parade", Beach Hut Deli's
and Spare Room's Decembers): those pages print no year, and on New Year's Day their old rows read as eleven months off.
`drop_last_year_rows` drops a row that is exactly a year after an archived show from the last 60 days at the same room, in every city.
McMenamins is exempt: its event pages print the year, and its Dec 2027 nights are real. Spare Room's and Kenton's readers also no longer
move a December page forward a year. Band names: Tractor Tavern writes bills as "Swindler x Buzz Brump x CHONK", which was one long name;
three or more are split now. Also "Landline 5pm", "Bootleg Ridge-No Cover", and "X ~ show name ~ ... with Y & DJ Z". Sahara Lounge's booking notes
("also asked ...", "sent text ...") stay out. Savior Complex (Funhouse Lounge) and Jack Grady are comedy; Kremwerk's T4T drag night is not music.
"Sarah Julia 2027 Tour" folds into "Sarah Julia".

### 2027-01-01 -- Jester Brown's band page, set up by hand
Nick claimed it and asked: "go ahead and set the page up for me". band_profiles.json holds what a band has published about itself (photo,
bio, members, links, videos, older shows, the verified mark), keyed by act key; `bandProfileHtml` draws it on the website's band page and
the app's. Bands without an entry look as before. A band with a video gets Watch instead of Listen, which could have found another act with
a similar name (Jester J Brown). Everything came from the band's Facebook Page and jesterbrown.com, which that Page links to.

### 2027-01-01 -- The app's tab bar wears the city's color
Nick, on Swipe: "the bottom nav could be better or a color to distinguish the two sets of buttons". The tab bar was the same cream as the
round buttons above it. It now uses the header's color (`--water-dd`: green, purple, burnt orange), with the open tab on a cream pill. Same
height, with the icons and labels centered in it. A long press on a tab or a round button no longer selects its label as text.

### 2027-01-01 -- No stray backslash in show names; Edit details in the app
Nick: "there is a \ in the show listing i cant edit". Google calendars write a comma as `\,`, and the Switchback and Wild Hare readers kept the
backslash in the show's name. They read it properly now (a check in test_parsers.py holds it), and the one listing it had reached is fixed.
The app's show page had no Edit details button: it sits in the part of the website's page that the app hides. Moderators get it there now.

### 2027-01-01 -- The website's show page: the poster first, one card to act on
Nick asked what a show page would look like "with a poster, without a poster", found the first version "a little bit too much information",
and picked this one over the old page. The whole poster (or the city's moving raindrop) hangs in the rain. Beside it, or sliding over it on
a phone, one cream card has the name, when, where and the buttons. Miracles and Who's Going come next; the bill, story and street address
are last. `showPageTop` builds it from the same parts as before. The apps keep their own show page.

### 2027-01-01 -- Search you can pick from on phones; one show per screen; room for the header's search box
Nick, four screenshots. (1) The header's search box had shrunk to a circle for signed-in members in every city: while it shows, Messages
and Notifications are icons and you are your picture; at 601-900px wide it hangs under the bar. (2) Typing on a phone refiltered the page
under the keyboard and left you at the bottom: now a list of matches covers the page (phoneMatches) and nothing behind it changes until
you pick, press Search or "See all". Also, the box sat inside scroll-padding-top, so Safari moved the page 60px on every letter: no
padding or snapping while a search box has focus. (3) One show per screen: cards are sized by lvh, the words clear Safari's open bar
(--bar), and the gap is 72 because Safari 26 shows 58px of page below lvh, behind its floating bar. (4) A tapped show is held at its top
while it fills in. Checked in real Safari on iPhone 17 and SE simulators.

### 2027-01-01 -- The flick, working in Safari; the name on two lines
Nick: "Swipe isn't working on Safari." assets/flick.js moved the page itself, and Safari cancelled the first quick flicks. It's gone;
the phone's own snapping does it again, without the two things that spoiled it before (the search row that grew the header mid-flick,
and the day headings). Tried in real Safari 26 on an iPhone simulator: a GitHub macOS job serves the repo, and a small XCUITest flicks
Safari and logs where the page rests. Use that for any change to scrolling; Chrome's phone mode hid this. On phones the name is always
Rain Or over Shows (Nick: "almost better than the one line").
Venue and band pages flick the same way; a part taller than the screen (Tomatoes' pitch) scrolls freely inside.

### 2026-12-31 -- Portland's TONIGHT picture in the new look; posters never trimmed
Nick, about Portland's Instagram post: "This is the old format". The day's redraw covered only Seattle and Austin. Portland now uses the
same picture (`city_card`) in its own green, with og/portland/drop.png and tonight-bg.jpg (drawn by og/portland/raindrop_scene.js from the
site's own raindrop). In every city a wide poster is shown whole; the old picture cut its sides off. Portland's Facebook stays a link.

### 2027-01-01 -- A show with a poster never shows the no-poster card first
Nick, swiping in the app: "sometimes you'll see the blank show poster card before the other one lands", in every city. The no-poster
picture sat under every poster, and each swipe made the card's <img> again, so the raindrop showed until the poster arrived. Now the
raindrop goes on a card only when the show has no poster or its poster fails. Each poster is one <img> that moves from card to card
already decoded, and the next seven are fetched ahead (`picImg`, `fillPics`, `warmPics`). Until a slow poster lands the card is plain
dark with the show's name, and the poster fades in. Same rule on the app's show page and the website's phone listings. Checked in
WebKit (Safari's engine, WebKitGTK) with posters slowed to 2.5 seconds, old against new.

### 2027-01-01 -- Phone listings: one flick, one show, one look
Nick, on an iPhone: "The scrolling was weird ... It should probably just be a flick up to go to the next show", and "I'm kind of
hung up on the date display and the toggle ... we've just got to prescribe how it's going to look." On the phone website a flick, hard
or soft, now moves exactly one show (assets/flick.js replaces the browser's own snapping, which skipped shows or sprang back). The
Photos / Short list switch is gone, and so are the day headings: every show says its own date, and Browse has "Go to a day" and
Heating Up. The search row under the header no longer pushes the page down as it appears. Apps and computers are unchanged.

### 2027-01-01 -- Header on one line, one button
Nick's iPhone dropped Sign in and the bookmark to a second line ("The wrap looks no good"), and "why would you need a bookmark icon
and a sign-in?" Signed out, the website header now shows only Sign in; signed in, only the menu, with a person instead of a bookmark.
Nothing is saved for signed-out visitors, so nobody loses anything; Add to home screen still has its own bar. The name keeps its size and stacks on two lines when it is tight.

### Venue pages, and one look for every kind of page

**2026-12-31** (Nick: "The Tomatoes venue page needs to have the link to the apps and all the stuff ... let's style out venue pages ... styling is considered with every page type."). A venue page opens like a band page: a wall of its next posters (or the photo a moderator set), Follow, Directions and the venue's own website, then its calendar by month, 30 shows at a time. On a computer, venue and band pages use the photo listings, and show, festival and venue-list pages share the dark page. The venue list is a tidy grid. Tomatoes brings its own top, `assets/venues/tomatoes.html`, used by the website, both apps and the search page: Watch free, the iPhone app, how a show works, comics' sign-up. Add its Google Play button there once Google approves the Android app. The pages Google visitors land on (`seo_pages.py`: venue, show, tonight, week, weekend, festival) got the same look in each city's colors, with Rain Or Shows' own app links in the footer.

**Phone website next to the app** (Nick: "I need to see what it looks like on a mobile website versus the app"). Recording every page both ways turned up five things, now fixed: Back from a show lands on the row you tapped on venue, band, festival and member pages (`pageRestore`; it used to go to the top); a venue link no longer opens the home page when sign-in finishes before the listings load (`reRenderCurrentView` waits); the app's venue page has the same picture as the website's (`venueWall`, `mountVenuePhoto`); a show's page on a phone has thumb-sized buttons; Tomatoes' next-show time fits on one line. Known difference: the app's venue page counts comedy at music rooms, the website's doesn't.

**Calmer listings** (Nick: "it's kind of a lot", "hard to figure out what to click on"). A photo listing is one cream card: photo, name, one plain line with date, time and venue. All of it opens the show; only the heart is separate. One button, "See the show", says so (Nick: "which one do you click on to get into the show page?"), and on phones a photo in the short list opens the show too.

**One show at a time** (Nick: "why does it work so well on the apps?"; picked it over the cards after scrolling both on a private copy of the site). On a phone each listing fills the screen like the app's Swipe card: poster, name, one line, and a tap opens the show. One flick up lands on the next show. Computers keep the cards on venue, band and member pages. The short list switch stays. The giveaway, photos and people strips sit below the sixth show.

**Went out together with PR 58:** gold promoted shows (/promoted.json, empty until one is sold), the FAQ on the About page (its promoter answer is on the website only) and the photo listings. It now rains behind the whole website (assets/page-rain.js), not in the apps. The ticket shape, the pills, Listen and Who's in left the listing; Listen joined the show page's buttons. The gold spot and the Google pages (`pic()`) match.

### 2026-12-31 -- The living raindrop
Nick: "Is it possible to put some movement in those moments?" In the app, a show with no picture now gets its city's raindrop,
moving (assets/live-drop.js): rain splashing off the drop, bats in Austin, swifts in Portland, the ferry in Seattle. The show page
drops the big printed name on those, since the name is right under it. The website's photo listings pick it up too. Only what is
on screen is drawn, and phones set to less motion get a still one.

### 2026-12-31 -- Seattle: Conor Byrne, Slim's, Black Lodge and Blue Moon
Nick tapped "Add all four rooms". Conor Byrne's calendar page (JSON), Slim's VenuePilot list, Black Lodge from The Vera
Project's list, and Blue Moon's public Google Calendar (crafts, karaoke, bingo and DJ nights dropped).

### 2026-12-31 -- Seattle: Sea Monster's first read forgotten
Its first read took every weekly night through 2030 (403 rows). The trimmed read (93) then looked like a broken page and
the safety net added the rest back. That one room's entry was cleared from seattle/last_good.json.

### "Did you make it?" is one clear pop-up

**2026-12-31** (Nick, after signing back in on the app: the question about hearted shows "was a little unclear ... needs to be
cleaned up as either a pop-up or something. It didn't work right."). Cause: your page drew the question, then emptied itself,
so only a late second copy survived, under "Delete account", with its heading and "Didn't make it" in cream on cream. The bell
asked once per show, only about shows marked going, and could ask before your stubs had loaded. Now one pop-up asks about one
show at a time, says whether you hearted it or said you were going, and takes I was there / Didn't make it / Ask me later. The
app opens it by itself once per show (last 21 days); the bell has one row for it, and your page has a card at the top (app
and website). "Didn't make it" takes back the heart and the going mark, as before.

### Seattle and Austin: the tonight map, festival pages and Further Out

- Dec 31 2026, later: Austin's page and post backgrounds went from burnt orange to deep brown (#4a2c1a), with orange kept for the header, tickets and accents (Nick: "That's a lot of burnt orange"). Check new city colors on a full-width desktop, not only a phone.
**2026-12-31 (city colors).** Nick picked, from mockups, each city's best-known university color: Seattle purple with gold, Austin burnt orange with teal buttons, Portland stays green. Until now every city's site and app were green. html[data-city] at the top of index.html sets the colors by address (or by the app's chosen city); fixed greens and oranges in the CSS became variables, so Portland is unchanged. Also redrawn: seo_pages site.css, mastheads, TONIGHT and On This Day art, link previews, newsletter colors and headers, campaign pictures.

**2026-12-31** (Nick: "we should have the same operating structure in any city."). Each city's build finds its rooms' spots
for the map, reads the towns an hour out from Ticketmaster (only rooms named in city_<key>.py) and builds festival pages from
`<key>/festivals.json`. Austin opens with Free Week, Jan 7-9: every room and night, read off the district's own posters.
Tacoma Comedy Club and San Antonio's comedy club are left out. The "new venues" line now knows each city's faraway rooms.

### TONIGHT picks, hand-added shows and fixes for every city

**2026-12-31** (Nick: "we should have the same operating structure in any city."). Seattle's and Austin's builds now pick each night's TONIGHT show the way Portland's does and draw its Instagram picture in a new look (Nick: "revisit the design"): the city's rainy background and raindrop, the band's photo as a taped print, and the room, day and time on a ticket. Files: `<city>/tonight/posts.json`, rooms from `TONIGHT_ROOMS` in city_<city>.py. Nothing posts by itself; Supabase still reads only Portland's file. `postcheck.py --tonight --city <city>` checks them. DROP_SHOWS now works in every city, and a show added by hand goes in `<city>/hand_shows.json`. The picks also skip jam nights and drop "(18+)", "(2 nights!)" and "w/ Support TBA" from names, Portland included. NEW_CITY.md section 7 lists everything an open city runs.
### A calmer footer

**2026-12-31** (Nick: "that footer is busy.. you could cut out the CITIES: and just put the city names"). Same links, about half the words, no capitals or labels. Tonight, This week, This weekend and Venues now show in every city and open that city's pages (they were Portland only). "Submit a show" is "Send in a show".

### The Thursday newsletter without an account

**2026-12-31** (Nick picked a box in the show list over a popup, saw the mockup, said build it). After the third show on the website, in all three cities, signed-out visitors can type an email address; a link is mailed and nothing else is sent until it's tapped. Then the address joins that city's Resend list, so it gets the Thursday letter and the free-ticket emails, and Resend's Unsubscribe works as for members. Not in the apps, not for members, gone once used. Limits: 3 link emails a day per address, 10 an hour per connection, 40 a day in all (Resend's free plan sends 100, sign-in emails included). Someone who later makes an account keeps their cities. Privacy page updated. Run supabase/schema-newsletter-signup.sql BEFORE this goes out. New city: a line in NL_BOX (index.html).
### 2026-12-31 -- Portland: Montavilla Station, The Old Church, Tomorrow Theater comedy
Montavilla Station's site hangs up on plain requests; "may_be_empty" hid that and two months of bands were missing. It
is read with a browser's handshake now, and a "may be empty" page that would not open is named in the health report.
The Old Church had 2 shows because CitySpark dropped it; its own Tockify calendar has about 30. Tomorrow Theater's
reader threw comedy away.

### 2026-12-31 -- Seattle and Austin: rooms we only half read
Nick: "redouble your efforts on Portland and Seattle to make sure you're catching everything. We want total coverage."
Every listed room was compared with its own list. Tractor Tavern had 15 of 82 nights (Ticketmaster only), The Rabbit Box
6 of 29, Sunset Tavern, Sea Monster Lounge, The Vera Project and Add-a-Ball none. New readers for those six and
Clock-Out Lounge (city_seattle.py "Round 4"). VenuePilot is a source option ("venuepilot": account number).
Austin: Paramount and State theatres' ticket page refuses automatic readers, so austin/paramount.json is read in Chrome
(paramount_read.js), like Mothership; refresh both when 3+ days old. State Theatre is a new room row, same company.
Bat City Comedy's site is down (certificate error in every browser), Hole in the Wall blocks us.
Black Lodge's nights are on Vera's list; they join once "Black Lodge" is in VENUES (needs Nick's yes).

### Eventbrite organizer pages are scrolled to the end

**2026-12-31**. Fallout's page now loads 12 more each time the bottom is reached (no "Show more" button), so the reader stopped at 36 of 47 and missed shows into February (Jenny Zigrino, Madd House). It now scrolls until the list is done, Portland's Ponderosa included. Not read: the later dates of a repeating show, which are only in Eventbrite's checkout calendar, and its robots.txt bars that page. Each entry gives its next date, and Fallout's own page has the next 24 nights.

### Austin: Fallout's list came back with holes; skipped nights are held

**2026-12-31**. Fallout Theater's Eventbrite page says 47 shows, but one build read 36 and the next 22, so seven shows on sale (The Blade, Midnight Church and others) left the feed with no warning. The show-more list is now read a second time when it falls short of the page's own total (Portland's Ponderosa too), the log says how many of how many, and a source marked "patchy" (Fallout, The Green Room) keeps a skipped night 3 days after it was last read. The seven are put back.

### Austin's comedy: Comedy Mothership and nine more rooms (private)

**2026-12-31** (Nick: "With Austin, the comedy listings are huge. Make sure the Mothership is up there. Make sure Kill Tony is up there. Everything."). New: Comedy Mothership, Sunset Strip, East Austin Comedy, ColdTowne, Fallout, Esther's Follies, ComedySportz, The Green Room, Gnar Bar, Don't Tell Comedy. Comedy open mics now stay in at every Austin comedy room, as in Portland. Mothership's site turns automatic readers away, so its list is read in Chrome (mothership_read.js) and kept in austin/mothership.json; the health report asks for a new read once it is four days old. Kill Tony tapes there on Mondays; a taping shows as "Kill Tony" once the club lists it, and none is guessed. The Hideout moved to 5555 N Lamar. Refuse our reader: Bat City Comedy, Paramount. Closed or gone: Rozco's; Moontower is off until 2028. Reading a source from a file and a page's own browser settings are new in build_city.py.
### Small Ridgefield, Newberg and Estacada rooms move to Further Out

**2026-12-31** (Nick: "If it's the big amphitheater in Ridgefield, it's got to be on the main page. But like smaller venues are in the further out section."). Ridgefield Craft Brewing, Old Liberty Theater, Stoller Wine Bar Newberg, Wolves & People Bar, Chehalem Valley Brewing, Chehalem Cultural Center and The Cazadero join OUT_OF_TOWN_VENUES; Cascades Amphitheater and ilani stay on the main page.

### Tim's "Today in Portland Live Music History" stories move into On This Day

**2026-12-31** (Nick: "Tim has done a bunch of this day in Portland live music history. So we want to incorporate those and style them appropriately into the other section, and then just leave liner notes as a section where Tim can do essays or whatever"). A desk story titled "Today in <city> Live Music History: ..." now lives in On This Day, under "From our writers", drawn as the ticket, taped photo, cassette and handwritten setlist, with its byline. 13 stories today, 12 by Tim. Nothing in the database changed: srHistParts in index.html reads the text as typed, so edits at the desk still show, new ones land there by themselves, and every address and comment stays. Liner Notes keeps everything else. The rule is srIsHist (index.html), is_history_story (build_shows.py) and _is_history (newsletter.py). The apps still show On This Day only on the website, but a link straight to one of these stories opens in them.

### TONIGHT posts: a ticketed show wins a tie

**2026-12-31.** When Deezer knew neither band, the pick went to whichever name came first in the alphabet (Bobby Short Shorts over the Mike Dillon Band on Jan 6). A show selling tickets now edges out one that isn't, and "The X" matches "X" in the fan lookup.

### Seattle's comedy clubs read their own calendars

**2026-12-31** (Portland had 758 comedy shows, Seattle 69, mostly theater tours: no club had a reader, and Ticketmaster sells only a few Emerald City nights). New readers: Emerald City Comedy Club (SeatEngine), Laughs Comedy Club (its Eventbrite list), Unexpected Productions (Tribe, the next 180 days). Open mics, classes and shows in other bars stay out; Laughs' doors times are never shown as show times, so some of its nights have no time. Comedy Underground's site is suspended and clubcomedyseattle.com is a parked page; Jet City Improv and the two Tacoma clubs are not read. Test: seattle comedy.

### Seattle's Instagram history card gets the ticket and handwritten setlist

**2026-12-31** (Nick: "mock it", then "Yes, start tomorrow"). Same layout as Portland's new card, in Seattle's blues with the ferry raindrop. day_page.py writes history/seattle/<date>/instagram.jpg along with the ticket; the old plain card and its --instagram switch are gone. Starts with Jan 1.

### Portland's On This Day Instagram card gets its own raindrop

**2026-12-31** (Nick, on Portland's all-lettering card: "Seattle's looks a lot cooler."; on the first raindrop: "under the band name, it gets a little gobbledygooky, like texty"; then "Yes, start tomorrow"). day_page.py now also writes history/<date>/instagram.jpg for Portland: Mt. Hood, the St. Johns Bridge and firs inside a drop, the venue and date on a small ticket, and the setlist handwritten on taped paper (fewer, bigger songs; the entry's `line` when no setlist survives). New assets/PermanentMarker.ttf (Apache 2.0, the website's setlist lettering) and assets/raindrop-portland.png. Starts with Jan 1.

### Resale links outlast a dead ticket list; Portland's leads drop Seattle's rooms

**2026-12-31** (all three tries timed out on Seattle's 9:49 AM build and 520 links were gone until a rebuild). When the Vivid catalog won't come, a show keeps the resale link it had (same venue, date and title, or the room's only show that day) for up to three days, and the health report says so; leads.json records the day the list last came as vivid_checked. Portland's leads now count only Oregon and southwest Washington rooms: Seattle and Spokane rooms were crowding the 200-name list. Tests: vivid keep.

### On This Day ticket: a line from the story fills the empty cream

**2026-12-31** (Nick, on the Seattle ticket: "This looks pretty good, but there's a lot of cream space."; on six before and afters: "i like the new fuller"). ticket() in history/day_page.py now sets the band as wide as it goes in both cities, prints the entry's new `line` under it, and adds "32 YEARS AGO" and a bigger drop on the stub. The gaps are shared out evenly, so long and short names both fill the space. How to write a `line` is in history/MEDIA.md, and day_page.py stops and asks for one if a new story has none. Used from the Dec 31 stories on (Nick: "revise current one"); older pictures are left as posted.

### cd5940da — Neumos and Barboza lists asked for with Chrome's handshake

**2026-12-31** (daily auto-repair, second pass). The build on a57c252f (fd195d78) read Central Saloon in full (31 to Mar 31, was 12 to Jan 16), but both Load More lists answered the runner's plain request with 406, so Neumos stayed at its page's 12 and Barboza read 11 from its page. A 406 never reached the browser-headers retry in fetch(). Both sources are now on the TLS tier with the bare list address as a second door, and _read() retries any 406 on the other tier. Test: seattle whole lists. Proven on the next build (c422280f): Neumos 71 to Sep 21, Barboza 51 to Jun 18, all with poster, time, age and ticket link; six shows kept their old address; none lost; Seattle 1,125 -> 1,254. Egan's added ten February nights by itself.

### c2b3d821 — Seattle: Neumos, Barboza and Central Saloon read their whole calendars

**2026-12-31** (daily auto-repair, Thursday, every city). Seattle health named two rooms "short", and both were real misses. **Neumos:** /events shows 12 nights and a Load More button; the button's address (/events/events_ajax/0, per_page 200) gives the whole list at once, 71 nights to Sep 21 (we held 12 of its own plus 8 from Ticketmaster). **Barboza** (same owner, same site software) had no reader at all, only 2 Ticketmaster rows; its own list has 52 of its own nights to Jun 18, one of them cancelled. **Central Saloon:** the home page carries the next 12; /music-events/ has the same JSON-LD for all 32, to Mar 31. New `fallback_urls` on a city source: the old page, opened only when the main address gives nothing. Nights marked Cancelled or POSTPONED are left out (SOAK at Barboza, Jacqueline Tabor at Central), as is Neumos's night on Barboza's list and a bare "with Special Guests". City builds now run pin_renamed_slugs, Portland's guard, so a show first listed under Ticketmaster's title keeps its address. Test: seattle whole lists. Portland: no zeros. The Goodfoot's own API read in Chrome: 34 events to Feb 6, two new (Laugh Basement Feb 1, First Friday Superjam Feb 5), snapshot stamped Dec 31. Bunk Bar (6 to Apr 24) and Walters (13 listed, 8 ours, rest circus/dance) match their own calendars: STALE_OK. Dark rooms checked on their own pages and quiet: Portland Art Museum and Tomorrow Theater (films and talks), The Scout Wine Bar (last Dec 19), Midtown Beer Garden (no dates announced). Norse Hall, Winona Grange and Lyons Den not opened today (quiet rooms, checked on earlier runs). Not Monday: no spot audit (next: venues 21-25, after CORNER14).

### 68d721cd — Starday Tavern's double listings folded; sorting check

**2026-12-31** (daily sorting check). 26 new titles judged. Starday's calendar enters most recurring nights twice ("2nd Base" and "2ND BASE / THE BLAZING SUNS", both 8 PM), so 85 of its nights showed twice; WOW Hall had two shows twice because TicketWeb words the title and time differently. New `fold_double_entries()` keeps one row at those two rooms only, with its own title and address. Rising Appalachia's early show and Seattle's Aesthetic Perfection (a Ticketmaster typo) were also double (TITLE_RENAMES, which Seattle's build now applies too). Stu Hamm's solo bass tour is music again: "storytelling" in the title had hidden it, and the Dec 30 verdict was wrong. Out of the music list: NA Beverage Fest, a brewery's Vinyl Night, a music industry meetup, and the Triple Door's two burlesque festivals. Band names now read from "1967 / A / B", "... Metal Show: A / B", a quoted night name before "w/", Eric Blu & The Soul Revue, and Come On, Let's Go!

### Aurora Vineyards moves to Further Out

**2026-12-31** (Nick, with a link to its New Year's Eve show: "This should be in the further out portion"). Added to OUT_OF_TOWN_VENUES, and its shows in today's shows.json carry the flag already so it doesn't wait for the next refresh. Addresses and ids unchanged. Newberg and Ridgefield, about as far, still sit in the main list by his Sep 21 rule.

### On This Day gets photos, video, tapes and real set lists

**2026-12-31** (Nick: "if you can get posters or photos from, or streams or set lists from those things, from the on this day posts, to add a little flair, that would be great."). 32 of the 46 stories so far have something real: a photo from the night or the same tour taped to the page, a player for the video or tape, a photo of the set list, or a link to the flyer or gallery. New optional fields on an entry: `photos`, `media`, `links` (histPhoto, histMedia in index.html). Players load only on a tap. The rules for what may be shown and what may only be linked are in history/MEDIA.md, for the daily history tasks. `image` is no longer read.

### Posts only promote what is live, and On This Day is never empty

**2026-12-31** (Nick opened On This Day at 12:56 AM and got "Today's piece isn't up yet": "if we are posting something, the thing we're posting about has to be up and going. That needs to be something you check, not me."). The Dec 30 Facebook history post links to the bare /history/ page, which went blank at midnight. The page now shows the newest story until today's is in, and a story dated ahead stays hidden until its day, so the daily tasks can write tomorrow's a day early (day_page.py leaves the /history/ picture alone for a future date). New `postcheck.py` reads the live site before a post goes out: the story, show or page loads, is the right one, isn't past, and its picture loads. It refuses links to the bare /history/ page.

### The resale ticket list gets three tries, every city

**2026-12-31** (Nick was offered it after Seattle's first feed health build lost all 451 resale links to a timeout). vivid_fetch_feed() tries again after 30 and 90 seconds; Portland and every city share it. When all three fail, the list of rooms we don't carry keeps its last copy instead of going blank. Test: vivid retry.

### Every city gets Portland's feed health, and a venue hunt

**2026-12-31** (Nick: "Do we also have automated checking like we have in Portland for other cities?" and "feed health is the #1 priority in keeping this thing afloat"). Seattle had the 7-day safety net but no health report, so nothing told the daily repair task or the moderator menu about it. build_city.py now writes `health` into `<city>/shows.json` with Portland's own code (`city_tables()` swaps in the city's SHORT_HORIZON_OK / STALE_OK / SEASONAL_VENUES), keeps the pages of rooms that need a look in `<city>/health/`, audits five rooms each Monday, retries a dropped connection once, and on hand-started runs reads the pages the probe just saved (Jazz Alley hung up on the second request). New check in both cities, `ran_dry()`: a room down to 40% of its usual nights with nothing two weeks out. It is written from a real miss: the Triple Door's reader never opened the next month, so 24 January nights were missing (Los Lobos x4, Elvin Bishop); fixed, as is Little Red Hen's next month (cal_jan27.html). A month grid's last cells no longer land in the wrong month. New readers: Darrell's Tavern (21 nights) and Egan's Ballard Jam House (13). `cities.py` lists cities from the files: the sorting check, the feed canary (now every city, not just Portland) and `venue_hunt.py` all use it, so a new city joins by itself. Builds save the rooms ticket sellers know and we don't (og/leads.json, `<city>/leads.json`); venue_hunt.py turns that into leads, with verdicts in sorting/venues.json. Tests: city health, seattle dec 31, every city.

### TONIGHT posts: Jack London Revue's bands count again

**2026-12-30.** The skip word "revue" also matched the venue name, so no band at Jack London Revue could ever be picked. The venue name no longer counts. "Feat" is cut from the act name before the fan lookup. history.json's Dec 30 Instagram entry is Jerry Joseph, which is what was posted.

### TONIGHT posts: no classical, and a known band beats a big room

**2026-12-30** (Nick: "you couldn't have picked a hipper show than a classical music show for New Year's Eve to promote on socials?"). Instagram's Dec 30 pick was "New Year's Eve with Beethoven's Ninth": its title never says symphony, and the Schnitz being the biggest room was enough to win. tonight_post.py now leaves out classical programs, decade and emo theme nights, raves, Disney/Broadway and drinks fests (NOT_HIP, title or Deezer genre); ranks by room size plus the band's Deezer fans (og/tonight/fans.json, kept 30 days) instead of room size first; looks at seven more music rooms (The Get Down, Jack London Revue, LaurelThirst and others); puts sold-out shows and vague party/fest names last; drops "(8pm Doors)" from names. On a slow night Instagram tries another band in a listed room before repeating Facebook's show. The site's listings are unchanged. Real fan counts first load in the next nightly build.

### Band pages: tap the photo, and a few fan photos from their shows

**2026-12-30** (Nick: "can't click on band page photos? will we have a section for photos/videos? ... not a stockpile, but maybe a mention"). The picture up top opens whole, with its show under it when it is a show's poster. New small section, website and app: the newest 6 photos and clips fans added to that band's show pages, each naming the person and linking to the show, then a line inviting whoever was at the last show. Reads photos_for_show for the band's newest 20 past shows; no database change. Adding is still on the show page, stub required. On a shared bill a photo can be of another act, so the heading says "from their shows". Also fixed: a band page opened from a link turned into the home feed about a second later (loadBandEdits called render()).

### Mama Sam & the Jam keeps its whole name

**2026-12-30** (Nick: "this band is called Mama Sam & the Jam"; the page said "Mama Sam & the"). The name reader cuts "... Jam" as a jam night ("Ron Steen Vocal Jazz Jam"). stripTails now keeps it after "& the" / "and the" and in "Traffic Jam" (Buffalo Traffic Jam read "Buffalo Traffic"). FULL_NAMES shows one name for a band billed several ways, so the "& Friends" and "& The Jam" shows share one page at /band/mama-sam/. OLD_KEYS sends the old cut-short addresses, and follows saved under them, to the right band on the site; _ros_act_key in Supabase does not know them, so a follow saved as "Mama Sam & the" gets no new-show alert until the band is followed again. Four new bill cases. Old vs new reader over all 13,461 listed and past shows: only Mama Sam and Buffalo Traffic Jam changed.

### On This Day posts get a ticket stub picture of the day's show

**2026-12-30** (Nick on the picture under today's Facebook history post: "terrible image"; he picked the ticket stub). Every daily post linked to /history/, whose preview was the plain og-default.png. New `history/day_page.py <city> <date>` draws a 1200x630 ticket (band, openers, room, date) from the day's entry and writes a page with its own address, history/<date>/ (Seattle: history/seattle/<date>/), because Facebook keeps one picture per address. The page opens the story at #/history/<date>. Portland's newest day is also the picture on /history/ itself. The two daily history tasks run it. Checked on all 46 entries. Lettering was briefly made smaller the same day; Nick meant the app promo posts and likes big letters on the ticket, so Portland's is back as drawn. Seattle's blue ticket keeps its own smaller sizes.

### Seattle's website opened (Nick: "Yes, open it")

**2026-12-30.** Seattle is no longer hidden from search engines: LISTED = True in city_seattle.py, noindex removed from seattle/index.html and from the show and venue pages at the next Seattle build, which also writes seattle/sitemap.xml (named in robots.txt). The website footer has a "Cities: Portland, Seattle" line (hidden in the app). WEB_CITIES includes Seattle, so the app links to its website. The footer, About, alerts line, submit form, directions and empty-venue text name the city you are in; they said Portland everywhere. og/seattle/announce-ig.jpg now says 40+ more rooms (Seattle has 53 in all). Checked: test_parsers passed; Seattle, Portland and app pages opened in Chromium with no errors.

### 0b8206497 — Sorting: last act of a list kept; start times from event pages at two rooms

**2026-12-30** (daily sorting check). 15 new titles and 6 rooms judged. The band-name reader dropped the last act of a comma list ending ", and X" (Robbie Fulks, Emma's Revolution, Satán Es Real, Kanou, Male Biter): ACT_SPLIT now reads it. A verified act stands even when the rest of the title is the night's name, and two run together are two acts (The Saloon Ensemble / Kris Deelane and The Hurt); "DAY 1" is not an act. Mr. Vale's Math Class and Carrie Clark and the Lonesome Lovers added to VERIFIED_ACTS. Mississippi Pizza's "Covers Only" (open mic) and "Acoustic Song Sharing Circle" are not shows (KIND_PINS). Source: Mississippi Pizza's calendar page no longer prints times or ages (0 of 42 rows had either; none in the feeds back to September either), and Twilight's grid never had times; both now come from each event's own page (_fill_from_event_pages: 4 at a time, 90 s cap, same date only). Checked in a browser: all 47 Mississippi Pizza pages carry both; first proven by tonight's build. Left alone: Realm and Kenton Club print no time anywhere; Music Millennium's event pages do (5 PM) but sit behind a browser check. sort_check.py treats curly and straight quotes as one title, so a verdict isn't asked for twice. Test dec30 event page times; 2 pins, 7 bill cases.

### b0cb4510 — Sorting check for every city: bands, comedy, everything else

**2026-12-29** (Nick: sorting "should be sort of an ongoing thing across markets, making sure that we are refining and verifying band names, sources that we're scraping from, etc."). New `sort_check.py` sorts each city's published feed as a visitor sees it and lists only new titles that look wrong: a comedian filed as music, a film night or game filed as a concert, a real bill filed as not music, a "band" that is a staff note, a time or broken letters, one show listed twice, and rooms where many rows look odd. Verdicts are kept in `sorting/reviewed.json` (`--accept`), so a title is judged once; a title that was sorted wrong goes in `sorting/pins.json`, which `test_parsers.py` checks. First pass, 202 titles judged: comedians now comedy (Liza Treyger, Sindhu Vee, Whitney Cummings, UpDating, Welcome to Night Vale; Funhouse Lounge's improvised plays and parodies); film fests, AFC/NCAA games, dance recitals and companies, dance nights out of music; Jazz at Lincoln Center and Angus & Julia Stone back in. Act names now read on "SAXSQUATCH NIGHT ONE", "Josh Cole @ Hopworks Brewery", "Organ Recital: Susan Powell", "Vlad Holiday", "Tuesday String Band" and similar; "TBA" and "& More" are no longer acts. "Beethoven???s", "V??kingur ??lafsson" and "MendonÃ§a" are mended with the same addresses. A comic known at a club in one city is comedy in all.

### Band past shows and On This Day are website-only; the app links out

**2026-12-29** (Nick: past shows on band pages "doesn't look good on the app", and "it's cool that this day in Portland live music history is only a website feature. And we should implement those when we add Seattle and Austin ... a cool way to drive people to the website"). App only: the band page's past-show list is replaced by one button, "See N past shows on rainorshows.com"; Sections > On This Day opens the website; #/history inside the app (old links, comment alerts) is one card with the same button. New appWebUrl(): WEB_CITIES lists cities whose website is announced (Portland only now), so Seattle and any new city show no website links in the app until their code is added at launch. The Android app keeps rainorshows.com and *.rainorshows.com inside itself (capacitor.config.json allowNavigation), so on Android the link goes through nickpeets.github.io/portlandlive, which forwards to rainorshows.com in the browser. The website's history file per city is now worked out from the city name in CITIES (history/<name>.json), so a new city needs no extra line. history/portland.json: 26 entries (Nov 25 to Dec 16, Dec 26 to 29) imported from the daily task's log; its pushes were being refused, so the page had been empty since Dec 24. Checked at 390 in the app, app on Seattle, Android stub and website: no page errors.

### claim-on-website — Claiming a page is website-only; the app links to it

**2026-12-29.** Nick: "maybe the claim page as a artist or a venue should be a website only function". In the app, band and venue pages end with one small link, "Is this you? / Is this your venue? Claim it on our website", which opens that page in the phone's browser (appClaimLink, appWebUrl; Portland only until a city is in WEB_CITIES). It ends in ?claim=1, which puts the claim box at the top of the page (CLAIM_FOR). Website: venue pages now have a claim box too (they had none); claims are still an email to corrections@, no sign-in, with the address written out. Also fixed: a band or venue page that opened the app sometimes kept the website's layout, because it was drawn before the app's script ran.

### 24a755162 — Crystal fill: ballroom's own nights only

**2026-12-29** (daily auto-repair, second pass). The verify build 797829c8 took Crystal Ballroom 33 -> 85: McMenamins location 2 is the whole Crystal block, so Ringlers' Music Bingo, Drag Karaoke, Shamrock Irish nights and Dance Flashbacks came in as ballroom shows (115 cards read, 68 added), and a 10 AM history tour blocked Fruition (Jan 28) and the NYE Y2K Ball (Dec 31). Now only cards linking crystalballroompdx.com/events/ are kept (tours, record fair, bingo skipped), and only other sources' rows block a date. Simulated on today's cards: 49 kept, 19 added, Crystal 52. Test dec29 crystal fill extended (Ringlers card, tour, two fill rows one night).

### c1a13d229 — Crystal Ballroom fills its McMenamins-promoted nights

**2026-12-29** (daily auto-repair, Tuesday). Health on the 82bcbd85 build: six dark, two stale, the Goodfoot note, Lyons Den quiet. Crystal Ballroom stale (no new show since Dec 8): the feed held 33 rows (11 Monqui, the rest Ticketmaster) while Songkick and mcmenamins.com list 41. The eight missing are the room's own McMenamins bookings: NYE Bash Dec 31, Fruition Jan 28, Osmani Garcia Feb 6, Trampled by Turtles Feb 19, Mike Gordon Feb 21, The Mary Wallopers Mar 30 (checked on mcmenamins.com/events/278187: 8pm, all ages, poster), Enjambre May 16, The Hellp May 18. parse_mcmenamins now reads location 2 as fill-only (MCMENAMINS_FILL_VENUES, rows marked _fill_only); build_shows adds one only on a date with no other Crystal row after Ticketmaster has run, so Monqui/TM rows and slugs stay put. Test dec29 crystal fill. The Goodfoot: live-music list pages 1-2 match the snapshot Dec 29 - Feb 6, stamp moved to Dec 29. Left alone: Wolves & People Bar stale (3 to Feb 27, checked on earlier runs, no other source), dark Midtown Beer Garden 9 days, Norse Hall 24, Portland Art Museum, Tomorrow Theater, The Scout Wine Bar, Winona Grange (quiet rooms, may_be_empty/STALE_OK). Not Monday: no spot audit (next: venues 21-25, after CORNER14).

### c404b975 — Threshold reads February's dates and two-act slots

**2026-12-28** (daily auto-repair, third pass). The second verify build 40414466 read Ponderosa 11 -> 33 shows to Apr 3 (posters and times on all 33) through the browser's "Show more" door; the venue's calendar runs to May 14 (Kenny Feidler Apr 15, Moonshine Bandits Apr 16-17, Adam Doleac May 6, Trey Lewis May 14 still missing -- likely one press short; no third attempt today). Threshold Brewing's coverage capture (saved by that build) showed the Google Doc already held all of February: "February 6th Saturday" / "February 14th - Sunday" dates and "6:30 to 8:30" times weren't read, so Dander and Double Wide and CoWorkers sat on Jan 31. parse_threshold rewritten on the same lines: those dates and times read, timeless acts kept while the schedule continues, "Brightwood / and / Dogwood June" joined, "*R" and month headers skipped. Capture: 14 -> 19 rows to Feb 28. Fixture threshold-dec2026.html; the Sep intake doc reads the same 22 rows.

### efbbaecb — Ponderosa: a browser presses "Show more" when the show-more URL is walled

**2026-12-28** (daily auto-repair, second pass). The verify build 040567eb read Ponderosa 1 -> 11 shows to Jan 24 (posters and times on all 11; Koe Wetzel now on the venue's Jan 9) and Cascades 12 -> 5 real shows to Sep 25 (upsells gone). But the organizer page says 41 upcoming and the show-more URL gave the runner a 403 challenge (og/health capture). Second door: fetch_headless_capture (new click_times) opens the organizer page, presses "Show more" until it stops, and parse_ponderosa reads the event lists the page loads for itself -- only this organizer's events; if nothing reads, the replies are saved to og/health/ and the 12 stand. Test extended (stubbed browser reply, another organizer's event refused). Threshold's coverage capture is now on og/health/ for tomorrow's run.

### a2bab7d7 — Ponderosa reads its Eventbrite calendar; Cascades upsells aren't shows

**2026-12-28** (daily auto-repair, Monday). Health on the 98ecf1b9 build: two zeros, six dark, two stale, the Goodfoot note, Lyons Den quiet. Ponderosa Lounge & Grill (zero, day 1): the feed held 1 show (Koe Wetzel, from CitySpark, dated Jan 10; the venue says Jan 9) while jubitz.com's own event calendar lists ~40 nights Dec 30 - May 14 (Hot Country Nights x5, Friday/Saturday bands, Sunday Country Classics), every one on its Eventbrite organizer page (eventbrite.com/o/ponderosa-lounge-and-grill-18494218613). New source parse_ponderosa (tls tier) reads the embedded 12 plus the page's show-more list (/org/<id>/showmore/; untested live -- if it answers nothing readable, the 12 stand and the reply is saved to og/health/ as "Ponderosa Lounge & Grill (show more)"); karaoke, line-dance and wrestling skipped; Ponderosa left _CS_VENUES. Test dec28 repair (synthetic page in the live Eventbrite keys). Left alone: Helium Comedy Club (homepage 503, day 2, held to Jan 3 -- Ticketmaster also lists the room), Threshold Brewing stale (14 to Jan 31; monthly Google Doc, February likely not posted yet -- the doc couldn't be opened from here; the verify build saves its coverage capture), Wolves & People Bar stale (3 to Feb 27), dark Midtown Beer Garden 8 days, Norse Hall, Portland Art Museum, Tomorrow Theater, The Scout Wine Bar, Winona Grange (all may_be_empty quiet rooms). Monday spot audit, venues 16-20 (from the runner's audit captures; the web reader was refused on the venues' own pages): Bunk Bar 6 to Apr 24 -- capture matches the feed exactly; Cascades Amphitheater -- 5 real shows May 21 - Sep 25, but 5 "Premium Seating: <act>" rows and a "2027 Live Nation Lawn Pass" were filed as shows, now skipped (fixture cascades-dec2026.html), plus Ticketmaster's "2027 PREMIUM SEASON TICKETS WAITLIST" via _TM_ADDON; Chehalem Cultural Center 2 to May 2 -- matches; Chehalem Valley Brewing 0 (may_be_empty SpotHopper, no capture saved -- unverified); CORNER14 4 Music Mondays to Jan 18 -- matches. Next audit: venues 21-25, after CORNER14.

### 07974459 — Lyons Den: leftover yesterday-show reads quiet, not "empty"

**2026-12-27** (daily auto-repair, Sunday). Health on the ea02f5f2 build: one zero, one partial, five dark, one empty, one stale, the Goodfoot note. The Lyons Den "empty": the runner's capture is the normal Squarespace JSON, with one "upcoming" show dated the night before (CloudShine, Dec 26) and 30 past; the venue simply hasn't posted January. _sqs_json_rows now treats an upcoming list with nothing dated today or later as all-past, so it reads "nothing upcoming posted yet"; fixture lyonsden-stale-upcoming.json. Left alone: Helium Comedy Club 212 to Sep 25 2027 (homepage 500, day 1, held to Jan 3 -- self-heal; Ticketmaster also lists the room). Singacoustic 60 to Jun 30 (EventPrime REST list 500, day 4; Eventbrite door read 8, the other 52 held to Jan 1 -- if the site stays down past then, Singacoustic drops to its Eventbrite nights). Wolves & People Bar stale (3 to Feb 27, no other source found). Dark Norse Hall 22 days, Portland Art Museum, Tomorrow Theater, The Scout Wine Bar, Winona Grange (all may_be_empty quiet rooms). Not Monday: no spot audit (next: venues 16-20, after Brunish Theatre).

### c75fde6eb — Singacoustic reads Eventbrite when its REST list fails; Goodfoot snapshot Dec 26

**2026-12-26** (daily auto-repair, Saturday). Health on the 00d164fe build: one zero, one stale, three dark, the Goodfoot note. Singacoustic 60 to Jun 30 (day 3 of EventPrime's REST list answering 500, held to Jan 1; the web reader couldn't read singacoustic.com either -- robots.txt unreachable, so the site itself looks unwell). Its Eventbrite organizer page is now the source's fallback url: parse_singacoustic reads the embedded list alone (Chrome handshake if the plain fetch gets "listing failed"), held titles kept so slugs stay, and the comedy open mic and other site-only nights are left to the safety net's under-40% add-back. Test singacoustic-eventbrite door. The Goodfoot: its live-music list (pages 1-2) matches the Dec 23 snapshot Dec 27 - Feb 6 (nothing new, none gone; Jan 1 "no show downstairs" notice skipped); stamp moved to Dec 26. Left alone: Wolves & People Bar stale (3 to Feb 27; Vivid lists none, Eventbrite's organizer list wasn't reachable, not marked STALE_OK), dark Norse Hall 21 days, Portland Art Museum, Tomorrow Theater (all may_be_empty). Not Monday: no spot audit (next: venues 16-20, after Brunish Theatre).

### ec5359ea — Armory reads its rebuilt site; Hopworks drops "@ Hopworks" suffix

**2026-12-25** (daily auto-repair, after the second verify build f67d97c5). Hopworks went 7 to Jan 17 -> 11 to Jan 23 (walled again; the Eventbrite second door served, held titles kept), but three Eventbrite names carried "@ Hopworks Brewery" -- stripped; Hopworks added to SHORT_HORIZON_OK (both its pages end Jan 23). Ashland Armory's capture showed the site rebuilt in Astro, off Squarespace: the old ?format=json URL lands on the homepage's "Upcoming shows" list (article.listing). _armory_listings reads the 4 nights with the same titles we hold, show times, posters, All Ages, price and ticket links; fixture armory-astro-dec2026.html. Not build-verified: the repair run's two builds are spent, so this ships with tonight's nightly build. Armory is held to Dec 31 meanwhile.

### 59e7a7b3 — Hopworks adds Eventbrite-only nights; Armory reads its HTML list

**2026-12-25** (daily auto-repair, second pass). The verify build 6971eddc cleared Moda Center (stale-OK) and Vancouver Elks (quiet) off health. Hopworks read live through the windowed browser (7 to Jan 17), but its Eventbrite listed 10 to Jan 23 -- Josh Cole Jan 10, Western Supply Co. Jan 21, Heather & The Starlettes Jan 23 were never on the Popmenu page. parse_hopworks now adds Eventbrite nights on dates Popmenu has nothing for. Ashland Armory's new health line said what the runner got: a 60 KB HTML page ("Live music in Ashland, Oregon | Live at the Armory") where ?format=json used to be; parse_armory reads it as a Squarespace event list, else saves the page to og/health/ and names it. New: The Siren Theater zero day 0 (429 rate limit, held to Jan 2) -- left to self-heal.

### 7e908c11 — Hopworks second door, Elks quiet, Armory names its page, Moda stale-OK

**2026-12-25** (daily auto-repair, Friday). Health on the cca10535 build: four zeros, one empty, two stale, three dark. Hopworks Brewery 7 to Jan 17 (day 1): Cloudflare "Just a moment" on both handshakes and the windowed browser. Its Eventbrite organizer page (o/113763965071) lists the same nights and more (Josh Cole Jan 10, Western Supply Co. Jan 21, Heather & The Starlettes Jan 23), so tls_rows gains a `walled_alt` second door read only after every tier fails; parse_hopworks reads it (trivia out) and keeps held titles on matching nights so slugs stay. Vancouver Elks Lodge "empty": the browser tier read the real Tribe feed (8 lodge nights, no band night), now may_be_empty; a may_be_empty TLS source stops early only after a real empty page, walled ones still get the browser. Ashland Armory 4 to Mar 3 (day 2, no WARN, no capture): parse_armory now raises on a non-JSON page naming its title; held rows check out (TicketWeb venue 18934 lists Whitey Morgan Feb 25, Songkick Dirtwire Mar 3). Moda Center stale: the runner's rosequarter.com capture lists 17 shows, all in the feed, so STALE_OK. Left alone: Singacoustic 60 to Jun 30 (EventPrime API 500, day 1, self-heal), Walters 8 to May 21 (city site Akamai "Access Denied" on the runner, day 1; the city page itself is up and lists the same spring series), Wolves & People 3 to Feb 27 (Eventbrite page unreachable from here), dark Norse Hall, Portland Art Museum, Tomorrow Theater (may_be_empty). siteground test reads a pinned fixture. Not Monday: no spot audit (next: venues 16-20, after Brunish Theatre).

- **2026-12-24 — Ghost venues skin lift** (`34e27fcd`): each ghost room now has a drawn storefront at night (name in neon with a tube out, years on the marquee, ghost in the doorway), built by `ghostScene()` from the room's own GHOSTS entry; colour and roof sign per room in `GV_LOOK`, with a default for new rooms. New search popup, tribute page (map link, story card, ticket-stub "Who was there", shelf of found ghosts) and neon chips on the profile. Same facts and sources. Egg notice moves to the top while a ghost card is open. Checked signs for all 25 rooms at 280-1280 px, app phone/iPad, site phone/desktop.

### be19a26e — Signed-in readability audit of the app

**2026-12-24.** Nick's screenshot: "@anita" in the app's search showed a face and no name (cream on cream). The Dec 23 audit had covered signed-out pages only. This one ran 31 app screens signed in (test account and data, no real database) and signed out, plus a tap on each distinct button (145), measuring text contrast. Fixed, app only: people search names, handles and initials; "Photos & clips" heading, count and note on past shows; the big title on show pages with no poster or a failed one (now the deck's ink for that colour); notification times and headings, message handles and times, Listen window x, account settings notes, form labels, festival and venue-chip labels. Site and app: people search results no longer carry stray Unfollow / Remove follower buttons; "1 shows" is "1 show". Audits of the app must include signed-in screens.

### ea45b4b8 — Map view in the app

**2026-12-24.** Nick: "build it." A pin button beside search flips the Swipe tab between the cards and a map of the same list (day, section and search all apply; SW.idx is shared, so the show stays the same both ways). Pins by venue, crowded pins merge, pinch / + / − / "every show" zoom, show card with heart, Show page and arrows (no ticket link, per the Dec 15 rule). MapLibre 5.24.2 self-hosted in assets/maplibre (loads only when the map opens); tiles from OpenFreeMap (OSM data, no key). Spots: assets/venue_geo.json, 137 of 145 venues, US Census geocoder. **A new venue needs a line there or it gets no pin** (the count then reads "N on map"). No spot: Bernese Mountain Series, Britt Pavilion, Doug Fir Lounge, Main Street, Midtown Beer Garden, Paramount Theatre, The Cazadero, The Haven. Seattle: button hidden until its venues have spots.

### notes — Dec 24 health: four day-1 zeros held, no code change

**2026-12-24** (daily auto-repair, Thursday). Health on the 895e8447 build: nine items, no code change. Zeros (all day 1, held to Dec 31): WOW Hall 28 to May 29 -- the TLS tier now gets a Monarx "Human Verification" proof-of-work page (403, og/health/wow-hall-wowhall-org.html) and the browser timed out, though it read live on c805d57f yesterday after the TLS move. The site itself is up (the web reader lists Dec 31 Dyke NYE and Jan 1 Sober Social Club). Alternate doors if it keeps failing: AXS venue 130606 (27 events, 10 a page, matches ours) and TicketWeb wow-hall-eugene-or/11660. Realm 27 to Jun 11 (SiteGround sgcaptcha, known flapper). The Blue Diamond 255 (every tier timed out, recurring; read on 862eca94). Ashland Armory 4 to Mar 3 (may_be_empty, no capture; Songkick still lists Dirtwire Mar 3, which we hold). Vancouver Elks Lodge "empty": the runner got a "One moment, please... verifying" bot page, not a shape change. Its only Dec show (Taska Party Band, Dec 23) is past, and its Eventbrite (o/vancouver-elks-17834252967) lists only a sold-out NYE gala. Stale, left alone: Moda Center 19 to Jan 2028 (no new show since Dec 3; Ticketmaster and Songkick list the same Jan 31 - Feb 27 run and Songkick counts 16 total, so we hold all of them. rosequarter.com was unreachable from here, so not marked STALE_OK). Wolves & People Bar 3 to Feb 27 (Vivid lists none; the Eventbrite organizer page was unreachable). Dark, left alone: Norse Hall 19 days, Tomorrow Theater 8 days (both may_be_empty). Not Monday: no spot audit (next: venues 16-20, after Brunish Theatre).

### 54bdc1ea3 — WOW Hall and Wilfs move to the TLS tier

**2026-12-23** (daily auto-repair, second pass). The verify build 094a2b41 cleared Stoller (off health) and read the new Goodfoot snapshot (30 rows to Feb 6, was 29 to Feb 4), but three new day-0 zeros held to Dec 31: WOW Hall (Tribe API 403 on both UAs -- a challenge, not a timeout), Wilfs (429, also Dec 21), The Blue Diamond (every tier timed out, already TLS -- server, left alone). WOW Hall and Wilfs now use the TLS tier, as Kelly's does for the same API.

### efb93d70b — Goodfoot snapshot refreshed Dec 23; Stoller Newberg stale-OK

**2026-12-23** (daily auto-repair, Wednesday). Health on the 862eca94 build: three items. Stoller Wine Bar Newberg stale (no new show since Dec 2, 16 upcoming to Jan 30): its own Tock "Live Music" listing runs Dec 23 - Jan 30 2027 (Thu-Sat 7-9 pm), the same span we hold -- February not posted yet, added to STALE_OK. The Goodfoot on its Dec 21 snapshot (2 days old, stale after 3): re-read the site's live-music list (pages 1-2) with the web reader; every row matches the snapshot through Feb 4, plus new Patterns Fly with Mae.Sun (Feb 6, 9 PM, $15, poster) and the Jan 31 trivia; re-stamped Dec 23 (29 rows to Feb 4 before). Left alone: Norse Hall dark 18 days (may_be_empty). Not Monday: no spot audit (next: venues 16-20, after Brunish Theatre).

### af3e219d — Not-a-show gate: a team word alone is a band name

**2026-12-22** (daily auto-repair, Tuesday). Health on the 14:37 UTC build: five zeros, all day 1 and held to Dec 29 -- Arbor Beer Lodge, Laurelthirst, WOW Hall (ConnectTimeout), The Blue Diamond (every tier timed out), Realm (SiteGround 202, known flapper). All five read live again on the 17:31 build (da1a6f9b): Arbor 3 to Jan 1, Laurelthirst 94 to Mar 31, Realm 27 to Jun 11, Blue Diamond 256, WOW Hall 27 to May 29 -- a runner network blip, no code change. Found in the build log instead: "Supernatural Beavers" (Laurelthirst, Jan 21 2027, a band) was dropped as a sports listing because "beavers" is a team word. A team word now drops a row only with game context (vs/@, game/football/..., or its home: "New England Patriots", "Oregon State Beavers"); "Ducks vs Cougars" at Dublin Pub still goes. Gate test gains six cases. Left alone: Norse Hall dark 17 days (may_be_empty); The Goodfoot on its Dec 21 snapshot (1 day old). Not Monday: no spot audit (next: venues 16-20, after Brunish Theatre).

### 8f383983 — Instagram TONIGHT never misses a slow night

**2026-12-22** (Nick: "go"). Instagram features a different show than Facebook and only a known act or listed room, so Christmas week found nothing and Dec 21-24 were skipped with no alert (Facebook got its fallback Dec 16; Instagram didn't). pick() is unchanged; build() now hands Instagram the Facebook show when nothing else qualifies and that show has a picture. Two new cases in test_tonight.py.

### Seattle safety net: Jazz Alley and Neumos seeded

**2026-12-21**. The first build on 1914d0b4 got Central Saloon live again (12), but Jazz Alley (connection reset) and Neumos (406) failed that run with no saved rows yet, so the feed went 956 -> 888. Their nights from the 14:43 UTC feed (646f5f54) are now in seattle/last_good.json; rebuilt by hand.

### 1914d0b4 — Seattle gets the 7-day safety net

**2026-12-21** (Nick: "yes"). He asked about the Dec 17 "Run failed" email (1d5f497: GitHub blocked a Mapbox key in a captured page; fixed that day, key redaction). The nightly runs since are fine, but Central Saloon was missing on Dec 19 and 21: its site answered the runner with a challenge (status 202) and a city build had no safety net. `hold_missing()` in build_city.py runs Portland's `safety_net()` on the readers' rows before Ticketmaster merges; state (rows, last good day, counts) is `<city>/last_good.json`; build-log lines KEPT / EXPIRED. Seeded with Central Saloon's nights from the Dec 20 feed. Any future city gets it too. Test seattle_safety_net.

### audit — Dec 21 audit result: Barrel Room only half fixed

**2026-12-21** (daily auto-repair). Verify build of d309d5df (799970bd): Barrel Room 5 -> 9, furthest May 16 (Open Mic Night's 3rd Sundays spelled out). NOT fixed: Dueling Pianos (only Dec 26 of "9+ more", Fri/Sat Jan 8 - Apr 30) and Open Jam and Games (only Dec 22 of 2 more, ends Dec 30). The browser got 16 responses per series page (og/health/barrel-room-series-*.html) and none carries session dates: only ticket-information (prices, end of sales), organizer and tracking calls; pressing the page's ticket button loaded no date list. Next lead: travelportland.com/event/6839afcc6db9061d7eb9cbb4 lists the Dueling Piano dates one by one (Dec 26; Jan 8/9, 15/16, 22/23, 29/30; Feb 5/6, 12/13, 19/20; more to Apr 30, no times) and skips Jan 1-2, so read dates there; or find which control opens Eventbrite's date picker. Transient zeros on the two verify builds, all day 0 and held to Dec 28: Helium (read timeout twice), Realm (SiteGround 202, known flapper), The Blue Diamond (timeouts; read fine one build earlier). Next Monday: venues 16-20.

### d309d5df — Barrel Room: every date of a repeating Eventbrite event

**2026-12-21** (daily auto-repair, second pass). The verify build of aaec230f: Britt Pavilion, Wilfs and The Blue Diamond all read live again; Beach Hut Deli 2 (NYE in, "No Music" days out), Birch Street 11 (NYE row), The Goodfoot 31 (both NYE bills). It also saved Barrel Room's series pages: the event page carries only the next session and the series' end, and loads its dates itself. Travel Portland lists Dueling Pianos Fri/Sat Jan 8 - Apr 30 with Jan 1-2 off, so guessing "every Fri & Sat" would be wrong. _barrel_series_rows opens the page in the browser tier (fetch_headless_capture gains click=) and reads dates tied to the series id; Open Mic Night ("every 3rd Sunday", 4 more, ends May 16) can also be spelled out because the count matches exactly. If no dates are read, og/health/ holds what the page loaded. Test: eventbrite series. Helium Comedy Club zero on that build: one read timeout, day 0.

### aaec230f — Monday audit: missed NYE shows, Britt gets the browser tier

**2026-12-21** (daily auto-repair, Monday). Health: Britt Pavilion zero (day 2, drops Dec 27): "One moment" check on both handshakes, but britt.org/events/ lists the same 11 Pavilion nights we hold (Jun 12 - Sep 3 2027), so it is not off-season; may_be_empty had stopped tls_rows before the windowed browser, now removed. The Goodfoot and Strum PDX snapshots re-read (same listings; good through Dec 24). Spot audit, venues 11-15, from the runner's captures. Beach Hut Deli Tigard: New Year's Eve with Bootleg Ridge missed (band named below the first line) and "Xmas Eve No Music" / "Xmas Day-Closed No Music" shown; the whole blurb now decides, ticket link and photo kept. Birch Street Uptown Lounge: the undated "New Year's Eve: Robby Mayer 9-Midnight" ran into Mia Nicholson's Dec 26 title; now its own row Dec 31 9 PM (Dec 26 keeps its address by slugPin). Barrel Room: Eventbrite's organizer page gives a repeating event only its next date (Dueling Pianos "9+ more", Open Jam 2, Open Mic 4); this build saves those event pages so a reader can be written. Brunish Theatre: only Avenue Q (Portland'5 rows are one per run, as for every theatre run). Bernese Mountain Series not captured. Also: The Goodfoot's upstairs New Year's Eve DJs were filtered with the pub trivia, and two "New Year's Eve with X" bills in one room merged as one act; both fixed (_NYE_LEAD). Saved captures blank key-shaped strings. Left alone: The Blue Diamond (all tiers time out, day 2; its own calendar matches the held rows, drops Dec 27), Wilfs (429, day 1; Dec and Jan calendars match the 14 held rows), Norse Hall dark (may_be_empty). Next Monday: venues 16-20, after Brunish Theatre. Test: dec21 audit.

### d4bfb833 — Daily auto-repair: Spare Room behind SiteGround, Scout/Winona quiet

**2026-12-20** (daily auto-repair, Sunday). Health: six zeros on today's build, all day 1 (held by the safety net to Dec 27). Spare Room: SiteGround's "One moment" check met the plain fetch on dec2026/jan2027/events.htm while the web reader got the real calendar (Karaoke From Hell Thursdays) -- moved to the TLS tier (same wall the windowed browser clears for the Elks); tls_rows now passes an expected optional-URL 404 straight back, and linked month pages retry with Chrome's handshake on a challenge; test tls optional 404. The Scout Wine Bar's own calendar ends at Mark MacMinn Dec 19 (only weekly tastings after) and Winona Grange's events.ics holds only meetings through Dec 2027: both may_be_empty. Left alone: Arbor Beer Lodge and Laurelthirst (ConnectTimeout, one-off), The Blue Diamond (every tier timed out -- server unresponsive, first time since it came back), Realm (SiteGround 202, known flapper), Britt Pavilion (off-season, seasonal, challenge on both handshakes), Norse Hall dark 15 days (may_be_empty), Lyons Den quiet. Not Monday: no spot audit (next: venues 11-15 after Aurora Vineyards).

### d8c60a8f — Swipe menu reskin (app)

**2026-12-19** (Nick: the dropdown's context text was hard to read; approved mock v3, "better"). `.sw-menu` items: names in Alfa Slab One 17px, context in Bitter 500 14px #3d2b20, counts as Oswald tags, the picked row as dark text on a light tint with an orange outline and a check (Nick didn't want white text on orange). Menu min-width 260px, clamped on screen, max-height above the tab bar with its own scroll. Checked with ?app=1 at 390x844, 360x740 and 820x1180.

### 20f80b26 — Hand-added acts from a poster (Alder Street, Moon Balloon)

**2026-12-19** (Nick: "yes" to adding the poster's special guests). Grass with Class at Polaris Hall tonight: the poster bills Band of Comerados with Alder Street & Moon Balloon; Etix names only the headliner. `ACT_ADDS` in build_shows.py, keyed (venue, source title, date), writes `actsAdd` on the row; `showActs()` in index.html and sampler/app-classify.js add those names to the bill (not marked verified, unlike Ticketmaster's `actsV`). The title and /show/ link don't change, so shared links keep working. Tonight's row patched in shows.json directly. Band alerts (`ak`) still come from the title only.

### f3e80839 — Share a show sends just the link

**2026-12-19** (Nick: "share from the app different from website", with an iMessage screenshot: the preview card plus a second bubble repeating the title, venue and date). rosShareShow() no longer passes `text`; the app's Share plugin and the browser share sheet both send the show's /show/<slug>/ link alone, and the preview card shows the rest.

### notes — Daily auto-repair: Talent Club page blank, held by the net

**2026-12-19** (daily auto-repair, Saturday). Health: Talent Club zero (scraped 0 since Dec 18, 8 rows held by the safety net to Dec 26). Not a parser break: the og/health capture of talentclublive.com/live-music/ is a 669-byte page with only the head and an empty <body>, and the web reader got the same blank page today; the homepage still answers (Instagram-fed calendar: Boot Juice Dec 18-19, Bansheetree January, Garcia Project March, all already in the held rows). Looks site-side (WordPress/Elementor page rendering empty), so no code change; if it is still blank in a few days, try a WP REST or homepage fallback before Dec 26 (the sandbox and web reader could not reach /wp-json/ to check the event post type). Left alone: Norse Hall dark 14 days (may_be_empty; same as Dec 13-18); The Goodfoot on its Dec 18 snapshot (1 day old). Not Monday: no spot audit (next: venues 11-15 after Aurora Vineyards).

### 6f92e2bd — Facebook show links landed on the home feed

**2026-12-19** (Nick: "my link that i just shared on FB doesn't take me to the show page"). Reproduced in Chrome with ?fbclid on the link: the show page opened, then ~100 ms later render() pushed "/" — called from loadBandEdits() once band edits arrived, and render() routes any show page home. The show route now redraws through router() instead. Same race could hit any show link when edits load slowly; Facebook's query string just made it reliable.

### 7121bedd — No band "Grass": Grass with Class is the night's name

**2026-12-19** (Nick: "there's no band Grass"). The resolver split "Grass with Class featuring Band of Comerados" (Polaris Hall, Dec 19) into "Grass" + "Band of Comerados". A one-word-with-one-word head before "featuring" is now the night's name, so the only act is Band of Comerados. Regression check: 8,383 Portland/Seattle/archive titles, only this show changes; "NACHO PICASSO with TELEVANGEL featuring ..." still keeps all four acts (both are now bill cases). index.html loads artist-resolver.js?v=20261219a.

### 56004fe92 — Daily auto-repair: Goodfoot snapshot, test suite green again

**2026-12-18** (daily auto-repair, Friday). Health: no zero/expired/short/stale items. The Goodfoot still walled from the runner, on its Dec 16 snapshot (2 days old); thegoodfoot.com/music/ answered the web reader with the same listings Dec 18 - Feb 4 as Dec 16 (nothing new, none gone), so the two past nights were dropped and the stamp moved to Dec 18 (39 events, good through Dec 21). test_parsers.py had been stopping before ALL PASS since the cities change (64bc1319): seo_pages' write() now calls self.localize and spare_room_runon_check's bare writer object had none; the test now stubs it. Left alone: Norse Hall dark 13 days (may_be_empty; Grieg Lodge's special-events page lists only the Dec 5/12 Christmas parties, Syttende Mai May 17 and the Nov 2027 lutefisk dinner, no concerts). Not Monday: no spot audit (next: venues 11-15 after Aurora Vineyards).

### f48e4d73 — Band alerts for every city

**2026-12-17** (Nick: "same every new city"). This is the Supabase side of band alerts per city. **supabase/schema-band-alerts-cities.sql** runs once after schema-band-alerts.sql.

- `band_alert_cities` holds base, name and file. Portland is '' with /og/new-acts.json and Seattle is /seattle with /seattle/new-acts.json. A new city is one row.
- `band_alert_runs` is now keyed by (day, base). The fetch asks for every active city's file and the sweep handles each one.
- A city's first ok day only records the baseline, so Seattle's first file (where every act is new) sends nothing.
- `band_alerts.base` is new. Email links go to rainorshows.com<base>/show/<slug>/, and the one-alert subject names the city.
- `my_band_alerts` returns base. In the app, the bell switches to that city, or on the website it goes to that city's show page.
- currentCity() now detects any city base from CITIES.

### 64bc1319 — Cities get Portland's features (pages, Picks, resale links, new-acts)

**2026-12-17** (Nick, on Seattle missing Picks, band alerts and show link pages: "yes" / "same every new city"). Everything is driven by the city file. city_seattle.py now sets BASE "/seattle", REGION "WA", LISTED False and PICK_ROOMS (Climate Pledge, WaMu, Paramount, Moore, Neptune, both Showboxes, Benaroya, Crocodile, Neumos, Tractor, El Corazon, Nectar, Hidden Hall, Jazz Alley, Triple Door, Marymoor, Ste. Michelle, White River, Lumen, T-Mobile).

- **Pages:** seo_pages.Pages takes base/city/region/noindex. The page text now carries city tokens and write() localizes paths, so Portland's output is byte-for-byte the same in wording. build_city.write_pages builds <base>/show/<slug>/, <base>/venue/<slug>/, the venue index and the tonight/week/weekend hubs. On today's data that's 872 show pages and 66 venue pages, all noindex while the city is unlisted, with og:url under /seattle and the app hand-off going to /seattle/.
- **Picks:** mark_pick_candidates takes the city's rooms. The Vivid resale pass now runs in the city build, with the IMPACT_FTP_USER/PASS secrets added to seattle.yml, since a Pick needs one of our links.
- **Band alerts (data side):** stamp_acts_first_seen takes out_path, and the city build writes <city>/new-acts.json with act-level firstSeen. The slug pass is the fallback. The Supabase side comes next.
- **App:** the city path guard is generic (CITY_PATHS). In a city, show and venue addresses stay clean (/seattle/show/<slug>/), clicks stay on the in-app hash route, and band and giveaway links still use the hash.

Tested locally: opening a Seattle show sets the address to /seattle/show/<slug>/, and a Portland page still reads Portland, OR at /show/. Suites: ALL PASS.

### ced8b526 — Ghost venues for Seattle

**2026-12-17** (Nick: "also ghost rooms for seattle"). Seattle now has 11 ghost rooms (GHOSTS_SEA): OK Hotel, The Vogue (First Ave), RKCNDY, The Off Ramp (alias Graceland), Velvet Elvis, Gorilla Gardens, Re-bar, Moe's Mo'Roc'N Cafe, the original Crocodile Cafe on 2nd Ave (aliases avoid the live room's name), High Dive, and Madame Lou's & Here-After. Each fact was checked against the sources linked on its card (HistoryLink, Seattle Times, KEXP, The Stranger, Seattle Weekly, Cascade PBS, KOMO, MoPOP, KNKX, Wikipedia). Cafe Racer was left out because of the 2012 shooting. The ghost list follows the city: rainorshows.com/seattle and the app set to SEA get Seattle's, everything else keeps Portland's 14. Keeper of the Flame now means finding every ghost in your city. Tested: "ok hotel" shows the card on /seattle and nothing on Portland, and "satyricon" still works on Portland.

### 12c76092 — Raindrop is the primary logo, Mount Signal the secondary

**2026-12-17** (Nick: "incorporate the Raindrop as our official logo with the old Mount Signal logo as a secondary"). logo_raindrop.svg (and a 1024px logo_raindrop.png) is the app icon's mark: a cream disc with the Crater Lake blue drop (#1a5fb4). It now appears in the masthead, favicon-32, apple-touch-icon, icon-192 and icon-512 (manifest), and in the header logo on the TONIGHT Instagram cards (tonight_post._raindrop) and the Seattle cards. Icon links carry ?v=drop so browsers pick up the change. Mount Signal (logo_mark.svg / logo_trans.png) stays as the secondary mark: in the footer brand, as the cards' faint background, and as the add-to-home-screen bar mark. test_tonight: ALL PASS.

### 56156aeb — On This Day (Portland + Seattle live music history)

**2026-12-17** (Nick: "THIS DAY IN SEATTLE LIVE MUSIC HISTORY...get on it, add it to the app for both cities, and make a schedule for each city to troll for content in that section and post daily as well along side the daily show"). There is now one history file per city, history/portland.json and history/seattle.json. Each entry has date, mmdd, artist, title, body, sources and image, and each city's daily history task writes its file. The new route #/history (and #/history/<date>) opens on today's piece for the current city, matching by date or else by month and day, shows earlier days below, and takes comments (key history-<city>-<date>). It's reachable from the desktop "On This Day" pill, phone Browse, and the app's Sections menu, where it leaves the deck. history/import_doc.py loads the Portland log (project doc claude/history-posts.md) into portland.json. Seeded: Portland Dec 17, Queens of the Stone Age at the Roseland (12.17.07), and Seattle Dec 17, Soundgarden at Mercer Arena (12.17.96). Checked at 390 and 1280 and in the app (?app=1, Sections → On This Day): no page errors.

### c82ae7a7 — Seattle: The Royal Room; Central Saloon fixed

**2026-12-17.** The first round-3 build gave Seattle 894 shows (from 738) at 51 rooms: Substation 54, Jazz Alley 85 nights, Triple Door 11, Skylark 7. Central Saloon came back with 0 because its server dropped the runner's plain request. The probe got in with the TLS fetch, so the source now sets `tls: True`. New: The Royal Room reads WP Event Manager's list on /calendar/ (47 upcoming, poster and time on each); fixture and suite case added. Round-4 captures: Conor Byrne's Squarespace calendar by month (collection 676e3ce0982ca631ce4061ca) and Darrell's calendar page. Seen in round 3: The Chapel Lounge's domain serves a gambling spam page, Tim's Tavern sits behind a bot wall, and Blue Moon and Slim's are Wix sites.

### 4d668927 — Seattle: keys blanked in captures; /seattle link preview

**2026-12-17.** The round-3 probe run was refused by GitHub's push protection because Tim's Tavern's page carries the venue's Mapbox token (seattle/captures/timstavern.html). build_city.py now blanks key-shaped strings (Mapbox, Google, Stripe live, Slack, GitHub, AWS) before a capture is saved. rainorshows.com/seattle had no preview tags, so a shared link would have shown no picture. seattle/index.html now has og/twitter tags pointing at og/seattle/og-seattle.jpg (1200x630: NOW IN SEATTLE, five rooms, GO SEE LIVE MUSIC!). og/seattle/announce-ig.jpg is the 1080x1350 Instagram picture for the launch post, and og/seattle/make_cards.py redraws both. The page is still noindex until Nick approves the announcement.

### 7c558b56 — Seattle: five more rooms + round-3 captures

**2026-12-17** (Nick: "start promoting seattle shows to seattle audience and getting more granular on seattle venues/bands/festivals"). New readers in city_seattle.py, written against seattle/captures/: Central Saloon (JSON-LD; time/price/age from the description), Substation (the Astro EventFeed props: Eventbrite ids, local start, ticket link, poster), Dimitriou's Jazz Alley (a run becomes one row a night, dark Mondays, 7:30 PM first set as the educated guess), The Triple Door (mainstage month grid, "Closed" cells skipped), Skylark Cafe (Webflow list; its "7:00 AM" evening sets are read as PM). On the captures: 9 / 49 / 85 nights / 18 / 6. Suite: seattle_rooms3_check. The capture list gains round 3 (Royal Room, Vera, Laughs REST feeds; Tractor, Clock-Out, Chop Suey event pages; Sunset on DICE; Sea Monster; Fremont Abbey; Triple Door's next month; Jazz Alley page 2) and rooms new to the list: Conor Byrne Pub, Blue Moon Tavern, Darrell's Tavern, Tim's Tavern, Slim's Last Chance, Baba Yaga, The Chapel Lounge, Egan's schedule. plan/seattle-venues.md: High Dive closed (2025, the owners moved to Hidden Hall); Columbia City Theater's domain serves a casino spam page; no Seattle festival had a 2027 lineup out yet (watch list added). Portland untouched.

## da430e25 — Swipe back: no flash of the next show

Dec 17 2026, Nick: "when you swipe right on the app, another blip of another show comes up." Swiping right (back) flew the top card off over the NEXT show's card, then redrew to the previous show. Now, as soon as the card heads right, the previous show's card is built underneath and the forward stack is hidden; dragging back left swaps them again, and a short drag snaps back and removes it. Checked at 390 in app mode: drag right shows "Pop-Up Performance" (the previous show) underneath, lands on 1 of 35; forward swipes unchanged; no page errors.

### f24326465 — Wonder Ballroom reads the new RHP event cards

**2026-12-17** (daily auto-repair, Thursday). Health: Wonder Ballroom zero (scraped 0 on Dec 16 and 17, 29 rows held by the safety net, would drop Dec 24). The og/health capture showed real listings: wonderballroom.com moved to the RHP events theme (og:site_name even reads "Doug Fir Lounge"), 30 .rhpSingleEvent cards dated "Sat, Jan 09" under "January 2027"..."June 2027" month separators, no year in the date, so the old "Jan 9, 2027" reader found nothing. parse_wonder now reads the cards first (year from the separator, Show time, age, price, etix button, poster) and keeps the old path as fallback. Against the capture: 29 rows Jan 9 - Jun 18 2027, the same titles and dates as the held rows (slugs unchanged), 29 posters, 29 times, 28 prices, 6 ages (only those cards print one). No pager on the page; nothing posted for December. Test wonder_rhp (fixtures/wonder-rhp-dec2026.html). Left alone: Norse Hall dark 12 days (may_be_empty, as on Dec 13-16); The Goodfoot on its Dec 16 snapshot. Not Monday: no spot audit (next: venues 11-15 after Aurora Vineyards).

### c3cab234 — Swipe menu: a day choice leaves the section

**2026-12-16** (Nick, with a screenshot of "Nothing left tonight" under a Picks chip: "if I'm going away from Nick's picks and want to look at tonight… the filter should automatically go away"). In the Swipe menu, picking Tonight / Tomorrow / This weekend / Everything while in Picks, All Ages or Further Out now leaves the section, through its toggle, and shows all of that day. The empty-deck buttons do the same. Checked at 390 in app mode: Picks, then Tonight, gives picks=false, no chip, and all 24 of tonight's shows.

### 67a623e9 — Seattle preview page (unlisted)

**2026-12-16** (Nick: "can you populate rainorshows.com/seattle? only available to those who have that url"). seattle/index.html is a standalone page that reads seattle/shows.json, which the Seattle workflow writes each night. It has Tonight / This week / Everything / Comedy / Venues, search, shows grouped by day (poster, venue link, neighborhood, time, age, price, Tickets), and a venue directory where tapping a room filters to it. Music is the default and Comedy is its own section. Rows tagged "other" are hidden. Unlisted: a noindex/nofollow meta tag, no link from the site, not in the sitemap, not in robots.txt (listing it there would advertise it). There are no accounts, hearts or show pages yet. That comes with the city switch in the main app. Checked at 390, 820 and 1280 with no page errors: Tonight 6, This week 42, Everything 608, 48 venues. Portland is untouched.

### 32f45dcb — App: sections in the Swipe menu

**2026-12-16** (Nick: "show me in mocks", then "ok that's cool. it should reopen from the start default"). The Swipe pill's menu has a Sections group under Tonight / Tomorrow / This weekend / Everything: Nick's Picks, All Ages, Further Out, Festivals, each with a count (counted with the site's own filtered(), section on, no search). Picking Picks, All Ages or Further Out clicks the site's hidden section toggle, so the deck shows that section, starting on Everything; the date choices still narrow it. A chip beside the pill ("Picks x", "All Ages x", "Further Out x") leaves the section and goes back to the date you were on. Festivals hides the deck and opens the festival list; the Swipe tab now also leaves Festivals and returns to the deck. Moderators get Pin/Unpin and x Drop over the card in Nick's Picks (setPickPin). Nothing is stored: every launch opens on Tonight with no section. Checked in app mode at 390x844 and 375x812 (menu, Further Out + Weekend, leave, Picks, Festivals, back via Swipe tab; no page errors); the site at 390, 820 and 1280 shows no deck and no errors. Pin/Drop not tried signed in.

### 4b6987d76 — TONIGHT post never skips a day

Dec 16 2026. No Facebook TONIGHT post went up: the Dec 13 rule (band Facebook Page + venue Page + our picture) passed none of 38 shows, because the MusicBrainz/Wikidata band-Page lookup only finds about 1 act in 3 (it skipped Dec 14, 16 and 19). Nick: "the program is not working correctly." The picker now tries the full rule first, then venue Page + our picture, then any show with our picture; it only skips when no show has a picture we host. SKIPS_IN_POSTS is now True, so a skipped night lands in posts.json "posts" with its fb_skip reason (the live fb_tonight_tick() reads that), which also lets Instagram post those nights and stops the alert wrongly blaming the nightly build.

### da6ef8dbd — Fresh Goodfoot and Strum web-reader snapshots

**2026-12-16** (daily auto-repair, Wednesday). Health: no zero/expired/short/stale items. The Goodfoot and Strum PDX snapshots (Dec 13) reached their 3-day limit with Cloudflare still walling the runner. thegoodfoot.com/music/ answered the web reader: the same 41 listings Dec 16 - Feb 4 as Dec 13 (nothing new, none gone; trivia still skipped by the parser). strumpdx.com/shows unchanged (Dec 18 Blast-O-Matics, Jan 2 THMPR, Jan 30 Kelly Jones, Apr 10 Luke Winslow-King). Past nights dropped, stamps moved to Dec 16, good through Dec 19. Left alone: HiFi Wine Bar and Norse Hall dark 11 days (may_be_empty; JazzOregon lists nothing upcoming at Norse Hall, Bandsintown nothing dated for HiFi; the venues' own pages needed a permission nobody was there to give); Showdown Saloon page 2 hit one 504 but still read 32 rows (self-heals). Not Monday: no spot audit (next: venues 11-15 after Aurora Vineyards).

### 0ced494f — New venue: Dublin Pub (Raleigh Hills)

**2026-12-15** (Nick sent dubpubpdx.com/musicandevents). The page embeds the pub's public Google Calendar, dublinpubpdx@gmail.com, which is read through _gcal_venue. Kept: bands (Paul Lesinski, Bart & Ted Ferguson, Josh & Erin...), the Wednesday blues jam with The Fabulous Badcats, and the Thursday Irish trad session. Skipped: Taco Tuesday, burger/happy-hour specials, closures and DJ nights. Weekly regulars show 4 weeks out. 21+, 6821 SW Beaverton-Hillsdale Hwy. Test: dublinpub.ics, built from the real Dec 2026 titles.

### d271619d — App venue page: Swipe button removed

**2026-12-15** (Nick: "doesn't work, and we don't need it"). Took the Swipe button off the app's venue page. The page now has just Follow and Directions.

### 077315ad — Swipe: no ticket link

**2026-12-15** (Nick: "just put the external get tickets link on the show page, not on the swipe page"). Took the TICKETS pill off the swipe card (the round button was already gone from the row). The only ticket link is GET TICKETS on the show page, which you reach by tapping ^ on the card.

### 94552ab9 — Swipe screen: Tickets moves onto the card

**2026-12-15** (Nick: "you haven't fixed the nav bar that has the external ticket link", meaning the swipe screen). The round Tickets button is gone from the row under the swipe card, which now has Listen / Heart / I'm going / Share. A TICKETS pill (or More info / Sold out) sits on the card next to the time and price and opens the ticket site. Dragging the card and tapping the poster both ignore the pill. Checked at 375x812.

### bc6de76e — Ticker: taken Miracles drop off; site Messages get Board + Direct

**2026-12-15** (Nick, relaying Anita and his own report). (1) The ticker still advertised the Bodhi Mojo Miracle at The Goodfoot, which Anita had handed off to Auprah on Dec 8. Ticker lines are written into news.json nightly and were never re-checked. Now fetch_miracles subtracts handed-off tickets, update_news drops miracle lines with none left (only when the fetch worked), and the page skips such a line as soon as the live MIRACLES count loads. (2) The website had no way into the Board or direct messages; only the app's Messages tab did. The site's Messages panel now has Board / Direct messages / + New message links, and the Direct page on both site and app has a "New message" box (@ search, pick a person, opens the thread). Standing rule: the site gets the app's features in the site's own look.

### 430badfc — App show page: tickets in the page; Board welcome title

**2026-12-15** (Nick: "ticket link to external page from show page, not nav bar" -> move it off the bottom bar; "don't call the board Music friends"). The app's show page has a full-width GET TICKETS (or More info / Sold out) button under the date, linking out to the ticket site; the bottom bar is Listen / Heart / I'm going. The Board's pinned post is now titled "Welcome to the Board". Checked at 375x812.

### d84d2cbc — Festival: Biamp Portland Jazz Festival 2027

**2026-12-15** (Nick: "go"). Added to festivals.json: Mar 4-13 2027, PDX Jazz, poster = the 2027 lineup banner. 24 sets taken from pdxjazz.org/lineup and each artist's page, which gives the date and venue; times only where the venue's own row has them. A dry run of festival_apply tagged 22 existing feed rows and added 2 new ones (The Old Church: Christopher Brown on 3/5, and Helen Sung + Kerry Politzer on 3/9). Not included: the generic "Biamp Portland Jazz Festival Presented by PDX Jazz" row at the Schnitz on 3/5, which is left untagged beside Emmylou Harris. Add more sets as PDX Jazz announces them.

### 5e335e42 — Board works like Music Friends! on Facebook

**2026-12-15** (Nick: "make sure the community board behaves like MusicFriends group on FB ... want to make it obvious on how to use it"). Modeled on the group itself (looked at it in Nick's Chrome). Added: a pinned welcome post with how-to and house rules (open on first visit, then folded to its title); a "Write something..." box with Show / Ride / Extra tix buttons; a short first line as the post's bold title, with See more on long posts; a Like / Comment / Share row with counts above it; the last two comments under each post (board_thread for the first 12 posts with comments), View N more, and a comment box on the post itself; "Comments" wording on the post page. Front end only, no SQL. Also fixed a load race where opening straight onto #/board threw renderBoardRoute is not defined. Checked at 375x812 with mocked data.

### 858cbcff — New venue: PRAx, Corvallis (Further Out)

**2026-12-15** (Nick, from Kerstan Ruffer's email). PRAx (Patricia Valian Reser Center for the Creative Arts, Oregon State, 470 SW 15th St) added as an out-of-town venue. parse_prax reads prax.oregonstate.edu/upcoming-events filtered to Music (category 171), pages 0-5: title, date, time, event page, poster; cancelled, student-only and non-music cards skipped. On Dec 15 the Music view listed about 60 events across 3 pages, starting with Alex and Tatiana Hargreaves (Fri Dec 18, Detrick Hall). Test: fixtures/prax-upcoming.html.

### cc68a845 — Share button for shows (app + site)

**2026-12-15** (Nick: "where is the share feature on the app???"). There was no way to share a show. New rosShareShow() shares the show's clean rainorshows.com link: the Capacitor Share plugin when the app build has it, else the system share sheet, else it copies the link and says so (Android's WebView has no share sheet). Added a Share button to the swipe card row (after Tickets; gap 20 -> 14px so five fit at 375px), a share button top-right on the app show page (opposite Back), and a SHARE pill on the site's show page. Checked at 375x812 in the app layout: the row fits, and both buttons copy the right link.

### 8cd9af71 — Show everything a venue has announced (180 -> 730 days)

**2026-12-15** (Nick). Stumptown Music Hall's feed had Joe Russo's Almost Dead (Aug 13 2027) plus Hum, Nathaniel Rateliff, All Time Low, Leon Bridges, Death Cab, King Gizzard and Sienna Spiro, all scraped but hidden past the 180-day window. Nick chose "show everything" over a one-year window. HORIZON_DAYS 180 -> 730 (the same ~2-year typo cap build_shows already uses); Ticketmaster pull 180 -> 730 days; new CRAWL_DAYS 400 caps the calendar walkers that spend a request per week or month (Jack London, Laurelthirst, CitySpark). Fixture counts in test_parsers updated for the far-out rows now kept (Den, Curious, Walters, Chehalem, Helium, Kelly's, Reser); all pass.

### 483ee50f0 — Music Millennium: windowed retry on an empty read

**2026-12-15** (daily auto-repair, Tuesday). Health: Music Millennium zero (scraped 0 on the scheduled build, held by the safety net, drops Dec 22). Its run history flaps (1, 1, 10, 0 over the last four builds) and the log said "fetched OK but the parser found no events", but the web reader read musicmillennium.com/InStore normally the same morning: 10 events, Dec 15 Swervedriver through Feb 19 Black Moth Super Rainbow, same table shape. So a WAF hiccup, not a new layout; og/health/ had no page because the parser fetches for itself. Now an empty first read gets one windowed-browser retry after 10 s, and when both are empty the page is saved to og/health/ (test mm_retry_check). Left alone: HiFi Wine Bar and Norse Hall dark 10 days (may_be_empty, as on Dec 13/14); The Goodfoot and Strum PDX on their Dec 13 snapshots. Not Monday: no spot audit (next: venues 11-15 after Aurora Vineyards).

### 0b9b2eca — Android phone notifications (sender side)

**2026-12-15.** Nick: "android doesn't do phone notifications on apps????" push-send now sends Android alerts through Firebase Cloud Messaging (HTTP v1) next to Apple's, using an FCM_SERVICE_ACCOUNT secret; until that secret is set, Android rows just log "FCM_SERVICE_ACCOUNT not set" and iPhone alerts are unaffected. The app now registers its token with its real platform (android or ios) instead of always "ios". Alert-switch hints mention Android Settings on Android.

### b5639355 — Board: @mentions work

**2026-12-15.** Nick: "the @ isn't working on the message board." Typing @ in the Board's new-post box or reply box now opens the same people list as comments: handle matches first, then names, with blocked people left out. Picking someone fills in @handle, and Enter picks rather than sending while the list is open. In posts and replies, each @handle that matches a real person links to their profile, on the site and in the app. Someone mentioned gets "Mentioned you on the Board" in the bell, which opens the thread, plus a push sent by the database. Checked with the fake client, with zero page errors: the list in both boxes, blocked people left out, links rendered (unknown handles and me@x stay plain text), the bell opening the thread, and a link opening the profile. Website screenshot-diffed: unchanged outside the Board.

### 42341e82 — Board @mentions backend (supabase/schema-board-mentions.sql)

**2026-12-15.** Run after schema-board.sql. It is safe to re-run. It adds a board_mentions table, filled by an after-insert trigger on posts and replies using the same parser as comments. Limits:
- Up to 10 mentions per post or reply.
- Never stored or notified: yourself, people blocked either way, and on a reply, the post's author (they already get "replied to your post").

Each mention queues a push, "X mentioned you on the Board", linked to /#/board/<post>. The functions board_mentions_for (links) and board_mentions_mine (the bell) read the mentions back. search_profiles now leaves out blocked people (both ways), which also covers comments. Tested on local Postgres with throwaway users. Passed:
- Case-insensitive match
- Duplicates and self ignored
- Unknown handles and me@x ignored
- Push URL correct
- Post author skipped on a reply
- Blocked person skipped and dropped from the bell
- Cap of 10
- A deleted post leaves the bell
- Readable while signed out
- Account deletion cascades
- Autocomplete hides blocked people both ways
- Clean re-run

### ec305aa7 — Show kinds and band names: a labelled test set for both cities

**2026-12-14.** Nick: "keep training our tools to be able to identify band names and sort out non music and comedy, and be able to put comedy in its place accurately." There is now a hand-labelled test set. It has 593 Seattle rows covering all 44 rooms, plus 106 Portland rows. Each row records whether it is music, comedy or not a show, and which acts are on the bill. `eval_kinds.py` scores what a visitor actually gets against it: the build's gate, then the build's contentType, then the site's own classifier and band-page act list (read out of index.html, which is unchanged).

Before → after:
- **Seattle comedy:** recall 85% → 98%, precision 98%.
- **Seattle not-a-show:** recall 23% → 81%, precision 100%.
- **Seattle exact act lists:** 65% → 83%.
- **Portland comedy:** recall 92% → 100%.
- **Portland not-a-show:** recall 54% → 100%.
- **Portland exact act lists:** 69% → 87%.

What changed, shared by both builds:
- **Comedians are learned across cities.** An act either city files as comedy is comedy at any room. That moved Michelle Wolf, Will Burkart, Nish Kumar, Jason Cheny, Christina P., Nataly Aukar and Luke Kidgell out of Portland's music feed. In Seattle it moved Ray Lau, Dustin Nickerson, Alistair Ogden and Janet McNamara (the Crocodile and The Rabbit Box).
- **Ticketmaster's classification comes first.** A Film event isn't comedy, and a Music event is never sniffed into comedy.
- **Themed dance parties with no live act are "not music".** Examples: decades nights, throwback nights, raves, emo nite, NYE parties. A band named on the bill keeps the row, and so do named DJs.
- **Other things that aren't shows:** karaoke (Karaoke From Hell stays music), sound baths and book fairs.
- **Drag follows your Nov 30 pins (not music),** unless a band or a comedy word is on the bill.
- **Nothing overrides an index.html pin or a moderator's call, and no title changes.**

Band pages:
- **Openers are kept after tour names.** "Mod Sun: … Tour (w/ Public Works)" now has both acts. That fixed about 40 Portland bills.
- **Promoters are dropped,** as in "Clock-Out Lounge Presents:".
- **New bill splitters:** "plus", " / " and "followed by".
- **Known names stay whole,** for example "Clap Your Hands, Say Yeah" and "Earth, Wind & Fire".
- **"&" splits only between band-like names.** Two people's names stay one act, which keeps your sideman edits working.
- **Film concerts and School of Rock showcases get no act.**

Portland feed check: 27 rows change kind or drop and 135 rows change act lists, every one listed by `python3 eval_kinds.py --portland-diff <old checkout>`. A local Seattle rebuild (captures + Ticketmaster cache) gives 660 shows, down from 663 (three karaoke nights). Comedy goes from 66 to 73 and not-music from 0 to 40. The suite gains `show_kinds_check` with the JS bill cases, 29 pinned rows and floors on the eval numbers.

### 23a49ddc — The Board (inside Messages, site and app)

**2026-12-15.** Nick approved the Board mock. Messages now has a Board | Direct switch, in the app's Messages tab and on the website's #/messages page. Direct is the existing inbox, unchanged, and the site's header mail popup stays DMs only. #/board lists posts with filters: All, Tonight (a linked show that's today), Rides, Extra tickets, Looking for crew, Recs. #/board/<id> opens one post with its replies and a reply box at the bottom, which doesn't focus itself. The New post sheet takes text, a category (Rides, Extra tickets, Looking for crew, Recs, Chat) and an optional show, searched from the upcoming feed. A show chip opens the show page. If that show has an open Miracle, a gold line says "1 free ticket on this show's Miracles — claim it there". Each post can be hearted, replied to, reported (post or person) and blocked from its ⋯ menu, and you can delete your own. The Board starts empty with "Be the first: share a show, find a ride, find your people". Signed out, you can read it. Posting, replying and hearting ask you to sign in, and posting needs a handle. When someone replies to your post you get a bell notification (and a push), and it opens the thread. In the app, Messages opens whichever side you used last, Board by default. Checked with the fake client, with zero page errors: posting, the filters, hearts, the menu, the language filter refusing a reply, the bell opening the thread and the chip opening the show. Website screenshot-diffed: only #/messages changed (the switch).

### 6a57b844 — Board backend (supabase/schema-board.sql)

**2026-12-15.** Run after schema-ugc-safety.sql. It is safe to re-run. It adds the tables board_posts, board_replies and board_hearts, with RLS on and no direct table access. Everything goes through SECURITY DEFINER functions:
- board_list: paginated, with a category filter. Posts older than 30 days drop off the list, but their threads stay reachable.
- board_thread
- board_post: about 10 a day per person
- board_reply: about 60 a day per person. It sends a push and a bell notification to the post's author, with a link to /#/board/<id>.
- board_heart
- board_delete_own
- board_activity_mine: feeds the bell

The language filter triggers cover both bodies. Blocks hide posts and replies both ways. content_reports accepts board_post and board_reply. report_queue and resolve_report keep every earlier case, and upholding a Board report deletes the post or reply. Account deletion cascades. Tested on a local Postgres built from supabase/*.sql with two fake users. Passed: post, reply (push queued with the thread URL), heart, the Tonight, Rides and Recs filters, masking, a slur refused, a block hiding posts both ways, a report hiding the post and upholding it deleting the post, the 11th post in a day refused, deleting your own, signed-out reading (with posting refused), account deletion clearing all three tables, and a clean re-run.

### f91731cb — Seattle: room details tidied

**2026-12-14.** Bottlerocket Social Hall and Hotel Crocodile now sit at 2505 1st Ave, Belltown, the Crocodile building. Belltown Yacht Club is set to Belltown, with its address still to confirm. Ticketmaster's two spellings of the Federal Way Performing Arts and Event Center now map to one name. This leaves The Rabbit Box (2 shows) as the only Seattle room without a neighborhood, because its address isn't confirmed.

### 01363b6b — App: keyboard only when you tap

**2026-12-14.** Nick: "messages defaults to keyboard on... should show the thread and have text box at bottom?" App only. A DM thread (page or inbox panel) no longer focuses its message box on open, and neither does the Delete account sheet. The thread opens scrolled to the newest message with the composer pinned at the bottom. When you tap the box, the thread's bottom follows the keyboard (visualViewport), so the composer sits right above it and the newest message stays in view. Search still focuses when you tap the magnifier, and comments never autofocused. Checked: thread open → nothing focused, scrolled to the end, composer at the bottom; show page → nothing focused; magnifier → search focused. Website screenshot-diffed: unchanged.

### acacf730 — Seattle: casino rooms left out

**2026-12-14.** Decision for now: the casino rooms stay out of seattle/shows.json and venues.json. These are Suquamish Clearwater, Muckleshoot, and any Tulalip or Emerald Queen room. They came in through Ticketmaster's 25-mile radius: 32 shows on Dec 14. The pattern is `EXCLUDE_VENUE` in city_seattle.py.

### 45187eb3 — Seattle: The Crocodile reader

**2026-12-14.** calendar.thecrocodile.com is a Webflow list that renders each card twice, one copy hidden. The reader takes the date and time from the copy that carries the time ("Dec 15, 2026 8:00 PM") and the link from the visible copy; a TicketWeb link becomes the Tickets link. 82 shows: The Crocodile 62, Bottlerocket Social Hall 14 (the old Madame Lou's / Here-After space, open again), Hotel Crocodile, and Croc-presented shows at The Rabbit Box, Belltown Yacht Club, Washington Hall and The Showbox. Fixture + suite case.

### 7661050d — Seattle: Kremwerk and Little Red Hen readers

**2026-12-14.** New readers, each with a fixture and a suite case:
- **Kremwerk:** its Squarespace events collection at /upcoming, through the shared `_sqs_json_rows` reader (17 nights).
- **Little Red Hen:** its hand-made monthly table, this month and next. It keeps the night's band (the line before "$N cover", with its price), the Tuesday bluegrass jam (7:30 PM), the Sunday Artist Showcase and the Bodacious Open Mic Jam. It drops karaoke, DJ nights, line-dance practice, dance lessons and the Seahawks parties. 11 rows in the rest of December.

Other rooms:
- **The Crocodile:** its calendar lives at calendar.thecrocodile.com, now captured; the reader comes next.
- **Sunset Tavern:** /shows/ is behind a bot check on the runner, and the home page has no event data. It's marked "submit form / ask the venue". DICE's key is not used.

### ffec9bdb — Seattle: next captures (Crocodile, Kremwerk, Little Red Hen)

**2026-12-14.** From the captures:
- The Crocodile's home page links its room page (/the-crocodile) and Opendate.
- Kremwerk's events live in a Squarespace collection at /upcoming.
- Little Red Hen's calendar is a hand-made page (pages/cal.htm).

These are now in the probe's capture list.
- Comedy Underground: its site's host account is suspended and listings call it permanently closed, so it's marked likely closed (to confirm).
- Washington Hall: a rental hall with no public calendar, so it's marked "submit form / ask the venue".

### 2b18ba57 — Seattle: Nectar/Hidden Hall, El Corazon/Funhouse and Neumos readers

**2026-12-14.** Built against the runner's captures, with fixtures and a suite case:
- **Nectar Lounge + Hidden Hall:** read from nectarlounge.com's calendar JSON-LD, 102 shows. Its startDate is UTC doors, so the show time comes from the description ("6pm show") when it's there. Prices are from the offer, "No cover" reads as Free, and ages come from the text.
- **El Corazon + The Funhouse:** read from the Webflow /calendar, 56 shows with supports, show time and poster.
- **Neumos:** read from its /events list, the first 12. The rest of that list loads by script, and Ticketmaster covers those dates.

Sunset Tavern: DICE's widget key is not ours, so it isn't used. The probe captures Sunset's own /shows/ page instead, and if that has no event data the room is marked "submit form / ask the venue" in plan/seattle-venues.md.

### 36a79137 — Seattle: first venue reader (Town Hall)

**2026-12-14.** From the second capture run: Town Hall Seattle's Tribe feed (49 events, mostly talks) gets `parse_townhall` in city_seattle.py. It keeps music nights only. A night stays if the title or its description says performance; it's dropped if it's in the Civics/Science series or reads as a talk. Result: 11 of 49 (Duke Ellington's Sacred Music, Yamandu Costa, Larry Carlton, Global Rhythms…). Fixture + suite case. plan/seattle-venues.md now lists what the captures showed per room: AXS rooms without AEG feeds, Tixr's bot wall, Squarespace rooms without an events collection, and Sunset Tavern on DICE (its widget's partner API is not used without an OK).

### eaaf1f39 — App: no flash of the feed between tabs

**2026-12-14.** Nick: "when switching through the tabs, it sputters and briefly goes to that other screen with the gold bar." Cause: the tab handlers close the deck and send the site home before drawing the target (Following, You, a show page), so the plain feed with its Miracle banner showed for a few frames. App only: a tab tap veils the list area; any render that lands on the plain feed with the deck closed keeps it veiled (the guard then opens the deck); the target's own render (deck shown, Following, You/profile, Messages, show page, band page, search) lifts it in the same task. 2.5 s safety lift. Measured with an in-page frame sampler (elementFromPoint on the banner / day headers every animation frame) over 15 transitions — swipe↔following↔you↔messages, show page in and out, back, logo: 19 feed frames before, 0 after, no transition left veiled. Website screenshot-diffed: unchanged.

### 7747b51b — Seattle: second capture pass for the venue readers

**2026-12-14.** The first probe run (1b931a14) found each room's platform: AXS (Showbox, Neumos, Barboza — no AEG blob), TicketWeb (Chop Suey, Clock-Out, Tractor), Tixr (Nectar, High Dive, Hidden Hall, Q), Squarespace (Crocodile, Kremwerk), Tribe (Town Hall), Wix (Sea Monster), Eventbrite (Substation, Fremont Abbey). Ticketmaster: 477 / 498 / 555 events at 15 / 25 / 35 mi (the extra at 35 is mostly Tacoma and Everett), so 25 stays. This adds the structured feeds behind those pages to the probe's capture list (WordPress REST indexes, Tribe and Squarespace JSON, Tixr group pages, calendar pages, second tries for the four that failed), so the readers can be written against real copies. Pushing this file starts the Seattle workflow, which saves them to seattle/captures/.

### cdc010db — App: free tickets (Miracles) first in the swipe deck

**2026-12-14.** Nick: "if there are miracles actively on the site, maybe show those first in swipe for that day of show". App only. On Tonight / Tomorrow / This weekend, shows with an open Miracle (MIRACLES: free tickets offered, not all handed off — the same data as the site's gold banner) go first within their day, then the usual order. The order is a snapshot taken when the deck is built or the day changes; counts arriving while you swipe never reshuffle the cards (the first deck waits for the list behind the launch splash). Cards with one get a gold "🎟 Free ticket" chip over the poster (the Miracle banner's #e3b23c); tapping it opens the show page with Miracles open and scrolled to. On the show page an open Miracle turns the Miracles card gold. Website screenshot-diffed: unchanged.

### f5aa4294 — App: lightbox that zooms and closes, scroll-to-top tabs, logo goes to Swipe, envelope off the header

**2026-12-14.** Nick on his iPhone: "can't pinch, can't get out of this other than the red button"; "when you click Following, it starts mid-feed"; tapping the logo dropped into the website's list (banners, a ghost search bar, FOLLOWING lit); "get rid of [the messages icon] because that's where we'll switch cities". App only. **Lightbox**: the site's old `.lb-x`/`.lb-img` rules (absolute X at top:14px, image box capped at 90vw) were landing on the app's lightbox, which put the X in the status bar and the poster off-center; it now has its own classes: X is 44pt below the safe area, poster centered and fit to the space. Pinch (1–4x, anchored between the fingers), one-finger pan when zoomed, double-tap 1x/2.5x, swipe down at 1x to close (poster follows, backdrop fades), tap outside the poster, any route change or Esc close it. **Scroll**: every tab tap (and the tab you're on) lands at the top; a new screen starts at the top; Back restores where you were. **Logo / plain feed**: in the app the website's plain list is never the destination — any render that lands there opens the swipe deck with Swipe lit (logo, home, empty Following/You returns); Following, search, venues keep their lists. The "ghost" bar was the Latest photos / People you may know fold, drawn white-on-white for the green site; now a cream card. **Header**: the envelope is gone in the app (Messages is a tab; the right end of the header is kept for the city switch); its unread count shows on the Messages tab. Tested with CDP multi-touch (pinch, pan, double-tap, swipe-down) and the tab/back sequences; website screenshot-diffed: unchanged.

### 7424b3ab — App Store compliance: delete account, Terms, content filter, reports

**2026-12-14.** For the App Store submission (Guidelines 5.1.1(v) and 1.2), on the app and the site. **Delete account**: Account settings → Delete account (site account menu; app You screen, with Terms · Privacy). A confirm sheet lists what goes, asks for DELETE, removes the person's photos/videos/avatar through the Storage API, then calls `delete_my_account()`, which deletes the auth user. Every foreign key to auth.users (checked on a stub database built from every supabase/ file) cascades or sets null, so their profile, follows, hearts, going, stubs, comments, photos, DMs, threads, ticket posts, blocks, reports, notification state and push tokens go with it; moderator edits and submissions stay without their name/email; the existing trigger queues their email's removal from Resend. **Terms of Use** at #/terms: zero tolerance for objectionable content and abusive users, reports acted on within 24 hours; linked from the footer (the only visible change on the site's pages), the sign-up form ("By creating an account you agree…"), the account menu, the You screen and Privacy. Privacy now says to delete from Account settings (in-app page and /privacy/). **Filter** (database triggers): slurs refused, strong profanity masked, in comments, DMs, show and ticket messages; refused in display names and handles; the site shows "That has language we don't allow…". **Reports**: Report @person in the ⋯ menu on profiles and DM threads; a flag on each received DM (report_dm, since DM ids aren't uuids); the moderation queue shows both and upholding deletes the DM. Block was already on profiles and threads. **Signed out in the app**: browsing works with no sign-in wall; Messages and You show a Sign in / Create account card. Email/password only in the app (Google/Apple hidden). SQL to run: supabase/schema-account-delete.sql, supabase/schema-ugc-safety.sql.

### 0afefb23 — Seattle, phase 1: the data side (nothing on the site yet)

**2026-12-14.** Nick: "expansion minded — start working on getting Seattle." New `build_city.py <city>` builds a city's listings with Portland's own code, the city being a parameter (`city_seattle.py`): Ticketmaster around downtown Seattle (47.6062,-122.3321, 25 mi; music + comedy; add-ons/parking/VIP dropped, comedy tagged, resale Z links sent to the room's own site, the 7-day guarded cache in seattle/tm_cache.json), AEG venue feeds through the Stumptown reader (venue ids found by the probe), then the same cleanup (not-a-show gate, titles, age, ticketer, dedupe, dawn times, sold out, ids, firstSeen). Every TM event in the radius becomes a row, since Seattle has no scraped calendars yet. Output: seattle/shows.json (same row schema as shows.json) and seattle/venues.json (name, neighborhood, address, show count); a collapsed build never overwrites a good one. Neighborhoods: the city's room table, then Seattle ZIP, then town. New workflow .github/workflows/seattle.yml (nightly 14:40 UTC, by hand, or on a push to the Seattle files): commits only seattle/. Started by hand or by a push it also probes: TM counts at 15/25/35 mi, AEG ids, and copies of ~33 venue pages into seattle/captures/ so readers can be written against real pages (the dev sandbox can't reach venue sites). plan/seattle-venues.md: the room-by-room research (status, platform, reader). Portland: build_shows.py only gains an optional `slim=` on tm_fetch_guarded; its build, feed, workflow and the site are unchanged. Suite: new seattle_city_check (TM sample + AEG split).

### e50fc841 — App round 5: no poster "sputter" on launch

**2026-12-14.** Nick: "right when you open the app, the poster kind of sputters." Measured a cold load in headless Chrome (390x844, ?app=1, 9 Mbps / 80 ms throttle, fake delays on session, tallies, follows): the website itself painted first (the app styles sit at the end of a 940 KB page), then a blank cream screen, then the deck, then the cards were rebuilt 3 times in 2 s (each data load re-ran draw(), re-making the poster <img> 3 times) and the title moved when the counts line arrived. Fix, app only: a tiny script in <head> (acts only in the app or with ?app=1) holds the page behind a green raindrop splash; the app block lifts it once, when the top card is drawn, its poster is decoded and fonts are ready (or a deep-linked page has drawn; 12 s cap). draw() now compares the three visible shows (slug, poster, title, time) and, when nothing changed, patches the counts and buttons in place instead of rebuilding, so the same <img> stays. The going/hearts line keeps its height while empty, so counts land without moving text. After: 1 card build and 1 poster <img> in the first 14 s, 0 rebuilds and 0 image swaps after the deck is shown. Swiping, show page, back, search, deep links unchanged; website screenshot-diffed: unchanged.

### 4ffa5710 — Tribe readers walk every page (Aurora stopped at page 1)

**2026-12-14** (daily auto-repair, Monday). Health: no zero/expired/short/stale items. The Goodfoot cleared live on attempt 5 (36 shows to Feb 4; the only snapshot nights missing are Shanrock's trivia, rightly skipped). Strum PDX still walled, on its Dec 13 snapshot (good through Dec 16). Left alone: HiFi Wine Bar and Norse Hall dark 9 days, Vino Veritas dark 30 days (all may_be_empty; the venues' own pages weren't readable from here; Bandsintown shows nothing named for HiFi); The Lyons Den quiet. Spot audit, venues 6-10 from the runner's coverage captures: Arbor Beer Lodge matches (Fundraiser + Living Members Dec 19; game night rightly skipped), Arlene Schnitzer via Portland'5 (61 in the capture's page, 92 in the feed with Ticketmaster; no gap seen), Artichoke Music 17/17 (Eventbrite collection "Upcoming (17)", to Feb 28), Ashland Armory 3/3 (NYE, Feb 25, Mar 3; nextPage is the past pager). Aurora Vineyards MISSED SHOWS: its Tribe API said total 167 / 4 pages (per_page capped at 50) and the reader read page 1 only -- feed stopped Mar 18 while Aurora's Tock lists LIVE nights into June. _tribe_rows now follows next_rest_url to the horizon (cap 8 pages; failed page keeps what was read; a challenge gets one TLS try), which also covers Blue Diamond, WOW Hall, Wilfs, Stoller, Firkin and Vancouver Elks. Test tribe_pages from the capture (fixtures/aurora-tribe-p1-dec14.json). Next Monday: venues 11-15 alphabetically (after Aurora Vineyards).

### 2d60d3b5 — App round 4: stray show bar, stub notifications, no "played before"

**2026-12-14.** Nick's iPhone: after tapping the "Did you make it?" notification for Dave Attell he saw the swipe deck with a show page's bar under it (play, heart, "On your shelf"), no header, and the clock over the TONIGHT row; and "get rid of the 'played before' count". Cause: the notification opened the show page but the deck stayed open on top of it, so the show page (header hidden, its own bar) sat under the deck. App only: the deck now lives only on the feed. Any other route closes it, it won't open off the feed, and show-page mode (no header, the bottom bar) is on only on a show route; the bar is hidden by CSS outside show-page mode. Phone-notification taps and in-page links to /show/<slug>/ open that show inside the app (not the static share page); /#/... links go to their route. A past show's page now starts with a "Did you make it? / I was there" card (it presses that page's own I was there, so the stub is for that show), or "On your shelf" once it's yours. The band page drops "played before" and the "shows on record" note; it keeps "N shows coming up". Checked: swipe → show → back; show → tab; deck open → bell → Did you make it? → that show, card, claim; deck open → push-style /show/ URL; deck open → /show/ link. Each time: right show, header back off the show page, no stray bar, zero page errors. Website screenshot-diffed: unchanged.

### a83a336d — App round 3: People screen, stat blocks, shorter tab bar

**2026-12-13.** Nick: "followers and following list needs work, still VERY small, and only accessible from small text link at top of profile"; tab bar still too tall. App only. Profiles (yours and friends') show Followers / Following / Stubs as big numbers in the green head; tap opens a full People screen: back chevron + name, Followers | Following tabs with counts, 54px avatars (photo or initials), 18px names, 15px handles, "Going tonight · venue" for people you follow who are out, a Follow / Follow back / Following / Requested button per row (the site's own follows insert/delete; a new follow is a request), a search box past 10 people, friendly empty states, and on your own Followers your follow requests on top with Accept / Decline (approve_follow / decline_follow). Tapping a row opens that person's profile. The Following tab gets a People row under its header. Who's going full list on the show page uses the same big rows. Profile head tightened. Tab bar: 50pt of icon + label plus half the home-indicator inset (min 6px), about 67pt on a Face ID iPhone; the show page's action bar and the message composer use the same bottom padding. Website: screenshot-diffed vs the previous commit at 390 and 1280, signed in and out, unchanged.

### dc0dbdf8 — App round 2: readable lists, real pictures, friend profiles

**2026-12-13.** Nick, on his iPhone: "listings are hard to see/read on the Following, the bands circles aren't great, we need to put images in there, and clicking friends just shows the shows theyre going to, and the YOU page has really small text", and "the icons at the bottom have an additional space below". App only (html.ros-app / APP block). Rows everywhere in the app: 76×96 poster, 19px title, 16px venue, 16px date + time ("Tonight · 8 PM"), the reason line at 15px and wrapping, tonight marked with a rust edge, darker inks. Your bands: the band's picture, best first (verified press photo, a poster where they're the only act, a poster they headline; archive included), initials only when there's none. Friends: their profile photo (avatar_url), 80px circles, 15/14px labels; tapping a friend opens their profile in the You layout (photo, name, handle, counts, Following/Message, Going / Hearted / Stubs, tonight marked, stub wall). You: 26px name, 16px handle and counts, 15px chips and labels, 16px rows, stub wall as a sideways strip of full-size stubs, 17px alerts list. Readability pass on the show page, messages and deck (nothing under ~14px, body 16px). Tab bar: 58pt of icons + labels plus only the home-indicator inset; all app insets now go through --sat/--sab, and if the native web view already insets the page (visible height short of the screen by 30pt+, i.e. contentInset not "never" in the installed build) the CSS insets switch off, so neither top nor bottom is doubled. Website: screenshot-diffed vs the previous commit at 390 and 1280, signed in and out, 0 changed pixels.

### 81a556c9 — App search, toast and lightbox fixes

**2026-12-13.** App only. The deck's magnifier now opens the site's own search box as a bar under the header (it was hidden with the rest of the search row, so the button went nowhere); results list as app rows, and the Swipe tab then swipes through them ("Everything" = the results). The "You're going" toast sits above the show page's bottom bar instead of behind it; the lightbox's Show page button stays on one line. Checked in app mode: drag-to-next on the deck, ⌃ to the show page, heart + I'm going, ⌄ back to the same card, search "jazz" (39 rows) then swipe them, lightbox; zero page errors.

### 80f58d67 — The app looks like the mock (website unchanged)

**2026-12-13.** Nick's iPhone screenshots showed the website inside the app. In the app only (html.ros-app): the rust ticker is gone (it sat on the status bar) and the header sits right under the status bar, 56px, raindrop mark, bell + mail; no search/Browse bar, no footer. Deck: poster card fills the space between header and buttons, cream ↑ button. Show page (Detail mock): poster/art hero with "VENUE presents / HEADLINER", cream sheet with title, venue · hood, time + chips, blurb, green Directions block, On the bill, Who's going (avatar stack, tap for the list), Miracles folded into a rust card, comments as cards, bottom bar Listen / Heart / I'm going / Tickets; pull down or ⌄ to go back. Following: green head with counts, Friends out tonight, Your bands, All/Bands/Venues/Friends chips, list rows with the reason. Messages: list and thread restyled (green bubbles for yours, compose pinned to the bottom). You: green head, Going / Hearted / Stubs, stub wall, phone alerts switch, Account settings + Log out. Venue and Band pages rebuilt from the same data as the mock pages. Every show list in the app is the new row (date, poster thumb, title, venue · time, heart). Website: screenshot-diffed against the previous commit at 390 and 1280, signed in and out, 0 changed pixels.

### 83235df2 — Phone notifications for the iPhone app (code; setup pending)

**2026-12-13.** Nick: phone notifications on following and everything, App Store version. In the app, once signed in, it asks once and registers the phone (register_push_token). supabase/schema-push.sql: push_tokens + push_outbox; triggers on band_alerts (band you follow booked a show), comment_mentions, dm_messages, follows (incl. requests) and miracle_alerts (free tickets, reusing that sweep's limits) queue one alert each, and poke the push-send Edge Function (supabase/functions/push-send), which signs an APNs request and sends it; a one-minute cron retries. Not live until: the SQL is run, the function is deployed, and its secrets APNS_KEY_P8 / APNS_KEY_ID (an Apple Push key) are set. Native side shipped in rainorshows-ios 33eaa5a (plugin + entitlement).

### 399cbec1 — Email-only sign-in inside the app

**2026-12-13.** Google blocks its sign-in inside app web views, and a Google/Apple redirect would leave the app, so inside the iPhone app the Google/Apple buttons are hidden and sign-in is email (as in Tomatoes). The website still shows both.

### 246ecae7 — The iPhone app gets the new design (website unchanged)

**2026-12-13.** Nick: "the new design will be the app." Everything here runs only inside the iPhone app (Capacitor.isNativePlatform) or with ?app=1 for testing; rainorshows.com looks exactly as before. App home is the swipe deck (Last Call's gesture engine, Tonight / Tomorrow / This weekend / Everything) with poster cards, info over the poster (design A). Tap the poster: full-screen lightbox, pinch to zoom, "Show page" button; the ↑ button opens the show page; Back returns to the same card. Tab bar along the bottom: Swipe · Following (the ★ Following feed) · Messages (#/messages) · You (your profile). Checked at 390×844 in app mode and plain web: deck, lightbox, show page and back, all four tabs, zero page errors; web has no deck, no tabs.

### fd8ea5c5 — Scholls Development LLC named on the site

**2026-12-13.** Nick: Scholls Development LLC (Oregon) is now the business entity for Rain Or Shows, to be used as the legal/seller name. "&copy; 2026 Scholls Development LLC" added to the app footer and the show/venue page footer; /privacy/ now says the site is run by Scholls Development LLC.

### 9d6dddd9 — Facebook pick needs band Page + venue Page + picture

**2026-12-13.** Nick: every Facebook post must have tags, and a show only qualifies for the Facebook TONIGHT post if all three exist: the band's official Facebook Page, the venue's, and a picture. Venues with a Page are listed in VENUE_FB (checked Dec 13); the headliner's Page comes from MusicBrainz, then Wikidata (cached in og/tonight/fb_pages.json). Otherwise the next biggest qualifying show gets the post; a night with none is skipped.

### e3601b02 — Facebook posts keep their pictures

**2026-12-13.** Nick: fill in the pictures missing on past Facebook TONIGHT posts, no photo uploads. Share cards were pruned once a show's date passed, so the page's og:image fell back to the venue's poster URL, which Facebook can't load. Now og/posted.json lists every show posted to Facebook (seeded with the 61 since Sep 27, then each day's pick is added) and those shows keep their card for good. Old posts then need a re-scrape in the Sharing Debugger.

### c5feac79 — Swipe mode taken off the site (for now)

**2026-12-13.** Nick: "revert the swipe function on the site so it's not there." Swipe mode (ddcf46f3 + 4a6dc74a) reverted; index.html is back to exactly what it was before (ea15454f). Plan: the swipe design (whole poster with info below, lightbox, comments/messages/alerts screens on the Design canvas) goes through the App Store version first, then comes to rainorshows.com. The code stays in history for that.

### 4a6dc74a — Swipe mode matches the mock

**2026-12-13.** Nick: "build the swipe just like your mock," then, mid-build, "swipe to browse too big, we want it to be like profiles on Tinder, and the phone is built for poster-sized display." The phone Swipe deck is now one day at a time: it opens on TONIGHT (Pacific date, same method as the feed), and a rust "Tonight ▾" pill switches to Tomorrow, This weekend (Fri–Sun ahead) or Everything (whatever the feed is showing), each with its count. If a section or search is on when you open the deck, Everything is the default. Top row: × back to the feed, the pill, the date, "3 of 44 tonight", and a search button that closes the deck and puts the cursor in the search box. Each card is now the poster, full-bleed and as tall as the screen allows (about 75% of a 390×844 phone), with the show's name, venue · neighborhood, time, age/price chips and the real "N going · N hearts" counts (hidden when zero) on a dark scrim at the bottom, plus a round ↑ button for the show page. Shows with no poster get a drawn one (venue kicker, big slab name, a sun, a stripe band). Under the card: one compact row of round buttons — Listen, Heart (bigger, rust), I'm going, Tickets. The "Swipe to browse" row is gone; first-timers get a one-time hint on the first card. The swipe mechanics from Last Call are unchanged. Tested at 390×844, 360×640, iPad and desktop: swipe, flick, snap-back, tap to show page and Back to the same card, day menu, search, close — no errors, nothing overflowing.

### ddcf46f3 — Swipe mode on phones

**2026-12-13.** Nick: a Tinder-style way to browse shows on phones, as a mode you switch into (not a replacement for the feed). A rust "Swipe" button beside Browse (phones only) opens a deck of whatever the feed is showing (search and sections included; it redraws when they change). Swipe left = next show, right = back; tap the card or Details = the show page, and Back puts the deck on the same card. Under the card: Listen (dimmed with no sample), Heart (same favorites as the feed), I'm going (writes show_attendees like Who's Going; sign-in prompt when signed out), Tickets (affiliate link first, else the venue's; "More info" for Facebook links). Remembered per browser; "Feed" turns it off. Nick: "we worked a lot of the mechanics out on last call" -- the gesture engine is Last Call's deck (afterhours deckDragStart/deckSwipe after the Oct 28-29 fixes): sideways-only drag painted on animation frames, tilt from where you grab, a flick counts short of the 90px line, the next card grows to full size as you drag, the top card owns the touch (no page dip), a cancelled pointer snaps back, a drag is never a tap, a redraw mid-drag waits. Checked in headless Chrome at 390 and 360 phone widths, iPad and desktop (button and deck phone-only; iPad and desktop unchanged): swipe, flick, short drag snaps back, tap opens the show page, Back resumes, Feed closes.

### 53db0bd6 — Fresh Goodfoot and Strum web-reader snapshots

**2026-12-13** (daily auto-repair, Sunday). Health: no zero/expired/short/stale items. The Goodfoot and Strum PDX run on web-reader snapshots from Dec 11 (two days old, stale after three). thegoodfoot.com/music/ answered the web reader: all Dec 11 listings still there through Feb 4, one new night (Jan 7 Darn Rad / Jack McGrane Band), real posters for Get On Up (Dec 26) and Jujuba (Jan 16); 45 events, good through Dec 16. strumpdx.com/shows unchanged (Dec 18, Jan 2, Jan 30, Apr 10), stamp moved to Dec 13. The strum snapshot test now reads a pinned fixture (fixtures/strum-snapshot-dec11.html) so refreshing the live snapshot can't break the suite. Left alone: HiFi Wine Bar and Norse Hall dark 8 days, Vino Veritas dark 29 days (all already may_be_empty; Bandsintown and JazzOregon show nothing upcoming for HiFi/Norse; the venues' own pages weren't readable from here); The Lyons Den quiet. Not Monday: no spot audit.

### 3d6d08fd — TONIGHT posts skip fight nights and DJ dance parties

**2026-12-12.** Nick: "Rumble at the Roseland is not a live music event" -- it went out as today's Instagram TONIGHT post (Roseland is a top-tier room and the event had no buzz score). Tomorrow's queued IG pick, Church of Hive, is a goth DJ dance party, and Dec 18's, TWIRL, a DJ disco night. SKIP in tonight_post.py now covers fight nights (rumble at the, boxing, MMA, fight night, Muay Thai, kickboxing, wrestling, jiu-jitsu, roller derby) and DJ/dance nights (Church of Hive, darkwave dance, goth night, throwbacks party, EDM, HOTWAX, TWIRL). Still listed on the site. New IG picks: Dec 13 Josie Edwards (Holocene), Dec 18 Taylor Fest (Hawthorne Theatre).

### e8925a276 — Strum PDX web-reader snapshot while Cloudflare walls the runner

Dec 12 2026 (daily auto-repair, Saturday). Health: Strum PDX zero for a third night (since Dec 10; 4 held, drops Dec 18). Yesterday's move to the TLS tier didn't clear it: both handshakes, the windowed browser and the retry round all got Cloudflare's managed "Just a moment..." check (og/health capture). No feed or ticketing door on the site (WordPress + WPBakery table, no iCal/JSON, no ticketer). Sources can now name a "snapshot" (snapshots/<slug>.html, the venue's own listing as the web reader saw it, stamped with its fetch date), read through the source's own parser only when every live tier is walled and only while at most 3 days old; feed health shows a note like The Goodfoot's. Strum's snapshot is the Dec 11 shows table (Dec 12, Dec 18 Blast-O-Matics — new, Jan 2, Jan 30, Apr 10); future repair runs refresh it while the wall stays up. Test strum_snapshot. Left alone: Vino Veritas dark 28 days (may_be_empty, unchanged); The Goodfoot snapshot from Dec 11 (1 day old). Not Monday: no spot audit.

### 29f8ba58 — Live typing dots in messages

**2026-12-11.** Nick: "go ahead with live presence." Typing dots in DM threads, both the #/messages/<handle> page and the thread inside the Messages panel. Supabase Realtime broadcast on channel dmtyping:<thread id>, no table or SQL: a "typing" ping at most every 2s while you type, "stop" on send or when the box empties; the other side shows animated dots, gone after 5s quiet, on stop, or when their message lands. No message text is sent. Channel dropped when you leave the thread. Checked at phone, iPad and desktop with a stand-in channel.

### 42e5ba61 — Messaging + notifications skin lift

**2026-12-11.** Nick: "the in-site messaging and notifications need a bit of a skin lift, pretty bare bones." Panels: green header, slab title, All/Unread pill switch, wider (360px; full width under the button on phones). Rows: 40px picture with a small icon for what happened (heart, going, follow, new show, message), name + label chip, two-line snippet, time ago, rust bar on unread. Notifications grouped Waiting on you / Today / This week / Earlier. Messages page and threads: green header, wavy water behind the chat, rounded bubbles, pill day dividers, round send button. Checked at phone, iPad and desktop. Typing dots from the mockup not built (needs live presence).

### 1f78c1a0 — Search finds band pages

**2026-12-11.** Nick: "can we search band pages?" Typing 3+ letters in the search box now puts up to 4 Band chips above the results (blue edge, raindrop if verified, upcoming show count), matching every act in the feed and the archive; each opens #/band/<slug>. Verified first, then most upcoming shows.

### c0075fa5 — "Accompanied by" splits acts; + split edits; round raindrop

**2026-12-11.** Nick: "there are 3 bands here" (Anna Tivel, Willy Vlautin & Wonderly Accompanied by 45th Parallel String Quartet). Resolver splits on "accompanied by"/"backed by"; band edits accept "A + B" to split one billed name (Willy Vlautin + Wonderly, Black Belt Eagle Scout + Nick Jaina, SQL Part 3 run). Nick: "fix the raindrop so it's round at the bottom" -- the drop overflowed its 124-unit frame; reshaped to fit.

### e6e06606 — Verified mark: Crater Lake raindrop, hand verification, Claim button

**2026-12-11.** Nick picked the badge: a deep Crater Lake blue (#1a5fb4) raindrop, no outline, cream check ("maybe craterlake blue"), after rejecting textured watercolor for the logo's clean lines. Shown beside verified band names and in On the bill chips. Moderators verify by hand from the Admin box (band_edits.verified, set_band_verified; SQL Part 2 run in the SQL Editor). Nick Peets verified ("you can verify me"). Claim this page is now a big button at the bottom of unverified band pages.

### 1fe22da5 — Band pages: tighter names, admin edits that teach, fix/claim links

**2026-12-11.** Nick: "Nick Peets opening ... it's just Nick Peets"; "Steve Wilkinson & Grant Cumpston ... Grant is a sideman"; "I need a way to edit as administrator"; "each edit I make or point out should give your naming logic more info". Resolver trims bill roles (opening/opener/supporting/headlining, EP/CD/single release). New band_edits table + set_band_edit/band_edits_all (schema-band-edits.sql, seeded with both fixes) -- Admin box on band pages for moderators; a trimming rename teaches the resolver to trim that sideman/role everywhere. Fix/claim mailto lines on every band page. Build re-keys yesterday's rows so edits never fire false alerts.

### 23d7eb1fd — Strum PDX to the TLS tier; fresh Goodfoot snapshot

Dec 11 2026 (daily auto-repair, Friday). Health: Strum PDX zero since Dec 10 (runner's plain fetch got "ChallengeError: challenge status 403" on both user agents; 4 held, drops Dec 18). The web reader saw the real shows table: Dec 12 Erik Koskinen & Jon Neufeld, Dec 18 Blast-O-Matics (new, not in the feed), Jan 2 THMPR, Jan 30 Kelly Jones, Apr 10 Luke Winslow-King. Source moved to "tls": True; test strum_tls. The Goodfoot's Dec 8 snapshot at its 3-day limit: thegoodfoot.com/music/ answered the web reader (46 dated listings Dec 11 - Feb 4, all old dates still listed, new Jan 21/24/30); good through Dec 14. Left alone: Vino Veritas dark (may_be_empty, unchanged). Not Monday: no spot audit.

### a8fc134f — TONIGHT picker skips orchestra, variety, drag; metal last

**2026-12-10.** Next week's queue had Holiday Pops Spectacular, a holiday variety show and the Jinkx & DeLa drag show on Facebook and YOB on Instagram. The picker now skips orchestra/pops, variety/holiday shows, revues and dance nights; drag/holiday shows can't pass as big comedy; genre lookups run for all music rows (genres.json had been empty, so metal was never detected); metal is picked only as a last resort.

### dce32c59f — Process: verified short horizon (SHORT_HORIZON_OK)

Dec 9 2026 (daily auto-repair, Wednesday). Health: Process short (11 rows, furthest Jan 1). A dispatched build saved the runner's copy of processpdx.club as og/health/process-coverage.html: 11 Webflow cards Dec 10 - Jan 1 (New Year's Day last), every one already in the feed, no pager or second list; RA and Discotech list even fewer (to Dec 26). Books about three weeks out, so added to SHORT_HORIZON_OK. The cards carry no images, so Process rows stay posterless (RA flyers would be the only source). Left alone: Arbor Beer Lodge and Vino Veritas dark (may_be_empty, unchanged); The Goodfoot snapshot from Dec 8 (1 day old). Venue sites still unreachable from the repair sandbox directly (web reader permission unanswered). Not Monday: no spot audit.

### 97acfae6 — Laurelthirst 6 AM / 9 AM: subtitle time wins; dawn-time safety net

Dec 8 2026 (Nick: "fix to say 6pm, then make sure it doesn't happen again"). The Get Down Funk Collective (Dec 9, Jan 13) read 6:00 AM and Gill Landry / Felix Hatfield (Dec 17) read 9:00 AM: Laurelthirst typed "am" in its calendar time field while the subtitle says "6-9PM" / "9PM" (poster also says 6PM-9PM). `_laurel_subtitle_time()` reads the subtitle; it wins over the calendar time, and with no subtitle a 1-10 AM start is read as PM. Site-wide: `fix_dawn_times()` in build_shows.py reads any 3:00-8:59 AM start as PM and prints each one (9 AM+ brunches/kids' shows and midnight-2 AM late sets untouched; moderator edits still win). Live rows and their show pages corrected in place.

### d83cfece7 — The Goodfoot: fresh web-reader snapshot

Dec 8 2026 (daily auto-repair, Tuesday). Health: The Goodfoot's Dec 5 snapshot at its 3-day limit (Cloudflare still walls the runner). thegoodfoot.com/music/ answered the web reader (Dec 8 – Feb 4, 46 dated listings); all 22 feed rows matched date-for-date, ~24 new Jan/Feb nights. Good through Dec 11. Left alone: The Lyons Den zero (one-off 503 from Squarespace's ?format=json; was quiet with nothing upcoming Dec 7, 3 rows held, drops Dec 15 — the web reader couldn't open its page today); Arbor Beer Lodge and Vino Veritas dark (may_be_empty, unchanged since last week). No spot audit (not Monday).

### 57798a76 — Ages: "21+ to drink" is a bar rule, not a door rule

Dec 7 2026 (Nick: "yes" to checking every venue). The age readers (`_norm_age`, `_age_in_text`, build's `detect_age`) checked 21 first, so "All Ages to Enter, 21 & Over to Drink" came out 21+. The drink clause (to drink / to purchase alcohol / w/ ID to drink) is now cut before reading; "All Ages to Enter" -> all-ages, bare "21+ to drink" -> unknown, real 21+ doors untouched. None of the saved venue pages in fixtures/ carry the phrase; the next build's age diff shows which live rows flip.

### 2d67a960 — Stumptown Music Hall: one row a show

Dec 7 2026. First good build (fd7141e2): 15 rows from the AEG feed, plus a 16th -- Monqui's calendar lists the room too, and its "Fontaines DC" didn't dedupe against the venue's "Fontaines D.C. (w/ Westside Cowboy)". New `prefer_venue_feed()` in build_shows.py: for venues in `VENUE_OWN_FEED`, other sources' rows are dropped on dates the venue's own feed lists. AXS's grey `/defaults/` placeholder no longer counts as a poster (Fontaines had it).

### e2506d05 — Stumptown Music Hall: image sizes can be text

Dec 7 2026. The first live build of 5b6b2dfe read 0 shows: AEG's feed sends media width/height as strings on some events and the area math threw. Cast to int; fixture now has string sizes.

### 5b6b2dfe — Stumptown Music Hall (new venue, AEG feed)

Dec 7 2026 (Nick: "add to site", from Monqui's announcement). New 4,250-cap room at the old Lloyd Center Nordstrom, 1310 NE 9th Ave, opening Apr 27 2027 (Jack White x2). Reads AEG's public per-venue JSON (venue 415) that stumptownmusichall.com's calendar loads: 22 shows Apr 27 – Sep 8 2027 on announce day; the 180-day line (Jun 5 today) takes the 15 through May 30 now, the summer dates join as the window rolls. AXS ticket links, act bios on show pages, posters, ages ("All Ages to Enter, 21 & Over to Drink" = all-ages; BUNT. 18+; Of The Trees 16+ left unknown), Death Cab's 00:00 left blank. Venue's own feed has Sienna Spiro Sep 8 (press said Sep 5) — venue wins. Test stumptownmusichall-aeg.json.

### audit — Dec 7 spot audit closed: Alberta Abbey's page 2 is page 1 again

Dec 7 2026 (auto-repair). The verify build of dc405464 saved albertaabbey.org/events/page/2/ as the runner read it: titled "Events - Page 2 of 3" but the RockHouse list on it is the same 11 nights (Panto Players' Alice in Wonderland Dec 11-20, Amazing Bubble Man Jan 10) -- the WordPress pager pages the post archive, not the events list, and there's no load-more. So the Abbey has nothing posted past Jan 10; 7 rows is right (two-sitting days fold to one row). The page walker stays (one extra fetch; stops on a repeat). Audit result this week: all five (Al's Den, Aladdin Theater, Alberta Abbey, Alberta Rose Theatre, Alberta Street Pub) match their own calendars as the runner read them. Next Monday: venues 6-10 alphabetically (Arbor Beer Lodge onward).

### dc405464 — Alberta Abbey: keep page 2 when it adds nothing

Dec 7 2026 (auto-repair, last attempt). The verify build of 15102214 fetched /events/page/2/ without error but added no rows (Alberta Abbey still 7, furthest Jan 10). Page 2 wasn't kept, so it's unknown whether it repeats page 1, lists past shows, or uses markup the reader misses. A page that adds nothing now logs its size/card count and is saved to og/health/ as "Alberta Abbey (page N)" for the next repair run. Not fixed yet.

### 15102214 — Alberta Abbey reads /events/page/2+ (first Monday spot audit)

Dec 7 2026 (auto-repair, second pass). The verify build of b5cc51ad saved the runner's pages for this week's audit five, compared against the feed: Al's Den 128/128 (McMenamins scroll list, to Mar 31), Aladdin Theater 68/68 (to May 27; Jul/Oct listings are past the 180-day line), Alberta Rose Theatre 46 (page 1 already runs to Sep 29, page 2 is past the window), Alberta Street Pub 35 (40 upcoming in its Squarespace feed; the 2 missing are Bridgetown Trivia, rightly skipped; its nextPage is the past-events pager). Alberta Abbey: /events/ shows 11 nights to Jan 10 and links rel=next /events/page/2/, which the reader never opened -- the Polaris pattern. _abbey_more_pages walks /events/page/N/ (cap 8) while each page links the next and adds rows; test abbey_pages from the capture. Realm recovered on that build (25, SiteGround cleared). Next Monday's audit starts at the 6th scraped venue alphabetically.

### Facebook TONIGHT post never goes up without a picture

Dec 7 2026 (Nick: the Dec 6 Max McNown post had a blank preview and no tags). Cause: the share-card build failed to fetch that poster (one of ~27 failures every build), so the show page fell back to the venue's own Webflow CDN file as og:image, which Facebook didn't load. build_og_cards now fetches through _poster_bytes(): plain, then with the venue site as Referer, then Chrome's handshake (curl_cffi); no pixel cap; AVIF via pillow-avif-plugin (added to the workflow); the first 12 failures print their reason in the build log. tonight_post.build(cards=...) only lets Facebook pick a show whose page has a self-hosted og/<slug>.jpg; if the top show has none, the next one goes up instead. Facebook tags: still not posted (Meta strips Page tags from app posts until Page Mentioning is approved).

### b5cc51ad — Monday spot audit: runner saves 5 venues' pages a week

Dec 7 2026 (daily auto-repair, Monday). Health: Realm zero (SiteGround sgcaptcha 202 on every tier, held 25 till Dec 14; it flaps — zero Dec 2, fine Dec 3-6 — known case, left alone); Lyons Den quiet (its Squarespace feed as the runner read it: 0 upcoming, latest Dec 6 Seven Day Pickle — truly nothing posted); Spare Room dark (dec2026.htm still 404, no December page posted); Arbor Beer Lodge and Vino Veritas dark (may_be_empty). Venue sites (proxy 403) and the web reader (permission prompt unanswered) unreachable from the repair sandbox again, so the spot audit has never run. Now on Mondays scrape() also saves the runner's page for 5 venues as "(coverage)" captures, alphabetical over the scraped venues, 5 more each week (this week Al's Den, Aladdin Theater, Alberta Abbey, Alberta Rose Theatre, Alberta Street Pub; next Monday starts at the 6th name). Test monday_audit.

### adf09af1d — The Goodfoot: fresh web-reader snapshot

Dec 5 2026 (daily auto-repair, Saturday). Health: The Goodfoot zero since Nov 30 (Cloudflare "Just a moment" on all five doors; 21 held, drop date Dec 8). The .ics was refused to the web reader again, but thegoodfoot.com/music/2/ (Dec 5 - Jan 4) answered, so goodfoot_snapshot.json is rebuilt from it: 26 listings, all 21 held shows matched (API titles/posters kept), 3 new (Bobby Short Shorts Dec 9, Wacky Wednesdays Dec 16, Under The Deku Tree / Bass Pancake Jan 3); trivia/upstairs filtered as before -> 24 rows. Good through Dec 8 (SNAPSHOT_MAX_AGE_DAYS 3). Left alone: Spare Room quiet (events.htm still links Sep-Nov only, no December page posted), Arbor Beer Lodge dark (its /events says no upcoming events; may_be_empty), Vino Veritas dark (may_be_empty; site not readable from here).

### f3b35fb9 — Covert Café flood fixed

Dec 3 2026. Its calendar repeats weekly regulars for the full 180 days (228 rows on ebd73511). Open mics/jams/improv skipped; titles repeating >8 times kept 28 days out (_gcal_venue repeat_days). About 84 rows.

### 9e17c78c — Seven rooms from the Facebook sweep

Dec 3 2026 (Nick: yes to all). Covert Café (Google Calendar), The Common Loon (/api/data), Aurora Vineyards (Tribe, LIVE nights only), Norse Hall (two Google Calendars, concerts only), and via MATO venue pages The Coffin Club, Midtown Beer Garden, Bar Botellón (last two may_be_empty). Ruled out: Black & Tan Hall (Seattle), Nite Hawk and Wyrd Hut (no calendar), Rialto (its music is Jack London Revue). Fixtures built from what each source served in Chrome; first live run is the real check (MATO reachability from the runner unproven).

### 14e114d0 — Show window 90 -> 180 days

Dec 3 2026 (Nick: yes, after Doug Fir showed 33 shows on its site and 12 in the feed, all 12 inside 90 days). HORIZON_DAYS 180; the 120-day literals and helper defaults follow it; Ticketmaster pull 180 days. Fixture counts raised only by rows past the old line; JLR walks 7 months. Expect a bigger feed and a somewhat longer build (Portland'5 event pages, CitySpark weeks).

### 3acc6941 — Band blurbs from every Tribe, Squarespace and Google Calendar reader

Dec 3 2026 (Nick: why aren't all shows with a band description showing it?). Only 4 readers kept an about (48 of 2,170 shows). New about_text() (tags, links, ticket/add-to-calendar boilerplate out; must read like a sentence) wired into _tribe_rows, _sqs_json_rows (excerpt else body) and the .ics reader (DESCRIPTION). Fixtures: Wilfs 38/39, Scout 14/14, Alberta Abbey 33/33. Big rooms on their own parsers (Mississippi Studios, Revolution Hall, Aladdin, Holocene, Etix/TM rooms) still carry none: their listing pages have no blurb; that needs a per-show page read.

### 04314eaf — The Hallowed Halls added; LateWORKS Dec 4 by hand

Dec 3 2026 (Nick: "hallowed halls...add to site"). The Hallowed Halls, 4420 SE 64th Ave (Foster-Powell): studio + ~100-cap event room, in VENUE_INFO so it shows in the directory and the submit form. No readable calendar: thehallowedhalls.com has none and tickettailor.com/events/thehallowedhalls is empty; shows announced on Instagram/Facebook. First show hand-added: Chatter PDX: LateWORKS, Dec 4, 9 PM (doors 8), contemporary classical. If they start posting on Ticket Tailor, that page is the source for a reader.

### c0492e6c1 — Show pages: About the band panel; blurbs end on a full sentence

Dec 3 2026 (Nick: jazz up the band description). Show pages: the venue act blurb becomes an About the band panel (label, first sentence as a lede, the rest clamped to three lines with Read more). Cleans a stray leading @ and ends a blurb chopped mid-sentence on its last full sentence. Scrapers keep up to 900 characters, cut at a sentence (about_cut), instead of a hard 400 that left Bodhi Mojo at The Goodfoot reading ...The latest.

### 81e4918da — Miracles on when a show's link is on a ticketing site

Dec 3 2026. Anita could not post a miracle on Bodhi Mojo at The Goodfoot (Dec 19): Goodfoot is a door room (ticketer null), but this show sells on Eventbrite and the venue API has no ticket link. A moderator Edit details -> Link on a ticketing host now turns Miracles on (showIsTicketed checks venueUrl first; apply_show_edits recomputes ticketer).

### dd9f83c19 — Reser asks ticket pages for dates; Wilfs/Tigardville/Winona OK

Dec 3 2026 (auto-repair, second pass). The verify build of 93878ac7 read The Reser's archive (41 event pages over 5 archive pages) but only 3 dated, so 0 -> 1 row (JK LIVE! Dec 12). Event pages now also read numeric dates and short weekdays with a wider time window, an undated page asks its secure.thereser.org ticket page, and when under half date the first undated event page and ticket page land in og/health/ for the next run. Coverage captures from that build, the venues' own feeds as the runner read them: Wilfs' Tribe API total 14, last show Dec 31, closed Jan 1-7 (the all-day "Happy New Year!" closure notice is no longer a show) and Tigardville's SpotHopper API (25 records) books bands through Dec 26 -> SHORT_HORIZON_OK; Winona Grange's iCal has only classes and Grange meetings after Dec 19 -> STALE_OK. Jack London Revue and Showdown Saloon went 'partial' on that build from read timeouts/504s (held by the net till Dec 11) -- one-off server errors, left alone.

### 93878ac75 — The Reser reads its events archive

Dec 3 2026 (daily auto-repair, Thursday). Health: The Goodfoot zero (Cloudflare "Just a moment" on all attempts, held 23 till Dec 8 — known flapper, left alone); The Reser dark since Nov 12; Wilfs and Tigardville Station short (10 / 12 rows, furthest Jan 1 — both already in STALE_OK on Nov 30 evidence; this build's coverage captures decide SHORT_HORIZON_OK); Winona Grange stale (4 rows, nothing new since Nov 12); Arbor Beer Lodge and Vino Veritas dark, Spare Room quiet (events.htm still links no December page; dec2026.htm 404). Venue sites and the web reader are unreachable from the repair sandbox again. The Reser: yesterday's fallback capture shows thereser.org is now a plain post archive whose cards carry only a "Posted" date, so parse_reser walks /events/page/N/ and opens each event page for its dates (JSON-LD, else page text), keeps music/dance by title and blurb (markets, author talks, films, classes out), poster from og:image, ticket link from secure.thereser.org; saves the first event page to og/health/ if nothing dates (test reser_archive, fixture reser-archive-dec2026.html from the capture).

### 4d6e8475f — WonderLove reads "December12th"; to SHORT_HORIZON_OK

Dec 2 2026 (auto-repair). The WonderLove coverage capture holds December only (25 hand-typed cards, Dec 2-31, no later month, no pager) — a month-at-a-time page, added to SHORT_HORIZON_OK. One card's date read "December12th" with no space, so GRINCHMAS (Dec 12) was dropped; the date pattern takes an optional gap now (fixture wonderlove-dec2026.html, 13 -> 14 rows).

### 480867008 — CORNER14 to STALE_OK; Tomorrow's Verse settled; The Reser needs a new reader

Dec 2 2026 (auto-repair, wrap-up). Second verify build (after 8b9394d2): Tomorrow's Verse's Wix API lists 830 CANCELED events (Bluegrass & Brews 131, Mixtape Music Bingo 122, Trivia With Sam 121, Cribbage 42...) — the regulars were cancelled at the source; the net no longer holds them, 'partial' cleared, 9 rows in the feed (was 45 with held rows). CORNER14's API read in full: 78 Trivia Tuesdays + the 5 Music Mondays we have, Sounds of Saturday cancelled — added to STALE_OK (verifies on the next build). The Reser: the fallback capture shows thereser.org moved off The Events Calendar to a plain 'events' post archive (/events/, /events/page/N/) whose cards carry only a "Posted" date — show dates live on each event page or in secure.thereser.org; needs a new reader that opens each /events/<slug>/ page (iCal fallback stays harmless). WonderLove short (hand-typed page, coverage capture now saved) to be checked on its capture next run. Realm zero again (SiteGround 202, held till Dec 10), Goodfoot zero (held till Dec 8) — known flappers.

### 8b9394d22 — Safety net skips source-cancelled nights; Reser fallback captures

Dec 2 2026 (auto-repair, second pass). Verify build after 614c8192: CORNER14's Wix API answered 83 scheduled (warmup had 6) but still 5 rows in the window; The Reser's iCal fallback ran and read 0 with no WARN; Tomorrow's Verse's unfiltered probe showed 57 CANCELED on its first page (total 1,283, 12 scheduled) and the side pages (/schedule, /live-music) hold only the same Wix events — the weekly regulars were cancelled at the source. The Wix reader now also reads CANCELED events into CANCELED_KEYS and safety_net() stops holding those nights (test wix_canceled). The Reser saves whatever its fallback served to og/health/ when it yields nothing. Wix API log lines name the top titles.

### 614c8192f — The Reser on iCal, CORNER14 asks the Wix API, Tomorrow's Verse probes

Dec 2 2026 (daily auto-repair, Wednesday). Health: The Goodfoot zero (Cloudflare "Just a moment" on all five attempts, held 23 till Dec 8; web-reader snapshot is from Nov 10 and the reader was refused again, so it stays stale — known flapper, left alone), Tomorrow's Verse partial (12 vs ~68; the Wix API itself now says total 18, so dda3f272 worked and the 50 weekly regulars — Bluegrass & Brews, TV Unplugged, Music Bingo, Sea Shanty — left the calendar query), CORNER14 stale (5 Music Mondays, nothing new since Nov 11), WonderLove short (13 to Dec 31; hand-typed one-page calendar that just grew from ~7 — coverage capture lands tomorrow), dark The Reser (REST 404 since Dec 1), Arbor/Ashland/Vino Veritas dark and Beach Hut/Spare Room quiet (events.htm still links no December page). Venue sites and the web reader are unreachable from the repair sandbox again, so nothing was marked OK. Changes: sources can name fallback_urls; The Reser falls back to its Events Calendar iCal export (paged by tribe-bar-date, Concert/Dance/Music categories; test reser_ics). CORNER14 now asks the Wix Events API (warmup fallback). Tomorrow's Verse logs an unfiltered API probe and, while thin, saves /schedule and /live-music to og/health/. Not Monday: no spot audit.

### dda3f2720 — Alberta Abbey RHP reader, Wix past hasMore=False

Dec 1 2026 (auto-repair, second attempt). The verify build after c89065ea saved the runner's view: albertaabbey.org is now WordPress + RockHouse Partners events (the Squarespace collection is gone, so re-discovery found nothing to read), and Tomorrow's Verse's Wix warmup said 18 events / hasMore=False, so the API (68 the night before) was never asked. Alberta Abbey now reads https://albertaabbey.org/events/ with an RHP card parser (poster, show time, price, Etix/TicketSpice link; runs one row per night; homepage widget fallback; old JSON shape still parses) — fixture albertaabbey-home-dec2026.html from the capture, test abbey_rhp_series. The Wix reader always asks the API now and falls back quietly when the warmup claimed completeness (test wix_hasmore). Health captures keep head+tail of pages over 800 KB.

### c89065eae — Alberta Abbey re-discovery, partial captures, Spare Room test date

Dec 1 2026 (daily auto-repair, Tuesday). Health: Alberta Abbey zero (Squarespace /eventcalendar?format=json 404 since Nov 30, held 16 till Dec 8), The Goodfoot zero (Cloudflare "Just a moment", known flapper, held 24 till Dec 8, left alone), Tomorrow's Verse partial (12 vs ~68 since the Nov 30 23:56 build, no Wix WARN, 63 added back by the net). Venue sites and the web reader are still unreachable from the repair sandbox (proxy 403; WebFetch permission unanswered), so no venue page was checked directly. Alberta Abbey: sources marked sqs_rediscover answer a collection 404 by reading the homepage nav and trying each events-looking link as ?format=json (test sqs_rediscover); a miss saves the homepage to og/health/. Tomorrow's Verse: 'partial' venues now get coverage captures and the Wix reader logs warmup/hasMore/API totals, so tomorrow's run can see which tier shrank. Spare Room month-link test failed once the real clock reached December (_spare_room_urls read the wall clock); it now takes the caller's date. Quiet/dark rooms unchanged (Arbor, Ashland Armory, The Reser, Vino Veritas dark; Beach Hut, Lyons Den, Spare Room — events.htm still links no December page — quiet). Not Monday: no spot audit; the overdue one still starts alphabetically.

### 00024cbe8 — Tigardville Station to STALE_OK

Nov 30 2026 (auto-repair, verification). The build after 3ee386fa: Al's Den 11 → 109 shows (Nov 30 → Feb 27, posters and times on all, 78 tagged comedy; "spike" alert expected once), other McMenamins rooms unchanged, feed 1,962 → 2,063; Havalina, Haymaker, Strum PDX, The Cazadero, The Scout Wine Bar, The Wild Hare Saloon and Wilfs no longer flagged. Tigardville read every SpotHopper page without a failure note and still had the same 12 rows (bands booked in early October, Dec 4–26, plus holidays) — genuinely nothing new; added to STALE_OK. The coverage-audit test now sets the live OK lists aside and checks an OK entry silences its venue.

### 3ee386fa2 — Al's Den house nights, SpotHopper paging, coverage OKs

Nov 30 2026 (auto-repair, second pass). The first coverage captures (c928f152) gave the runner's view of each flagged calendar. Al's Den: McMenamins' scroll list had 100 cards to Feb 17 but the reader kept 11 — house nights link a relative venueevent.aspx instead of /events/; both read now (resolved like a browser), comedy/storytelling nights tagged comedy, pageSize 250 with 100 fallback (test mcmenamins-alsden-scroll, fixture from the capture). The same fix applies to every McMenamins room. Tigardville Station: SpotHopper page 1 said 13 of 25 (fixtures 20/31, 24/33) — ?page=N now read (test spothopper_paging; Chehalem Valley too). Verified on the venues' own calendars as the runner fetched them, added with dated reasons: SHORT_HORIZON_OK Havalina (own feed ends Dec 30), Haymaker (ends Dec 24); STALE_OK Strum PDX (Dec 4–12 + Apr 10), The Cazadero (2026 lineup ends NYE), The Scout Wine Bar (3 upcoming, all in), The Wild Hare Saloon (calendar untouched since Nov 9), Wilfs (8 total, all in). Quiet rooms confirmed quiet: Lyons Den (0 upcoming in its feed), Spare Room (no December page linked yet), Beach Hut Deli. Monday spot audit still not done (no route to venue sites from the repair sandbox); the next one starts alphabetically.

### c928f1522 — Coverage captures for short/stale venues

Nov 30 2026 (daily feed-health auto-repair, Monday). Venue sites still unreachable from the repair sandbox (proxy 403) and the web reader refused again (permission prompt unanswered, 4th run), so the coverage flags could not be checked on the venues' own pages. scrape() now saves the runner's page for every venue the previous run flagged short or stale to og/health/ as "<venue> (coverage)" with row count and furthest date (McMenamins stashes each room's scroll list, so Al's Den gets its own page); test coverage_captures. Evidence from shows.json history, not yet confirmed on the sites: Haymaker and Havalina add a month at a time (Haymaker furthest Nov 30 until mid-Nov, then Dec 11 → Dec 24; Havalina Nov 17 → Dec 4 → Dec 29); Al's Den sits at Dec 27 while White Eagle/Mission/Kennedy School from the same McMenamins call reach late Feb. Stale (Strum PDX, The Cazadero, The Scout Wine Bar, The Wild Hare Saloon, Tigardville Station, Wilfs): counts shrinking, no new rows; nothing added to SHORT_HORIZON_OK / STALE_OK. Singacoustic 503 (first zero, held 5 till Dec 7) left to self-heal; The Goodfoot Cloudflare (held 25 till Dec 7) known flapper. Dark/quiet rooms unchanged. Monday spot audit NOT done — needs the venues' own calendars; next audit starts alphabetically.

### 1bc9d5d5 — Browser-tier JSON reads the raw response

Nov 29 2026 (auto-repair, second pass). On the verification build Realm came back on its own (handshake cleared, 21 shows to Feb 26) but Vancouver Elks Lodge flapped to 0 (held 6 till Dec 7): SiteGround's "One moment, please..." page on both handshakes, then the windowed browser cleared it and loaded the Tribe JSON yet failed with JSONDecodeError at char 33234 — the rendered tab isn't the JSON (HTML entities in page.content()). fetch_headless_json now parses the navigation's raw response body first, then inner_text, then unescaped HTML (test browser_json).

### 75c2c357 — Browser tier: SiteGround captcha wait + capture

Nov 29 2026 (daily feed-health auto-repair). Realm scraped 0 again (held 21 rows till Dec 6): both handshakes got SiteGround's sgcaptcha meta-refresh (202) and the windowed browser returned a page that parsed to 0 rows even after 3af5499e's "one moment" wait. og/health only ever held the handshake page, so the browser's page was unseen. fetch_headless._looks_challenged now keeps waiting while the page sits on /.well-known/sgcaptcha or is titled Robot Challenge/captcha, and tls_rows saves the browser tier's own page as the og/health capture when it yields nothing (test siteground_wait extended). Vancouver Elks Lodge recovered on yesterday's fix (6 shows). The Goodfoot (Cloudflare, held till Dec 6) unchanged — known flapper. Coverage items (short: Al's Den, Haymaker, Hopworks; stale: Strum PDX, The Cazadero, The Scout Wine Bar, The Wild Hare Saloon, Tigardville Station, Wilfs), dark rooms (Arbor Beer Lodge, Ashland Armory, The Reser, Vino Veritas) and quiet ones (Beach Hut Deli, Lyons Den, Spare Room — Spare Room's capture lists only Sept–Nov) NOT verified: web-reader fetches of the venues' own pages were refused again (permission prompt unanswered), so nothing added to SHORT_HORIZON_OK / STALE_OK. Not a Monday, no spot audit.

### 16be787f — TONIGHT picks: popular acts only

Nov 28 2026. Nick: "Music of Hans Zimmer" was the IG pick — wants popular acts, not classical. pick() now skips big-room shows with Deezer buzz under 1,000 (MIN_BUZZ) and SKIP covers music of/tribute/symphony presents/candlelight/nativity/carolers/fundraiser/dueling pianos/covers only/celebration of life. Dry run: Nov 28 IG Zimmer -> Neurosis; Dec 5 Gospel Christmas dropped.

### 3af5499e2 — Browser tier waits out SiteGround's check

Nov 28 2026 (daily feed-health auto-repair). Realm (held 21 rows till Dec 5) and Vancouver Elks Lodge (held 6 till Dec 5, first zero) both hit SiteGround's bot check on the runner: og/health captures show the sgcaptcha meta-refresh (Realm, 202) and the "One moment, please... request is being verified" proof-of-work page (Elks). The handshakes flagged it, but the windowed browser didn't know that title and read the check page immediately (Realm "browser: 0 rows", Elks "JSONDecodeError"). fetch_headless._looks_challenged now waits on "one moment" titles, "request is being verified"/sgcaptcha bodies and mid-reload title errors; test siteground_wait. The Goodfoot (Cloudflare, held till Dec 4) unchanged — known flapper, no new door. Coverage items (short: Al's Den, Haymaker, Hopworks; stale: Strum PDX, The Cazadero, The Scout Wine Bar, The Wild Hare Saloon, Tigardville Station, Wilfs) and dark rooms (Ashland Armory, The Reser, Vino Veritas) NOT verified: all 8 web-reader fetches of the venues' own pages timed out on an unanswered permission prompt again, so nothing added to SHORT_HORIZON_OK / STALE_OK. Not a Monday, no spot audit.

### c5db852c0 — TONIGHT post on Instagram

Nov 26 2026. Nick wanted the daily TONIGHT post on Instagram too. tonight_post.make_card() draws a 1080x1350 picture per night (og/tonight/<date>.jpg: TONIGHT torn banner, poster, act, venue/time, link-in-bio strip; Alfa Slab One in assets/). supabase/schema-ig-tonight.sql: the fb_tonight row keeps the picture URL; ig_tonight_tick() (cron every 5 min, noon-2pm PT) creates the media container and publishes it to the Instagram account linked to the Page (ig_user_id, found by fb_setup_step), retries 4x, emails Nick if not up by 1pm. Needs a Page key with instagram_basic + instagram_content_publish (re-run fb_setup with the app secret left null).

### f8eb9724d — TLS tier names the HTTP status

Nov 26 2026 (daily feed-health auto-repair). Talent Club scraped 0 for the first time (safety net holding 3 rows till Dec 4) with every tier reading only "HTTPError" and no capture, so 404 vs 5xx couldn't be told apart. TLS-tier fetches now name the status ("HTTPError 404", "ChallengeError 403") and the page the runner was served is saved to og/health/; parser unchanged, left to self-heal or be fixed from tomorrow's capture. The Goodfoot (Cloudflare on the runner, held till Dec 3) is still on the 7-day net: its web-reader snapshot is from Nov 10 (stale after 3 days) and could not be refreshed. Coverage items (short: Haymaker, Hopworks; stale: Al's Den, The Cazadero, The Scout Wine Bar, The Wild Hare Saloon, Tigardville Station) and dark rooms (Ashland Armory, The Reser, Theater of the Clouds, Vino Veritas) NOT verified: every web-reader fetch of the venues' own pages was refused again (permission prompt unanswered), so nothing was added to SHORT_HORIZON_OK / STALE_OK. Not a Monday, no spot audit.

### daf28e4da — Newsletter readability, MOVED TO cleanup

Nov 25 2026. Nick: three shows a night has to be easy to read; a Polaris listing said MOVED TO ALADDIN; not sure about the Night by night heading. Newsletter nights are now a cream day bar then one show per row (18px act, venue and time under it); heading gone; header is the torn-flyer image (og/newsletter/header.jpg). build_shows.fix_moved_shows() runs after title cleanup: a "MOVED TO <venue>" listing is dropped if that room already lists the show that night, otherwise it moves there with the note stripped. headline() uses the part after "present(s):".

### 26f877269 — Weekly newsletter (for real)

Nov 25 2026. The Nov 19 newsletter never reached main. newsletter.py (nightly build) writes og/newsletter/latest.html: next 7 nights, 3 photo cards, up to 3 music shows a night (biggest rooms first, comedy and the TONIGHT-post skip list left out, an act only once a week), Liner Notes published in the last 7 days, See every show button, Resend unsubscribe link, footer address. supabase/schema-newsletter.sql: newsletter_tick() (cron every 5 min, acts Thursday 9-11am PT) fetches the page, refuses it unless ros-week is today, sends a Resend broadcast to the Members segment, emails Nick if not out by 10:30.

### cd20a794e — Miracle alert emails

Nov 25 2026. Nick wants every account holder emailed when a miracle goes up, linking to that show's page. supabase/schema-miracle-alerts.sql (run Nov 25): members mirrored into the Resend "Members" segment (trigger + backfill + resend-contact-drain cron), miracle_alert_sweep() every 5 min sends a Resend broadcast (not the 100/day transactional cap) for free posts 10+ min old, one per show, max 3/day, giver account 24h+ old, future shows only, unsubscribe + footer address. The post form now sends show_title/show_venue. Needs vault secrets resend_full_key (Full access key) and resend_members_segment.

### cd6ad7291 — TONIGHT post: huge comedy

Nov 25 2026. Nick: "put in comedy if it's a huge act." tonight_post.py now lets a comedy show be the pick when it's in a top-tier room (Moda, Coliseum, Keller, Schnitz); music wins a tie, and the post ends "GO SEE LIVE COMEDY!". Circus, magic, movie-in-concert and podcasts stay out. Next picks: Jinkx & DeLa (Dec 17), Brad Williams (Jan 8), Nurse John (Jan 15), Jeff Arcuri (Jan 27).

### 6356cdf5a — Daily TONIGHT Facebook post

Nov 25 2026. The daily TONIGHT posts were a hand-queued Planner batch that ran out after Nov 20, so Nov 21-24 were missed; Nick: "We don't want to ever miss a day." tonight_post.py runs in the nightly build and writes og/tonight/posts.json (next 8 nights; biggest room first, then buzz; comedy, talk shows, ballet, movie-in-concert, karaoke etc. left out; no act repeated within 14 nights). supabase/schema-fb-tonight.sql: fb_tonight_tick() on pg_cron every 5 min posts today's entry to the Page through the Graph API at noon PT (app "Rain Or Shows Poster", id 1139798711980377), retries 6x, emails nickpeets@gmail.com via Resend if not up by 1pm or no show. Page key lives only in the vault (fb_page_token), made by fb_setup() from the Graph Explorer key.

### 4070ac206 — Bare "Closed" rows dropped too

Nov 24 2026 (auto-repair, second pass). After 802e3bf5's build the feed still had Starday's "Closed" (Nov 26) and Funhouse Lounge's "CLOSED" (Dec 24); a title that is only "closed" now goes through the gate as well.

### 802e3bf56 — Closure notices and bare holidays aren't shows

Nov 24 2026 (daily feed-health auto-repair). 29 rows in the feed were venue closure notices or bare holiday names ("Closed for Thanksgiving" at Havalina and Haymaker, The 1905's "CLOSED FOR THE HOLIDAYS" run, Tigardville's "Christmas Day"/"New Years Day", McMenamins' "Restaurant Specials To Go", Wild Hare's "Christmas Eve Early Closing"). The not-a-show gate now drops closures, to-go specials and holiday-only titles; music words still rescue a row. Coverage items (short: Havalina, Haymaker, Hopworks; stale: Al's Den, The Cazadero, The Scout Wine Bar, The Wild Hare Saloon, Tigardville Station; dark: The Reser, Theater of the Clouds, Vino Veritas) NOT verified: every web-reader fetch of the venues' own pages was refused this run (permission prompt unanswered), and no health captures exist for these kinds, so nothing was added to SHORT_HORIZON_OK / STALE_OK. shows.json history suggests Havalina/Haymaker/Hopworks post about a month at a time (Haymaker sat at Nov 30 until mid-Nov, then jumped to Dec), but that is not a check of their sites.

### 23a684e44 — Nightly coverage audit (short / stale calendars)

Nov 23 2026 (Nick: "We are missing shows... this should be part of your nightly check"). Polaris and Mississippi sat at ~15 shows, never past 3 weeks, for a month because only page 1 of a paged calendar was read; no alarm fired because the count was steady. Two new health kinds every night: `short` (10+ upcoming, furthest under 30 days out) and `stale` (no newly announced show in 21 days, tracked as `_last_new` in manual_shows.json, seeded from shows.json git history). Dry run: on Nov 20's data it flags Polaris and Mississippi; on Nov 23 it flags Al's Den, Havalina, Haymaker, The Cazadero, The Scout Wine Bar, The Wild Hare Saloon, Tigardville Station for the auto-repair run to check against each venue's own site. Verified-fine rooms go in SHORT_HORIZON_OK / STALE_OK with a dated reason.

### 167656ca — Mississippi/Polaris reads every calendar page

Nov 22 2026 (Nick: December shows missing at Polaris). mississippistudios.com's homepage is page 1 of a paged list (~60 events, about three weeks across both rooms); /full-view/2 through /full-view/6 hold the rest. The source read only page 1, so Polaris Hall stopped at Dec 12 and Mississippi Studios at Dec 11. Source now reads pages 1-8 (enough for the 90-day horizon); pages 2-8 are optional_urls so a page past the end is a quiet note, not a WARN. Parser unchanged; build_shows dedupes across pages.

### 8119597b — Arbor Beer Lodge and Ashland Armory may_be_empty

Nov 22 2026 (daily feed-health auto-repair). Arbor Beer Lodge and Ashland Armory flagged "empty". The runner captures in og/health/ show both pages working with nothing to list: Arbor's /events reads "No upcoming events are currently scheduled." (the Nov 7 card reader still matches the page), and the Armory's Squarespace JSON holds one upcoming show, Dirtwire on Mar 3 2027, past the 90-day window. Both marked may_be_empty with dated comments; parsers unchanged. Vino Veritas (dark 8 days, already may_be_empty), Chehalem Valley Brewing, The Reser and Theater of the Clouds (dark) left alone; the sandbox's web reader couldn't reach any venue page this run.

### cd069ad72 — Realm posters past lazy-load placeholders

Nov 20 2026 (daily feed-health auto-repair). Realm scraped 0 since Nov 19 (Cloudflare ChallengeError on chrome, safari and the windowed browser, both rounds; safety net holding 23 rows till Nov 27) — the same runner-only flap it cleared on its own after Sep 25 and Nov 1, and no alternate door could be checked from the sandbox, so the source is unchanged. Separately, all 23 held rows (and every Realm row back to at least Nov 8) had no poster: the reader took img src first, so a lazy-load placeholder beat data-src. _realm_poster now prefers data-src / data-lazy-src / data-srcset, then srcset, src, the noscript copy and inline background-image, skipping data: URIs and the logo; test realm_poster_check. Takes effect the next time Realm clears. Chehalem Valley Brewing, The Reser and Theater of the Clouds (dark) and Ashland Armory (quiet, nothing posted after Nov 17) left alone.

### 8c4c3ca9 — Alberta Rose reads multi-night runs

Nov 19 2026 (Nick: The Next Waltz missing). Alberta Rose run cards carry no .singleEventDate — just a range ("Fri, Nov 20 - sun, Nov 29") and one .rhp-event-series-dates line per night — so parse_albertarose skipped every run whole: The Next Waltz (Nov 20, 21, 28, 29), White Album Xmas (10 nights), Live Wire, Nitemare B4 Xmas and others. Each night is now its own row with its own show time (Next Waltz Sun Nov 29 is 5 PM); two shows on one night keep the first. Run cards link a /calendar/category/series/ page that the /event/ poster map never keys, so their poster comes from the card's own image. Captured fixture 51 → 80 rows, 80/80 posters; new fixture alberta-rose-series.html.

### 95ff36f3c — Bunk Bar reads its relaunched site's SquadUp payload

Nov 19 2026 (daily feed-health auto-repair). Bunk Bar scraped 0 since Nov 18 (safety net holding 7 rows till Nov 26): the runner's capture showed shows.bunksandwiches.com relaunched with hashed CSS-module names (_1UBMmW_eventCard), so the EventCard_ selector found nothing, while the page still lists 9 shows through April. parse_bunkbar now reads the Next.js flight payload's SquadUp events first (local start_at, SquadUp ticket link, poster, description resolved from its $-reference chunk, age, price, about, sold out — Veaux); show time beats doors in both word orders. The card reader is the fallback, matches both class styles, and converts UTC with America/Los_Angeles instead of a fixed UTC-7, which had held rows an hour off (Seth-Fest 7 PM doors/8 PM show was right only by luck; BASIC showed 9 PM for an 8 PM show). Fixture bunkbar-nov2026.html, test bunkbar_relaunch_check. Chehalem Valley Brewing and Theater of the Clouds (dark) and Ashland Armory (quiet) left alone; the sandbox's web reader couldn't reach their pages this run.

### d7814160d — WonderLove (262 SE Main)

Nov 16 2026. Bar, food cart pod and event venue in the Central Eastside, added at Nick's ask. The calendar is hand-typed Divi cards on wonderlovepdx.com/event-venue/ (date, title, a 'TICKETED || 21+ || 7:00PM-9:00PM || LOUNGE' line, poster, Linktree or Facebook button). Most cards are bar programming: football nights, themed karaoke, vendor markets, mixers and closures are skipped; open mic, comedy (to the Comedy bin), dance parties and NYE are kept. NYE's 24-hour time is read; pre-9 AM times are blanked. Test wonderlove_check.

### 3840260de — The Goodfoot reads a daily web-reader snapshot

Nov 10 2026. 2dda44ac3's verified build still hit Cloudflare's managed check ("Performing security verification") on all five doors, so GitHub's runner can't reach thegoodfoot.com at all, while the site's .ics export (/tec-events-overview/list/?ical=1, plus &tribe-bar-date= for the next window) answers a normal web reader. Stopgap Nick okayed: the daily feed-health task reads the .ics with its web reader, pipes the VEVENTs into goodfoot_snapshot.py, and commits goodfoot_snapshot.json. parse_goodfoot uses it only when every live attempt is walled and only if it is at most 3 days old, with each row validated (thegoodfoot.com event URL, uploads-folder poster, real date); held titles/posters from the API are kept for matching rows. Feed health shows a note while it's in use; a stale snapshot means 0 and the 7-day safety net. Closure notices are no longer listed. First snapshot: 40 listings Nov 10 - Jan 4, all 35 real held shows matched, 5 new (Farnell Newton Dec 22, NYE Yak Attack, Brett's House Party Jan 2, Off the Felt Dec 13, Laugh Basement Jan 4). Tests goodfoot_snapshot_check, goodfoot_doors_check.

### 2dda44ac3 — The Goodfoot rotates doors through Cloudflare

Nov 10 2026 (feed-health auto-repair, Nick: "fix it"). The Goodfoot scraped 0 since Nov 6 (safety net holding 36 rows till Nov 14): all five windowed-browser attempts hit the Cloudflare challenge on the runner every day, while the site, its events list and the Tribe REST API all answered normally from outside. Attempts now rotate: the browser's native user agent first (the fixed Chrome/128 UA contradicts the newer Chromium's sec-ch-ua hints), thegoodfoot.com and www., 40 s wait. Entry page is /events/list/; if it clears but the API is walled, the list's Event JSON-LD is read. Rows now carry price and about; a midnight start falls back to the title's "(9pm Doors)". A challenge page the runner ends on is saved to og/health/ and its title goes in the health note. Test goodfoot_doors_check.

### 1fa31be34 — Switchback posters: read the iCal as CRLF

Nov 8 2026 (auto-repair, second attempt). The verify build after 2369faa38 brought Switchback back from 2 to 13 shows with blurbs, ages and Free, but 0 posters: the live Google iCal is CRLF and the ATTACH regex's "$" never matched before "\r"; the fixture test missed it because the loader reads in text mode. _sb_extras normalises CRLF; switchback_crlf_check reads the fixture raw and requires 13 posters.

### 2369faa38 — Switchback reads its Music Calendar's plain act names

Nov 8 2026 (daily feed-health auto-repair). Switchback Saloon scraped 0 since Nov 6 (safety net holding 2 rows till Nov 14): the runner's capture showed the Music Calendar iCal is the live schedule again, with plain act names ("Wavicle & Electric Prophet", "Salt Slug") and no "Live Music:" prefix, so the filter dropped everything. Every one-off event in the Music Calendar is now a listing (World Cup / trivia-type lines and the weekly Country Co Op and La Playa open mic skipped, including RECURRENCE-ID overrides); the prefix filter stays for Special Events. Rows now carry the description as about, age/price from it ("Free admission 21+"), and the Drive poster attachment as a drive.google.com/thumbnail URL (not verifiable from the sandbox; cards fall back if it doesn't load). Fixture switchback-music-nov2026.ics, 50 rows. Winona Grange (DNS failure on the runner, first day, held till Nov 15) left to self-heal; The Goodfoot (Cloudflare headless challenge, known flapper), Brunish/Chehalem Valley/Theater of the Clouds (dark) and The Lyons Den (quiet) left alone.

### 333694396 — Arbor Beer Lodge WordPress cards; Spare Room titles

Nov 7 2026 (daily auto-repair). Arbor's site moved to WordPress and the Squarespace JSON URL now serves HTML, so the reader found nothing (health: empty). New _arbor_cards reads poster, act (out of "Live Music with X at Arbor Beer Lodge!"), date, time, cover and age from each card; trivia/putting/happy hour skipped; JSON path kept. Fixture arbor-wp-events.html, test arbor_wp_check. Spare Room titles lose a trailing " -" and get their mangled en dash back.

### d8944030a — Spare Room run-on entries crashed the build

Nov 7 2026 (daily auto-repair). The 14:07 UTC Refresh listings run failed: Spare Room's November page runs several dated entries into one <li>, so the parser made the whole month one show; its slug was too long for a filename and seo_pages.write raised OSError (File name too long), so no feed was committed. parse_spareroom now splits each <li> at every month-day start and strips "no cover"; seo_pages.write skips any page name over 200 bytes with a note instead of crashing. Test spare_room_runon_check. Markup is synthetic (the crash text's shape) — the venue host is unreachable from the sandbox.

### 49472f695 — Sign in with Google / Apple

Nov 6 2026. Continue with Google / Continue with Apple on the sign-in sheet; buttons appear per provider as it's switched on in Supabase (GET /auth/v1/settings). Return trip lands on / (already allowlisted); the page you left is kept in sessionStorage (ros_oauth_back, 15 min) and reopened; first-timers with an auto handle get the header menu opened. SQL schema-oauth-names.sql: handle_new_user names accounts from display_name -> full_name -> name -> email (not Apple relay) -> 'New user'.

### 4648097f3 — Miracles chip no longer scrolls on desktop

Nov 6 2026 (Nick: clicking the gold bar on desktop sent him to the bottom of the page). Show-page jump pulses the Miracles box (.tx-pulse) when it's already in view; scrolls only when off screen. Chip text: 'claim at right →' at 900px+, 'claim below' under.

### 657501c9e — Show edits: inline on show pages

Nov 6 2026 (built Oct 28; that block never landed). Moderators get Edit details on a show page: title, time, price, age, link (Tickets button), about line. Table show_edits + RPCs show_edits_all / set_show_edit (supabase/schema-show-edits.sql). Applied live and by the build after dedupe; the row keeps its address via slugPin and the venue values in seOrig (Reset).

### 1e8432d5d — Ezra Meredith at Switchback moves to 8 PM

Nov 5 2026. Nick: the Nov 7 Ezra Meredith w/ Morgan Geer (Drunken Prayer) show is now at 8 PM in place of Taylor Kingman's. Hand row time 10:00 PM -> 8:00 PM; slug unchanged.

### ca0178d49 — The Get Down reads its relaunched site

Nov 4 2026 (daily feed-health auto-repair). The Get Down scraped 0 since Nov 3 (safety net holding 24 rows till Nov 11): the runner's capture showed thegetdownpdx.com relaunched on Next.js, with an empty card grid that the browser fills from /api/collections?slug=events. parse_getdown now reads that API, unions it with the homepage's schema.org Event JSON-LD (25 shows in the capture, all with posters, Tixr links, prices, show times converted from UTC; Members Only marked sold out), and keeps the old Webflow card reader as a fallback. The Goodfoot (Cloudflare headless challenge, held till Nov 10) left alone as the known flapper; Brunish, Chehalem Valley and Theater of the Clouds (dark) and the three quiet rooms left alone.

### da1576741 — Spare Room: no November page yet reads as quiet

Nov 2 2026 (auto-repair, second attempt). The verify build after 948f846 captured events.htm: it still links only oct2026.htm and sept2026.htm, so the venue hasn't posted November (not a renamed file). With nothing linked for this month or later, the reader follows the newest past month, so feed health says "nothing upcoming posted yet" (quiet) instead of "page shape likely changed". November rows will appear on the first build after they post a month page, under either the guessed name or whatever events.htm links. The Headliners Club (one-off 500 from its Tribe API, held till Nov 10) left alone.

### 948f846cc — Spare Room follows month links from events.htm

Nov 2 2026 (daily feed-health auto-repair). Spare Room was at 0: nov2026.htm 404s two days into November (October's page was up by Sep 29) and the 404 left it off feed health entirely. The source now also fetches events.htm last and follows any month-page link on it for this month or later that the guessed filenames miss; if it still comes back empty, events.htm is saved to og/health/ for the next run. The Goodfoot (Cloudflare headless challenge, held till Nov 9), Brunish and Chehalem Valley (dark, quiet) and the three quiet rooms from yesterday left alone.

### ef7f3b4e9 — All-past venue pages read as quiet

Nov 1 2026 (daily feed-health auto-repair). Lyons Den, Arbor Beer Lodge and Beach Hut Tigard flagged "empty -- page shape likely changed"; the runner captures showed working pages with nothing posted past Oct 31. Those readers now hand back recent past rows when nothing is upcoming, so health reads "nothing upcoming posted yet" (quiet). Beach Hut dates use _next_date (infer_year sent October to 2027). Realm (Cloudflare on the runner, held till Nov 8), Spare Room (nov2026.htm 404, not posted yet) and the dark rooms left alone.

### 2c16dca86 — Helium sold out per showtime

Oct 31 2026. Taylor Tomlinson sold out, card showed nothing. Only the bill's /events/<id> page marks each set; parse_helium now reads it and stamps soldOut per (date, time). Two-set nights are sold out only when both are. Suite case + fixtures/helium-event-sold.html.

### 904605d2 — Search pages Google can read

Oct 30 2026. Nick: "what's happening in portland tonight" doesn't find the site. Cause: every /show/ and /venue/ page script-redirected to /#/..., which Google follows, so all of them collapsed into the homepage (which has no listings in its HTML). seo_pages.py now writes real pages: show pages with schema.org Event markup, venue pages with every upcoming show, /venue/ index, and nightly hubs /show/tonight/, /show/this-week/, /show/this-weekend/. Facebook/Instagram/?ref= visitors still jump into the app. Sitemap: hubs + lastmod. Homepage: title, WebSite markup, footer links to the hubs.

### daa71094f — Showdown walks every page, skips a dead one

Oct 30 2026 (auto-repair, second attempt). The verify build after dc67747 named the cause: showdownpdx.com 504s on deeper pages (page 3 failed twice; 20 of ~52). The reader now walks /page/2/../page/<last>/ from page one's pager, three tries a page, skipping a page that still fails rather than ending the walk; two dead pages in a row stops. Old rel=next walk kept as fallback.

### dc67747f3 — Showdown paging retries and reports early stops

Oct 30 2026 (daily feed-health auto-repair). Showdown Saloon scraped 10 vs usual ~52: page one parsed, the page walk stopped silently (a failed page fetch was swallowed); safety net held 41 rows. Failed pages now retry once; an early stop writes its reason to feed health ('why', now on partial items too) and saves page one to og/health/. The Goodfoot (Cloudflare headless challenge, known flapper) and Brunish/The Old Church (dark, quiet rooms) left alone.

### 188b0f5 — Holocene/JLR/Hopworks fixes; failure captures for auto-repair

Oct 29 2026. Holocene relaunched its calendar (article.crow cards): date from the event link, time/age, Etix tickets, sold out, decoded 1200w Etix posters. Jack London Revue -> www. (bare domain's TLS broke). Hopworks moved to the TLS tier (runner 403). Chehalem Valley and Montavilla Station marked may_be_empty. Empty sources now leave the runner's page in og/health/ (+ index.json) for the daily auto-repair task (Nick: fix feed health without prompting).

### 5c3008b3 — Switchback Nov 7 retitled

Oct 28 2026. Nick's billing: "Ezra Meredith w/ Morgan Geer (Drunken Prayer)" (hand-added row + dated rename).

### f2732c5a — Hand-added Switchback pop-up, Nov 7

Oct 28 2026. Pop-up show not on Switchback's calendar (Nick): Nov 7 10 PM, Ezra Meredith & The Deer Lodge All Stars with Morgan Geer (Drunken Prayer), Free. _hand row in manual_shows.json, kept forever.

### b73eb595 — Dated title rename: Switchback Nov 7

Oct 28 2026. TITLE_RENAMES keys can now be (venue, title, date) for one show; the dated key wins over a plain (venue, title). First entry, from The Deer Lodge's poster (Nick): Switchback Saloon, Nov 7 10 PM, "Ezra Meredith" -> "Ezra Meredith & The Deer Lodge All Stars with Morgan Geer (Drunken Prayer)". Other Ezra nights unchanged.

### 30c7bd9a — Kelly's Olympian rebuilt-site reader

Oct 28 2026. Nick hit a 404 from a Kelly's show on ROS (The Neon Prairie Dogs, Oct 27). Kelly's reopened Oct 27 on a rebuilt site: the WordPress/Tribe feed and every /show/<slug>/ page are gone, so the scraper had been zero since Oct 23 and the safety net was holding 9 rows whose links all 404ed. parse_kellys_olympian now reads the server-rendered /shows page (one <article> per show; no year, inferred; Postponed/Cancelled badge skipped; Eventbrite link as ticketUrl; venueUrl is /shows; '$10 advance, $15 day of show' kept as adv/day-of; with/Featuring lineup on the title; comedy tagged). Live run from the Codespace: chrome handshake cleared, 26 rows. Fixture kellys-shows.html (captured Oct 28, 20 rows on the Sep 14 test clock) replaces kellys-tribe.json.

### e6740f1a — Squarespace show links fixed

Oct 27 2026. A reader (Steve Keller, Oct 21) found Tickets buttons going to error pages. _sqs_json_rows added Squarespace's site-root fullUrl to a base that already held the events path, so links at Hoku Events, Swan Dive, HiFi Wine Bar, Vino Veritas and The Lyons Den pointed at /events/events/<slug> and 404ed (69 upcoming, 65 archived). Now joined to the site origin; archive.json links repaired once (link fields only).

### 9417fd6e — Miracles stand out

Oct 21 2026 (first real miracle: 2 free tickets, NICE AS F*#K at Wonder Ballroom, Oct 22). loadMiracles() reads ticket_posts and handoff_counts_for_posts once per feed load (MIRACLES[slug] = tickets left). Gold chip on cards, gold Claim bar at the top of the plain home feed, gold line on the show page header, Miracles section outlined; chip/bar clicks scroll to the section ([data-go-miracles]).

### 9c8af7dd — Nathan Earle at B-Side Records

Oct 21 2026: new venue B-Side Records & Vintage (10801 SE Main St, Milwaukie) in VENUE_INFO. One hand row from a Facebook post: Nathan Earle w/ Ned and Wendy The Band at The Riff, Fri Oct 23, 7-9 PM, $10.

### abb046e5 — Bernese Mountain Series shows

Oct 17 2026: 8 hand-added rows in manual_shows.json from Kerstan's list (Poor Man's Whiskey Oct 23 through Shelby Means Mar 11 2027). No times given. Each shows More info with her email; open to everyone, on her request.

### 1ac40a42 — Bernese Mountain Series, reserve by email

Oct 17 2026: Bernese Mountain Series added to VENUE_INFO (Lake Oswego; address is the city, since shows may be at a home). New VENUE_RESERVE_EMAIL in build_shows.py: rows at that venue with no link get `reserveEmail`; the show page shows a More info button that reveals "By reservation — email …" with a Copy button. No mailto, on Nick's call. Shows come in through the Submit form.

### a807436a — Portland's Folk Festival 2027

Oct 13 2026: festival `portlands-folk-festival-2027` (Crystal Ballroom, Jan 29–30 2027, all ages), one row per day, first-wave bill, from McMenamins' own event pages. `festival_apply` folds a venue row named for the festival (same venue + date) into the set so the night is never listed twice; the set keeps its slug.

### f7331b6a — Heating Up widens its window instead of vanishing

Oct 13 2026: when fewer than 5 shows qualify on the last 7 days of hearts and going marks, Heating Up widens to 14, then 30 days, and the banner says which. New RPC `show_heat_windows` (supabase/schema-heating-up-windows.sql); falls back to `show_heat` if it is not installed.

### c70a8280 — Britt and Cuthbert marked seasonal

Oct 13 2026: both outdoor sheds are off-season, so Feed health stops listing them as dark. Added to SEASONAL_VENUES in scrape_venues.py.

### (this commit) — Handoff count hidden from profiles

Nick, Sep 21 2026: take "0 handoffs" off profiles until we know what handoffs are for and how to present them. The profile header now reads followers · following only. Nothing else changed: the `handoff_count` RPC and the Stage 5 reputation badge code stay in place, and the line is left commented out in `renderProfileRoute()` in `index.html`. Open question before restoring it: a handoff is a completed free ticket pass through Miracles, so the count only means something once people know the exchange exists; restore it with a short explanation (or show it only when it is above zero).

### b8430630 — Share pages: link previews now show the poster

Removed `<meta http-equiv="refresh">` from the clean-URL shell in `build_shows.py` and from every existing `show/`, `venue/`, `festival/` page. Facebook's crawler followed it to `/#/…` (the homepage) and took the logo; confirmed in the Sharing Debugger before the fix. The `location.replace` script still sends people to the app.

### e337a90 — Nav reconciled with the Aug 23 design refresh: divider dropped, mobile Browse dropdown, unified header menu

Second presentation-layer pass over the nav, reconciling what shipped in
`fe736a7` with the Aug 23, 2026 refresh of the design doc. The doc's
product-logic text was unchanged in that refresh; only the screens moved.
`index.html` only — no pipeline, data, or filter-logic changes.

- **Divider removed in favour of pill weight.** `.ctl-divider` is gone. The
  two kinds of row-2 control are now distinguished the way the new doc
  distinguishes them: "when" pills (Tonight / This Week / Picks) fill solid
  when active, "narrow by" pills (Venues / Festivals / Comedy) stay outlined
  with a lighter highlight. No physical rule between the groups.
- **Toggle switches restyled, not removed.** Neither pill kind shows a switch
  in the new doc. The `.toggle` span is restyled to cover the whole pill
  (`position:absolute;inset:0`, transparent) instead of being deleted — same
  element, same id, same listener. Checked first that clicking pill *text*
  never worked (only the 34×18 switch was ever the hit target), so removing
  the switch outright would have made every row-2 pill unclickable.
- **Wrap math re-checked rather than assumed.** With the switch out of layout
  flow every pill is narrower, and 980–1280px no longer wraps at all — so the
  original wrap bug is moot in that range. `.ctl-group` is still required
  though: the same split (Venues stranded with the time pills while
  Festivals/Comedy orphan onto their own line) returns at ~780–850px without
  it, confirmed by A/B test against a `display:contents` variant. The rule
  stays; its comment now records the new danger zone.
- **Mobile Browse dropdown.** Venues / Festivals / Comedy collapse into a
  single "Browse" select on narrow screens, replacing the 2-column pill pair.
  It re-triggers the existing `#venuesToggle` / `#comedyToggle` click handlers
  rather than reimplementing view/filter logic, and a sync block at the top of
  `render()` keeps the select's displayed value matched to actual state however
  that state changed (pill click, Reset, Venues auto-clear, etc).
- **Festivals stays disabled — deliberate deviation.** The Aug 23 mockup shows
  Festivals as an active tab. It remains a dimmed "Coming soon" placeholder
  here, on both desktop and inside the Browse dropdown, with no click handler
  and no state variable, because there is still no festival object in the data
  (multi-day events are individually-titled rows like "… Festival — Day 1").
  Recorded as an intentional divergence from the visual reference, not an
  oversight.
- **Header menus merged.** The quick-menu and the sign-in-gated account menu
  are now one dropdown behind a single trigger. Saved and Following remain
  available while signed out — they are `localStorage`-backed
  (`portlandlive:favorites`), not account-gated — and only the "Signed in as
  &lt;name&gt;" line and Log out are gated to a signed-in session.
  `#authSignInBtn` and `#authLogoutBtn` are the exact elements `auth.js`
  manages, relocated into the merged menu rather than rebuilt. The retired
  `#authCorner` / `#authUserPill` / `#authMenuBtn` / `#authMenu` shells stay in
  the DOM (empty, hidden) because `auth.js` resolves all six ids once at load
  and calls `.hidden` on them directly — deleting any would throw. A
  `MutationObserver` mirrors `#authSignInBtn`'s hidden flag onto
  `#authLogoutBtn`, which never needed a gate of its own before (it used to
  live inside the always-signed-in-only `#authUserPill`). `auth.js` itself is
  untouched.
  - *Not added:* "Your stubs" and "Account settings" menu items. The design
    doc shows them; neither is a built feature, and the stub shelf already
    renders inside the Saved view, so adding them would mean menu entries
    pointing at nothing. Same call as Festivals above. Revisit when there is
    a real destination for each.
- **Fixed a CSS specificity bug found while reviewing this pass's own
  screenshots.** The pre-existing `.toggle.on{background:var(--rust)}` rule
  (used by the quick-menu's real switches) ties on specificity with the new
  transparent-toggle rule and sits later in source, so it won — painting a
  solid rust block across the entire pill whenever a row-2 pill went active
  and hiding the label text completely. Overridden with
  `.pill-when`/`.pill-narrow`-scoped `.toggle.on` selectors rather than by
  reordering the stylesheet, so the fix does not depend on source position.

Verified at 980 / 1000 / 1100 / 1280px and mobile: active-state rendering for
all three "when" pills and both live "narrow by" pills, Browse dropdown wiring
including the disabled Festivals option and the blank-option reset,
neighborhood grouping output unchanged, Saved/Following working signed-out, and
Log out correctly hidden signed-out and shown in a simulated signed-in DOM. The
mobile header trigger was re-checked for the pass-1 hero-headline collision: its
box overlaps `.eyebrow`'s wide centred text box, but a real click lands on the
button and opens the menu, so the pass-1 top-left relocation hack was dropped.
Sign In itself was not exercisable in the sandbox — supabase-js cannot load
without network — and was checked against the live site after deploy instead.

### fe736a7 — Nav bar restructure: two-row split, Sort dropdown, Festivals placeholder, Saved/Following to quick-menu

First pass bootstrapping the Aug 2026 design doc into the existing control bar.
`index.html` only.

- Row 1: search + a new Sort dropdown (Date default, Neighborhood option),
  replacing the standalone By Neighborhood toggle. Selecting Neighborhood
  re-triggers the existing `#byHoodToggle` click handler (kept in the DOM,
  hidden) rather than reimplementing it, so the day/neighborhood grouping logic
  is untouched.
- Row 2: Tonight | This Week | Picks, a divider, then Venues | Festivals |
  Comedy. Festivals shipped as a disabled "Coming soon" placeholder with no
  handler and no state, since no festival object exists in the data.
- Fixed a row-2 wrap bug found mid-pass: at the 920px control-bar cap,
  Venues/Festivals/Comedy could split across lines. Grouped them plus the
  divider into a `nowrap` inner flex container (`.ctl-group`) that wraps as one
  atomic unit, neutralised via `display:contents` in the 600px mobile query so
  the mobile 2-column grid is unaffected.
- Saved and Following moved out of the control bar into a new always-visible
  quick-menu, built fresh rather than folded into the sign-in-gated account
  menu, since both are `localStorage`-backed and work without an account.

*Log hygiene note:* this entry was written after the fact. The commit was
authored locally as `e7bbab6` but reached `main` through a different path and
landed as **`fe736a7`** — the two are byte-identical for `index.html` (verified
by `git diff e7bbab6:index.html origin/main:index.html`, empty). The local
BUILDLOG commit referencing `e7bbab6` never reached `main`, so no stale hash was
ever published; `fe736a7` above is the only correct reference for this change.

### 2c2058a -- fix: Havalina scraper was silently dead (undefined _ASP_PDT), plus pagination follow

Havalina (havalinapdx.com), and 7 other Squarespace-derived parsers
including Alberta Street Pub, called .astimezone(_ASP_PDT) -- a name
that was never assigned anywhere in scrape_venues.py. Every real run
raised NameError, caught silently by scrape()'s per-source
try/except, so Havalina contributed zero scraped rows every day.
shows.json kept showing a plausible-looking Havalina calendar only
because manual_shows.json still held old data from before this broke.

Fix: define _ASP_PDT (America/Los_Angeles via zoneinfo, crude -7:00
fallback if tzdata is missing -- same pattern as _laurel_pacific()).
Also rewrote parse_havalina to follow Squarespace's
pagination.nextPageUrl (re-appending format=json, which Squarespace
omits on page 2+) instead of reading only page 1, so a fuller
calendar isn't silently capped -- verified live this does not change
today's count: Havalina's real upcoming calendar is exactly 36 shows
(2026-08-19 - 2026-09-13); page 2 correctly returns nothing further.

Verified live against havalinapdx.com/events?format=json, then via
python3 scrape_venues.py && python3 build_shows.py: 1286 shows across
46 venues (was 1288). BASELINE ALERT fired for Havalina (spike vs a
near-zero trailing average) and for Laurelthirst (same) -- expected,
both venues' history was depressed by the same class of bug; not
suppressed. Unrelated pre-existing alerts this run (Barrel Room and
Hawthorne Theatre at 0, Main Street at 0, Pioneer Courthouse Square
spike, Kelly's Olympian / McMenamins Edgefield sustained decline) are
out of scope and untouched.
### 8190e39 — Permanent per-show pages (`#/show/<slug>`)

Every show — upcoming or past — now gets a permanent page at `#/show/<slug>`, hash-routed inside `index.html`. No new files, no build-step change.

- **Slug is a JS port of `make_slug()`/`_norm_key()`/`clean_title()`** from `build_shows.py`, verified 0 mismatches against every entry in `archive.json` (75) and every entry in `shows.json` (1288) before it was wired into routing.
- **Resolution order:** `shows.json` (upcoming) first, then `archive.json` (past) — lazy-loaded only when a show isn't in the live feed, never on initial page load.
- **Upcoming state:** Tickets, Save (♥), and Share ("Who's in?") — the existing components, unchanged. Share links now point at the permanent slug URL instead of the old ephemeral `#show-{id}` anchor; old shared links keep working via the untouched `wiDeepLink` handler.
- **Past state:** no ticket link. An "I was there" button mints a stub into the existing stub shelf (dedupe by title|venue|date), flipping to a disabled "On your shelf" state once claimed — closes the whim-show gap, where a show nobody pre-saved had no path to becoming a stub.
- Every card in the feed now links to its page; the old `#show-{id}` in-page scroll-highlight is preserved untouched for anyone holding an old link.
- Unknown slugs render a friendly not-found state — never a blank page or console error. Cold load, back/forward, and fast re-entrant hash changes (navigating away while `archive.json` is still in flight) are all handled.
- A clearly labeled placeholder for future social features (comments, who's going, ticket exchange) is in place — not built.

**Verified against the live site, not just fixtures.** Built and run through a 24-check Playwright suite locally first (cold-load upcoming/past/not-found, stub minting + persistence, card-click navigation, browser back/forward, old-anchor backward compat, share-link generation) before ever touching the real repo. Merged to `main` via #2, then confirmed against `https://shows.nickpeets.com/` fetched fresh and cache-busted: byte-for-byte SHA-256 match with the locally-tested file, and both an upcoming and a past show page render correctly in production with zero console errors.

### f98fe2b — Layer 5: an independent feed canary that fails on purpose

The 32-day outage was not a monitoring gap so much as a *notification* gap: the pipeline did raise signals, into an Actions log nobody reads. `.github/workflows/canary.yml` closes that by turning a health check into a workflow failure — because GitHub emails the repository owner when a scheduled workflow fails. **The failure is the notification.**

- **Separate file, on purpose.** If `main.yml` is disabled, broken, or deleted, the canary keeps watching. A monitor that shares a failure mode with the thing it monitors is not a monitor.
- **It checks the PUBLISHED feed**, `https://shows.nickpeets.com/shows.json`, not the repo — so it also catches a Pages deploy that silently stopped updating even while commits keep landing on main.
- **Fails when:** the fetch fails, `generated` is more than `MAX_AGE_HOURS = 48` old (two missed daily runs), or the feed carries fewer than `MIN_SHOWS = 600` (the same floor as Layer 1). A missing or unparseable `generated` is also a failure — silence is not health.
- **Schedule: `0 20 * * *`**, 20:00 UTC daily, ~6 hours after the 14:00 UTC refresh — late enough that a slow or retried run is not mistaken for a dead one.
- **Python standard library only.** No `pip install`, so the alarm cannot go dark because a dependency moved.
- **`workflow_dispatch` input `simulate` (`stale` | `low` | `fetchfail`)** forces each failure condition on demand, so the alarm can be proven to ring without waiting for a real outage.

**Gap closed: proven against the live feed, not fixtures.** The canary had previously only been exercised against `file://` fixtures. All four modes were dispatched against `main` at 64c14b9 and behaved exactly as specified:

| Run | Mode | Result | Log evidence |
|---|---|---|---|
| #1 | `stale` | **RED** (7s) | `PROBLEM: live feed is 9.0 days old ...; the daily refresh has not published in over 48h` |
| #2 | `low` | **RED** (10s) | `PROBLEM: live feed has 0 shows, below the floor of 600` |
| #3 | `fetchfail` | **RED** (7s) | `PROBLEM: SIMULATED: feed could not be fetched` |
| #4 | *(none — live)* | **GREEN** (10s) | `live feed: 1239 shows, generated '2026-08-19T19:38:19+00:00'` / `feed age: 2.7 hours (limit 48)` / `CANARY OK` |

Every red run emitted the `::error::FEED CANARY FAILED - the live listings feed is unhealthy` annotation and exited 1; each failed for its own intended reason rather than a shared YAML or runtime fault, which is the point of testing the three modes separately.

**Incidental confirmation.** Run #4 read 1239 shows and a 2.7-hour-old timestamp off the published feed — byte-matching the repo's `shows.json` (`generated 2026-08-19T19:38:19+00:00`, 1239 shows across 46 venues). The Pages deploy and main are in sync, and the calibration these five layers were tuned against is the calibration actually being served.

**Alert channel is live.** Actions email notifications are enabled for the owner (Email, failed-workflows-only), so a red canary sends GitHub's standard run-failure mail — subject `[nickpeets/portlandlive] Run failed: Feed canary - main (<sha>)` — carrying the annotation text above. Nothing else in this repo needs to be watched by hand for the feed to stay honest.

### 9e30a23 — Layer 4: staleness banner on the live site

For 32 days the site presented month-old listings as current, because nothing in the page had any opinion about the age of the data it was rendering. `index.html` now tells on itself.

- **On load, `showStalenessBanner()` compares `shows.json`'s `generated` stamp to now.** Older than `STALE_AFTER_DAYS = 3` and a quiet amber banner appears above the hero: *"Listings may be out of date — last updated &lt;date&gt;."* Fresh data leaves it hidden.
- **Three days, not one.** The feed rebuilds daily, so a one-day threshold would cry wolf on any single missed run; three days means two consecutive failures — a pattern, not a hiccup.
- **It can never break the page.** The whole body is wrapped in `try/catch`, the element is `hidden` by default in markup so the failure mode is an invisible banner rather than a false one, and a null, missing, or unparseable `generated` value returns early with no throw (`!(d instanceof Date) || isNaN(d)`).
- **Styling is deliberately quiet** — amber `#fff4e5` on `#5a3e00`, one line, `role="status"` / `aria-live="polite"` so screen readers announce it without stealing focus. It informs; it does not alarm.

This is the only one of the five layers a visitor can see. The other four tell Nick something is wrong; this one tells the people actually reading the listings.

### 85df697 — Layer 3: retention expiry + per-venue staleness report

When a venue scrapes zero, its previous listings are retained in `manual_shows.json`. That is right for a transient blip — Kelly's Olympian scraped zero once behind an anti-bot challenge and recovered with real data on the next run — and wrong for a source that is permanently gone. Barrel Room migrated off its old site and served 44 fossil listings for 32 days because retention had no expiry.

- **Retained entries now expire after `_RETENTION_MAX_ZERO_RUNS = 5` consecutive zero-scrape runs**, after which the venue goes honest-empty rather than continuing to serve a snapshot of a dead source.
- **Why N = 5, and why N < 10 is a hard coupling constraint.** The DROPPED-TO-0 alert is computed against a 10-run trailing average, so it decays to silence as that window fills with zeros. If retention outlived the window, fossils would outlive their own alarm — which is exactly what happened to Barrel Room. Retention must die while the alert is still loud. N = 5 also leaves four runs of slack over Kelly's observed 1-zero transient.
- **Safety rule (critical): only venues that have EVER scraped successfully can expire.** A venue whose entire baseline history is zeros was never scraped at all, which means its rows in `manual_shows.json` are genuinely hand-added — festival dates, one-off listings — and must never be deleted. `retention_status()` skips any venue with no positive entry in its history.
- **Per-venue staleness report each run.** `SERVING RETAINED DATA` lists every venue being served from a previous scrape with a countdown (`n/5 zero runs before entries expire`); `RETENTION EXPIRED` lists venues just dropped. This is a standing signal that does not decay, unlike the trailing-average alert it backstops.

**Verified against the live `venue_baselines.json`.** Barrel Room, Hawthorne Theatre and Main Street report as retained at 2/5 zero runs; Ponderosa Lounge & Grill (`[0]*10`, never successfully scraped) is correctly held as hand-added and exempt from expiry; nothing expires this run.

### e73bfb5 — Layer 2: slope-aware sustained-decline alarm

`check_baselines()` in `scrape_venues.py` previously alarmed on only two shapes: a venue dropping to zero, or a single-run swing beyond ±60% of its trailing average. A scraper that bleeds slowly — a pagination selector that stops finding page 2, a feed that quietly truncates — slides under both forever. Laurelthirst went 34 → 25 (−23.5%) without a peep.

- **Fires when all three hold:** trailing average ≥ 10 shows (`_DECLINE_MIN_AVG`, so ±2 shows at a small venue is not a trend), ≥ 3 separate declining steps (`_DECLINE_MIN_STEPS`, so one dip cannot trip it), and cumulative loss ≥ 20% versus the start of the window (`_DECLINE_CUM_PCT`). A minimum window of 5 runs (`_DECLINE_MIN_WINDOW`) is required before any judgement is made.
- **Why 20% and not 25%.** At 25% the Laurelthirst 34 → 25 bleed — the exact case this check exists to catch — stays silent. Thresholds 15/18/20/22/25 were swept against the real 10-run windows in `venue_baselines.json`; 20 sits in the middle of the stable band, with zero false positives on flat, noisy, rising, or small-venue series.
- **Existing checks kept.** Drop-to-zero and the ±60% single-run rule are unchanged; the new detector is additive, and all alerts print through the same block.

**What it flags today.** Two venues, both real: **Barrel Room** `[76,71,71,71,71,71,70,70,0,0]` (−100%, already known dead) and **McMenamins Edgefield** `[18,18,18,18,17,16,16,16,6,6]` (−67%, 3 declining steps) — a genuine decline that no existing alarm had ever surfaced and that should be investigated as a parser regression. Every other venue in the file stays quiet, including the spiky ones (Havalina 11 → 36, Arlene Schnitzer 24 → 37) and the tiny ones (Al's Den, Brunish Theatre).

### bce596d + e60adb9 — Layer 1: build-side hard-fail guardrails

`build_shows.py` now refuses to publish a catastrophically degraded feed. Two checks run in `guard_build()` **before** `shows.json` is written, so a bad build leaves the last good feed in place and fails the run RED instead of quietly replacing a healthy feed with a gutted one.

- **Floor: `MIN_TOTAL_SHOWS = 600`.** Calibrated against the healthy run of 1239 upcoming shows across 46 venues (48% of it) and against the lowest healthy run observed, 1070 (56% of it). Loose enough that seasonal troughs and single-scraper hiccups never trip it; tight enough that losing half the feed does.
- **Blast radius: `MAX_NEW_ZERO_VENUES = 3`.** Fails when *more than* three previously-nonzero venues drop to zero in a single build — the signature of a shared-dependency break (a parser library, a user-agent block, a CitySpark-style backend change) rather than one venue going quiet. Observed newly-zero-per-run history is 0,0,0,0,0,1,2,4.
- **Failure is loud and terminal.** `::error::BUILD GUARD FAILED` annotation, each fatal reason printed, `sys.exit(1)`. The Build step in `main.yml` has no `continue-on-error`, so a guard failure fails the job, which — with the owner's Actions email notifications on failed workflows — reaches a human.
- **Ordering matters.** The guard reads the *existing* `shows.json` from disk for its per-venue comparison and runs before the write; if that file is unreadable the zero-drop check is skipped with a notice rather than throwing, and the floor check still applies.

**Correction (e60adb9).** The comparison originally shipped as `>=`, which failed the build at exactly three newly-zero venues — one venue stricter than the constant's name and the calibration both intend. Now `>`: three passes with an under-limit notice, four fails.

**Verification.** Against the live 1239-show feed: unmodified feed passes; 599 shows trips the floor; 600 passes it; 2 and 3 newly-zero venues pass, 4 and 5 fail.

### 6ac9884 — Fix pipeline push: stage archive.json + fail run on exhausted push retries

The daily **Refresh listings** workflow reported green every day from 2026-07-19 onward while silently discarding its own work. 32 consecutive runs scraped, built, and committed a fresh feed, then failed to push it — and exited 0 anyway. The live site served 2026-07-18 listings for a month behind an unbroken wall of green checkmarks in Actions.

- **Root cause: the workflow did not know about the file its own build step creates.** The "Commit if changed" step staged an explicit three-file list — `shows.json`, `manual_shows.json`, `venue_baselines.json`. On 2026-07-19 the append-only archive shipped (4d41f78) and `build_shows.py` began writing a fourth file, `archive.json`, on every run: `archive_past_shows()` re-stamps `data["generated"]` and writes unconditionally, so the file is dirty after every build even when zero shows are added. It was never staged, so it sat as an unstaged tracked modification — and `git pull --rebase origin main` refuses to run with unstaged changes (`error: cannot rebase: You have unstaged changes`). Every push attempt died at the rebase, before it ever reached the remote.
- **Timeline is exact.** Last successful bot commit 77e4fb4 (2026-07-18). Archive engine landed 4d41f78 (2026-07-19 05:17 UTC). `main.yml` last modified 2026-06-17 — never updated for the new file. The first scheduled run *after* the archive landed was the first to fail, and every run since failed identically. 32 days of scraped data discarded.
- **Second bug: the retry loop reported success on total failure.** GitHub Actions runs `run:` blocks under `bash -e`, and `set -e` exempts any command that is not the last in an `&&` list. So `git pull --rebase origin main && git push && break` could fail all three attempts without aborting the step — and the last command actually executed was `sleep 5`, exit 0. The step passed, the job went green, and a dead pipeline looked healthy. This is what kept a two-line staging bug invisible for a month: the failure had no alarm attached to it.
- **Fix 1 — stage the fourth file.** `archive.json` added to the explicit add list: `git add shows.json manual_shows.json venue_baselines.json archive.json`. Still an explicit list; never `git add -A`.
- **Fix 2 — exhausted retries now fail the run RED.** A `pushed` flag is set only on the success branch (`if git pull --rebase origin main && git push; then pushed=1; break; fi`), and a guard after the loop emits a `::error::` annotation and `exit 1` when the flag was never set. Retry count and sleep behavior are unchanged — only the terminal outcome. A genuine push failure can never again report success.
- **Verification.** The unstaged-archive rebase block was reproduced against a scratch repo. All four paths of the loop were exercised under `bash -e`: old loop with all 3 attempts failing -> exit 0 (the bug); new loop with all 3 failing -> exit 1 plus annotation; new loop succeeding on attempt 1 -> exit 0; new loop succeeding on attempt 3 after two failures -> exit 0. YAML parses clean (6 steps, both triggers intact) and the run block passes `bash -n`. Shipped alone, on a clean tree, touching only `.github/workflows/main.yml` (1 file, +7/-2).
- **Known side effect (accepted).** `archive.json`'s `generated` timestamp changes every run, so the `git diff --staged --quiet && echo "no changes" && exit 0` early-exit is now effectively dead — the workflow will produce a "Refresh listings" commit daily even when listings are byte-identical. Harmless; logged under Open Items.
- **Landed by hand.** The agent session that diagnosed and verified this fix had read-only git access — its sandbox proxy would not inject a push credential for this repo, and reads passed through anonymously because the repo is public, so clone/fetch/pull all looked healthy while write was never authorized. A `git push --dry-run` gate caught that *before* a commit was created. The change was therefore applied through the GitHub web editor; the diff shown there was confirmed identical (same SHA-256) to the locally verified file before committing.

### 4d41f78 — Append-only show archive: accumulate past shows into archive.json with stable slugs

Stage 0 of permanent show pages: a permanent, accumulative record of past shows that survives scraper churn. build_shows.py regenerates shows.json every run and drops past shows (date < cutoff), and manual_shows.json is overwritten by the scraper, so past shows source data disappears over time. This adds an append-only accumulation engine so history is never lost. Data foundation only; no UI.

- **Append-only accumulation engine.** Before the live feed drops past shows, archive_past_shows() captures every show with date < cutoff and merges it into archive.json. The archive loads its existing contents, indexes them by slug, and only ever appends new entries; it never removes or overwrites existing ones, so it only grows. On first run (or a missing/unreadable file) it initializes an empty {generated, source, shows: []}. Survives manual_shows.json scraper churn.
- **Stable deterministic slug = permanent identity.** Each show identity/URL is make_slug() computed from immutable facts only: date + normalized venue + normalized title, reusing the existing _norm_key/clean_title normalization (strip HTML/entities, dash-normalize, lowercase, collapse non-alphanumerics), joined with hyphens. The build sequential integer id is never part of identity (it is reassigned every build). Same show produces the same slug every run, so re-runs never duplicate. Example: 2026-06-09-the-goodfoot-greaterkind-8pm-doors.
- **Append-only / never-overwrite with collision disambiguation.** Dedupe is on the stable slug, never the id. Two genuinely distinct shows that collide on slug (same date+venue+title) but differ by non-empty time get a base-2 / base-3 disambiguator instead of silently merging; identical repeats are skipped.
- **Self-contained snapshots.** Each archived record stores the full show data (title, venue, neighborhood, address, date, time, venueUrl, imageUrl) plus the slug, so entries survive even after the show vanishes from manual_shows.json.
- **Live feed unchanged.** shows.json output is untouched; past shows are still dropped from the forward-looking feed exactly as before. The archive step only reads the show list before the drop; it does not alter the live feed path.
- **Provenance & validation.** The implementation was found uncommitted from a prior session and was NOT trusted on sight; it was reviewed line-by-line against the Stage 0 spec and proven idempotent before commit: a fresh double-build (deleted archive, rebuilt twice) yielded +28 then +0 with zero duplicate slugs, and every stored slug re-derived identically from make_slug.
- **Known item (not addressed here).** The past/future cutoff uses a fixed UTC-8 offset inherited from the live build, so it is an hour off during PDT. Consistent with the live feed by design; flagged for a future build-wide timezone fix rather than a one-off change in the archive step.

### 0b886f5 — Stub lifecycle: saved→passed→claim→stub

Reworked the Stub Shelf into an explicit saved-show **lifecycle** in the Saved view, built on one principle: **saved (intent) and went (proof) are different states.** A saved show never becomes a stub automatically — only when the user explicitly claims "I was there" — because people don't attend every show they save.

Three states, all inside the Saved view:
- **STATE 1 — upcoming saved:** renders as a normal listing (future date). No stub, no claim button.
- **STATE 2 — passed but unclaimed:** stays saved, still in listing format, grouped under a new **"Did you make it?"** section (below upcoming saved) with a big, prominent primary "I was there" button. Rendered from the favorite key (venue|date|title) via pastSavedSnapshots(), so passed shows survive leaving shows.json.
- **STATE 3 — claimed:** tapping "I was there" mints a stub (authentic Ticketmaster-style card, snapshot { title, venue, neighborhood, address, date, time, mintedAt }, dedupe by title|venue|date) into portlandlive:stubs; the row leaves "Did you make it?" and appears on the Stubs shelf. The listing→stub transformation is the reward. Unclaimed passed shows persist forever — no auto-convert, no age-out.

**Delete everywhere** (all reversible, small unobtrusive controls): upcoming saved and passed-unclaimed both delete via the heart (removes the favorite key); stubs delete via a hover "×" on the stub card (removes from portlandlive:stubs — the show then returns to "Did you make it?" since the favorite is still saved).

**Decisions:** (1) **Day-of card affordance removed** — the inline "I was there" on today's show cards is gone; claiming now lives only in the Saved view, so there is a single minting path (no divergent affordances). A show isn't "went" until it's over. (2) **Claiming leaves the favorite intact** — the stub is a separate store; a claimed show simply moves visually from "Did you make it?" onto the shelf while its stub is what persists.

**Saved-view section order shipped:** Upcoming saved → "Did you make it?" → Stubs shelf (with Make my wall / Export / Import) → Bands → Venues. Bands/Venues (follows, not attendance) sit below the full show lifecycle so the saved→passed→claim→stub narrative stays contiguous at the top. Verified all three states, all three delete paths, reload persistence, no auto-convert/age-out, invitational empty states, and no console errors across toggles + Reset; removed the now-dead iWasThereBtn() helper so no orphaned affordance remains.
### 835b32f — FORCE_MUSIC override: DJ Shadow

Added `"dj shadow"` to **FORCE_MUSIC** in `index.html`. DJ Shadow is a major touring artist (Endtroducing) whose real Crystal Ballroom concert was wrongly caught by the DJ-prefix → Other convention and hidden from the default music-only view. This is exactly what FORCE_MUSIC exists for; the generic DJ-night convention stays correct for actual DJ nights. Verified: the show moves to Music, totals move by exactly 1 (1063 → 1064 music), only DJ Shadow reclassifies (other → music), nothing else shifts; all toggles (Tonight, This Week, Picks, By Neighborhood, Venues, Saved, Comedy, Following) and Reset clean, no console errors. Resolves the DJ Shadow item flagged for review in the prior re-audit; Max Amini (standup in Other) and the Hedwig sing-along tour (kept in Music) stand as previously reasoned — no override.


### 1b6e485 — Retire Audit (dev) toggle; classifier re-audit

The FORCE_MUSIC / FORCE_NON_MUSIC classifier overrides have been live and stable, so this closes the audit open item: one more pass over current data, two conservative override additions, and the dev toggle comes out of the user-facing control bar.

- **Re-audit against current data (1170 shows).** Bucket counts before changes: Music 1063 / Trivia 45 / Other 52 / Comedy 10. Comedy and Trivia buckets were clean (no real music buried — e.g. "Music Bingo" and "Todd Basil: Music Math Death Lasagna (Live Comedy Taping)" carry "music" in the title but are correctly non-music). Skimming Music for leaks surfaced mostly correct band/DJ-set concerts; the "w/ DJ …" and songwriter-open-mic entries are genuinely music and were left alone.
- **Two clear misclassifications fixed (conservative additions).** Added `"greg holden & garrison starr"` to **FORCE_MUSIC** — Greg Holden and Garrison Starr are touring singer-songwriters, and "Greg Holden & Garrison Starr Live in Portland" at Alberta Street Pub was sitting in Other (the keyword classifier defaulted it because neither name is a music keyword). Added `["fly fishing film", "other"]` to **FORCE_NON_MUSIC** — "International Fly Fishing Film Festival" at the Aladdin is a film festival that was leaking into Music. Both fragments were checked to match exactly one event each and nothing else; the two moves cancel in the totals, confirming nothing else shifted.
- **Left in the report, not the lists (ambiguous).** "DJ Shadow" (a named electronic/hip-hop artist, but the app buckets "DJ"-prefixed events as Other by convention); "Max Amini Live in Portland!" (standup currently in Other rather than Comedy — a within-non-music refinement, not a music error); and the two "Hedwig And The Angry Inch … Movie Tour" entries (music-adjacent film screenings currently in Music). These are judgment calls, so per the brief they stay in the report rather than the override lists.
- **Audit (dev) toggle retired from the UI.** Removed the "⚠ Audit (dev)" pill markup and its click handler from the control bar. The audit machinery is intentionally kept for dev use — `auditPanelHtml()` still renders and `state.audit` is now driven by a URL param, so the panel is reachable at `?audit=1` with no user-visible toggle.

Verified against the served page before commit: pill gone from the control bar; the two override targets land in their new buckets (Greg Holden —>music, Fly Fishing Film Festival —>other) with counts otherwise unchanged; `?audit=1` still renders the full audit panel (Music 1063 / Comedy 10 / Trivia 45 / Other 52); all remaining toggles (Tonight, This Week, Picks, By Neighborhood, Venues, Saved, Comedy, Following) plus Reset run clean; grep for `audit-pill` / `auditToggle` returns zero orphans; no console errors.

### 0cd9831 — Stub Wall collage export + stubs JSON backup (export/import with merge)

Phase 2 for the Stub Shelf: turn the collection into something you can take out of the browser. Two additions, both living in the Saved view's shelf section, both self-contained.

- **Stub Wall as a share mechanic.** A "Make my wall" button (shown only when 1+ stubs exist) renders the whole collection to a single `<canvas>` collage — each stub drawn in the same authentic style (deterministic header-band color per title hash, mono caps title/venue/date, aged paper), laid out in a staggered grid with a small seeded rotation per stub (stable across re-renders), on a dark neutral background, with a `REALGOODTIME.COM` + stub-count footer strip. Output is `canvas.toBlob` — PNG (`realgoodtime-wall.png`); it prefers the Web Share API (`navigator.canShare({files})` guard, matching the existing share-to-plan pattern) and falls back to download. Canvas long edge is capped ~2000px — stubs shrink rather than the canvas growing unbounded.
- **Backup because localStorage is fragile.** The shelf lives entirely in `portlandlive:stubs`; a cleared cache or a new device loses it. "Export stubs" downloads the raw array pretty-printed as `portlandlive-stubs.json`. "Import stubs" (always available, even on an empty shelf) parses a file, validates shape (array of objects with at least title/venue/date), skips invalid entries with a count, and **merges** into the existing collection using the same `(title, venue, date)` dedupe identity — it never overwrites or clears what's already there. Malformed files get a friendly toast and change nothing. Feedback stays in the honor-system spirit: "Imported 1 stub (2 already on your shelf) — skipped 1 invalid".

Verified against the served page before commit: wall renders all stubs readably and produces a valid PNG blob; two renders are byte-identical (deterministic layout); share path guarded, download fallback works; export yields valid JSON matching the store; import merges + dedupes (5—>7 from a payload with a dup and two invalids) and survives a malformed file with no state change; empty shelf hides wall/export but keeps import; new classes (`stub-tools`, `stub-tool-btn`, `stub-import-input`) collide with nothing; no console errors across all toggles + Reset. Design principles unchanged — the collection only grows, nothing punishes absence.

### f125ee7 — Add Stub Shelf: 'I was there' minting, snapshot storage, authentic Ticketmaster-style stub rendering

A collectible ticket-stub system. When a user marks a show “I was there,” the app mints a rendered stub into a permanent personal collection stored under the new `portlandlive:stubs` localStorage key.
- **Snapshot-at-mint (past shows leave the feed).** Each stub is a self-contained snapshot — `{ title, venue, neighborhood, address, date, time, mintedAt }` — captured when minted. The build drops past shows from `shows.json`, so the shelf never looks up the live feed to render; it draws entirely from its own stored data. Dedupe is one stub per `(title, venue, date)`; minting twice is a gentle no-op (“Already on your shelf”), never a duplicate.
- **Two minting affordances, where past-show data still exists.** (1) Day-of: an unobtrusive “I was there” control in the card sub-row, shown only for shows dated today (never future). (2) In Saved: a “Past shows” group lists saved shows whose date has passed, parsing the favorite key `venue|date|title` so they can be minted even after leaving the feed; future saved shows get no affordance. Minting never touches the favorites store — stubs and hearts are separate.
- **Shelf location — a section inside the Saved view** (below Shows/Bands/Venues), not a new view. Chosen because it needs no extra pill or mutual-exclusivity branch, it lives where the past-show mint affordances already are, and it renders even when favorites is empty (the empty-favorites early-return still calls the shelf). Newest-first, a plain count line (“2 stubs” — a count, never a goal or progress bar), and an inviting empty state (“Your shelf is empty…”).
- **Authentic Ticketmaster-era stub design** (replaces the removed decorative carnival style; all CSS new and self-contained under `stub-*`/`iwt-*`, grep-confirmed no collision with the removed `tk-*` classes). Aged off-white paper, a solid colored header band with “REALGOODTIME.COM PRESENTS” in white mono caps + a short code, dense monospace uppercase body (title, venue, address, prominent date/time line), a SEC/ROW/ADM columned data block with the neighborhood as a code, edge-crawl digits down the left, and a dashed perforation into a torn-edge tear-off stub. Four header-band colors (deep blue, dark red, dark green, black) assigned deterministically by a hash of the title, so a stub's color never changes between renders.
- **Design principles (non-negotiable).** Nothing punishes absence: no streaks, no days-since counters, no decay. The collection only grows — there is no losing state. Honor system: stubs gate nothing; they're purely sentimental.

Verified against the served page before commit: minted from a today-dated show card and from a past-dated Saved show (the past-Saved case was tested by adding a past-dated favorite key — show data was NOT edited to fake a today show); stubs render with correct snapshotted data in the authentic style; reload persists stubs; minting the same show twice yields no duplicate (gentle feedback); future shows show no affordance; the empty state renders when the store is cleared; reset behavior clean; no console errors across all toggles (Tonight, This Week, Picks, By Neighborhood, Venues, Saved, Comedy, Following, Audit) and Reset.

### 6e5ccbc — Remove Tickets view (pill, view mode, stub rendering, CSS)

Subtraction-only removal of the collectible ticket-stub view. Gone: the "Tickets" control-bar pill and its click handler; the `state.tickets` view mode with its early-return render branch and `ticketsOf()`/`tkVariant()` stub renderer; and the entire fenced stub CSS block (stub card styling, perforation, 4-tone header accents).
- **Reversible-by-design, now removed.** The view was always self-contained and flagged as removable; taking it out required no refactoring elsewhere. Mutual-exclusivity wiring in the Saved, Comedy, Reset, and Following handlers had its `state.tickets` / `#ticketsToggle` references stripped so no handler points at a deleted id.
- **Old decorative stub retrievable in git history.** The original carnival-style decorative stub design remains fully recoverable at its introducing commit `d1d64ad` (“Tickets view toggle (collectible ticket-stub cards)”).
- **For the record — planned replacement design.** The upcoming stub-collection feature will NOT reuse this decorative style. It will render an authentic Ticketmaster-era stub: dense monospace data columns, a presenter band, and a torn perforation end.

Verified against the served page before commit: no Tickets pill in the control bar; both inline `<script>` blocks parse clean; no console errors on load or while exercising every remaining toggle (Tonight, This Week, Picks, By Neighborhood, Saved, Venues, Comedy, Following, Audit) and Reset; grep of `index.html` for `state.tickets`, `ticketsOf`, `ticketsToggle`, `tkVariant`, `tk-*`, `stub`, and `perforation` returns zero. The Audit (dev) toggle, poster lightbox, Saved, Following, Comedy, and hearts are untouched. Line delta: 1558 → 1451 (−107).

### 5569a05 — Rename "My Favorites" pill to "Saved"

A display-only relabel of the favorites pill to clarify the split between the two heart-driven features. Nothing behavioral changed — this is purely the visible button text.

- **Pill relabeled My Favorites → Saved.** The rename communicates the distinction between the two heart-driven views: **Saved** is the collection view (everything you've hearted, grouped by shows/bands/venues), while **★ Following** is the feed filter that collapses the show list to bands & venues you follow.
- **Display text only — internals deliberately untouched.** All state variables, `localStorage` keys, element ids (`myShowsToggle`, class `my-shows`), and internal code comments were left as-is; the comments intentionally retain "My Favorites" as internal terminology documenting the distinction. One-line change in `index.html` (`<span>`), verified in preview with the toggle still functioning.
- **Favorites/Following UX open item RESOLVED.** The confusing shared "favorites" labeling is closed out by this rename.

### ba9c448 — Remove Hatfield Hall Rotunda; add Oregon Zoo

Venue-directory cleanup plus a new manually-maintained venue. Hatfield Hall Rotunda is gone from the scraper, its baseline, and the hand-added data; the Oregon Zoo joins as a manual venue because its event pages are not machine-readable. This entry also honestly records a Rose Quarter false start and resolves a stale open item.

- **Hatfield Hall Rotunda fully removed.** Dropped from `VENUE_INFO` in `scrape_venues.py`, deleted from `venue_baselines.json`, purged from `manual_shows.json`, and a defensive `continue` guard was added to the Portland'5 card parser so it can never re-enter. This closes the standing "Hatfield 0-shows" open item by retiring the venue outright.
- **Rose Quarter scraping already existed — net code change: none.** While adding Rose Quarter support I discovered a working `parse_rosequarter` parser and SOURCES entry already committed. A duplicate parser was briefly added, immediately caught via doubled rows + baseline alerts, and fully reverted (`git checkout`). The pre-existing scraper contributes 20 in-horizon shows (Moda Center 13 / Theater of the Clouds 5 / Veterans Memorial Coliseum 2), neighborhood "Lloyd/Rose Quarter", with Music-tag filtering plus a defensive title blocklist (`vs.`, `Winterhawks`, `Blazers`, `Disney On Ice`, etc.) verified against the live feed.
- **Kelly's Olympian open item RESOLVED.** The live feed already carries the venue (visible as "Kelly's Olympian — Downtown — 20 shows") and the daily Action scrapes it without issue; the old anti-bot note was stale and has been retired.
- **Oregon Zoo added as a manually-maintained venue.** The zoo's event pages are Drupal free-text prose with no structured markup, so scraping was not viable; instead 6 verified 2026 ZooNights headliners were hand-added (Jul 17 Norman Sylvester, Jul 24 Ural Thomas & the Pain, Jul 31 Hit Machine, Aug 7 Garcia Birthday Band, Aug 14 Taken by the Sky, Aug 21 Jujuba Entertainment), all 6:30 PM, address 4001 SW Canyon Rd. Neighborhood "Washington Park" is a new convention — no prior Washington Park entries existed.
- **Coliseum/Moda address discrepancy reviewed, existing config retained.** The task specified Coliseum "300 N Ramsay Way" / Moda "1 N Center Court St", but the already-committed config carries "300 N Winning Way" / "1 N Center Ct St", which match the venue's own ticketing listing; the existing values were kept.

Result after the change: 1146 → 1171 shows (+25) across 49 → 50 venues (+1 Oregon Zoo). Hatfield is absent from the rendered Venues directory.

### 0577e72 — Build hygiene: strip HTML from titles, strengthen dedupe key, merge fields on collision

Tightened the `build_shows.py` scrape/build hygiene so raw markup never reaches `shows.json` and near-duplicate rows can no longer slip through the dedupe. This work was found already staged from a prior session; it was reviewed line-by-line and validated against the live data before committing, then extended with the field-merge fix below.

- **`clean_title()` strips tags + decodes entities, applied before dedupe keying.** Titles are decoded, tag-stripped (`<[^>]+>`), decoded again, and whitespace-collapsed at build time, so a `<span>` (or an entity) from a source feed can't reach `shows.json`. Sanitization runs in the row loop *before* the dedupe key is computed, so the cleaned title also feeds the key.
- **`_norm_key()` makes the dedupe key punctuation/dash/HTML-insensitive.** The `(title, venue, date)` key now strips HTML, dash-normalizes, lowercases, and collapses every run of non-alphanumerics to one space. This closes the class of duplicate that let the "Drag Brunch Hosted by Nicoleonoscopi" show survive as two rows (a markup/punctuation variant produced a distinct key under the old title-only normalization). The source has since been cleaned, so on current data this change removes nothing extra — it is prophylactic.
- **Same-day time-collision FLAG path (flags, never silently merges).** When two rows share the normalized title/venue/date and *both* carry a non-empty, differing `time`, the build prints a `WARNING`/`FLAG` and keeps the first rather than merging — these may be two real shows the same day and need a human to confirm.
- **New: field-merge on collision (keep the most-complete row).** When a duplicate is dropped, any field the kept (first-seen) row left empty is back-filled from the dropped row (currently `time`, `imageUrl`, `venueUrl`). Motivating case: `Mountain Grass Unit @ The Get Down 2026-10-03` existed as an empty-time row plus a `9:00 PM` row; the old logic kept the empty-time row and discarded the time. Now the kept row adopts `9:00 PM` (and the image URL) before the dup is dropped. Dedupe no longer discards information.
- **Known residual edge (logged, acceptable for now).** Two *genuinely distinct* same-title/venue/date shows where one row lacks a `time` would still merge (the FLAG guard only fires when both times are present and differ). Not observed in current data; left as-is intentionally.

Build after the change: 1146 shows across 49 venues, no duplicate-removal beyond the one true dupe, and no time-collision flags. Old vs new total unchanged at 1146; the only content delta vs the prior `shows.json` is the two merged fields on the Mountain Grass Unit row.

### 5d5f348 — Remove artist heart from show cards (entry point only)
Removed the band/artist heart from the show cards while leaving the entire band-favorite data model
and matching logic untouched. This mirrors the earlier venue-heart cleanup: only the entry point on
the card was removed, not the underlying feature.

- **Artist heart removed from both card layouts.** The heart was appended in the shared `titleHtml`
builder (`heartFav(bandFavKey(s.title), s.title, 'band')`), so dropping it there removes the artist
heart from both the imageless (`scard`) and horizontal (`s-body`) card layouts at once.
- **Hearts now live in exactly two places.** Show cards keep their save-heart (`heartBtn(s)`); venues
are heartable only on the venue detail page. There is no longer any way to heart an artist from the UI.
- **Data model deliberately preserved.** `bandFavKey`, the `band::` key format, the Following filter's
band-matching (including `_normTitle` normalization), and the My Favorites view's band display + un-heart
control are all intact. Legacy `band::` favorites still match in the Following filter and remain
un-heartable from My Favorites.
- **Follow-on (not built):** artist-hearting has no entry point pending a future proper artist field
(currently band identity is derived from the show title).

Verified against the served page before commit: no artist hearts on show cards (both layouts), save-heart
still present, venue heart works only on the venue detail page, and the Following filter still matches a
`band::` favorite (incl. case/space-normalized). Audit (dev) toggle left in place.

### 8796ed2 — Favorites foundation: bands + venues + consolidated My Favorites view
Extended favoriting beyond shows to bands and venues, and reworked the saved view into a single grouped surface. Also fixed a pre-existing persistence bug that had silently disabled favorites rehydration.
- **Band + venue favoriting added.** Heart toggles now appear on show cards, in the venue directory, and on the venue detail view (previously only show cards had hearts).
- **"My Shows" reworked into "My Favorites".** Single view now groups saved items into Shows / Bands / Venues sections instead of a shows-only list.
- **Storage model.** Uses the existing `state.favorites` Set persisted to `portlandlive:favorites` in localStorage. Keys are namespaced: `band::<id>`, `venue::<id>`, and bare `<id>` for shows. Existing show-heart entries are preserved as-is (no migration needed).
- **Fixed pre-existing persistence bug (TDZ).** `FAV_KEY` was declared *after* `state`, so the rehydrate-on-load path hit a temporal-dead-zone ReferenceError that was swallowed by the surrounding try/catch — favorites silently never rehydrated across a reload. Moved the `FAV_KEY` declaration above `state`. **Note:** this means show-favorites persistence was actually broken before this commit; it is now genuinely working for the first time.
- **Planned follow-on (not yet built):** a favorites-based filter toggle (show only favorited items in the main listings).

### 605b741 — Comedy toggle wired into the control bar
Added a **Comedy** pill to the control bar, matching the existing view-toggle pattern (same
`<label class="pill">` + `<span class="toggle" id="comedyToggle">` markup as Tickets, placed just
before it). The data layer was already scaffolded: `state.comedy` existed and `filtered()` already
had the content-type gate (`state.comedy` → comedy, else music). This change supplies the missing
UI wiring — markup, click handler, and reset hook — without touching classifier logic.
- ON filters the feed to shows tagged `comedy` (uses the existing classifier tag); OFF returns to
  the default music-only view. Comedy view returns **18 shows** (incl. Ali Wong Live + Off Book,
  correctly tagged via the overrides shipped in e3abb7e).
- Reset wiring matches the corrected reset-desync pattern (the Venues/Tickets fix in d3fa40f):
  reset clears `state.comedy` AND removes the `on` class from the pill, so no desync.
- Interaction: turning Comedy on exits the Venues view and clears the Tickets display so two
  conflicting views are never active at once (mirrors how Venues clears competitors).
Verified against the served page: pill appears + highlights on click; feed filters to 18 comedy
shows; reset reverts to music AND the pill goes inactive; Tonight/Tickets and other toggles still
work. Audit (dev) toggle left in place.


### e3abb7e — Classifier name-based overrides live (initial entries)
The FORCE_MUSIC / FORCE_NON_MUSIC override layer (scaffolded prior) is now populated and runs
after the keyword classifier, taking precedence over it. Initial entries:
- FORCE_MUSIC: `"anja huwe"`, `"xmal"` — forces the Anja Huwe / Xmal Deutschland show (mis-tagged
  Other) back into **Music**. Two fragments target the same Star Theater show to survive the
  feed’s "Deustchland" misspelling; redundant match is harmless.
- FORCE_NON_MUSIC: `["ali wong","comedy"]`, `["off book","comedy"]` — force those two stand-up/
  improv acts out of Music and tag them **comedy** (ready for a future comedy toggle);
  `"poetry slam"`, `"drag brunch"` — force the poetry slam and both drag-brunch shows to **other**.
Bucket counts moved (verified against the served audit panel): Music 955→950, Comedy 16→18,
Trivia 50 (unchanged), Other 66→69; total 1087 conserved. Only the targeted acts moved;
spot-checked that no legitimate band was swept out of Music. The **Audit (dev)** toggle is
**retained** for a later re-audit pass (not removed).


### d1d64ad — Tickets view toggle (collectible ticket-stub cards)
Added a self-contained "Tickets" view toggle to index.html: a control-bar pill that re-renders the currently-filtered show set as collectible ticket-stub cards (perforated stub with date/time, band headline, venue + neighborhood, image; Listen / heart / Who-in actions intact). Four deterministic accent variants (hash of venue|title) give visual variety. OFF restores the normal horizontal-card list unchanged. Fully reversible: state.tickets flag + render branch + ticketsOf()/tkVariant() + fenced /* TICKET MODE START/END */ CSS block. Composes with Tonight/This Week/search/Picks; overrides By-Neighborhood grouping while ON.


### a3ba245 — Search from venue page exits venue + searches all shows
Search initiated while viewing a venue now exits the venue and searches across all shows (mirror of the `openVenue` clear-search behavior). Fixes the Havalina "no results" dead-end.

### dacb4cf — Restored Venues directory toggle
Restored the Venues directory toggle: an alphabetical list of all 48 venues with neighborhood and show count; click a venue to open its detail view. For coverage auditing.

### 1b12762 — Added python-dateutil to workflow deps
Added `python-dateutil` to the workflow dependencies (fixes Starday Tavern 0-shows). The daily GitHub Action runs on a clean ubuntu runner, isolated from the broken codespace conda env (which has a requests/urllib3 break).

### 9bf3862 — Cascade images + expanded lineup
Cascade images now use a deterministic `image.id === discovery_id` join, done via RSC-chunk reassembly and `json.loads` (NOT regex). Expanded Cascade from 8 to 12 concerts (added Riley Green; Rob Zombie/Manson; Mötley/Carnival of Sins; uicideboy uicideboy; filtered out Season Tickets). Surgical patch to `shows.json`; fix code in `scrape_venues.py` for future runs.

### dc1d4e3 — Cascade per-event image scoping + Live Nation URLs
Cascade: per-event image scoping plus Live Nation `/event/<discovery_id>/<slug>` URLs (fixed 404 ticket links).

### d3fa40f — Fix Venues + Tickets toggle reset-desync
Reset/Refresh handler reverted the listing (state.view="shows") but never removed the 'on' class from #venuesToggle, so the Venues pill stayed visually active after reset. Added $('#venuesToggle').classList.remove('on') in the reset handler. While auditing the other control-bar toggles, found Tickets shared the same gap: reset cleared neither state.tickets nor the #ticketsToggle 'on' class — fixed both (state.tickets=false; $('#ticketsToggle').classList.remove('on')). Tonight / This Week / Picks / By Neighborhood / My Shows already cleared their flag and un-highlighted their pill correctly, so no change needed. (Audit (dev) toggle is a temp dev tool and out of scope.) Verified against the live served page (port 8000): toggled Venues on → pill highlighted + venues directory shown; hit reset → list reverted to today's shows AND pill went inactive. Same confirmed for Tickets.

### 1b6f8f7 — 2026 Waterfront Blues Festival added to listings

Hand-added three shows (one per day) for the 2026 Waterfront Blues Festival via `manual_shows.json`, then regenerated `shows.json` with `build_shows.py` (1087 → 1090 shows). Festival runs Thu Jul 2, Fri Jul 3, and Sat Jul 4, 2026 at Tom McCall Waterfront Park / Downtown; each entry starts 1:00 PM with the ticket link https://waterfrontbluesfest.com/tickets. Titles are kept parallel and clean ("Waterfront Blues Festival — Day 1/2/3") with no lineup names or fireworks crammed in — the flat per-show schema has no field for those. A proper festival section is the planned follow-on, where the full lineup, per-act set times, and the Jul 4 fireworks detail will live.

### 3165194 — Favorites filter: Following toggle (hide-style) + venue hearts limited to venue page + normalized band/venue matching
- **"★ Following" filter pill added** — hide-style: collapses the feed to shows by hearted bands OR at hearted venues. Applied *before* sort so time-anchored ordering is preserved.
- **Venue hearts relocated** — now appear ONLY on the venue detail page (removed from show cards and the venue directory). Band hearts remain on show cards. The My Favorites view retains venue chips as an un-heart affordance.
- **Normalized matching** — band/venue matching now runs through `_normTitle` at compare-time (case/whitespace-insensitive); stored key format unchanged, so prior hearts still match.
- **Verified** against the live feed, incl. the Waterfront Blues Festival surfacing via its venue heart.

### 980dc1d — Poster lightbox on show cards
Artwork on show cards now opens a reused dimmed overlay; the image is capped at max 90vw / 90vh with object-fit:contain, and closes via the X button, backdrop click, or Escape. Cards with no art are inert, and stopPropagation guards keep card actions from firing when the poster is clicked.

### 2f90395 — Following clarity: match-reason chips + summary line
Matched cards show a muted reason chip (venue priority on a double-match), computed with the same _normTitle comparison the filter uses. A summary line reads "Following N venues · N bands · N shows" (the band segment is omitted at zero). Display-only; no data-model changes.

## Open Items

- **⚠ Push retry loop green-on-failure — FIXED in 6ac9884.** Kept here as the cautionary note: `run:` blocks execute under `bash -e`, which exempts any command that is not the last in an `&&` list, so the old `git pull --rebase origin main && git push && break` could fail all three attempts while the step's last executed command (`sleep 5`) exited 0. This is the defect that hid the 32-day outage. Any future retry loop in this repo must set an explicit success flag and exit non-zero when it is unset.
- **⚠ Baseline-erosion timer (TIME-CRITICAL)** — `check_baselines()` keeps a 10-entry rolling window per venue and only *warns*; it never blocks a write. origin's `venue_baselines.json` was frozen **healthy** precisely because pushes were failing, so Barrel Room's "DROPPED TO 0" alert still fires. Now that pushes resume, every run appends a `0`; after ~10 successful runs the trailing average reaches 0 and the alert stops firing entirely — erasing the evidence of the regression below. The two parser items must be fixed within **days, not weeks**.
- **⚠ Barrel Room parser 72→0** — the Barrel Room scrape returns 0 shows against a trailing baseline of [77, 76, 76, 71, 71, 71, 71, 71, 70, 70]. A real regression that stayed invisible for 32 days because the pipeline was discarding every run. Surfaced by the audit; not yet fixed.
- **⚠ CitySpark / Ponderosa Lounge & Grill 0-shows** — the CitySpark-backed venue parse yields nothing; Ponderosa's baseline history is all zeros, so it has never successfully scraped. Same family as Barrel Room; surfaced by the audit, not yet fixed.
- **Daily no-op commit from archive.json timestamp** — `archive.json` re-stamps `generated` on every run, so the workflow's "no changes → exit 0" short-circuit never triggers and a commit is created daily even when nothing substantive changed. Cosmetic. Fix if the noise ever matters: exclude the timestamp from change-detection.
- **⚠ Audit (dev) toggle still live / user-visible** — **retained on purpose** for a later re-audit pass after the override layer (e3abb7e); remove once the classifier audit is fully signed off.
- **Scraper feed duplicate rows** — at least one show is emitted more than once (e.g. the "Drag Brunch Hosted by Nicoleonoscopi!" row appears twice). A data-cleaning item to investigate scraper-side, same family as the raw `<span>`-in-title artifact in some feed titles. Not yet addressed.
- **Hatfield Hall 0-shows** — undiagnosed.
- **Kelly's Olympian anti-bot block** — challenge 202.
- **Codespace Python env broken** — requests/urllib3.
- **Coverage audit pending** — Venues directory vs. rated venue list.
- **Venues toggle reset-desync** — when the Venues directory toggle is ON and the user clicks the in-page Refresh/Reset button (not browser refresh), the listing reverts to today's shows BUT the Venues toggle pill stays visually ON; the pill active state is not cleared when reset returns to the default show list. Fix: the reset/refresh handler should clear the Venues view flag (state.venues) and un-highlight the pill so toggle state matches the view shown. — **RESOLVED in d3fa40f.**
- **Band favorites key on full show title** — band hearts match against the full show title, not a separate artist field. Follow-up: introduce a dedicated artist field for cleaner band-level favoriting.
- **My Favorites vs ★ Following pill naming (UX)** — the two share the same heart data but behave differently: *My Favorites* is a collection view (everything hearted, grouped) while *★ Following* is a feed filter (collapse listings to hearted matches). The pill names don't communicate this split. Candidate fix: rename (e.g. "Saved" vs "Following") or eventually merge the two. Display/naming only; no behavior change decided yet.

- **2026-09-22 — People you may know (46831bab)** — inline card on the plain home feed after the first day reaching 4 shows; mutual follows + shared Who's Going (No-one profiles excluded); x hides a person; "Don't show this" plus two bookmark-menu switches. SQL: supabase/schema-pymk.sql.

- **2026-09-22 — PYMK newest-members fallback (0b64dcf4)** — members who joined in the last 30 days fill leftover slots after mutuals/shared shows, labeled "New on Rain Or Shows"; same exclusions. SQL: people_you_may_know replaced in schema-pymk.sql.

- **2026-09-22 — Search phrase fix (607bc818)** — multi-word phrase match let the last word end mid-word; "billy st" had matched three shows via "St" in street addresses and missed Billy Strings.

- **2026-09-22 — Heart redrawn (7dd7d1ed)** — symmetric about center; old path's dip sat left of center and the right lobe stopped short.

- **2026-09-22 — PYMK live switch (f0f0fcdc)** — checking Show People you may know redraws the feed so the card appears at once; unchecking removes it at once.

- **2026-09-22 — Heart, round version (eecb91cb)** — back to the original rounded shape with curved sides, rebuilt symmetric (no bulge on the right).

- **2026-09-22 — Listen fix (27d5662a)** — the Listen button carries data-venue since 6d9303fd, which the feed's venue-link rule caught first; the rule now skips .listen.

- **2026-09-22 — Who's Going respects No one (ad255aae)** — No-one rows come back unnamed; page lists everyone else plus "and N others". SQL: supabase/schema-whos-going-private.sql.
- **2026-09-22 — Message emails (2b66f663)** — pg_cron sweep every 5 min; one email per unread conversation after 15 min (last 24 h only); no message text; bookmark-menu switch + /#/unsubscribe/<token>. SQL: supabase/schema-dm-email.sql.

- **2026-09-22 — Listen names (332eb04d)** — resolver splits 2+-and bills and lowercase x billings, reads hosted-by/plays/benefit/anniversary, cuts at a mid-title parenthetical; art openings, exhibitions, birthday bashes, burlesque, variety shows, student bands get no Listen. Audit 28 -> 10 flags; 84 cases.

- **2026-09-22 — Talks out of music (92e6ae17)** — Jon Meacham (historian, Schnitzer) on FORCE_NON_MUSIC; _p5_detail returns kind comedy/other, _P5_TALK (Literary Arts, Arts & Lectures, lecture, historian, book tour, in conversation with, podcast, Pulitzer, bestselling author); app honors contentType other.

- **2026-09-22 — Picks rebuilt (d51c6ade)** — build marks pickable + buzz (Deezer nb_fan, exact-name match only) for big rooms / in town / 14 days / affiliateUrl or resaleUrl; page ranks log10(buzz)+0.5*hearts, max 2 per room, 12; pick_pins (in/out) set by moderators from the Picks feed or show page; supports-the-site chip on Pick cards. SQL: supabase/schema-picks.sql.

- **2026-09-22 — Phone controls + PYMK panel (ca2b6358)** — phones: search shares a row with #phoneBrowse (All shows, Tonight, This Week, Picks, Venues, Comedy, Following, All Ages, Festivals, Further Out), pill rows hidden; desktop unchanged. PYMK moved out of the listings to a folding panel under Latest photos & clips, folded on every draw.

- **2026-09-22 — Science Pub out (9c642f61)** — science pub added to the not-a-show gate beside Science On Tap and History Pub; drops OMSI Science Pub at the Mission Theater (3 nights). Gate test 16 -> 18 titles.

- **2026-09-22 — Pins beat the gates (04960f29)** — pinned shows are added back after the music and Further Out gates in the Picks view; Billy Strings (Matthew Knight Arena, Eugene) was pinned but hidden.

- **2026-09-22 — Search vs sections (58b13063)** — Nick picked A: leaveSections(section) clears the search box; typing calls leaveSections(null) so a search always covers every show (Following + an unfollowed band used to come up empty). Back from a show page keeps the search.

- **2026-09-22 — Alberta Rose event pages (f77b6e26)** — _ar_enrich reads each event page (text after the title, cut at More events) with _page_kind: comedy words -> comedy, talk words -> other. Talk list gains author of, a conversation about/with, memoir, Oregon Humanities, book signing, keynote. Fixture alberta-rose-event.html (Stephanie Land) must read as a talk.

- **2026-09-22 — Multi-show nights (f8352039)** — dedupe (now dedupe_shows) keeps times 75+ min apart in a `times` list on the one row (slug unchanged); closer times stay a doors-vs-show collision. Cards and show pages read "7:00 PM & 9:30 PM". Restores ~50 Helium/Kickstand late shows.

- **2026-09-22 — Listed as (9bbfbc6f)** — moderators mark any show Music, Comedy or Not music on its page (show_kinds table, set_show_kind); page applies it live, build applies it after posters so it wins over every classifier. SQL: supabase/schema-show-kinds.sql.

- **2026-09-22 — Block (7e43543c)** — blocks table + block_user/unblock_user/my_blocks; triggers refuse follows, threads and messages across a block; dm_open, dm_threads_mine, profile_by_handle and people_you_may_know respect it. Page: ⋯ menu on profiles and threads, confirm, Blocked/Unblock header, Blocked people on your own profile; blocked comments and Who's Going rows hidden for the blocker. SQL: supabase/schema-blocks.sql.

- **2026-09-22 — ?ref= tracking (349975d6)** — first ?ref= kept 30 days on the device (ros_ref), GoatCounter event ref/<name> per visit, record_signup_ref credits new accounts (made within a day) once; show/venue shells keep ?ref through the redirect. Report: SELECT in supabase/schema-signup-refs.sql.

- **2026-09-22 — Giveaway (75082668)** — brothers-comatose-2026 (Aladdin, Oct 31; closes Oct 26 11:59 PM PT): 1 entry for I'm going in the window, +1 per invitee (?ref=inv-<handle>) who also marks going; moderators excluded; giveaway_draw weighted, once. Banner on the plain feed, #/giveaway page, line on the show page. SQL: supabase/schema-giveaway.sql.

- **2026-09-22 — Condensed feed top on phones (5606454f)** — giveaway banner one line (Halloween at the Aladdin hidden on phones), photo and PYMK fold headers slimmer and 8px apart; banner-to-first-day 211px -> 147px on a 393px screen.

- **2026-09-22 — Search row tightened (a345e0d7)** — phones: controls bottom padding 30 -> 10, results top 8 -> 4 (search-row-to-banner 38px -> 14px); Browse 130 -> 108px, search 221 -> 243px.

- **2026-09-23 — Ticker + new logo (e9ff2d7f)** — phones: ticker always one line (30px); long lines slide across once (1.5s hold, ~45px/s, 1.5s hold) and the rotation waits for them. Masthead uses logo_mark.svg: print-set colors (#ffff00 arcs, #7fcdff sky, #3d5749 green), no lettering, thin cream edge.

- **2026-09-23 — Logo edge (4ca7642e)** — logo_mark.svg cream edge widened to the old logo_color.png share (88 of 752 = 12% of the radius; was 50 of 714).

- **2026-09-23 — Browse trimmed (c9241f59)** — phone list: Browse, Following, Picks, Comedy, Venues, Festivals, All Ages, Further Out; Tonight and This Week pills hidden on desktop (toggles kept in the DOM); parseDateQuery reads "this week" (next 7 days) and "next week".

- **2026-09-23 — Section order (49bcd029)** — Nick: Venues, Picks, Comedy, Festivals, All Ages, Further Out. Desktop pills ordered by CSS (ctl-group flattened); phone Browse keeps Following first.

- **2026-09-23 — Share previews (b347a207)** — syncSharePath() in router(): show pages sit at /show/<slug>/#/show/<slug>, venue pages at /venue/<slug>/, everything else at /; link previews read the per-show page (poster). replaceState calls that kept location.pathname now use /; festivals.json and news.json fetched from /.

- **2026-09-23 — Pages stay put (95d64783)** — isFeedRoute(): reRenderCurrentView() calls router() for every non-feed page; applyShowKinds and applyPosterOverrides only redraw on feed routes. Fixes the giveaway page vanishing for signed-in members (WB).

- **2026-09-23 — Giveaway show link + counter (bd178a56)** — See the show button and linked poster; giveaway_totals(slug) (public, totals only) drives "N entries from N people so far". SQL: supabase/schema-giveaway-totals.sql.

- **2026-09-23 — Pins first (183d2faa)** — Picks view puts pinned shows at the top (soonest first), then the auto picks by date.

- **2026-09-23 — Giveaway odds (49070dfe)** — members see "your chance right now: X in N (about 1 in K)"; visitors see "join now: 1 in N+1, bring a friend: 2 in N+3"; members with no entry see "tap I'm going: 1 in N+1". All from giveaway_totals.

- **2026-09-23 — Odds as 1 in K (3daed816)** — every odds line reads "odds of winning ... 1 in K" (K = entries / yours; one decimal under 10); members also see bring-a-friend odds; no friend line when you hold every entry.

- **2026-09-23 — Further Out clean (93b98ff6)** — plainHome now excludes state.outOfTown, so the banner/photos/PYMK stack only shows on the plain feed.

- **2026-09-23 — Giveaway contact (7356a3f6)** — rules end with a mailto link to giveaway@rainorshows.com (needs a Porkbun forward).

- **2026-09-23 — Submission fold (8fbc35e5)** — fold_submissions(): venue matched ignoring case/punctuation/leading The and takes our name/neighborhood/address; a submission at the same venue+date within 60 min (or no time + shared title word) folds into the existing row (our title/slug kept, blanks filled: link, age, time). James T's Treasure Chest -> James T & Friends. Test: submission_fold_check.

- **2026-09-23 — Title renames (edd5192f)** — TITLE_RENAMES in build_shows.py (venue + source title -> our title, matched loosely), applied before dedupe. First entry: Starday Tavern James T & Friends -> James T's Treasure Chest (monthly, 3rd Tuesday).

- **2026-09-23 — Same-act twins (244e1299)** — tm_apply matches when the headliner is the same (Everything Everything at the Aladdin); dedupe_shows merges same date/venue/headliner/slot within 75 min, venue listing over _tm. Early/late (label or 75+ min) never merge. 7 pairs in the Sep 22 feed; TSO 8 PM and Holiday Pops evening no longer swallowed. Test: tm_same_act_check.

- **2026-09-23 — Name search covers all (d5386df0)** — filtered(): a search with words beyond a date skips the music-only gate (Mark Normand at Helium was unfindable); date-only searches stay music; Comedy section unchanged.

- **2026-09-23 — Giveaway banner race (87885320)** — giveawayLoad() shares one promise; a second draw while the first request was out got null and the banner vanished (phones). Failed requests retry.

- **2026-09-23 — Stories part 1 (dabfbce5)** — writers table (moderators + timstout), app_flags.stories_public (false = writers only), stories table + stories_list/story_get/story_save/story_publish/story_delete, stories photo bucket. Page #/stories, reader #/story/<slug>, editor #/stories/edit/<id|new>: text (light markdown), photo, show-card blocks; feed strip 5 days. Pill/Browse/footer hidden unless visible. SQL: supabase/schema-stories.sql.

- **2026-09-23 — Stories last (f5f0873e)** — Stories pill order 8 (after Further Out); phone Browse option moved to the end.

- **2026-09-23 — Follow-request emails (1632895b)** — follow_email_sweep (pg_cron follow-email-sweep */5): pending requests 10 min to 7 days old, each emailed once (follow_email_state), bundled per person; shares dm_email_prefs switch + unsubscribe. #/requests lands on the feed with the bell open. Switch label: Email me about messages and follow requests. SQL: supabase/schema-follow-email.sql.

- **2026-09-23 — Venue outreach script (959f894e)** — outreach/send_outreach.py: --list N (dry run), --test addr (3 samples), --send N (batch N via Resend from nick@rainorshows.com, reply-to nick@, logs outreach/sent.csv, never repeats). venues.csv + sent.csv gitignored.

- **2026-09-23 — Easter eggs (20a72fad)** — searching "rain" rains on the page 5 s (search still runs); 5 logo taps within ~2.5 s = lightning flash, yellow logo glow, 4 s shower. Reduced-motion users get only the glow.

- **2026-09-23 — Hearts in place (10b0e5ae)** — heartsRefresh(k): on non-feed pages a heart tap updates the matching buttons only; the feed still redraws. Fixes the profile page jumping to the top.

- **2026-09-23 — Ticketmaster safety net (4587f1bc)** — tm_fetch_guarded: six pulls (portland/eugene... x music/comedy) each cached in og/tm_cache.json; a pull that errors, returns <60% of the last good (20+), or returns 0 where there were 3+ reuses the last good still-upcoming events (cache max 7 days old) and logs a WARN. Sep 23 build lost ~100 TM shows incl. Billy Strings. Test: tm_guard_check.

- **2026-09-23 — Picks cards stay in Picks (f99f8b4c)** — listOf uses list--b only when state.picks AND the route is the feed; a profile opened from Picks drew its wall with giant poster cards.

- **2026-09-23 — Stories part 2 (f28eb080)** — new blocks: audio (upload to stories bucket, 25 MB, MP3/M4A) and embed (srEmbed builds players from recognised YouTube/Vimeo/Spotify/SoundCloud/Apple Music ids only; Bandcamp and other links become link cards). Live hint as you paste. SQL: supabase/schema-stories-media.sql.

- **2026-09-23 — Story editor safety (e30cc3e1)** — reRenderCurrentView() never touches #/stories/edit (hourly token refresh reopened the editor from the last saved copy and erased Nick's work); editor keeps a localStorage backup (ros_story_backup_<id>) as you type and restores it on open if newer than the saved copy; cleared on save/delete.

- **2026-09-23 — No reload while writing (c3f11202)** — the new-build check treats an open story editor as busy; it wiped Nick's edits when it reloaded mid-story.

- **2026-09-23 — Preview saves first (e858da9b)** — the editor's Preview button saves, then opens the story; it used to open the last saved copy (a new YouTube block was missing).

- **2026-09-23 — Liner Notes (6029f73a)** — the Stories section is now called Liner Notes everywhere it shows; routes stay #/stories and #/story/<slug>; pieces inside are still stories.

- **2026-09-23 — Liner Notes public (30915c24)** — app_flags.stories_public switched on; writing (New story, drafts, editor) stays writers-only in the database; desk note reworded.

- **2026-09-23 — Even stack (dbe1c0b3)** — giveaway banner, Liner Notes strip, Latest photos and People you may know all 8px apart on desktop and phones; open panels keep 8px above their contents.

- **2026-09-23 — Liner Notes dot (3b214ce3)** — feed strip removed; a yellow dot on the Liner Notes pill (desktop) / Browse button (phones, option reads "Liner Notes • new") when a piece was published in the last 14 days and this device has not opened Liner Notes since (localStorage ros_liner_seen).

- **2026-09-23 — Badges (0bf1002b)** — stubBadges(): First Stub/Regular 10/Lifer 50/Century 100, Room Hopper 5/Map Maker 15 venues, All Over Town 8 hoods, Road Trip (Further Out), Across the River (E+W same month by address), School Night, Weeknight Warrior 10, Night Owl 3 (10 PM+), Matinee (<5 PM), Double Header, Month of Music (4 straight weeks), Laugh Track, Fest Goer, Halloween, NYE, plus <Venue> Regular at 5. Profile shelf (earned + 4 closest); visibility follows stubs; mintStub flashes Badge earned. Honor system, never prizes.

- **2026-09-23 — Get Down posters (0f786960)** — parse_getdown reads .poster background-image beside each .day-card-2 (30 of 33 shows had none) and takes the enclosing a.cal-container-2 as the ticket link. Fixture: 34/34 posters.

- **2026-09-23 — Submit note (11762e8f)** — Submit page note: shows on a venue calendar arrive on their own; if not listed there, confirm with the venue first (BundyBand 1 PM Laurelthirst submission, not on their calendar).

- **2026-09-23 — Batch four venues (f7a453da)** — six rooms from the Facebook music group with readable sites: Vancouver Elks Lodge (Tribe REST, band nights only), Hoku Events (Squarespace JSON; private/memorial/cancelled/burlesque skipped), The Cazadero (Estacada; hand-typed yearly lineup), Hopworks Brewery (Popmenu list), Threshold Brewing (published Google Doc), Beach Hut Deli Tigard (store page). ~80 shows. Test: batch_four_check. Facebook-only rooms from the list go to outreach.

- **2026-09-23 — Badge explanations (78790b39)** — every badge shows a one-line how-to-earn under its name (progress in yellow when locked); Badges section moved below the stub grid on profiles.

- **2026-09-23 — Hopworks posters (9cd033ef)** — parse_hopworks reads each Popmenu column (h2 title, p time, img poster); 8 of 15 shows have a poster on their site. Poster audit of batch four: Elks 8/8, Hoku 20/20, Hopworks 8/15; Cazadero, Threshold, Beach Hut post none. Rule: check posters on every new venue.

- **2026-09-23 — Giveaway share page + Following pill (edab6e89)** — giveaway/index.html (og: poster + giveaway title, redirects to #/giveaway keeping ?ref=); #/giveaway?ref=x now routes to the giveaway and the ref is counted (the scheduled FB posts used that shape); invite links are rainorshows.com/giveaway/?ref=inv-<handle>; share path /giveaway/. Desktop ★ Following pill first in the row, signed-in only, mirrors the menu switch.

- **2026-09-23 — Your name box (dba610a3)** — renderNameEditor in auth.js: members edit profiles.display_name (1-60 chars, spaces tidied) from the bookmark menu; handle unchanged; past comments/going marks keep their saved name. Tim could not change his.

- **2026-09-23 — @-mention autocomplete (4598da52)** — mentionAutocomplete() on the comment box: "@" + 2 letters calls search_profiles (6), arrows/Enter/Tab or tap fills "@handle "; Esc/blur closes; Enter is a newline when closed.

- **2026-09-23 — Name vs handle (5dd46d8a)** — menu order Your name, then Your @handle (one-time rename, only for auto-made handles) with an @ prefix and a one-line explanation; they read as duplicates before.

- **2026-09-24 — Story share pages (839cde8b)** — write_story_pages(): nightly og/story/<slug>/index.html per published story (og title, first ~180 chars, cover_url else logo) via stories_list/story_get with the anon key; lives in og/ so the workflow already commits it; og .jpg cleanup never touches it. Address bar shows /og/story/<slug>/.

- **2026-09-24 — Forgot password (a38f3468)** — Sign In sheet: Forgot your password? -> reset mode (email only, resetPasswordForEmail, redirectTo site root, same answer for any email) -> PASSWORD_RECOVERY on return opens newpass mode (updateUser). Needs Supabase custom SMTP via Resend (smtp.resend.com:465, user resend) -- the default sender only mails team members, 2/hour.

- **2026-09-24 — auth.js version tag (63eb69f3)** — script src auth.js?v=20260924a; bump the v= on every auth.js change (the Forgot password button did nothing for browsers holding the old auth.js).

- **2026-09-24 — Waiting on you (c1dda6eb)** — bell panel groups follow requests and reports under Waiting on you (Clear leaves these until answered) above Everything else; follow requests get inline Allow/Decline (approve_follow/decline_follow); panel header wraps so Clear fits.

- **2026-09-24 — Pills leave pages cleanly (419aecd7)** — leaveSections(): picking a section from a non-feed route pushes / so the address matches the view; Liner Notes pill forces router() when #/stories is already the hash (Picks showed under #/stories and Liner Notes did nothing).

- **2026-09-24 — Venue tabs (a2ad7e26)** — venue header gets Upcoming N / Past shows N tabs; Past swaps the list in place (archive, newest first, 30 + Show more); each venue opens on Upcoming; tabs hide while searching within a venue.

- **2026-09-24 — Venue extras (0e741a4f)** — venueMostPlayed(): top 3 acts by nights at the room (archive + upcoming; house nights skipped; 3+ nights; w/ / feat / : / - trimmed); venue photo from venue_photos (moderator Set/Change/Remove on the venue page, stored posters/venues/<slug>.jpg), used as the venue share image by the build. SQL: supabase/schema-venue-photos.sql.

- **2026-09-24 — Same-password reset (a1bfc773)** — newpass mode treats Supabase "should be different from the old password" as success (the reset link already signed them in); auth.js?v=20260924b.

- **2026-09-24 — PYMK follow state (dd591abd)** — PYMK_FOLLOW map: the profile page records follow/requested/none per person; PYMK cards show a disabled Requested/Following instead of Follow (the 5-minute PYMK cache kept offering Follow).

- **2026-09-24 — Venue safety net (5bda97d6)** — safety_net() in scrape_venues.py replaces the 5-run retention: 0 today keeps last good upcoming rows up to RETAIN_DAYS=7 calendar days (manual_shows.json _last_good); a drop under 40% of the trailing average (avg 8+, not seasonal) adds back the missing upcoming rows; kept venues are not learned into baselines; never-scraped hand venues kept forever; SAFETY NET / EXPIRED log lines. The Goodfoot lost 39 shows when five builds in an afternoon used up the old 5-run window; restored from 1f46b7ea. Test: safety_net_check.

- **2026-09-24 — Goodfoot windowed reader (bb9e68f0)** — fetch_headless_json(headed=True) launches a windowed Chromium on an Xvfb display (_Display; Playwright --with-deps installs Xvfb on the runner; falls back to headless with a note); The Goodfoot uses it. Headless stopped clearing their Cloudflare check Sep 24; windowed clears in ~1 s, 50 events.

- **2026-09-24 — Report photo in the menu (cafd2bff)** — the avatar report flag left the Who's Going rows (unlabelled, on some rows only); the profile ⋯ menu offers "Report profile photo" when there is a photo, "Photo reported" after.

- **2026-09-25 — Avatar size fix (3a0f5e98)** — phone photos (3-6 MB) hit the 2 MB avatar cap. avUpload now shrinks JPEG/PNG/WebP to 800px JPEG in the browser (pick up to 25 MB); GIFs still 2 MB as-is; bucket cap unchanged.

- **2026-09-25 — Clip upload failures shown (f56a78dc)** — the redraw after an upload erased the failure reason, so failed photos/clips looked like nothing happened (Charles Carroll, Parcels at Edgefield). Reason now persists; clip read times out at 15 s, frame grab at 6 s with a stand-in poster; clips capped at 50 MB (Supabase Free global limit); upload clock.

- **2026-09-25 — Feed health tiers + quiet venues (49df23ba)** — a zero venue's health line now shows what each fetch tier got (FETCH_NOTES in tls_rows: chrome/safari/browser). An all-past page (LaVerne's) reports "nothing upcoming posted yet (latest listing ...)" as kind quiet, no alert dot. Kelly's and Realm clear from the Codespace; the block is on GitHub's runner only.

- **2026-09-25 — Phone cards pass (38368f97)** — narrower poster (72px, 62px under 380px), date · time / venue / chips on separate lines via phone-only .s-brk spans, heart count on the heart button (.h-n) instead of the tally line, short "SAT OCT 31" dates on Heating Up cards, one-line banner and a "🔥 16" pill on the day header. Desktop unchanged except the banner wording ("in the past week").

- **2026-09-25 — Goodfoot attempt notes (3d644b11)** — parse_goodfoot records each of its three windowed-browser attempts (events / empty / exception) into FETCH_NOTES so a zero shows "Tiers: attempt 1: empty · …" on the health line. The 4:21 PM build ran pre-push code (workflow was triggered before the 4:15 push): Kelly's and Realm cleared on their own.

- **2026-09-25 — Heart count on the button everywhere (f772f615)** — the .h-n count next to the heart in the card corner is no longer phone-only; the under-card tally line hides hearts in all layouts (show pages keep them in the pill). Picks (layout B) cards get it too.

- **2026-09-25 — Nick's Picks + pin from the feed (8d96728c)** — Picks is named Nick's Picks on the desktop pill, phone Browse menu, empty state, About text and show-page pin labels. mountPickControls runs on every feed piece for moderators: a small corner 📌 Pin button (.pick-mod-feed) on main-feed cards that flips in place; Pin + Drop remain in the Picks view.

- **2026-09-25 — Search scrolls to top (982ef2d3)** — searchRender() wraps render() for both search boxes and jumps to the top when scrolled (Nick: typing a date into the masthead box left him deep in the old feed). The masthead box stays visible while focused and folds on blur, so the jump doesn't interrupt typing.

- **2026-09-28 — Comments on Liner Notes (50f946e3)** — published stories get the show-page comments section (same comments table, slug story-<slug>, like ghost-<slug>): mentions, bold/italic, YouTube cards, report, delete own. slugHref routes story- slugs to #/story/; the bell labels story mentions "Liner Notes". Drafts get none.

- **2026-09-29 — Liner Notes: scheduled posts (a2030e05)** — Schedule/Reschedule/Unschedule/Publish now in the editor (datetime-local, device time); Scheduled section on the desk; readers see a story only once published_at passes (stories_list/story_get gate, no cron). SQL: supabase/schema-stories-schedule.sql (story_schedule RPC; story_publish no longer reuses a future time). Share page (og/story) follows at the next nightly build.

- **2026-09-29 — Hearts on comments (762efada)** — heart + count on every comment (shows, Liner Notes, ghost pages); bell item "Liked your comment" (kind commentlike, opens the thread). SQL: supabase/schema-comment-likes.sql (comment_likes; comment_like, comment_likes_for, my_comment_likes); blocked people can neither like nor notify.

- **2026-09-29 — Out of Town: Ashland Armory, Talent Club, Britt Pavilion (2c4b9ec4)** — Southern Oregon rooms. Armory (Squarespace JSON, 4 shows, all ages from the body), Talent Club (Elementor loop, 16 shows, 21+, 2 comedy nights to the Comedy bin), Britt Pavilion (britt.org tiles, Pavilion only, may_be_empty for the off-season; comedy from each show page). Fixtures from the intake-southern-oregon branch.

- **2026-09-30 — Walled venues + search (44e5d186, fd450e00, d537f5cc)** — tls_rows: windowed browser for plain pages (Realm ran headless), browser exceptions named, one retry round of handshakes after 30s; Britt, Talent Club and the Elks ride the TLS tier after a "One moment" challenge on the runner; Cascades off-season is may_be_empty. Kelly's is now challenged from the Codespace too (runner cleared it 11:27 PM). Search: venue links match the whole directory and draw even with no show matched (Old Market Pub).

- **2026-10-01 — Past shows in search (d74d7630)** — a no-date search with no upcoming match lists the last 90 days of the archive under "Past shows", newest first, 30 max; empty state shrinks to one line. Skipped under Tonight/This Week/Heating Up; Comedy pill searches past comedy.

- **2026-10-01 — Public easter eggs panel (b0b014c6)** — eggProfileSection draws on any profile the viewer can see: own page via my_eggs/my_ghost_visits, others via eggs_for_user (schema-eggs-public.sql, gated by can_see_upcoming like stubs). Withheld profiles get the one-line stubs-style notice. Visitors see found rooms and ghost stubs, not just counts; the Badges row still shows the count only.

- **2026-10-01 — Story links never 404 (a1705293)** — 404.html sends /og/story/<slug>/ to #/story/<slug> when the share page is not built yet (story posted after the morning build). Preview card still comes from the next build.

- **2026-10-12 — Singacoustic (5e4a7792)** — 52-seat listening room at 2600 NE Sandy (Kerns), added at the owner request. WordPress + EventPrime: REST list of ids, then each show page for date and time (Outlook calendar link), poster, Eventbrite button, price and age from the description. The Eventbrite organizer page (TLS tier) adds the weekly open mic, missing ticket links and prices, sold-out, and the time when the page time is before 9 AM (Nathan Stanley listed at 07:30 AM); without Eventbrite that time stays blank. 12 shows at capture. Fixtures cut from the intake-singacoustic branch.

- **2026-10-14 — En-dash headliners (3493c50a)** — `_tm_headliner` now splits on " – " and " — " as well as " - ". Wonder listed "GLAIVE – GOD SAVE THE THREE TOUR", TM added "glaive w/ Tiffany Day"; the headliners never matched, so both showed. Against the Oct 14 feed: 3 rows merge (glaive; Hawthorne VIP-upgrade add-ons for Sophie Hunter and 1 Umbrella), nothing else changes. Test: tm_same_act_check.

- **2026-10-15 — Cuthbert may be empty (3b86c3ed)** — cascadetickets.com/cuthbert-amphitheater says "There are no upcoming events at this time" (season over); McDonald and Lola's Room parse fine on the same reader. Source marked may_be_empty so feed health stops calling it a page-shape change.

- **2026-10-15 — Jack London month feed; The Den (6e3c16fa)** — JLR's calendar page became an empty FullCalendar shell ("Loading...") that POSTs admin-ajax get_events_for_calendar per month; `parse_jlr` reads the nonce and params off the page and asks for each month to the horizon, then the TicketWeb reader parses the response. A browser render alone only gave the current month. The Den (116 SE Yamhill) gets its own reader: Ticketmaster no longer lists it; its Squarespace events JSON (tls tier) has the shows, genre tag dropped from titles, Eventim ticket links, 21+ from the body. Fixtures den-events.json, jlr-calendar-shell.html from intake-oct15.

- **2026-10-17 — Header Sign up / Sign in button (2eeec257)** — Anita: signed-out visitors had no visible way in (Sign In lived inside the bookmark menu). Cream pill beside the menu, "Sign up / Sign in" (phones "Sign up / in"), hidden once signed in by mirroring #authSignInBtn; click presses that button, auth.js untouched.

- **2026-10-28 — Refresh runs queue, no rebase deadlock (ecce9a7e)** — Run #292 lost a push race to an overlapping run and conflicted on generated files; the retry loop never aborted the rebase, so all 3 attempts failed. Workflow now has a concurrency group (runs queue, none cancelled), pulls with -X theirs, and aborts a failed rebase before retrying.

- **2026-12-01 — Heating Up = next 2 weeks (fa2b5f75)** — Nick: list the shows happening in the next 14 days that people hearted or are going to, not shows tapped in the past 2 weeks. Scores off the all-time show_tallies counts the cards already load (going x2 + hearts, 3+ to qualify, 5 shows before it appears); show_heat / show_heat_windows no longer called, no SQL to run. Banner: "shows in the next 2 weeks people hearted or said they're going to" (phones: "hottest of the next 2 weeks").

- **2026-12-03 — Heating Up bar lowered (b182b878)** — only 4 shows scored 3+, so the button stayed hidden. Now score 2+ (one going or two hearts) and the button shows once 3 shows qualify.

## 539a440d — schema-push: service_role grants
The push-send function got "permission denied for table push_outbox" on its first live run. Granted service_role access to push_outbox/push_tokens (run in prod, added to the file). First test push sent OK.

## c8766f8b — Dante's Jan 22 title fix
Correction from Jamie Gould: All Out + Not Here double album release; TITLE_RENAMES adds Proleterror & Scontro (confirmed on Dante's/TicketWeb). Address and saves kept via slug pin.

## 5095fd27 — ugc filter: Nigeria/Nigerian false positive
Added the word-end anchor to the first slur pattern; "Nigerian highlife" was being refused.

## e8e1b3f2 — TONIGHT picker bug sweep
Dec 14 2026: Facebook skipped the night and emailed "no music show" with 17 shows on. Fixes: " / " splits acts (Graham Hunt / 9Million), LaurelThirst counts as a venue with a Page (more via og/tonight/fb_venues.json), a relaxed pass lets a smaller room go up when no big room passes the band Page + venue Page + picture rule, Page misses are looked up again after 14 days (fb_checked.json), history.json stops the same act two days running (Angine de Poitrine Dec 10 and 11), "*RESCHEDULED DATE*" notes are stripped from act names. Skip nights are written to "skipped" until supabase/schema-fb-skip-reason.sql is live (then SKIPS_IN_POSTS = True lets Instagram still post those nights). test_tonight.py added.

## e0ae8310 — Hearts on Board comments
Nick: comments on Board posts can now be hearted, like show comments (counts public, who hearted never listed). Like button under each comment bubble, list and thread. supabase/schema-board-reply-hearts.sql adds board_reply_hearts, board_reply_heart(reply), board_reply_hearts_for(ids). Thread view now reuses the list comment renderer.

## 2ef23287b — "We're an app" popup
Dec 17 2026, Nick: let site visitors know Rain Or Shows is on the App Store. Popup shown once per visitor after 4s (iPhone, iPad, desktop; skipped inside the app, on Android until Play is public, on review pages, and while another dialog is open; ?noapp=1 skips it). Safari smart app banner (app-id 6846834797), footer "iPhone app" link, iOS menu entry "Get the iPhone app" replaces Add to home screen. GoatCounter events app-popup-shown / app-popup-click.

## 08c6805e7 — Festivals filled out for 2027
Dec 17 2026, Nick: "festival section is lacking on both sides." Upcoming went from 2 to 8: Wintergrass (Feb 18-21, Bellevue), Newgrass (Mar 12, Newberg), Oregon Country Fair (Jul 9-11), Pickathon (Aug 4-8), Bass Canyon (Aug 13-15), Tygh Valley Bluegrass Jamboree (Sep 17-19). Drawn raindrop panel for festivals without a poster; app festival page text was cream on cream (fixed). Waterfront Blues Festival announced Dec 15 it will not return in 2027 — not listed.

## c4880fb97 — Social login in the apps
Dec 17 2026, Nick: "a social login on both iPhone and Android app are next" (bootstrapped from Tomatoes). auth.js: native SocialLogin sheet → signInWithIdToken (nonce hashed for the provider, raw to Supabase); Apple on iPhone, Google on both. Google Cloud project rain-or-shows: new clients Rain Or Shows iOS (…b0270vut), Android (Play key SHA-1 67:63:3C…) and Android (upload key 71:26:CF…). Supabase: Google on (client IDs web + iOS, no web secret yet), Apple on (client ID com.rainorshows.app, no web secret). WEB_OAUTH in auth.js keeps the website buttons off until web secrets exist.

## 1a4214fa9 — Comedy in the app
Dec 17 2026, Nick: "what about comedy on the apps?" The Swipe menu sections now include Comedy (stand-up, improv, sketch; ~750 shows) between Further Out and Festivals; it drives the site's own Comedy toggle, so the deck shows comedy only.

## b27d34e4b — Google/Apple sign-in on the website
Dec 17 2026, Nick: "go". No secrets needed after all: Google Identity Services button + Apple JS popup → signInWithIdToken (nonce hashed for the provider, raw to Supabase). Apple: Services ID com.rainorshows.web (primary App ID com.rainorshows.app, domain rainorshows.com, return https://rainorshows.com/), added to Supabase Apple client IDs. Google: existing web client (origin https://rainorshows.com).

## 3f5775d93 — City switch + full Seattle
Dec 17 2026, Nick: "make it happen" on the city-switch mock, then "make it full". App: PDX ▾ pill before the bell; menu Portland / Seattle; choice saved (ros:city), feed from cityBase()/shows.json. rainorshows.com/seattle: seattle/index.html loads /index.html (always current) with noindex; a history/link guard keeps every address under /seattle (clean show/venue/band paths → /seattle/#/…). Website pill held while Seattle is unlisted. auth.js now loaded from /auth.js.

- 2026-12-17: App header fix d7bcf52f9: signed-out button reads "Sign in", tighter spacing, nothing past the right edge.

- 2026-12-24: Map fix bc02c31c6 (Nick: "locations are off"): venue spots checked against addresses, all fine; the card was left on an offscreen venue after zooming. Now, after a pinch or drag, if the picked show is off screen the card jumps to the venue nearest the middle.

- 2026-12-24: 396601e5e Starday Tavern neighborhood corrected to Foster-Powell (was Brentwood-Darlington).

- 2026-12-29: 8ea99124 Google Play links (Nick: "Publish it"): Android has been public since Dec 24. The app popup now shows to Android visitors with "Get it on Google Play" (iPhone sees the App Store, desktop both), the Android menu entry is "Get the Android app" and replaces add-to-home-screen, and the footer links both apps.

- 2026-12-29: Swipe opens the show page (Nick: "We want it to always open up the page... it's a little janky"). App only: a tap on a card always opens the show page; the poster opens from the picture there. Swiping down (or the arrow) moves the page with your finger with the deck behind it, and springs back if you let go early. Coming back keeps your day and card (it was resetting to Tonight's first show). The "Swipe down to go back" line at the bottom of the page is gone.

- 2026-12-29: Festival pages rebuilt (Nick: "We want to be the location people go to find out where things are happening on these festivals"). Every name on a bill links to its band page, on all festivals. New on the page: "Who's on when" by day and stage (`schedule` in festivals.json; kept apart from `lineup` because lineup rows become feed rows), buttons for tickets, directions and the festival's site, checked facts, past lineups by year (`festival_past.json`: Pickathon and Wintergrass, each year with its source, as announced) and the festival's acts with a Portland show coming up. Band pages list the festivals an act has played. The static /festival/ pages carry all of it for Google. In the app, past lineups link to the website. A past lineup goes in only with a source; a year that can't be confirmed stays out. Also in the app: the number tiles on band pages were cream on cream, now readable. Second pass the same day (Nick: "still kinda bleh... especially in the actual listings"): the listings are photo cards; wide screens get a stage-by-stage timetable; the bill is photo tiles (`photos` in festivals.json, from the festival's own artist pages); upcoming Portland shows use the front page show cards; past lineups are set like a poster (`ranked` series put headliners first, the rest are alphabetical and one size).

- 2026-12-30: On This Day page reskin (Nick: "needs a reskin... Not very interesting to look at", "cut down on naming the sources"; Nick picked the ticket stubs over gig posters). Ticket on top (same design as the Facebook picture; Seattle's is blue), handwritten setlist sheet, lineup, Listen button, small stubs with year and room for the other days (18, then "Show all"). The sources block is now one short credit line (histCredit); the full notes stay in history/<city>.json. histParts reads each day's text, so keep the body format: bill, M.D.YY, venue, blank line, story, "Setlist:", "Encore:", lineup "Name - part", "Listen: <link>".
- 2026-12-30: The Board by city (Nick approved the mock and "Build it, put it live"). It opens on your city's posts, with an "All cities" tab; every post shows its city and the new-post sheet has "Post to". Until a city has 10 posts in the last 30 days (FILL_UNDER) the other cities' posts follow its own under "More from ...". A post tagged with another city's show loads that city's feed for the card, and tapping it switches the app to that city (the website goes to that city's page). Older posts are Portland's. Direct messages stay shared. SQL: supabase/schema-board-cities.sql, run it before the page goes live; pages loaded earlier keep working.

- 2026-12-30: Photos on Board posts (Nick: "i can't post photos on the board?"). Up to 4 a post, words optional; a Photo button on the Board opens the picker. Resized like show photos and kept in the same bucket under <user>/board/. A failed upload posts nothing; deleting a post deletes its files; a reported post shows its pictures to the moderator. The quick button "Extra tix" is now "Tix" so four fit. SQL: supabase/schema-board-photos.sql, run it before the page goes live.

- 2026-12-30: @followers on the Board (Nick: "add it, i am the admin there"). A moderator post with @followers alerts everyone who follows them (bell, and phone where alerts are on), once a day by the Portland day, posts only. Plain text from anyone else. The new-post sheet says how many people it reaches first. Audience = board_blast_people(). SQL: supabase/schema-board-followers.sql, run it before the page goes live.

- 2026-12-30: The Board on a computer (Nick: "the actual board design kind of looks weird on the website"). From 900px wide it fills the page column with the filters as a drop-down beside the city tabs and the welcome folded to one line (Nick turned down a side column: it gave up a third of the space). A single photo fills the card. Phones and the apps are unchanged. Also: the news strip on other cities no longer shows Portland venue, festival and Miracle lines.

- 2026-12-31: Affiliate links in every city (Nick: "make sure affiliates are working in seattle and any subsequent city"). Seattle's were fine in the feed (219 Ticketmaster, 448 Vivid of 985). Found: the Vivid matcher only read Oregon and Washington addresses even when a city gave its own ZIPs, so Austin's private builds got 0 resale links. ZIPs alone now decide, and a catalog name may end in the city's own name or state. Every city build prints its affiliate counts, runs the link audit Portland has, and warns when a kind is missing altogether (build_city.link_check). A new city needs VIVID_ZIPS (and VIVID_ALIASES for odd room names) in its city file. TicketWeb stays a plain link: not confirmed as covered.

- 2026-12-31: Seattle's show pages work like Portland's (Nick: "show pages not showing up on ROS seattle...make sure it works exactly as Portland"). On rainorshows.com/seattle every show opened empty: the app couldn't read its own /seattle/show/<slug>/ address. Also: Seattle shows shared or reloaded from the app went to a Portland address that doesn't exist (404.html now forwards the ones already sent); a show link opened in the app could stay blank when the listings loaded first (any city); an alert for another city's show switches city. Seattle now keeps its past shows (seattle/archive.json, filled back to Dec 14) and their pages, so shared links last past show day.

- 2027-01-01: Olsen Run Comedy Club, Eugene (Nick: "just booked Dave Attell. So I think you probably need that venue"). Read from the club's own shop list (olsenrun.com, Shopify): one row per showtime with price and per-show sold out. Further Out, like the other Eugene rooms. Tribute bands there stay music.

- 2027-01-01: The bottom bar offers the app (Nick: "you could put download the app in there as well, or instead of"). "Add ROS to your home screen" is gone, with its instructions sheet. iPhone and Android go to their own store; a narrow window on a computer opens the app popup with both. Only on a visit after the popup's; closing or tapping it retires it. Counted as app-bar-shown / app-bar-click.


- 2027-01-01: Bands claim their page with a short form, and fans can have a shirt saved (Nick: "the save one is brilliant", "in conjunction with the I'm going", "overkill unless we know the band has merch"). The form asks name, email, a page that proves it, and "Got merch?"; Nick gets an email with Approve / Not them (opening the link changes nothing), and the band is emailed either way. For a band that sells shirts, I'm going is followed by "Want a shirt?" and a size; fans pay at the show. The band's private link (#/merch/<token>) shows how many of each size per show, never who, and turns the question off or on. A band verified by hand gets its link from "Merch table" in the Admin box. Venue claims are still an email. SQL: supabase/schema-band-claims.sql, run before the site code.


- 2027-01-01: The band claim form opens in a popup; the page shows only the Claim this page button (Nick: "this should be in the popup, only the claim pill should show on the page"). Closing it keeps what was typed. The app's "Claim it on our website" link opens the popup by itself.

- 2027-01-01: Austin has a burnt orange sunset with blinking stars in place of rain (Nick's pick on a card), on the website, in the app and on the show and venue pages. Portland, Seattle, the Bay Area and Denver keep their rain.

- 2027-01-01: Austin's pictures match its sunset and stars (Nick picked "Stars on all of them"): Facebook cover, newsletter top, TONIGHT, On This Day (raindrop, ticket and setlist unchanged) and the launch posts. og/austin/sky.js draws the sky.

- 2027-01-01: Denver has light snow in place of rain (Nick's pick on a card), on the website, in the app and on the show and venue pages. Portland, Seattle and the Bay Area keep their rain; Austin keeps its stars.

- 2027-01-01: Denver's pictures have light snow in place of rain: launch posts, cover, link preview, newsletter top, TONIGHT and On This Day. og/denver/snow.js draws it; live-drop.js makes it move and loop.

- 2027-01-01: The Bay Area has fog drifting through in place of rain (Nick's pick on a card), over the same gold into blue sunset, on the website, in the app and on the show and venue pages. Portland and Seattle keep their rain.

- 2027-01-01: The Bay Area's pictures have the fog too: Facebook cover, link preview, newsletter top, TONIGHT, On This Day and the launch posts. og/bayarea/fog.js draws it, with the words kept clear.
