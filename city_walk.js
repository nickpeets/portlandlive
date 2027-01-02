// The walk-through before a city opens (Dec 31 2026, Nick, after Portland's ticket giveaway turned up on Seattle's
// site: "these are the kind of things that need to get worked out when we're opening a new city").
//   node city_walk.js austin [out-dir]     the files here     node city_walk.js seattle --live   rainorshows.com
// Opens every section, menu, popup and page on the city's website and in the app view, and lists anything that names
// another city, one of its rooms or festivals, or links into its pages. Exits 1 when it finds something.
// Signed-in screens (messages, followers) are not covered: look at those by hand. Nothing is written or sent.
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const key = process.argv[2], live = process.argv.includes('--live'), out = process.argv.slice(3).find(a => a[0] !== '-');
const read = f => { try { return JSON.parse(fs.readFileSync(path.join(__dirname, f), 'utf8')); } catch (_) { return null; } };
const src = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8'), CITY = {};
for (const m of src.matchAll(/^  (\w+): \{ code: '(\w+)', name: '([^']+)', base: '([^']*)', state: '(\w+)', region: '([^']+)'/gm)) CITY[m[1]] = { code: m[2], name: m[3], base: m[4], st: m[5], region: m[6] };
const me = Object.keys(CITY).find(k => CITY[k].base === '/' + key || (key === 'portland' && !CITY[k].base));
if (!me) { console.log('no city ' + key); process.exit(2); }
const C = CITY[me], others = Object.keys(CITY).filter(k => k !== me), SITE = 'https://rainorshows.com';
const shows = k => ((read((CITY[k].base.slice(1) || '.') + '/shows.json') || {}).shows || []);
const mine = new Set(shows(me).map(s => s.venue)), rooms = new Set(), esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
others.forEach(k => shows(k).forEach(s => { if (s.venue && s.venue.length > 7 && !mine.has(s.venue)) rooms.add(s.venue); }));
const festsOf = d => ((read(d + 'festivals.json') || {}).festivals || []).map(f => f.name), myFests = new Set(festsOf(C.base ? C.base.slice(1) + '/' : ''));
const fests = [...new Set(others.flatMap(k => festsOf(CITY[k].base ? CITY[k].base.slice(1) + '/' : '')))].filter(n => !myFests.has(n));
const words = others.flatMap(k => [CITY[k].name, CITY[k].region, CITY[k].code]).filter(w => w !== C.region);
// Our own room can hold another city's room name ("Paramount Theatre Oakland"); take ours out before looking.
const own = [...mine].filter(v => [...rooms].some(r => v !== r && v.includes(r))), OWN = own.length ? new RegExp(own.sort((a, b) => b.length - a.length).map(esc).join('|'), 'g') : null;
const clean = t => OWN ? t.replace(OWN, ' ') : t;
const RX = new RegExp('(^|[^\\w])(' + [...words, ...fests, ...rooms].map(esc).join('|') + ')(?![\\w])', 'g');
// Allowed: Board posts shown under the heading "More from <city>" while a new city's Board is quiet, each tagged with its
// city (the Board's own design); the page that sends a giveaway's visitors to its city; the list of cities itself, the company's home state in the terms, a band's own name or home town on a bill.
const OK = /Jay Washington|Tampa Chess Club|^More from |^This giveaway is in |Switch to .* to see it and enter|^Switch to |Scholls Development LLC, Oregon/;
const SKIP = '.city-menu,.foot-cities,script,style,noscript,.show-card,.card,[data-show-slug]';

const ROUTES = ['', '#/venues', '#/festivals', '#/stories', '#/history', '#/board', '#/about', '#/submit', '#/giveaway', '#/privacy', '#/terms', '#/messages', '#/requests'];
const PILLS = ['picksToggle', 'comedyToggle', 'festivalsToggle', 'allAgesToggle', 'outOfTownToggle', 'byHoodToggle', 'followingToggle'];
(async () => {
  const b = await chromium.launch(), found = [], seen = new Set();
  const say = (mode, where, what, ctx) => { const id = where + what; if (!seen.has(mode + id)) { seen.add(mode + id); found.push(`${mode.padEnd(4)} ${where.padEnd(16)} ${what}  |  ${ctx}`); } };
  await Promise.all(['web', 'app'].map(async mode => {
    const cx = await b.newContext({ viewport: mode === 'app' ? { width: 390, height: 844 } : { width: 1180, height: 900 } });
    if (!live) await cx.route(SITE + '/**', async r => {
      const p = decodeURIComponent(new URL(r.request().url()).pathname); let f = path.join(__dirname, p);
      if (!f.startsWith(__dirname)) return r.abort();
      if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
      if (!fs.existsSync(f)) return r.fulfill({ status: 404, contentType: 'text/html', body: fs.readFileSync(path.join(__dirname, '404.html')) });
      const t = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.svg': 'image/svg+xml', '.css': 'text/css' }[path.extname(f)];
      return r.fulfill({ body: fs.readFileSync(f), ...(t ? { contentType: t } : {}) });
    });
    // Somewhere that can't reach jsdelivr, point SUPABASE_JS at a copy of supabase.js (npm pack @supabase/supabase-js),
    // or the Board, stories and giveaway never load and the walk misses them.
    if (process.env.SUPABASE_JS) await cx.route(/cdn\.jsdelivr\.net.*supabase/, r => r.fulfill({ contentType: 'text/javascript', body: fs.readFileSync(process.env.SUPABASE_JS) }));
    await cx.route(/ticketm|imgix|squarespace|zgo\.at|goatcounter|googletagmanager|cloudfront/, r => r.abort());
    if (mode === 'app') await cx.addInitScript(k => { try { localStorage.setItem('ros:city', k); } catch (_) {} }, me);
    const p = await cx.newPage(); p.on('pageerror', e => say(mode, 'script error', e.message, ''));
    const home = SITE + (mode === 'app' ? '/?app=1' : (C.base || '') + '/');
    const look = async where => {
      const got = await p.evaluate(({ SKIP, base, bases }) => {
        const txt = [], link = [];
        const vis = e => e && e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden';
        const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
        while (w.nextNode()) { const n = w.currentNode, e = n.parentElement, t = n.nodeValue.trim(); if (t && vis(e) && !e.closest(SKIP)) txt.push(t); }
        document.querySelectorAll('[title],[placeholder],[aria-label]').forEach(e => { if (vis(e) && !e.closest(SKIP)) ['title', 'placeholder', 'aria-label'].forEach(a => e.getAttribute(a) && txt.push(e.getAttribute(a))); });
        document.querySelectorAll('a[href]').forEach(a => { if (!vis(a) || a.closest('.city-menu,.foot-cities')) return; const u = new URL(a.href);
          if (u.hostname === 'rainorshows.com' && /^(\/[a-z-]+)?\/(show|venue|festival)\//.test(u.pathname) && !u.pathname.startsWith(base + '/')) link.push(u.pathname); });
        return { txt, link, title: document.title };
      }, { SKIP, base: C.base });
      got.txt.push(got.title);
      for (const t of got.txt.filter(t => !OK.test(t.replace(/\s+/g, ' ')) && !(where === '#/board' && others.some(k => t === CITY[k].name)))) for (const m of clean(t).matchAll(RX)) say(mode, where, m[2], t.replace(/\s+/g, ' ').slice(Math.max(0, m.index - 50), m.index + 90));
      got.link.forEach(l => say(mode, where, 'link', l));
      if (out) { fs.mkdirSync(out, { recursive: true }); await p.screenshot({ path: path.join(out, `${mode}-${where.replace(/\W+/g, '-')}.png`) }); }
    };
    await p.goto(home, { waitUntil: 'domcontentloaded' }); await p.waitForTimeout(3500); await look('first visit');
    await p.waitForTimeout(3500); await look('popups');          // anything that slides up by itself
    if (await p.evaluate(() => typeof window.supabase === 'undefined')) say(mode, 'Board, stories', 'not loaded', 'the accounts library was blocked, so this walk is not complete');
    await p.keyboard.press('Escape'); await p.evaluate(() => { [...document.querySelectorAll('button')].filter(b => /maybe later|not now/i.test(b.textContent) && b.getClientRects().length).forEach(b => b.click()); });
    for (const r of ROUTES) { await p.evaluate(h => { location.hash = h || '#/'; }, r); await p.waitForTimeout(1300); if (r === '#/giveaway' && !p.url().startsWith(home.split('?')[0])) console.log(`${mode}: the giveaway address leaves for ${p.url()}, as it should`); else await look(r || 'home');
      // A giveaway belongs to one city: anywhere else its address goes to that city (or, in the app, offers to switch).
      if (r === '#/giveaway') { await p.goto(home, { waitUntil: 'domcontentloaded' }); await p.waitForTimeout(1500); } }
    await p.goto(home, { waitUntil: 'domcontentloaded' }); await p.waitForTimeout(2200);
    for (const id of PILLS) { if (await p.evaluate(i => { const e = document.getElementById(i); if (!e) return false; e.click(); return true; }, id)) { await p.waitForTimeout(700); await look(id.replace('Toggle', ''));
      if (await p.evaluate(i => { const l = document.getElementById(i).closest('.pill,label'); return l && l.getClientRects().length && /no results found|nothing announced yet/i.test(document.querySelector('#results').innerText + document.body.innerText.slice(0, 1500)); }, id)) say(mode, id.replace('Toggle', ''), 'empty section', 'the button is showing but nothing is behind it'); } }
    const top = shows(me).filter(s => s.resaleUrl || s.affiliateUrl)[0] || shows(me)[0];
    if (top) {
      const slug = fs.existsSync(path.join(__dirname, C.base, 'show')) ? fs.readdirSync(path.join(__dirname, C.base, 'show')).find(d => d.startsWith(top.date) && fs.readFileSync(path.join(__dirname, C.base, 'show', d, 'index.html'), 'utf8').includes(top.title.replace(/&/g, '&amp;'))) : '';
      if (slug) { await p.goto(SITE + C.base + '/show/' + slug + '/' + (mode === 'app' ? '?app=1' : '?ref=walk'), { waitUntil: 'domcontentloaded' }); await p.waitForTimeout(2800); await look('a show'); }
      await p.goto(SITE + C.base + '/venue/' + top.venue.toLowerCase().replace(/&/g, 'and').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') + '/' + (mode === 'app' ? '?app=1' : '?ref=walk'), { waitUntil: 'domcontentloaded' }); await p.waitForTimeout(2300); await look('a venue');
    }
    await cx.close();
  }));
  await b.close();
  // The plain pages Google and link previews read.
  const dir = path.join(__dirname, C.base || '.');
  for (const f of [C.base ? 'index.html' : null, 'show/tonight/index.html', 'show/this-week/index.html', 'show/this-weekend/index.html', 'venue/index.html'].filter(Boolean)) {
    if (!fs.existsSync(path.join(dir, f))) { say('page', f, 'missing', ''); continue; }
    const t = fs.readFileSync(path.join(dir, f), 'utf8').replace(/<script[\s\S]*?<\/script>|<!--[\s\S]*?-->/g, '');
    const heads = (t.match(/<title>[^<]*|<h1[^>]*>[^<]*|content="[^"]*"|<p[^>]*>[^<]*/g) || []).map(clean).join('\n');
    for (const m of heads.matchAll(RX)) say('page', f, m[2], heads.slice(Math.max(0, m.index - 40), m.index + 60).replace(/\s+/g, ' '));
  }
  found.sort().forEach(x => console.log(x));
  console.log(found.length ? `\n${found.length} to look at on ${C.name}` : `${C.name}: nothing from another city, website and app`);
  process.exit(found.length ? 1 : 0);
})();
