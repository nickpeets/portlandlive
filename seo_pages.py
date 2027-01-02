"""Search-friendly static pages for Rain Or Shows (Oct 30 2026).

Why this exists: every clean-URL page used to be a 1 KB shell whose first
act was a script redirect to rainorshows.com/#/... Google follows script
redirects, and everything after the # is invisible to it, so all ~7,000 show
and venue pages folded into the homepage -- and the homepage itself has no
listings in its HTML (the app draws them from shows.json). Net effect: Google
had one thin page to rank, and "what's happening in portland tonight" never
found the site.

Now each page is a real page a crawler can read:
  /show/<slug>/       one show: date, time, venue, poster, tickets, other
                      shows that night, and schema.org Event markup (the
                      leaf page Google's events results need)
  /venue/<slug>/      one room: address + every upcoming show
  /venue/             every room we cover
  /show/tonight/      every show in Portland tonight     (rebuilt each run)
  /show/this-week/    the next seven days
  /show/this-weekend/ Friday through Sunday

People who arrive from Facebook/Instagram/etc. (or with ?ref=) still jump
straight into the app, same as before -- the page and the app show the same
show, so nobody is shown something different from what Google indexed.
Everyone else (Google visitors included) gets the page, with a big button
into the app for Who's Going, comments and Miracles.

Everything lands inside show/ and venue/, which the nightly workflow already
commits -- no workflow edit needed. Shared CSS lives at /show/assets/site.css
(not show/_assets: Jekyll drops folders that start with "_").
"""
import datetime
import html as _html
import json
import os
import re
import urllib.parse

try:
    from zoneinfo import ZoneInfo
    PT = ZoneInfo("America/Los_Angeles")
except Exception:          # pragma: no cover
    PT = None
PT_NAME = "America/Los_Angeles"   # build_city.set_clock swaps both for a city in another time zone

SITE = "https://rainorshows.com"

# The same look as the photo listings in index.html (html.px-bg there): the city's dark, rainy page, taped photos, dated
# tickets. <html data-px="sea"> picks the city's colors; keep them in step with the html[data-px=...] lines in index.html.
THEME = {"/seattle": "#2f1c58", "/austin": "#994400", "/bayarea": "#e3a72f", "/denver": "#1b6ca8", "/losangeles": "#a62f6b", "/saltlakecity": "#9e1b32"}   # the phone browser's bar
CSS = """:root{--bg:#2f4539;--deep:#263a2f;--tk:#b5562b;--tape:rgba(235,155,95,.9);--drop:url(/assets/drop-pdx.png);--ink:#4a3526;--rust:#b5562b;--forest:#3d574a;--cream:#f3ead7;--paper:#f8f1e0;--soft:#d9d6c4;--line:rgba(243,234,215,.22)}
html[data-px="bay"]{--bg:#0a2c4f;--deep:#003262;--tk:#c4472a;--tape:rgba(253,196,80,.9);--drop:url(/assets/drop-bay.png)}
html[data-px="den"]{--bg:#4a241b;--deep:#1b6ca8;--tk:#a63f26;--tape:rgba(245,205,110,.9);--drop:url(/assets/drop-den.png)}
html[data-px="sea"]{--bg:#3d2670;--deep:#2f1c58;--tk:#7a5bc4;--tape:rgba(196,178,236,.9);--drop:url(/assets/drop-sea.png)}
html[data-px="aus"]{--bg:#4a2c1a;--deep:#994400;--tk:#17606d;--tape:rgba(240,163,95,.9);--drop:url(/assets/drop-aus.png)}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='390' height='620' stroke='%23fff' stroke-opacity='.13' stroke-width='2' stroke-linecap='round'%3E%3Cpath d='M28 40l-6 21M120 96l-7 25M214 30l-5 18M330 74l-7 24M372 180l-5 19M64 214l-6 22M176 268l-7 24M288 236l-5 19M20 356l-5 18M142 402l-7 25M250 380l-6 20M352 344l-7 24M84 512l-6 21M206 540l-5 18M310 494l-7 25M380 566l-6 20'/%3E%3C/svg%3E");color:var(--cream);font:17px/1.5 Bitter,Georgia,serif;overflow-wrap:anywhere}
/* a star city (html[data-sky="stars"] in index.html): its sunset with stars, still, in place of the rain */
html[data-px="aus"]{--bg:#2a1810;--sky:linear-gradient(180deg,#c8641b 0,#97450f 210px,#5f2f14 450px,#3c2212 700px,#2a1810 1000px)}
html[data-px="lax"]{--bg:#170f33;--deep:#a62f6b;--tk:#b3264f;--tape:rgba(255,190,215,.9);--drop:url(/assets/drop-lax.png);--sky:linear-gradient(180deg,#d4568c 0,#a8428a 210px,#64317d 440px,#321f5c 680px,#170f33 1000px)}
html:is([data-px="aus"],[data-px="lax"]) body{background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='390' height='620' fill='%23fff'%3E%3Ccircle cx='322' cy='265' r='1.5' fill-opacity='.55'/%3E%3Ccircle cx='357' cy='546' r='.8' fill-opacity='.55'/%3E%3Ccircle cx='131' cy='57' r='.8' fill-opacity='.3'/%3E%3Ccircle cx='194' cy='484' r='.8' fill-opacity='.55'/%3E%3Ccircle cx='282' cy='108' r='1.5' fill-opacity='.3'/%3E%3Ccircle cx='10' cy='225' r='1.1' fill-opacity='.55'/%3E%3Ccircle cx='97' cy='402' r='.8' fill-opacity='.3'/%3E%3Ccircle cx='75' cy='459' r='.8' fill-opacity='.3'/%3E%3Ccircle cx='4' cy='9' r='.8' fill-opacity='.3'/%3E%3Ccircle cx='88' cy='174' r='1.1' fill-opacity='.55'/%3E%3Ccircle cx='105' cy='556' r='1.5' fill-opacity='.85'/%3E%3Ccircle cx='108' cy='190' r='1.5' fill-opacity='.3'/%3E%3Ccircle cx='200' cy='309' r='.8' fill-opacity='.55'/%3E%3Ccircle cx='216' cy='173' r='.8' fill-opacity='.55'/%3E%3Ccircle cx='37' cy='343' r='1.1' fill-opacity='.85'/%3E%3Ccircle cx='304' cy='7' r='1.5' fill-opacity='.85'/%3E%3Ccircle cx='366' cy='350' r='.8' fill-opacity='.55'/%3E%3Ccircle cx='185' cy='317' r='1.1' fill-opacity='.85'/%3E%3Ccircle cx='165' cy='193' r='1.1' fill-opacity='.55'/%3E%3Ccircle cx='364' cy='184' r='.8' fill-opacity='.55'/%3E%3Ccircle cx='15' cy='370' r='1.1' fill-opacity='.3'/%3E%3Ccircle cx='285' cy='432' r='1.1' fill-opacity='.55'/%3E%3Ccircle cx='300' cy='13' r='1.1' fill-opacity='.3'/%3E%3Ccircle cx='366' cy='189' r='1.5' fill-opacity='.3'/%3E%3Ccircle cx='64' cy='255' r='1.1' fill-opacity='.55'/%3E%3Ccircle cx='266' cy='367' r='1.5' fill-opacity='.55'/%3E%3Ccircle cx='240' cy='114' r='1.5' fill-opacity='.85'/%3E%3Ccircle cx='192' cy='306' r='.8' fill-opacity='.55'/%3E%3Ccircle cx='50' cy='217' r='1.1' fill-opacity='.85'/%3E%3Ccircle cx='316' cy='375' r='.8' fill-opacity='.55'/%3E%3Ccircle cx='145' cy='562' r='.8' fill-opacity='.55'/%3E%3Ccircle cx='355' cy='328' r='1.1' fill-opacity='.3'/%3E%3Ccircle cx='44' cy='156' r='1.5' fill-opacity='.85'/%3E%3Ccircle cx='162' cy='499' r='.8' fill-opacity='.85'/%3E%3Ccircle cx='28' cy='86' r='1.5' fill-opacity='.85'/%3E%3Ccircle cx='211' cy='36' r='.8' fill-opacity='.85'/%3E%3Ccircle cx='308' cy='356' r='1.1' fill-opacity='.55'/%3E%3Ccircle cx='337' cy='435' r='.8' fill-opacity='.3'/%3E%3Ccircle cx='330' cy='37' r='1.1' fill-opacity='.55'/%3E%3Ccircle cx='110' cy='137' r='1.5' fill-opacity='.85'/%3E%3Ccircle cx='71' cy='427' r='.8' fill-opacity='.3'/%3E%3Ccircle cx='226' cy='385' r='.8' fill-opacity='.3'/%3E%3Ccircle cx='219' cy='305' r='.8' fill-opacity='.55'/%3E%3Ccircle cx='321' cy='177' r='1.5' fill-opacity='.55'/%3E%3Ccircle cx='253' cy='329' r='1.1' fill-opacity='.55'/%3E%3Ccircle cx='153' cy='485' r='1.1' fill-opacity='.3'/%3E%3C/svg%3E"),var(--sky) 0 0/100% 1000px no-repeat,var(--bg)}
html[data-px="slc"]{--bg:#122730;--deep:#9e1b32;--tk:#b0202f;--tape:rgba(205,228,233,.9);--drop:url(/assets/drop-slc.png);--sky:linear-gradient(180deg,#56808f 0,#3d6473 240px,#264653 520px,#122730 900px)}
html[data-px="slc"] body{background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='390' height='620' fill='%23e4f1f4'%3E%3Cellipse cx='358' cy='269' rx='19' ry='1.5' fill-opacity='0.22'/%3E%3Cellipse cx='243' cy='550' rx='8' ry='0.8' fill-opacity='0.22'/%3E%3Cellipse cx='62' cy='61' rx='13' ry='1.1' fill-opacity='0.14'/%3E%3Cellipse cx='283' cy='260' rx='20' ry='0.8' fill-opacity='0.22'/%3E%3Cellipse cx='379' cy='263' rx='8' ry='0.8' fill-opacity='0.14'/%3E%3Cellipse cx='204' cy='294' rx='13' ry='0.8' fill-opacity='0.08'/%3E%3Cellipse cx='321' cy='150' rx='27' ry='1.1' fill-opacity='0.08'/%3E%3Cellipse cx='7' cy='143' rx='8' ry='0.8' fill-opacity='0.08'/%3E%3Cellipse cx='153' cy='177' rx='13' ry='1.1' fill-opacity='0.08'/%3E%3Cellipse cx='325' cy='560' rx='29' ry='0.8' fill-opacity='0.08'/%3E%3Cellipse cx='157' cy='209' rx='20' ry='0.8' fill-opacity='0.14'/%3E%3Cellipse cx='79' cy='432' rx='13' ry='1.1' fill-opacity='0.08'/%3E%3Cellipse cx='313' cy='347' rx='17' ry='1.5' fill-opacity='0.08'/%3E%3Cellipse cx='163' cy='354' rx='10' ry='1.1' fill-opacity='0.14'/%3E%3Cellipse cx='166' cy='500' rx='30' ry='0.8' fill-opacity='0.14'/%3E%3Cellipse cx='95' cy='491' rx='30' ry='0.8' fill-opacity='0.14'/%3E%3Cellipse cx='211' cy='31' rx='19' ry='0.8' fill-opacity='0.22'/%3E%3Cellipse cx='197' cy='436' rx='19' ry='1.5' fill-opacity='0.08'/%3E%3Cellipse cx='367' cy='471' rx='9' ry='0.8' fill-opacity='0.22'/%3E%3Cellipse cx='130' cy='209' rx='11' ry='1.1' fill-opacity='0.14'/%3E%3Cellipse cx='273' cy='532' rx='19' ry='1.1' fill-opacity='0.14'/%3E%3Cellipse cx='193' cy='118' rx='26' ry='1.1' fill-opacity='0.08'/%3E%3Cellipse cx='111' cy='451' rx='10' ry='1.1' fill-opacity='0.22'/%3E%3Cellipse cx='179' cy='379' rx='12' ry='1.1' fill-opacity='0.22'/%3E%3Cellipse cx='164' cy='566' rx='10' ry='1.5' fill-opacity='0.14'/%3E%3Cellipse cx='45' cy='321' rx='13' ry='1.5' fill-opacity='0.08'/%3E%3Cellipse cx='87' cy='324' rx='23' ry='1.5' fill-opacity='0.08'/%3E%3Cellipse cx='278' cy='90' rx='27' ry='1.1' fill-opacity='0.08'/%3E%3Cellipse cx='181' cy='251' rx='27' ry='1.1' fill-opacity='0.14'/%3E%3Cellipse cx='33' cy='439' rx='12' ry='1.5' fill-opacity='0.08'/%3E%3Cellipse cx='111' cy='513' rx='18' ry='0.8' fill-opacity='0.22'/%3E%3Cellipse cx='327' cy='585' rx='12' ry='1.1' fill-opacity='0.08'/%3E%3Cellipse cx='195' cy='180' rx='21' ry='0.8' fill-opacity='0.08'/%3E%3Cellipse cx='77' cy='438' rx='17' ry='1.1' fill-opacity='0.22'/%3E%3Cpath transform='translate(70 90) scale(0.6)' d='M-31 -4Q-17 -16 -5 -1Q0 -4 5 -1Q17 -16 31 -4Q17 -10 6 4Q0 8 -6 4Q-17 -10 -31 -4Z' fill-opacity='.4'/%3E%3Cpath transform='translate(330 250) scale(0.5)' d='M-31 -4Q-17 -16 -5 -1Q0 -4 5 -1Q17 -16 31 -4Q17 -10 6 4Q0 8 -6 4Q-17 -10 -31 -4Z' fill-opacity='.4'/%3E%3Cpath transform='translate(40 430) scale(0.45)' d='M-31 -4Q-17 -16 -5 -1Q0 -4 5 -1Q17 -16 31 -4Q17 -10 6 4Q0 8 -6 4Q-17 -10 -31 -4Z' fill-opacity='.4'/%3E%3C/svg%3E") 0 0/390px 620px,var(--sky) 0 0/100% 1000px no-repeat,var(--bg)}
a{color:var(--cream);text-underline-offset:3px}
.top{background:var(--deep);padding:12px 16px 8px;display:flex;flex-wrap:wrap;gap:4px 22px;align-items:center;justify-content:center}
.top .mark{font:22px 'Alfa Slab One',Georgia,serif;color:var(--cream);text-decoration:none;display:inline-flex;align-items:center;gap:9px;min-height:44px}
.top .mark::before{content:"";width:34px;height:34px;border-radius:50%;background:var(--cream) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 20'%3E%3Cpath d='M8 1C8 1 1 9.5 1 13.2a7 7 0 0 0 14 0C15 9.5 8 1 8 1Z' fill='%231a5fb4'/%3E%3C/svg%3E") center/13px no-repeat}
.top .city{height:24px;width:auto;margin-left:2px}
.top nav{display:flex;flex-wrap:wrap;gap:0 18px;font:500 15px Oswald,Arial,sans-serif;letter-spacing:.4px}
.top nav a{color:var(--cream);text-decoration:none;display:inline-flex;align-items:center;min-height:44px;border-bottom:3px solid transparent}
.top nav a[aria-current],.top nav a:hover{border-bottom-color:var(--tk)}
main{max-width:860px;margin:0 auto;padding:24px 16px 40px}
h1{font:400 32px/1.12 'Alfa Slab One',Georgia,serif;color:var(--cream);margin:4px 0 10px;text-wrap:balance}
h2{font:400 23px/1.2 'Alfa Slab One',Georgia,serif;color:var(--cream);margin:36px 0 12px}
.lede{color:var(--soft);margin-bottom:6px}
.stale{background:var(--paper);color:var(--ink);padding:10px 14px;border-radius:6px;margin:12px 0;font-size:16px}
.stale a{color:#8f3f1f}
.cta{display:inline-flex;align-items:center;min-height:48px;background:var(--tk);color:#fff;text-decoration:none;font:600 16px/1.2 Oswald,Arial,sans-serif;letter-spacing:.4px;padding:8px 20px;border-radius:24px;margin:12px 8px 0 0}
.cta.alt{background:var(--cream);color:var(--ink)}
.cta.out{background:none;border:1.5px solid rgba(243,234,215,.55);color:var(--cream)}
/* plain rows: tonight, this week, festival timetables, and the far end of a long calendar */
ul.shows{list-style:none}
ul.shows li{display:grid;grid-template-columns:86px 1fr;gap:2px 14px;padding:13px 0;border-bottom:1px solid var(--line)}
ul.shows .t{font:500 15px/1.35 Oswald,Arial,sans-serif;color:#f3c08f;padding-top:2px}
ul.shows .n{font:400 18px/1.25 'Alfa Slab One',Georgia,serif;color:var(--cream);text-decoration:none}
ul.shows .n:hover{text-decoration:underline}
ul.shows .v{grid-column:2;font-size:16px;color:var(--soft)}
ul.shows .v a{color:var(--soft)}
.chip{display:inline-block;font:500 13px/1.6 Oswald,Arial,sans-serif;letter-spacing:.3px;background:rgba(243,234,215,.14);border-radius:12px;padding:0 9px;margin-left:7px;vertical-align:2px;color:var(--cream);white-space:nowrap}
/* the Bay Area's sunset (the same lines are in index.html, html[data-city="bay"]): a gold header with navy words over a page that fades from dusk to navy */
html[data-px="bay"] body{background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='390' height='620'%3E%3CradialGradient id='f'%3E%3Cstop stop-color='%23d8e2ec'/%3E%3Cstop offset='.5' stop-color='%23d8e2ec' stop-opacity='.55'/%3E%3Cstop offset='1' stop-color='%23d8e2ec' stop-opacity='0'/%3E%3C/radialGradient%3E%3Cellipse cx='60' cy='90' rx='150' ry='34' fill='url(%23f)' opacity='0.2'/%3E%3Cellipse cx='450' cy='90' rx='150' ry='34' fill='url(%23f)' opacity='0.2'/%3E%3Cellipse cx='-90' cy='150' rx='170' ry='40' fill='url(%23f)' opacity='0.17'/%3E%3Cellipse cx='300' cy='150' rx='170' ry='40' fill='url(%23f)' opacity='0.17'/%3E%3Cellipse cx='150' cy='260' rx='190' ry='38' fill='url(%23f)' opacity='0.2'/%3E%3Cellipse cx='540' cy='260' rx='190' ry='38' fill='url(%23f)' opacity='0.2'/%3E%3Cellipse cx='-30' cy='330' rx='140' ry='36' fill='url(%23f)' opacity='0.16'/%3E%3Cellipse cx='360' cy='330' rx='140' ry='36' fill='url(%23f)' opacity='0.16'/%3E%3Cellipse cx='40' cy='420' rx='160' ry='40' fill='url(%23f)' opacity='0.19'/%3E%3Cellipse cx='430' cy='420' rx='160' ry='40' fill='url(%23f)' opacity='0.19'/%3E%3Cellipse cx='-140' cy='500' rx='180' ry='42' fill='url(%23f)' opacity='0.2'/%3E%3Cellipse cx='250' cy='500' rx='180' ry='42' fill='url(%23f)' opacity='0.2'/%3E%3Cellipse cx='-50' cy='590' rx='130' ry='30' fill='url(%23f)' opacity='0.15'/%3E%3Cellipse cx='340' cy='590' rx='130' ry='30' fill='url(%23f)' opacity='0.15'/%3E%3Cellipse cx='90' cy='-20' rx='140' ry='28' fill='url(%23f)' opacity='0.13'/%3E%3Cellipse cx='90' cy='600' rx='140' ry='28' fill='url(%23f)' opacity='0.13'/%3E%3Cellipse cx='480' cy='-20' rx='140' ry='28' fill='url(%23f)' opacity='0.13'/%3E%3Cellipse cx='480' cy='600' rx='140' ry='28' fill='url(%23f)' opacity='0.13'/%3E%3C/svg%3E")}html[data-px="bay"]{background:linear-gradient(180deg,#8f5245 0,#57475a 190px,#26395c 420px,#0a2c4f 640px) 0 0/100% 640px no-repeat,#0a2c4f}
html[data-px="den"] body{background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='390' height='620' fill='%23fff'%3E%3Ccircle cx='322' cy='265' r='2.4' fill-opacity='.75'/%3E%3Ccircle cx='187' cy='546' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='242' cy='259' r='2.4' fill-opacity='.75'/%3E%3Ccircle cx='30' cy='164' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='194' cy='484' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='198' cy='560' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='297' cy='259' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='378' cy='225' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='147' cy='190' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='85' cy='77' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='320' cy='459' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='71' cy='5' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='111' cy='224' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='89' cy='300' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='105' cy='556' r='2.4' fill-opacity='.75'/%3E%3Ccircle cx='324' cy='213' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='357' cy='205' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='156' cy='26' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='216' cy='173' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='139' cy='70' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='158' cy='604' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='309' cy='350' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='162' cy='367' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='250' cy='327' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='250' cy='487' r='2.4' fill-opacity='.75'/%3E%3Ccircle cx='94' cy='62' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='15' cy='370' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='13' cy='566' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='191' cy='389' r='2.4' fill-opacity='.75'/%3E%3Ccircle cx='8' cy='467' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='366' cy='189' r='2.4' fill-opacity='.75'/%3E%3Ccircle cx='104' cy='125' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='240' cy='356' r='2.4' fill-opacity='.75'/%3E%3Ccircle cx='185' cy='541' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='240' cy='114' r='2.4' fill-opacity='.75'/%3E%3Ccircle cx='192' cy='306' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='225' cy='97' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='178' cy='529' r='2.4' fill-opacity='.75'/%3E%3Ccircle cx='189' cy='155' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='145' cy='562' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='163' cy='328' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='94' cy='84' r='2.4' fill-opacity='.75'/%3E%3Ccircle cx='80' cy='320' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='86' cy='53' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='311' cy='550' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='20' cy='247' r='2.4' fill-opacity='.75'/%3E%3Ccircle cx='308' cy='356' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='237' cy='435' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='32' cy='37' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='175' cy='216' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='378' cy='581' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='326' cy='427' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='90' cy='448' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='80' cy='64' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='154' cy='148' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='321' cy='177' r='2.4' fill-opacity='.75'/%3E%3Ccircle cx='236' cy='503' r='2.4' fill-opacity='.75'/%3E%3Ccircle cx='377' cy='329' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='144' cy='302' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='210' cy='154' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='197' cy='548' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='325' cy='515' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='96' cy='95' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='143' cy='531' r='2.4' fill-opacity='.75'/%3E%3Ccircle cx='261' cy='373' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='186' cy='605' r='2.4' fill-opacity='.75'/%3E%3Ccircle cx='21' cy='317' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='290' cy='291' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='139' cy='304' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='336' cy='186' r='2.4' fill-opacity='.75'/%3E%3Ccircle cx='9' cy='489' r='2.4' fill-opacity='.75'/%3E%3Ccircle cx='132' cy='337' r='2.4' fill-opacity='.75'/%3E%3Ccircle cx='144' cy='478' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='260' cy='369' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='144' cy='357' r='2.4' fill-opacity='.75'/%3E%3Ccircle cx='213' cy='362' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='356' cy='464' r='1.6' fill-opacity='.6'/%3E%3Ccircle cx='175' cy='534' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='275' cy='174' r='1.1' fill-opacity='.45'/%3E%3Ccircle cx='189' cy='492' r='1.6' fill-opacity='.6'/%3E%3C/svg%3E")}html[data-px="den"]{background:linear-gradient(180deg,#2a6591 0,#525968 260px,#673c31 520px,#4a241b 800px) 0 0/100% 800px no-repeat,#4a241b}   /* Denver: clear sky over red rock, light snow (still) in place of the rain */
html[data-px="bay"] .top{background:#e3a72f}html[data-px="bay"] .top :is(.mark,nav a){color:#00284f}html[data-px="bay"] .top nav a:is([aria-current],:hover){border-bottom-color:#00284f}
/* photo listings: one show per row, always */
.pics{list-style:none;display:grid;gap:22px;padding:6px 0}
.pics a{display:block;background:var(--paper);color:#5a4636;border-radius:12px;overflow:hidden;box-shadow:0 5px 14px rgba(0,0,0,.35);text-decoration:none;font-size:17px;line-height:1.4}
.pics .ph{display:block;aspect-ratio:5/4;background:var(--deep) var(--drop) center/auto 86% no-repeat;overflow:hidden}
.pics .ph img{display:block;width:100%;height:100%;object-fit:cover;object-position:50% 28%}
.pics .n{display:block;font:400 25px/1.14 'Alfa Slab One',Georgia,serif;color:var(--ink);margin:14px 16px 5px;text-wrap:balance}
.pics a:hover .n{text-decoration:underline}
.pics .w{display:block;margin:0 16px}
.pics .go{display:inline-flex;align-items:center;min-height:44px;margin:12px 16px 17px;padding:0 20px;border-radius:22px;background:var(--tk);color:#fff;font:600 16px Oswald,Arial,sans-serif;letter-spacing:.3px}
/* one venue */
.hero{position:relative;border-radius:9px;overflow:hidden;min-height:260px;display:flex;align-items:flex-end;background:linear-gradient(var(--deep),#141d18);box-shadow:0 6px 14px rgba(0,0,0,.3)}
.hero .wall{position:absolute;inset:-14px;display:grid;grid-template-columns:repeat(3,1fr);grid-auto-rows:1fr;gap:5px;transform:rotate(-2deg) scale(1.04)}
.wall i{background:var(--deep) center 25%/cover}
.wall.n1{grid-template-columns:1fr;inset:0;transform:none}.wall.n2,.wall.n4{grid-template-columns:1fr 1fr}
.wall.n8 i:nth-child(n+7){display:none}
.hero .in{position:relative;width:100%;padding:90px 20px 20px;background:linear-gradient(to top,rgba(20,26,24,.97) 0%,rgba(20,26,24,.86) 45%,rgba(20,26,24,0) 100%)}
.kick{font:500 14px Oswald,Arial,sans-serif;letter-spacing:.8px;color:#f3c08f}
.hero .lede{margin:0}.hero .kick,.hero .lede{text-shadow:0 1px 3px rgba(0,0,0,.8)}
/* one show */
.show{display:grid;gap:26px}
.show img{width:100%;display:block;border:9px solid var(--paper);box-shadow:0 7px 14px rgba(0,0,0,.42);transform:rotate(-1.2deg)}
.facts{font-size:18px}
.facts div{margin:3px 0}
.venues{list-style:none;display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px;margin-top:20px}
.venues li{background:var(--paper);border-left:5px solid var(--tk);border-radius:8px;padding:10px 14px;color:#6b5646}
.venues a{display:block;color:var(--ink);font-weight:600;font-size:17px;text-decoration:none}
.venues a:hover{text-decoration:underline}
.venues small{font-size:15px}
footer{padding:26px 16px 40px;font-size:15px;color:var(--soft);background:var(--deep)}
footer p{max-width:828px;margin:0 auto 10px}
footer a{color:var(--cream);line-height:2.1}
@media(min-width:640px){
  .show{grid-template-columns:minmax(0,360px) 1fr;gap:36px;padding-top:12px}
  .hero .wall{grid-template-columns:repeat(4,1fr)}.wall.n1{grid-template-columns:1fr!important}.wall.n2{grid-template-columns:1fr 1fr!important}.wall.n3{grid-template-columns:repeat(3,1fr)!important}
  .wall.n8 i:nth-child(n+7){display:block}
  .hero{min-height:330px}.hero .in{padding:130px 26px 24px}h1{font-size:38px}
  .pics a{display:grid;grid-template-columns:300px 1fr;grid-template-rows:1fr auto auto auto 1fr}
  .pics .ph{grid-row:1/-1}
  .pics .n{grid-column:2;grid-row:2;margin:0 24px 5px}
  .pics .w{grid-column:2;grid-row:3;margin:0 24px}
  .pics .go{grid-column:2;grid-row:4;justify-self:start;margin:12px 24px 0}
  ul.shows li{grid-template-columns:120px 1fr}
}
"""

_TIME_RE = re.compile(r"^\s*(\d{1,2})(?::(\d{2}))?\s*([ap])\.?\s*m?\.?", re.I)
_ADDR_RE = re.compile(r"^(?P<street>.+?),\s*(?P<city>[^,]+?),\s*(?P<state>[A-Z]{2})\b\s*(?P<zip>\d{5})?")


def esc(x):
    return _html.escape(x or "", quote=True)


def today_pt():
    if PT:
        return datetime.datetime.now(PT).date()
    return datetime.date.today()


def minutes(t):
    m = _TIME_RE.match(t or "")
    if not m:
        if (t or "").strip().lower() == "noon":
            return 12 * 60
        return None
    h = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "p" else 0)
    return h * 60 + int(m.group(2) or 0)


def iso_start(s):
    """schema.org startDate with Pacific offset; date only when no time."""
    d = s.get("date") or ""
    try:
        day = datetime.date.fromisoformat(d)
    except Exception:
        return None
    m = minutes(s.get("time"))
    if m is None:
        return d
    dt = datetime.datetime(day.year, day.month, day.day, m // 60, m % 60, tzinfo=PT)
    return dt.isoformat()


def postal(address, venue):
    m = _ADDR_RE.match(address or "")
    if not m:
        return {"@type": "PostalAddress", "streetAddress": address or venue,
                "addressLocality": "§CITY§", "addressRegion": "§REGION§", "addressCountry": "US"}
    a = {"@type": "PostalAddress", "streetAddress": m["street"].strip(),
         "addressLocality": m["city"].strip(), "addressRegion": m["state"], "addressCountry": "US"}
    if m["zip"]:
        a["postalCode"] = m["zip"]
    return a


def nice_date(d, fmt="%A, %B %-d"):
    try:
        return datetime.date.fromisoformat(d).strftime(fmt)
    except Exception:
        return d or ""


def sort_key(s):
    m = minutes(s.get("time"))
    return (s.get("date") or "", 9999 if m is None else m, (s.get("venue") or "").lower(), s.get("title") or "")


# Shows you watch from home; same list as ONLINE_VENUES in index.html.
ONLINE_VENUES = {"Tomatoes"}


def is_online(s):
    return (s.get("venue") or "") in ONLINE_VENUES


def resale_is_main(s):
    """Sold out with a tracked resale link: resale is the main button (same rule as index.html)."""
    return bool(s.get("soldOut")) and (s.get("resaleUrl") or "").startswith("https://vivid-seats.pxf.io/")


VENUE_OWN_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "venues")
PX = {"/seattle": "sea", "/austin": "aus", "/bayarea": "bay", "/denver": "den", "/losangeles": "lax", "/saltlakecity": "slc"}
APP_LINKS = ("<a href=\"https://apps.apple.com/app/rain-or-shows/id6846834797\" rel=\"noopener\">iPhone app</a> &middot; "
             "<a href=\"https://play.google.com/store/apps/details?id=com.rainorshows.app\" rel=\"noopener\">Android app</a>")
_PLAIN = re.compile(r"^(theat(er|re)|hall|lounge|room|club|music|comedy|house|public|tavern|center|centre|cafe|station|live|saloon|studios?|arts?|"
                    r"portland|seattle|austin|street|brewing|brewery|jazz|amphitheat(er|re)|ballroom|auditorium|wine|beer|garden|market|park|"
                    r"with|from|north|south|east|west)$")


def venue_site(name, rows):
    """The venue's own website, or "". Same rule as venueSite() in index.html: the address most of its listings
    link to, only when that address carries the venue's own name (never a ticket seller's or promoter's)."""
    n = {}
    for s in rows:
        h = (urllib.parse.urlsplit(s.get("venueUrl") or "").hostname or "").lower()
        if h:
            n[h] = n.get(h, 0) + 1
    if not n:
        return ""
    host = max(n, key=n.get)
    if n[host] * 2 < len(rows) or re.match(r"(tickets?|\w*cal(endar)?|shows|events?|app)\.", host):
        return ""
    own = re.sub(r"[^a-z0-9]", "", (host.split(".")[-2:] or [""])[0])
    words = re.findall(r"[a-z0-9]{4,}", re.sub(r"['\u2019]", "", (name or "").lower()))
    return f"https://{host}/" if any(not _PLAIN.match(w) and w in own for w in words) else ""


def ticket_link(s):
    """(url, rel). The affiliate link only ever rides the Tickets button."""
    if (s.get("affiliateUrl") or "").startswith("http"):
        return s["affiliateUrl"], "sponsored noopener"
    for k in ("ticketUrl", "venueUrl"):
        if (s.get(k) or "").startswith("http"):
            return s[k], "noopener"
    return None, None


class Pages:
    def __init__(self, show_dir, venue_dir, make_slug, venue_slug, clean_title, base="", city="Portland", region="OR", noindex=False):
        # Cities (Dec 17 2026, Nick: Seattle should work like Portland, "same every new city"): `base` is the
        # city's path ("" for Portland, "/seattle"), `city`/`region` fill the page text. Page code writes
        # Portland-rooted paths and §CITY§ / §REGION§ tokens; write() localizes them.
        self.base, self.city, self.region, self.noindex = base, city, region, noindex   # noindex: a city still unlisted
        self.show_dir, self.venue_dir = show_dir, venue_dir
        self.make_slug, self.venue_slug, self.clean_title = make_slug, venue_slug, clean_title
        self.today = today_pt()

    def city_attr(self):   # "/seattle" -> data-city="seattle", which gives the page its city's color
        return f' data-city="{self.base[1:]}"' if self.base else ""

    # ---- shared bits -------------------------------------------------
    def head(self, title, desc, canonical, image, app_hash=None, jsonld=None, robots=None, large=False):
        h = [f"<!doctype html><html lang=\"en\" data-px=\"{PX.get(self.base, 'pdx')}\"{self.city_attr()}><head><meta charset=\"utf-8\">",
             "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">",
             f"<title>{esc(title)}</title>",
             f"<meta name=\"description\" content=\"{esc(desc)}\">",
             f"<link rel=\"canonical\" href=\"{esc(canonical)}\">"]
        if robots:
            h.append(f"<meta name=\"robots\" content=\"{robots}\">")
        h += ["<meta property=\"og:type\" content=\"website\">",
              "<meta property=\"og:site_name\" content=\"Rain Or Shows\">",
              f"<meta property=\"og:title\" content=\"{esc(title)}\">",
              f"<meta property=\"og:description\" content=\"{esc(desc)}\">",
              f"<meta property=\"og:image\" content=\"{esc(image)}\">"]
        if "/og/" in (image or ""):
            h.append("<meta property=\"og:image:width\" content=\"1200\"><meta property=\"og:image:height\" content=\"630\">")
        h += [f"<meta property=\"og:url\" content=\"{esc(canonical)}\">",
              f"<meta name=\"twitter:card\" content=\"{'summary_large_image' if large else 'summary'}\">",
              "<link rel=\"icon\" type=\"image/png\" sizes=\"32x32\" href=\"/favicon-32.png\">",
              "<link rel=\"apple-touch-icon\" href=\"/apple-touch-icon.png\">",
              "<meta name=\"theme-color\" content=\"" + THEME.get(self.base, "#263a2f") + "\">",
              "<link rel=\"preconnect\" href=\"https://fonts.googleapis.com\"><link rel=\"preconnect\" href=\"https://fonts.gstatic.com\" crossorigin>",
              "<link href=\"https://fonts.googleapis.com/css2?family=Alfa+Slab+One&family=Bitter:wght@400;600&family=Oswald:wght@500;600&display=swap\" rel=\"stylesheet\">",
              "<link rel=\"stylesheet\" href=\"/show/assets/site.css\">"]
        if app_hash:
            # Social visitors go straight into the app, as before. Search
            # visitors and crawlers stay on this page (same show, same facts).
            # Nov 4 2026 (later): so does anyone who has used the app before
            # (the app sets ros_app), since the app's own addresses are now
            # clean /show/<slug>/ ones and a refresh lands here.
            # Nov 4 2026: an address that still carries the app's #/ route
            # (a refresh, Back, a bookmark or a copied link from inside the
            # app -- syncSharePath puts /show/<slug>/ in the bar and keeps the
            # hash) goes back into the app too, instead of stranding the
            # visitor on this bare page.
            h.append("<script>(function(){var q=location.search,r=document.referrer||'';"
                     "var a=0;try{a=localStorage.getItem('ros_app')}catch(e){}"
                     "if(a||/^#\\//.test(location.hash)||/[?&]ref=/.test(q)||/^https?:\\/\\/([^\\/]*\\.)?(facebook|fb|instagram|messenger|threads|twitter|x|t|reddit|bsky|linkedin)\\.(com|co|net|me|app)(\\/|$)/i.test(r))"
                     f"location.replace({json.dumps(SITE + '/')}+q+(/^#\\//.test(location.hash)?location.hash:{json.dumps(app_hash)}));}})();</script>")
        if jsonld:
            h.append("<script type=\"application/ld+json\">"
                     + json.dumps(jsonld, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
                     + "</script>")
        h.append("</head><body>")
        return "".join(h)

    def topbar(self, current=None):
        links = [("tonight", "/show/tonight/", "Tonight"), ("week", "/show/this-week/", "This week"),
                 ("weekend", "/show/this-weekend/", "This weekend"), ("venues", "/venue/", "Venues")]
        nav = "".join(f"<a href=\"{u}\"{' aria-current=\"page\"' if k == current else ''}>{t}</a>" for k, u, t in links)
        key = self.base.strip("/") or "portland"
        sign = (f"<img class=\"city\" src=\"/mast/{key}.svg\" alt=\"{esc(self.city)}\">"
                if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mast", key + ".svg")) else "")
        return f"<header class=\"top\"><a class=\"mark\" href=\"/\">Rain Or Shows{sign}</a><nav>{nav}</nav></header>"

    def footer(self):
        return ("<footer><p>Rain Or Shows lists every night of live music in §CITY§, §REGION§ &mdash; big rooms, bars "
                "and basements. Always confirm with "
                "the venue before heading out.</p><p style=\"margin-top:8px\"><a href=\"/\">Open the full listings</a> &middot; "
                "<a href=\"/show/tonight/\">Tonight</a> &middot; <a href=\"/show/this-week/\">This week</a> &middot; "
                "<a href=\"/show/this-weekend/\">This weekend</a> &middot; <a href=\"/venue/\">Venues</a> &middot; "
                "<a href=\"/#/submit\">Submit a show</a> &middot; " + APP_LINKS + "</p>"
                "<p style=\"margin-top:8px\">&copy; " + str(datetime.date.today().year) + " Scholls Development LLC</p></footer>"
                # Keep ?ref=... on app links so sign-up tracking still works.
                "<script>(function(){var q=location.search;if(!q)return;document.querySelectorAll('a[data-app]')"
                ".forEach(function(a){var h=a.getAttribute('href'),i=h.indexOf('#');a.setAttribute('href',h.slice(0,i<0?h.length:i)+q+(i<0?'':h.slice(i)));});})();</script>"
                "</body></html>")

    def title_of(self, s):
        return self.clean_title(s.get("title") or "")

    def li(self, s, show_date=False, with_venue=True):
        slug = self.make_slug(s)
        t = s.get("time") or ""
        if show_date:
            t = nice_date(s.get("date"), "%a %-m/%-d") + (f"<br>{esc(t)}" if t else "")
        else:
            t = esc(t) or "&mdash;"
        chips = ""
        if s.get("contentType") == "comedy":
            chips += "<span class=\"chip\">Comedy</span>"
        if s.get("age") == "all-ages":
            chips += "<span class=\"chip\">All ages</span>"
        elif s.get("age"):
            chips += f"<span class=\"chip\">{esc(s['age'])}</span>"
        if s.get("price"):
            chips += f"<span class=\"chip\">{esc(s['price'])}</span>"
        if s.get("soldOut"):
            chips += "<span class=\"chip\">Sold out</span>"
        v = ""
        if with_venue:
            vs = self.venue_slug(s.get("venue") or "")
            vn = esc(s.get("venue"))
            v = f"<a href=\"/venue/{vs}/\">{vn}</a>" if vs else vn
            if s.get("neighborhood"):
                v += f" &middot; {esc(s['neighborhood'])}"
        return (f"<li><span class=\"t\">{t}</span><span><a class=\"n\" href=\"/show/{slug}/\">{esc(self.title_of(s))}</a>{chips}</span>"
                + (f"<span class=\"v\">{v}</span>" if v else "") + "</li>")

    def pic(self, s):
        """One show as one card, like the photo listings in the app page: photo, name, one plain line. All of it is the link."""
        slug, img = self.make_slug(s), (s.get("imageUrl") or "").strip()
        when = ("Sold out \u00b7 " if s.get("soldOut") else "") + nice_date(s.get("date"), "%a, %b %-d") + (f", {esc(s['time'].replace(':00', ''))}" if s.get("time") else "")
        photo = (f"<img src=\"{esc(img)}\" alt=\"\" loading=\"lazy\" onerror=\"this.remove()\">" if img.startswith("http") else "")
        return (f"<li><a href=\"/show/{slug}/\"><span class=\"ph\">{photo}</span><span class=\"n\">{esc(self.title_of(s))}</span>"
                f"<span class=\"w\">{when}</span><span class=\"go\">See the show</span></a></li>")

    def write(self, rel, html):
        # Nov 7 2026: a Spare Room parse slip produced a 1,000-char slug and
        # makedirs raised "File name too long", killing the whole build.
        # One unwritable page is skipped with a note, never fatal.
        if any(len(part.encode("utf-8")) > 200 for part in rel.split("/")):
            print(f"  SEO page skipped (name too long): {rel[:80]}...")
            return
        root = (self.show_dir if rel.startswith("show/") else self.venue_dir if rel.startswith("venue/")
                else os.path.join(os.path.dirname(self.show_dir), "festival"))
        path = os.path.join(root,
                            *rel.split("/")[1:], "index.html")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.localize(html))

    def localize(self, html):
        if self.city.endswith(" Area"):   # "in the Bay Area"
            html = re.sub("(?i)\\b(in|from|for|around) \u00a7CITY\u00a7", "\\1 the \u00a7CITY\u00a7", html)
        html = html.replace("\u00a7CITY\u00a7", self.city).replace("\u00a7REGION\u00a7", self.region)
        if self.noindex and '<meta name="robots"' not in html:
            html = html.replace("<head>", '<head><meta name="robots" content="noindex, nofollow">', 1)
        b = self.base
        if not b:
            return html
        for a in ('href="/show/', 'href="/venue/', 'href="/#/', f'{SITE}/show/', f'{SITE}/venue/', f'{SITE}/festival/'):
            html = html.replace(a, a.replace("/show/", b + "/show/").replace("/venue/", b + "/venue/").replace("/festival/", b + "/festival/").replace('"/#/', '"' + b + "/#/"))
        html = html.replace('href="/"', f'href="{b}/"').replace(json.dumps(SITE + "/"), json.dumps(SITE + b + "/"))
        return html.replace(f'href="{b}/show/assets/', 'href="/show/assets/')   # one shared stylesheet

    def write_css(self):
        os.makedirs(os.path.join(self.show_dir, "assets"), exist_ok=True)
        with open(os.path.join(self.show_dir, "assets", "site.css"), "w", encoding="utf-8") as f:
            f.write(CSS)

    # ---- one show ----------------------------------------------------
    def event_ld(self, s, slug, image):
        ev = {"@context": "https://schema.org",
              "@type": "ComedyEvent" if s.get("contentType") == "comedy" else "MusicEvent",
              "name": self.title_of(s),
              "startDate": iso_start(s),
              "eventStatus": "https://schema.org/EventScheduled",
              "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
              "location": {"@type": "Place", "name": s.get("venue") or "",
                           "address": postal(s.get("address"), s.get("venue"))},
              "url": f"{SITE}/show/{slug}/",
              "description": f"{self.title_of(s)} at {s.get('venue','')} in §CITY§, §REGION§ on "
                             f"{nice_date(s.get('date'))}" + (f" at {s['time']}" if s.get("time") else "") + "."}
        if is_online(s):
            ev["eventAttendanceMode"] = "https://schema.org/OnlineEventAttendanceMode"
            ev["location"] = {"@type": "VirtualLocation", "url": s.get("venueUrl") or SITE}
            ev["description"] = ev["description"].replace(f" at {s.get('venue','')} in §CITY§, §REGION§ on ", f" at {s.get('venue','')}, online, on ")
        if image and not image.endswith("/logo_share.png"):
            ev["image"] = [image]
        url, _ = ticket_link(s)
        if url:
            offer = {"@type": "Offer", "url": url,
                     "availability": "https://schema.org/SoldOut" if s.get("soldOut") else "https://schema.org/InStock"}
            p = s.get("price") or ""
            if p.strip().lower() == "free":
                offer.update(price="0", priceCurrency="USD")
            else:
                m = re.search(r"\$(\d+(?:\.\d\d)?)", p)
                if m:
                    offer.update(price=m.group(1), priceCurrency="USD")
            ev["offers"] = offer
        return ev

    def show_page(self, s, image):
        slug = self.make_slug(s)
        title = self.title_of(s)
        venue = s.get("venue") or ""
        upcoming = (s.get("date") or "") >= self.today.isoformat()
        when = nice_date(s.get("date"), "%A, %B %-d, %Y")
        place = "online" if is_online(s) else "§CITY§, §REGION§"
        desc = f"{title} at {venue}, {place} \u2014 {when}" + (f", {s['time']}" if s.get("time") else "")
        if s.get("price"):
            desc += f". {s['price']}"
        if s.get("age"):
            desc += ". All ages" if s["age"] == "all-ages" else f". {s['age']}"
        desc += "."
        head = self.head(f"{title} at {venue} \u2014 {nice_date(s.get('date'), '%b %-d')} | Rain Or Shows",
                         desc, f"{SITE}/show/{slug}/", image, app_hash=f"#/show/{slug}",
                         jsonld=self.event_ld(s, slug, image) if upcoming and iso_start(s) else None,
                         large=image != f"{SITE}/logo_share.png")
        vs = self.venue_slug(venue)
        facts = [f"<div><strong>{esc(when)}</strong>" + (f" &middot; {esc(s['time'])}" if s.get("time") else "") + "</div>",
                 f"<div><a href=\"/venue/{vs}/\">{esc(venue)}</a>"
                 + (f" &middot; {esc(s['neighborhood'])}" if s.get("neighborhood") else "") + "</div>"]
        if s.get("address"):
            facts.append(f"<div>{esc(s['address'])}</div>")
        extra = []
        if s.get("contentType") == "comedy":
            extra.append("Comedy")
        if s.get("age"):
            extra.append("All ages" if s["age"] == "all-ages" else s["age"])
        if s.get("price"):
            extra.append(s["price"])
        if s.get("soldOut"):
            extra.append("Sold out")
        if extra:
            facts.append(f"<div>{esc(' · '.join(extra))}</div>")
        btns = ""
        url, rel = ticket_link(s)
        if upcoming and resale_is_main(s):
            # No price here: it moves daily and would rewrite the page every build.
            btns += f"<a class=\"cta\" href=\"{esc(s['resaleUrl'])}\" rel=\"sponsored noopener\">Resale tickets</a>"
        elif upcoming and url:
            btns += f"<a class=\"cta\" href=\"{esc(url)}\" rel=\"{rel}\">{'Watch free' if is_online(s) else 'Tickets &amp; info'}</a>"
        btns += (f"<a class=\"cta alt\" data-app href=\"/#/show/{slug}\">"
                 + ("Who&rsquo;s going &amp; comments" if upcoming else "Photos &amp; who was there") + "</a>")
        if upcoming and resale_is_main(s):
            venue_url = s.get("venueUrl") or ""
            btns += ("<p style=\"font-size:14px;margin:10px 0 0\">Resale on Vivid Seats. Tickets through this link support Rain Or Shows."
                     + (f" <a href=\"{esc(venue_url)}\" rel=\"noopener\">Sold out &middot; venue page</a>" if venue_url.startswith("http") else "")
                     + "</p>")
        img = (f"<img src=\"{esc(image)}\" alt=\"{esc(title)} poster\" loading=\"lazy\" onerror=\"this.remove()\">"
               if image and not image.endswith("/logo_share.png") else "")
        if not upcoming:
            facts.insert(0, "<div class=\"lede\">This show has already happened.</div>")
        body = (f"{self.topbar()}<main><div class=\"show\"><div>{img}</div><div>"
                f"<h1>{esc(title)}</h1><div class=\"facts\">{''.join(facts)}</div>{btns}</div></div>")
        # Links out rather than a list of the night's other shows: a list
        # would rewrite thousands of pages every time a night's lineup moved,
        # and git would keep every version. These links never change.
        more = [f"<a href=\"/venue/{vs}/\">More at {esc(venue)}</a>"]
        if upcoming:
            d = s.get("date") or ""
            if d == self.today.isoformat():
                more.insert(0, "<a href=\"/show/tonight/\">Everything in §CITY§ tonight</a>")
            more.append("<a href=\"/show/this-week/\">This week</a>")
            more.append("<a href=\"/show/this-weekend/\">This weekend</a>")
        body += "<p style=\"margin-top:22px\">" + " &middot; ".join(more) + "</p>"
        body += "</main>"
        self.write(f"show/{slug}", head + body + self.footer())

    # ---- one venue ---------------------------------------------------
    def venue_page(self, v, upcoming, image):
        name = v.get("name") or ""
        vs = self.venue_slug(name)
        n = len(upcoming)
        hood = v.get("neighborhood") or ""
        addr = v.get("address") or next((s.get("address") for s in upcoming if s.get("address")), "")
        desc = (f"{n} upcoming show{'s' if n != 1 else ''} at {name}" if n else f"Shows at {name}")
        desc += (f", {addr}" if addr else "") + (f" ({hood})" if hood else "")
        desc += ". Dates, times, ages and tickets, updated every morning."
        ld = {"@context": "https://schema.org", "@type": "MusicVenue", "name": name,
              "url": f"{SITE}/venue/{vs}/", "address": postal(addr, name)}
        if name in ONLINE_VENUES:   # a website, not a room: no address to claim
            ld = {"@context": "https://schema.org", "@type": "Organization", "name": name, "url": f"{SITE}/venue/{vs}/"}
        online = name in ONLINE_VENUES
        head = self.head(f"{name}{'' if online else ' §CITY§'} \u2014 Upcoming Shows & Calendar | Rain Or Shows", desc,
                         f"{SITE}/venue/{vs}/", image, app_hash=f"#/venue/{vs}", jsonld=ld)
        own = os.path.join(VENUE_OWN_DIR, vs + ".html")
        app = f"<a class=\"cta alt\" data-app href=\"/#/venue/{vs}\">Follow &amp; past shows</a>"
        body = f"{self.topbar('venues')}<main>"
        if online and os.path.exists(own):
            # The venue brings its own top; the app pages show the same file (venueOwnTop in index.html).
            with open(own, encoding="utf-8") as f:
                body += re.sub(r"<h2 class=\"tm-name\">(.*?)</h2>", r"<h1 class=\"tm-name\">\1</h1>", re.sub(r"<!--.*?-->\s*", "", f.read(), flags=re.S))
        else:
            pics = list(dict.fromkeys(u for u in ((s.get("imageUrl") or "").strip() for s in upcoming) if u.startswith("http")))[:8]
            if 4 < len(pics) < 8:
                pics = pics[:4]
            wall = (f"<div class=\"wall n{len(pics)}\" aria-hidden=\"true\">" + "".join(
                "<i style=\"background-image:url('" + esc(u.replace("'", "%27")) + "')\"></i>" for u in pics) + "</div>") if pics else ""
            q = urllib.parse.quote_plus(f"{name}, {addr}" if addr else f"{name}, {self.city}, {self.region}")
            site = venue_site(name, upcoming)
            body += (f"<div class=\"hero\">{wall}<div class=\"in\"><div class=\"kick\">Venue{' &middot; ' + esc(hood) if hood else ''}</div>"
                     f"<h1>{esc(name)}</h1>" + (f"<p class=\"lede\">{esc(addr)}</p>" if addr else "") + app
                     + f"<a class=\"cta out\" href=\"https://www.google.com/maps/search/?api=1&amp;query={esc(q)}\" rel=\"noopener\">Directions</a>"
                     + (f"<a class=\"cta out\" href=\"{esc(site)}\" rel=\"noopener\">Website</a>" if site else "") + "</div></div>")
        # The next dozen as photos, then plain rows, so a room with 200 shows still loads fast.
        month = None
        for k, s in enumerate(upcoming[:150]):
            tag = "pics" if k < 12 else "shows"
            m = (nice_date(s.get("date"), "%B %Y"), tag)
            if m != month:
                body += ("</ul>" if month else "") + (f"<h2>{m[0]}</h2>" if not month or month[0] != m[0] else "") + f"<ul class=\"{tag}\">"
                month = m
            body += self.pic(s) if tag == "pics" else self.li(s, show_date=True, with_venue=False)
        if month:
            body += "</ul>"
        else:
            body += "<p style=\"margin-top:20px\">Nothing on the calendar right now. Check back soon.</p>"
        claim = "mailto:corrections@rainorshows.com?subject=" + urllib.parse.quote(f"[ROS] Claim venue page: {name}")
        body += (f"<p style=\"margin-top:24px\">{app}</p>" if online else
                 f"<p class=\"lede\" style=\"margin-top:40px\">Is this your venue? <a href=\"{esc(claim)}\">Claim this page</a> and help keep the calendar right.</p>")
        body += "</main>"
        self.write(f"venue/{vs}", head + body + self.footer())

    # ---- one festival (Dec 29 2026) ----------------------------------
    # Was a 1 KB redirect that said "0 sets". Now the page itself: dates,
    # place, timetable by stage, the bill and past lineups, so a search for
    # "pickathon 2019 lineup" has something to find.
    def festival_page(self, f, past, image):
        name, slug = f["name"], f["slug"]
        start, end = f.get("start") or "", f.get("end") or f.get("start") or ""
        year = start[:4]
        w = f.get("where") or {}
        place = ", ".join(x for x in (w.get("name"), w.get("address") or f.get("neighborhood")) if x)
        sched, lineup = f.get("schedule") or [], f.get("lineup") or []
        bill = f.get("bill") or list(dict.fromkeys(l["artist"] for l in sched + lineup if l.get("artist") and not l.get("event")))
        eds = (past or {}).get("editions") or []
        when = nice_date(start) + (f" to {nice_date(end)}" if end != start else "") + f", {year}"
        desc = f"{name} {year}: {when}" + (f" at {place}" if place else "") + "."
        if bill:
            desc += " " + ", ".join(bill[:6]) + (" and more." if len(bill) > 6 else ".")
        else:
            desc += " Lineup to be announced."
        if eds:
            desc += f" Past lineups {eds[-1]['year']} to {eds[0]['year']}."
        ld = {"@context": "https://schema.org", "@type": "Festival", "name": f"{name} {year}",
              "startDate": start, "endDate": end, "url": f"{SITE}/festival/{slug}/",
              "eventStatus": "https://schema.org/EventScheduled",
              "location": {"@type": "Place", "name": w.get("name") or f.get("neighborhood") or name,
                           "address": w.get("address") or f.get("neighborhood") or ""}}
        if image and not image.endswith("/logo_share.png"):
            ld["image"] = [image]
        if bill:
            ld["performer"] = [{"@type": "MusicGroup", "name": a} for a in bill[:60]]
        title = f"{name} {year} \u2014 " + ("Lineup & Schedule" if sched or lineup else "Lineup" if bill else "Dates & Past Lineups" if eds else "Dates & Lineup") + " | Rain Or Shows"
        head = self.head(title, desc, f"{SITE}/festival/{slug}/", image, app_hash=f"#/festival/{slug}", jsonld=ld)
        body = (f"{self.topbar()}<main><h1>{esc(name)} {year}</h1><p class=\"lede\">{esc(when)}{' &middot; ' + esc(place) if place else ''}</p>"
                f"<p>{esc(f.get('blurb') or '')}</p>"
                f"<a class=\"cta alt\" data-app href=\"/#/festival/{slug}\">Open in Rain Or Shows</a>")
        if f.get("url"):
            body += f"<a class=\"cta\" href=\"{esc(f['url'])}\" rel=\"noopener\">Festival site</a>"
        rows = [(l.get("date") or "", l.get("time") or "", l.get("artist") or "", l.get("stage") or l.get("venue") or "") for l in sched + lineup]
        rows.sort(key=lambda r: (r[0], sort_key({"time": r[1]})))
        day = None
        for d, t, a, v in rows:
            if d != day:
                body += ("</ul>" if day else "") + f"<h2>{nice_date(d)}</h2><ul class=\"shows\">"
                day = d
            body += f"<li><span class=\"t\">{esc(t)}</span><span class=\"n\">{esc(a)}</span><span class=\"v\">{esc(v)}</span></li>"
        if day:
            body += "</ul>"
        if bill and not rows:
            body += f"<h2>On the bill</h2><p>{esc(', '.join(bill))}</p>"
        for k, v in f.get("facts") or []:
            body += f"<h2>{esc(k)}</h2><p>{esc(v)}</p>"
        for e in eds:
            body += (f"<h2>{esc(name)} {e['year']} lineup</h2><p>{esc(', '.join(e['acts']))}</p>"
                     f"<p class=\"lede\"><a href=\"{esc(e['source'])}\" rel=\"noopener\">Source</a></p>")
        self.write(f"festival/{slug}", head + body + "</main>" + self.footer())

    def venue_index(self, venues, counts):
        rows = sorted(venues, key=lambda v: re.sub(r"^the\s+", "", (v.get("name") or "").lower()))
        lis = "".join(
            f"<li><a href=\"/venue/{self.venue_slug(v['name'])}/\">{esc(v['name'])}</a>"
            f" <small>{esc(v.get('neighborhood') or '')}{' · ' + str(counts.get(v['name'], 0)) + ' upcoming' if counts.get(v['name']) else ''}</small></li>"
            for v in rows if v.get("name") and self.venue_slug(v["name"]))
        desc = (f"{len(rows)} §CITY§-area live music venues and comedy rooms, "
                f"{'from the Crystal Ballroom to neighborhood bars' if self.city == 'Portland' else 'big halls to neighborhood bars'}, each with its upcoming show calendar.")
        head = self.head("§CITY§ Live Music Venues \u2014 Every Room's Calendar | Rain Or Shows", desc,
                         f"{SITE}/venue/", f"{SITE}/logo_share.png")
        body = (f"{self.topbar('venues')}<main><h1>§CITY§ music venues</h1><p class=\"lede\">{esc(desc)}</p>"
                f"<ul class=\"venues\">{lis}</ul></main>")
        self.write("venue/", head + body + self.footer())

    # ---- hubs --------------------------------------------------------
    def hub(self, key, path, title, h1, desc, rows, by_day, stamp_date=None):
        head = self.head(title, desc, f"{SITE}{path}", f"{SITE}/logo_share.png")
        body = f"{self.topbar(key)}<main><h1>{esc(h1)}</h1><p class=\"lede\">{esc(desc)}</p>"
        if stamp_date:
            # If a build is ever skipped, say so instead of quietly showing yesterday.
            body += (f"<div class=\"stale\" id=\"stale\" hidden>This list is from {esc(nice_date(stamp_date))}. "
                     "<a href=\"/\">See today&rsquo;s shows</a>.</div>"
                     "<script>(function(){try{var d=new Intl.DateTimeFormat('en-CA',{timeZone:'" + PT_NAME + "'}).format(new Date());"
                     f"if(d!=={json.dumps(stamp_date)})document.getElementById('stale').hidden=false;}}catch(e){{}}}})();</script>")
        body += "<a class=\"cta alt\" data-app href=\"/\">Open the full listings</a>"
        if not rows:
            body += "<p style=\"margin-top:16px\">No shows listed yet. Check the full listings.</p>"
        elif by_day:
            day = None
            for s in rows:
                if s.get("date") != day:
                    if day is not None:
                        body += "</ul>"
                    day = s.get("date")
                    label = "Tonight" if day == self.today.isoformat() else nice_date(day)
                    n = sum(1 for r in rows if r.get("date") == day)
                    body += f"<h2>{esc(label)} &middot; {n} show{'s' if n != 1 else ''}</h2><ul class=\"shows\">"
                body += self.li(s)
            body += "</ul>"
        else:
            body += "<ul class=\"shows\" style=\"margin-top:12px\">" + "".join(self.li(s) for s in rows) + "</ul>"
        body += "</main>"
        self.write(path.strip("/"), head + body + self.footer())

    def hubs(self, shows):
        local = sorted((s for s in shows if not s.get("outOfTown")), key=sort_key)
        t = self.today
        tiso = t.isoformat()
        tonight = [s for s in local if s.get("date") == tiso]
        week_end = (t + datetime.timedelta(days=6)).isoformat()
        week = [s for s in local if tiso <= (s.get("date") or "") <= week_end]
        # Weekend: Friday-Sunday. On Fri/Sat/Sun it's "today through Sunday".
        wd = t.weekday()  # Mon=0
        start = t if wd >= 4 else t + datetime.timedelta(days=4 - wd)
        sun = start + datetime.timedelta(days=6 - start.weekday())
        weekend = [s for s in local if start.isoformat() <= (s.get("date") or "") <= sun.isoformat()]
        rooms = sorted({s.get("venue") for s in tonight if s.get("venue")},
                       key=lambda v: -sum(1 for s in tonight if s.get("venue") == v))
        sample = ", ".join(rooms[:4])
        day = t.strftime("%A, %B %-d")
        self.hub("tonight", "/show/tonight/",
                 f"Live Music in §CITY§ Tonight \u2014 {t.strftime('%a, %b %-d')} | Rain Or Shows",
                 "What\u2019s happening in §CITY§ tonight",
                 f"{len(tonight)} shows in §CITY§, §REGION§ tonight ({day}): concerts, bar gigs and comedy"
                 + (f" at {sample} and more" if sample else "") + ". Updated every morning.",
                 tonight, by_day=False, stamp_date=tiso)
        self.hub("week", "/show/this-week/",
                 f"§CITY§ Concerts This Week \u2014 {t.strftime('%b %-d')}\u2013"
                 f"{(t + datetime.timedelta(days=6)).strftime('%b %-d')} | Rain Or Shows",
                 "§CITY§ live music this week",
                 f"{len(week)} concerts, shows and comedy nights in §CITY§, §REGION§ over the next seven days, "
                 "night by night. Updated every morning.", week, by_day=True, stamp_date=tiso)
        self.hub("weekend", "/show/this-weekend/",
                 f"Things to Do in §CITY§ This Weekend: Live Music & Comedy \u2014 "
                 f"{start.strftime('%b %-d')}\u2013{sun.strftime('%b %-d')} | Rain Or Shows",
                 "§CITY§ live music this weekend",
                 f"{len(weekend)} shows in §CITY§, §REGION§ from {start.strftime('%A, %B %-d')} through "
                 f"{sun.strftime('%A, %B %-d')}. Updated every morning.", weekend, by_day=True, stamp_date=tiso)
        return len(tonight), len(week), len(weekend)
