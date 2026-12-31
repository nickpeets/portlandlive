"""Ready-made venue readers by calendar system (Dec 31 2026), so a new city's room is one line in its SOURCES.

Each was written and tested on an Austin room; pages saved in fixtures/ keep them honest (test_parsers.py).
    import readers
    {"name": "Room (Squarespace)", "parser": readers.squarespace("Room", "https://room.com/shows"),
     "urls": ["https://room.com/shows?format=json"]},
python3 new_city.py readers <city> looks at the pages the build saved and writes these lines for you.
"""


def _a():
    import city_austin
    return city_austin


def squarespace(room, page):      # urls: <page>?format=json
    return _a()._sqs(room, page)


def google_calendar(room, page):  # urls: https://calendar.google.com/calendar/ical/<id>/public/basic.ics
    return _a()._gcal(room, page)


def tribe(room, page):            # urls: <site>/wp-json/tribe/events/v1/events?per_page=50
    return _a()._tribe(room, page)


def bandzoogle(room, site):       # urls: the calendar page
    return lambda t, d: _a()._bandzoogle(t, d, room, site)


def rhp(room, slug):              # Rockhouse Partners pages; slug = the room in each event's address
    return lambda t, d: _a()._rhp(t, d, room, slug)


def spothopper(room, page):       # urls: https://www.spothopperapp.com/api/spots/<id>/events
    return _a()._spothopper(room, page)


def turntable(room, site):        # urls: https://<room>.turntabletickets.com/
    return lambda t, d: _a().parse_parker(t, d, room=room, home=site, age="")


def seatengine(room, page, tz):   # comedy clubs: the club's /events page; tz: the city's TZ (its times are UTC)
    return lambda t, d: _a().parse_capcity(t, d, room=room, home=page, tz=tz)


def prekindle(rooms, home=""):    # rooms: {their name for a room: ours}; urls: .../api/events/organizer/<id>
    return lambda t, d: _a().parse_radio(t, d, rooms=rooms, home=home)
