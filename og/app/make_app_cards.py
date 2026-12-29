# App promo pictures for Instagram, Dec 18-22 2026 (Nick: "make different posts about the app in consecutive
# days...make em different"). One look per day. Run: python3 og/app/make_app_cards.py
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import tonight_post as tp
from PIL import Image, ImageDraw
W, H = 1080, 1350
CREAM, INK = (239, 226, 196), (40, 32, 26)
DAYS = [
  # Dec 29 2026: this card said "RIGHT IF YOU'RE IN", which is wrong. Left = next show, right = back; swiping never
  # marks a show (heart = save, check = I'm going). Try any app claim at rainorshows.com/?app=1 before posting it.
  ("2026-12-18", "SWIPE", "TONIGHT'S PORTLAND SHOWS", "Left for the next show.\nRight to go back.", (47, 69, 57), CREAM, (181, 86, 43)),
  ("2026-12-19", "LISTEN", "BEFORE YOU BUY", "Tap Listen on any show and\nhear the band first.", (181, 86, 43), CREAM, (74, 40, 22)),
  ("2026-12-20", "FOLLOW", "YOUR BANDS", "The app tells you when they\nannounce a show.", (26, 95, 180), CREAM, (14, 50, 100)),
  ("2026-12-21", "GOING?", "TAP IT", "See who else is headed\nto the same show.", (239, 226, 196), INK, (181, 86, 43)),
  ("2026-12-22", "ON THIS DAY", "IN PORTLAND", "A show from Portland's past,\nwith the setlist. Every morning.", (36, 30, 26), CREAM, (181, 86, 43)),
]
def fit(d, text, maxw, start):
    s = start
    while s > 40 and d.textlength(text, font=tp._font(s)) > maxw: s -= 6
    return tp._font(s)
for date, big, kick, sub, bg, fg, shadow in DAYS:
    im = Image.new("RGB", (W, H), bg); d = ImageDraw.Draw(im)
    drop = tp._raindrop(150); im.paste(drop, ((W - 150) // 2, 120), drop)
    fk = tp._sans(44); w = d.textlength(kick, font=fk); d.text(((W - w) / 2, 330), kick, font=fk, fill=fg)
    fb = fit(d, big, W - 120, 250); w = d.textlength(big, font=fb)
    y = 410
    d.text(((W - w) / 2 + 9, y + 9), big, font=fb, fill=shadow); d.text(((W - w) / 2, y), big, font=fb, fill=fg)
    y += fb.size + 70
    fs = tp._sans(46)
    for ln in sub.split("\n"):
        w = d.textlength(ln, font=fs); d.text(((W - w) / 2, y), ln, font=fs, fill=fg); y += 62
    fa = tp._font(54); t = "RAIN OR SHOWS APP"; w = d.textlength(t, font=fa); d.text(((W - w) / 2, H - 330), t, font=fa, fill=fg)
    fn = tp._sans(34); t = "FREE ON IPHONE AND ANDROID"; w = d.textlength(t, font=fn); d.text(((W - w) / 2, H - 255), t, font=fn, fill=fg)
    d.rectangle((0, H - 130, W, H), fill=(181, 86, 43) if bg != (181, 86, 43) else (47, 69, 57))
    fg2 = tp._font(56); g = "GO SEE LIVE MUSIC!"; w = d.textlength(g, font=fg2)
    d.text(((W - w) / 2 + 3, H - 108), g, font=fg2, fill=(90, 40, 18)); d.text(((W - w) / 2, H - 111), g, font=fg2, fill=CREAM)
    im.save(os.path.join(HERE, date + "-app.jpg"), quality=90)
