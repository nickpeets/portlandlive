"""Small copies of the show pictures, for the private click-through before Vancouver BC opens. Delete this, vancouverbc/preview/ and its step in vancouverbc.yml at opening."""
import hashlib, io, json, os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
try:
    from curl_cffi import requests as rq
    KW = {"impersonate": "chrome"}
except Exception:
    import requests as rq
    KW = {}
OUT = "vancouverbc/preview"


def one(u):
    f = f"{OUT}/{hashlib.md5(u.encode()).hexdigest()[:12]}.jpg"
    if os.path.exists(f):
        return 0
    try:
        im = Image.open(io.BytesIO(rq.get(u, timeout=15, **KW).content)).convert("RGB")
        im.thumbnail((560, 700))
        im.save(f, quality=66, optimize=True)
        return 1
    except Exception as e:
        print("  no picture:", u[:90], type(e).__name__)
        return 0


os.makedirs(OUT, exist_ok=True)
urls = sorted({s["imageUrl"] for s in json.load(open("vancouverbc/shows.json"))["shows"] if (s.get("imageUrl") or "").startswith("http")})
if os.path.exists("vancouverbc/look.json"):   # flyers to look at before they go anywhere
    urls += json.load(open("vancouverbc/look.json"))
with ThreadPoolExecutor(12) as ex:
    print("preview pictures:", sum(ex.map(one, urls)), "new of", len(urls))
