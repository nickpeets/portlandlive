# Photos, video, tapes and posters for On This Day

## The ticket's story line

Every entry gets a `line`: one true, surprising thing from the story, about 40 to 65 characters, no period at the end. It is printed on the day's ticket picture under the band (Nick, Dec 31 2026: the ticket had "a lot of cream space"). Only say what the story or its sources say. Don't repeat the band's name, the venue or the date, which are already on the ticket. Examples: "Ten bucks on New Year's Eve, nine months before Nevermind" and "Their first Seattle show, and they were the opening act". Run day_page.py after adding it.

## The Instagram card, every city

Nick, Dec 31 2026: "this is the format for on this day in live music history for each city until otherwise instructed." The raindrop with the city's own scene inside, the band big, the venue and date on a small ticket, the setlist handwritten on taped paper. day_page.py draws it as instagram.jpg. A new city needs its own scene and colors in raindrop() before its first story (no trademarked landmarks, such as Seattle's Space Needle); the layout stays the same.

## Extras

Optional extras on an entry in history/<city>.json. Leave a field out when nothing real turns up: a story without extras is fine, a wrong one is not.

## What may go in

| Field | What | Rule |
|---|---|---|
| `photos` | A picture shown on the page | Only CC BY, CC BY-SA, CC0 or public domain. Never NC or ND, never "found online". Always credit. |
| `media` | YouTube or archive.org player | Their own player only; never copy the file. Skip uploads that are just a released album or concert film. |
| `links` | Posters, flyers, photo galleries | Anything still under copyright. Link to the page; never show or copy the picture. |

Order of preference: the same night, then the same room or tour. If it isn't the same night, the caption or note must say what it is and the date. Open every link and check the date, city and act on the source page itself.

## Where to look (needs Chrome on the Dell; the cloud can't reach these sites)

- archive.org: advancedsearch.php?q=date:YYYY-MM-DD AND (Portland OR Seattle), then /metadata/<id>
- YouTube: act + venue + date. The watch page must say "playableInEmbed":true
- Flickr: flickr.com/search/?text=<act>&license=4,5,9,10&min_taken_date=<unix>&max_taken_date=<unix>. The date filter finds the exact night
- commons.wikimedia.org: act + year
- Posters: concertarchives.org, auction houses, the poster artist. Galleries: vrtxmag.com, wweek.com

## Shape

```json
"photos": [{"src": "https://live.staticflickr.com/..._b.jpg", "page": "https://www.flickr.com/photos/...", "by": "Name", "license": "CC BY 2.0", "licenseUrl": "https://creativecommons.org/licenses/by/2.0/", "caption": "Who, where, date"}],
"media": [{"url": "https://www.youtube.com/watch?v=ID", "label": "The whole show, on video", "note": "89 minutes, filmed by a fan"},
          {"url": "https://archive.org/details/ID", "label": "The Jicks' set", "note": "Soundboard", "act": "The Jicks"}],
"links": [{"url": "https://...", "label": "See the original flyer"}]
```

- The first photo tops the story in a 3:2 crop, so pick a picture that survives it. The rest go under the setlist, uncropped: that is the place for a photo of the set list.
- An archive.org item is drawn as a cassette. Add `"video": true` when it is a video, and `act` when the tape isn't the headliner.
- At most 2 photos, 2 players and 2 links. Keep `Listen:` in the body as before; it hides itself when the same address is in `media`.
