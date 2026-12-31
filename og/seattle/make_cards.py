# Seattle announcement + link-preview pictures (Dec 17 2026). Run: python3 og/seattle/make_cards.py
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import tonight_post as tp
HERE = os.path.dirname(os.path.abspath(__file__))
from PIL import Image, ImageDraw
FOREST, RUST, CREAM = (51, 32, 107), (75, 46, 131), tp.CREAM   # the city's own colors (Dec 31 2026)
AMBER = (230, 207, 154)
ROOMS = ["The Crocodile", "Neumos", "Tractor Tavern", "Chop Suey", "The Showbox",
         "Neptune", "Nectar Lounge", "Jazz Alley", "El Corazon", "Clock-Out"]

def card(W, H, path, big, sub, rooms_rows, foot_line):
    im = Image.new("RGB", (W, H), FOREST)
    faint = tp._logo(int(H * 0.9), (62, 42, 124))
    im.paste(faint, ((W - faint.width) // 2, (H - faint.height) // 2), faint)
    d = ImageDraw.Draw(im)
    s = W / 1080
    lg = tp._raindrop(int(92 * s)); im.paste(lg, (int(44 * s), int(34 * s)), lg)
    d.text((int(150 * s), int(58 * s)), "RAIN OR SHOWS", font=tp._font(int(40 * s)), fill=CREAM)
    FOOT = int(118 * s) if H > 700 else 96
    # headline
    fh = tp._font(big)
    lines = ["NOW IN", "SEATTLE"]
    sizes = [tp._font(int(big * 0.5)), fh]
    blockh = sizes[0].size + 10 + sizes[1].size + 24 + int(44 * s) + 30 + len(rooms_rows) * int(48 * s)
    y = int(150 * s) + max(0, (H - FOOT - int(150 * s) - blockh) // 2)
    for ln, f in zip(lines, sizes):
        w = d.textlength(ln, font=f)
        d.text(((W - w) / 2 + 8 * s, y + 8 * s), ln, font=f, fill=RUST)
        d.text(((W - w) / 2, y), ln, font=f, fill=CREAM)
        y += f.size + 10
    y += 14
    fs = tp._sans(int(40 * s)); w = d.textlength(sub, font=fs)
    d.text(((W - w) / 2, y), sub, font=fs, fill=AMBER); y += int(44 * s) + 30
    fr = tp._sans(int(30 * s) if H > 700 else 28)
    for row in rooms_rows:
        t = "  \u00b7  ".join(row); w = d.textlength(t, font=fr)
        d.text(((W - w) / 2, y), t, font=fr, fill=CREAM); y += int(48 * s)
    d.rectangle((0, H - FOOT, W, H), fill=RUST)
    fg = tp._font(int(52 * s) if H > 700 else 40)
    g = "GO SEE LIVE MUSIC!"; gw = d.textlength(g, font=fg)
    gy = H - FOOT + (14 if H > 700 else 10)
    d.text(((W - gw) / 2 + 3, gy + 3), g, font=fg, fill=(30, 18, 66))
    d.text(((W - gw) / 2, gy), g, font=fg, fill=CREAM)
    if foot_line:
        fb = tp._sans(int(24 * s)); bw = d.textlength(foot_line, font=fb)
        d.text(((W - bw) / 2, H - FOOT + int(78 * s)), foot_line, font=fb, fill=(232, 222, 250))
    im.save(path, quality=90)

card(1080, 1350, os.path.join(HERE, "announce-ig.jpg"), 190, "Every show, every night",
     [ROOMS[0:3], ROOMS[3:6], ROOMS[6:8], ROOMS[8:10], ["and 40+ more rooms"]], "RAINORSHOWS.COM/SEATTLE  \u00b7  LINK IN BIO")
# link preview: wide, fewer rows
im = card(1200, 630, os.path.join(HERE, "og-seattle.jpg"), 120, "Every show, every night",
     [["The Crocodile", "Neumos", "Tractor", "Chop Suey", "Jazz Alley"]], "")
