/* The sky behind the whole page: the city's real weather, right now (Jan 1 2027, Nick: "if it's really foggy in the Bay Area, it'll be
   foggy at the time when they're looking at it. If it's sunny, it'll be sun"). Sun, clouds, rain, thunderstorm, hail, snow, fog, or stars on a clear night.
   It replaces page-rain.js, page-stars.js, page-snow.js and page-fog.js: same drawings, one file, so the sky can change while a page is open.
   Weather: api.weather.gov, the US government's airport readings: free, no key, and it has Canada's airports too. Asked at most every 10 minutes.
   No answer, or a city not in PLACE: the look Nick picked for the city (data-sky on <html>: stars, snow, fog; none means rain).
   <html data-wx> says what is drawn, and live-drop.js draws the same weather in the raindrop pictures. To see any of them: add ?wx=storm (or hail, sun...) to an address.
   One canvas behind everything (z-index -1) that never takes a tap. Stops when the tab is hidden; on a phone set to less motion it holds still, with no lightning.
   PageRain.start(sel): sel names what rain and hail land on. PageRain.stop(). PageRain.into(el): a full-screen layer, the app's Swipe, gets its own.
   index.html makes a small stand-in PageRain that remembers a start() from before this file arrives. */
(function(){
'use strict';
var H = document.documentElement, was = window.PageRain || {}, skies = [], raf = 0, last = 0, on = false, sel = '', kind = '', KINDS = ['sun', 'clouds', 'stars', 'rain', 'storm', 'hail', 'snow', 'fog'];
var calm = window.matchMedia ? matchMedia('(prefers-reduced-motion: reduce)') : { matches: false }, R = Math.random, TAU = 6.2832;
var css = document.createElement('style');
css.textContent = 'html.raining{background:var(--water,#5b8a76)}html.raining.px-bg{background:var(--px-bg)}html.raining :is(body,.controls,.results-wrap){background:none!important}';

/* ---- the weather ---- */
// Airports near the music, best first, and where the sun is asked about. A new city: add a line here.
var PLACE = {
  pdx: [['KPDX'], 45.52, -122.68], sea: [['KBFI', 'KSEA'], 47.61, -122.33], bay: [['KSFO', 'KOAK'], 37.78, -122.42], aus: [['KATT', 'KAUS'], 30.27, -97.74],
  den: [['KDEN', 'KBKF'], 39.74, -104.99], lax: [['KLAX', 'KBUR'], 34.05, -118.24], slc: [['KSLC'], 40.76, -111.89], boi: [['KBOI'], 43.62, -116.2], van: [['CYVR'], 49.28, -123.12]
};
var RANK = ['storm', 'hail', 'snow', 'rain', 'fog'];   // any airport's storm, rain or fog counts; for clouds or clear, the first airport's word is taken
function kindOf(p, city){
  if(!p || !p.timestamp || Date.now() - Date.parse(p.timestamp) > 108e5) return '';   // older than three hours is no news
  var raw = ' ' + (p.rawMessage || '').split(' RMK')[0] + ' ', say = (p.textDescription || '').toLowerCase() + ' ' + (p.presentWeather || []).map(function(w){ return w.inVicinity ? '' : w.weather || ''; }).join(' ');
  var C = (p.cloudLayers || []).map(function(c){ return [c.amount, c.base && c.base.value]; }); if(!C.length) raw.replace(/ (FEW|SCT|BKN|OVC|VV)(\d{3})/g, function(_, a, b){ C.push([a, b * 30.5]); });
  if(!say.trim() && !C.length && !/ (CLR|SKC|CAVOK|NSC|NCD) /.test(raw) && !p.rawMessage) return '';
  if(/thunder/.test(say) || / [+-]?TS[A-Z]* /.test(raw)) return 'storm';
  if(/hail|snow_pellets/.test(say) || / [+-]?(SH)?(GR|GS)[A-Z]* /.test(raw)) return 'hail';
  if(/snow|ice_pellets|sleet/.test(say) || / [+-]?(SH|BL|DR)?(RA)?(SN|PL|SG)[A-Z]* /.test(raw)) return 'snow';
  if(/rain|drizzle|showers/.test(say) || / [+-]?(SH|FZ)?(RA|DZ)[A-Z]* /.test(raw)) return 'rain';
  var far = p.visibility && p.visibility.value, low = C.some(function(c){ return /BKN|OVC|VV/.test(c[0]) && c[1] !== null && c[1] <= (city === 'bay' ? 400 : 120); });   // the Bay Area's fog is often reported as very low cloud
  if(low || (/fog/.test(say) && (far == null || far <= 5000)) || / (FZ|BC|MI|PR)?FG /.test(raw)) return 'fog';
  return C.some(function(c){ return /BKN|OVC|VV/.test(c[0]) && !(c[1] > 5500); }) || (!C.length && /cloudy/.test(say) && !/partly/.test(say)) ? 'clouds' : 'clear';   // thin, very high cloud still looks like a clear sky
}
function sunUp(lat, lon){   // is the sun above the horizon there now? good to a few minutes
  var d = Date.now() / 864e5 - 10957.5, r = Math.PI / 180, g = (357.53 + .9856 * d) * r, l = (280.46 + .98565 * d + 1.915 * Math.sin(g) + .02 * Math.sin(2 * g)) * r, dec = Math.asin(.3978 * Math.sin(l)),
    ra = Math.atan2(.9175 * Math.sin(l), Math.cos(l)), ha = (280.46 + 360.98565 * d + lon) * r - ra;
  return Math.sin(lat * r) * Math.sin(dec) + Math.cos(lat * r) * Math.cos(dec) * Math.cos(ha) > -.0145;
}
function city(){ try{ return currentCity(); }catch(_){ return H.getAttribute('data-city') || 'pdx'; } }
function picked(){ var k = H.getAttribute('data-sky'); return KINDS.indexOf(k) < 0 ? 'rain' : k; }
function look(w, P){ return w === 'clear' ? (sunUp(P[1], P[2]) ? 'sun' : 'stars') : w; }
function kept(c){ try{ var k = JSON.parse(localStorage.getItem('ros:wx') || '{}')[c]; return k && Date.now() - k.at < 54e5 ? k : null; }catch(_){ return null; } }
function keep(c, w){ try{ var a = JSON.parse(localStorage.getItem('ros:wx') || '{}'); a[c] = { w: w, at: Date.now() }; localStorage.setItem('ros:wx', JSON.stringify(a)); }catch(_){} }
function ask(c, P){
  return Promise.all(P[0].map(function(s){
    var a = window.AbortController ? new AbortController() : null, t = setTimeout(function(){ if(a) a.abort(); }, 8000);
    return fetch('https://api.weather.gov/stations/' + s + '/observations/latest', a ? { signal: a.signal } : {}).then(function(r){ return r.ok ? r.json() : null; }).then(function(j){ return kindOf(j && j.properties, c); }).catch(function(){ return ''; }).then(function(k){ clearTimeout(t); return k; });
  })).then(function(a){ return RANK.filter(function(k){ return a.indexOf(k) >= 0; })[0] || a.filter(Boolean)[0] || ''; });
}
var asking = false;
function weather(){   // show what is known, then ask if that is more than 10 minutes old
  var t = /[?&]wx=([a-z]+)/.exec(location.search), c = city(), P = PLACE[c], k; if(t && KINDS.indexOf(t[1]) >= 0){ set(t[1]); return; }
  if(!P || !window.fetch || !window.Promise){ set(picked()); return; }
  k = kept(c); if(k) set(look(k.w, P)); if((k && Date.now() - k.at < 6e5) || asking) return;
  asking = true; if(!k && !kind) setTimeout(function(){ if(!kind) set(picked()); }, 1500);   // a slow answer: the city's own look first
  ask(c, P).then(function(w){ asking = false; if(w){ keep(c, w); set(look(w, P)); } else if(!k) set(picked()); });
}

/* ---- the layers ---- */
function add(host){
  var cv = document.createElement('canvas'), k = { host: host, cv: cv, g: cv.getContext('2d') }; if(!k.g) return;
  cv.setAttribute('aria-hidden', 'true'); cv.className = 'page-rain';
  cv.style.cssText = 'position:' + (host === document.body ? 'fixed' : 'absolute') + ';left:0;top:0;z-index:-1;pointer-events:none;opacity:0;transition:opacity .9s';
  host.insertBefore(cv, host.firstChild); skies.push(k); size(k);
}
function size(k){
  k.w = H.clientWidth; k.h = Math.max(window.innerHeight, H.clientHeight) + 120;   // taller than the screen, so a phone's shrinking address bar never bares an edge
  var d = kind === 'fog' ? .25 : Math.min(2, window.devicePixelRatio || 1);   // fog has no edges, so it is drawn small and stretched
  k.cv.width = Math.ceil(k.w * d); k.cv.height = Math.ceil(k.h * d); k.cv.style.width = k.w + 'px'; k.cv.style.height = k.h + 'px'; k.g.setTransform(d, 0, 0, d, 0, 0); k.hit = []; k.cards = []; k.seen = 0; k.bolt = null; k.next = 0; k.m = k.w < 700;
  if(kind) SKY[kind].make(k);
}
function set(w){
  if(!w || w === kind) return; kind = w; H.setAttribute('data-wx', w);
  skies.forEach(function(k){ k.cv.style.opacity = 0; size(k); }); requestAnimationFrame(show); go();
}
function show(){ skies.forEach(function(k){ void k.cv.offsetWidth; k.cv.style.opacity = 1; }); }
function many(n, f){ var a = []; while(a.length < n) a.push(f(a.length)); return a; }
function dot(g, x, y, r){ g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill(); }

/* ---- rain, storm, hail: they fall, and land on the cards ---- */
function drop(k, any){ var z = R(); return { z: z, x: R() * (k.w + k.h * .27), y: any ? R() * k.h : -40 - R() * 120, l: 13 + z * 17, v: 240 + z * 260 }; }
function cardsOf(k, ts){
  if(k.host !== document.body || !sel) return []; if(ts - k.seen > 400 || !k.seen){ k.seen = ts; k.cards = []; var a = document.querySelectorAll(sel), i, r; for(i = 0; i < a.length && k.cards.length < 14; i++){ r = a[i].getBoundingClientRect(); if(r.bottom > 0 && r.top < k.h && r.width) k.cards.push(a[i]); } }
  return k.cards.map(function(c){ return c.getBoundingClientRect(); });
}
function fall(k, ts, dt, ice, fast){
  var g = k.g, B = cardsOf(k, ts), i, j, d, lean = ice ? .12 : .27; g.lineCap = 'round'; g.strokeStyle = g.fillStyle = ice ? '#fff' : getRain();
  for(i = 0; i < k.p.length; i++){
    d = k.p[i]; var y0 = d.y; d.y += d.v * fast * dt; d.x -= d.v * fast * dt * lean;
    if(d.z > .35) for(j = 0; j < B.length; j++) if(d.x > B[j].left + 6 && d.x < B[j].right - 6){ var e = k.cards[j]._edge, off = e ? e(d.x - B[j].left) : 0, top = B[j].top + off;
      if(d.y > top && (y0 <= top || (e && d.y < top + 40))){ if(k.hit.length < 40) k.hit.push({ c: k.cards[j], x: d.x, off: off, a: 0, z: d.z, way: R() - .5 }); d.y = k.h + 99; break; } }
    if(d.y - d.l > k.h){ k.p[i] = drop(k); continue; }
    if(ice){ g.globalAlpha = .16 + d.z * .16; g.lineWidth = 1.6 + d.z * 2.6; g.beginPath(); g.moveTo(d.x, d.y); g.lineTo(d.x + d.l * .2, d.y - d.l * 1.7); g.stroke(); g.globalAlpha = .5 + d.z * .5; dot(g, d.x, d.y, 1.5 + d.z * 2.3); }   // a stone with a streak behind it, so it isn't taken for snow
    else { g.globalAlpha = .1 + d.z * .2; g.lineWidth = 1.1 + d.z * 1.1; g.beginPath(); g.moveTo(d.x, d.y); g.lineTo(d.x + d.l * .27, d.y - d.l); g.stroke(); }
  }
  k.hit = k.hit.filter(function(s){ s.a += dt * (ice ? 2.4 : 3.2); if(s.a >= 1 || !s.c.isConnected) return false; var y = s.c.getBoundingClientRect().top + s.off;
    if(ice){ g.globalAlpha = .9 * (1 - s.a * .6); dot(g, s.x + s.way * 46 * s.a, y - 3 - Math.sin(s.a * Math.PI) * (12 + s.z * 12), 1.5 + s.z * 2.3); return true; }   // a hailstone bounces
    g.globalAlpha = (1 - s.a) * .5; for(var j = -1; j < 2; j++) dot(g, s.x + j * 9 * s.a, y - 2 - Math.sin(s.a * Math.PI) * (j ? 7 : 11), 1 + s.z * .6); return true; });
}
var rainC = ''; function getRain(){ return rainC || (rainC = getComputedStyle(H).getPropertyValue('--rain').trim() || '#fff'); }
// Lightning: one bolt every 6 to 13 seconds and a soft glow that rises and fades once. Never a strobe: quick flashes can bring on seizures.
function bolt(k, ts){
  var g = k.g, b = k.bolt, t, a, i; if(calm.matches) return;
  if(!k.next) k.next = ts + 1800;
  if(!b && ts > k.next){ var x = k.w * (k.m ? .1 + R() * .8 : R() < .5 ? .02 + R() * .12 : .86 + R() * .12), y = -10, p = [[x, y]], f = [], end = k.h * (.45 + R() * .3); while(y < end){ y += 16 + R() * 30; x += (R() - .5) * 46; p.push([x, y]); if(R() < .2 && f.length < 3){ var q = [[x, y]], u = x, v = y, s = R() < .5 ? -1 : 1, n = 3 + R() * 4; while(n-- > 0){ v += 12 + R() * 18; u += s * (8 + R() * 20); q.push([u, v]); } f.push(q); } }
    b = k.bolt = { at: ts, p: p, f: f }; k.next = ts + 6000 + R() * 7000; }
  if(!b) return; t = (ts - b.at) / 1000; if(t > 1.1){ k.bolt = null; return; } a = t < .09 ? t / .09 : Math.pow(1 - (t - .09) / 1.01, 2);
  var q2 = g.createRadialGradient(b.p[0][0], 0, 0, b.p[0][0], 0, k.h * .95); q2.addColorStop(0, 'rgba(226,232,255,.42)'); q2.addColorStop(1, 'rgba(226,232,255,.05)'); g.globalAlpha = a; g.fillStyle = q2; g.fillRect(0, 0, k.w, k.h);
  function line(p, w, c){ g.strokeStyle = c; g.lineWidth = w; g.beginPath(); g.moveTo(p[0][0], p[0][1]); for(i = 1; i < p.length; i++) g.lineTo(p[i][0], p[i][1]); g.stroke(); }
  g.lineJoin = g.lineCap = 'round'; line(b.p, 11, 'rgba(190,205,255,.25)'); b.f.concat([b.p]).forEach(function(p, n, A){ line(p, n === A.length - 1 ? 3.4 : 1.7, '#fffdf2'); }); g.globalAlpha = 1;
}

/* ---- clouds and fog are soft pictures made once, then slid along ---- */
var PUFF = null, BANK = null;
function puff(s){
  var c = document.createElement('canvas'), g, r = s, i; c.width = 300; c.height = 130; g = c.getContext('2d'); function rnd(){ return (r = r * 16807 % 2147483647) / 2147483647; }
  for(i = 0; i < 26; i++){ var u = (i + rnd()) / 26, hill = Math.sin(Math.PI * u), B = 14 + 30 * hill * (.6 + .4 * rnd()), x = 34 + u * 232, y = 96 - hill * 34 * rnd() - B * .35, q = g.createRadialGradient(x, y - B * .2, B * .15, x, y, B);
    q.addColorStop(0, 'rgba(255,255,255,.62)'); q.addColorStop(.6, 'rgba(250,252,255,.3)'); q.addColorStop(1, 'rgba(245,249,255,0)'); g.fillStyle = q; dot(g, x, y, B); }
  return c;
}
// Few, faint and spread over the whole width (Nick, Jan 1 2027: "there's too many clouds, and I don't want to get away from the color of the city").
function puffs(k, n){ PUFF = PUFF || [puff(11), puff(203), puff(977)]; k.c = many(n, function(i){ var z = (i * .618) % 1; return { t: i % 3, y: ((i * 3 % n) + .35) / n * k.h * .86, x: (i + .62) / n, z: z, s: (k.m ? .62 : .95) * (.75 + z * .6) }; }); }
function drift(k, t, a, v){ k.c.forEach(function(c){ var w = 300 * c.s, W = k.w + w; k.g.globalAlpha = a * (1 + c.z * .5); k.g.drawImage(PUFF[c.t], (c.x * W + t * v * (5 + c.z * 7)) % W - w, c.y, w, 130 * c.s); }); k.g.globalAlpha = 1; }
// y, h: where a fog bank sits and how tall it is (1 = the screen). w: how wide the picture is laid (1 = its own shape). v: px a second. a: how thick.
var BANKS = [[0, -.12, .62, 1, 7, .3], [1, .2, .6, 1.3, 13, .28], [0, .48, .62, 1.15, 19, .32], [1, .62, .5, .85, 30, .28]], TW = 512, TH = 160;
function bank(seed){   // smooth noise that meets itself left to right, thinned out toward the top and bottom
  var c = document.createElement('canvas'), g, im, n = [], o, x, y, r = seed; c.width = TW; c.height = TH; g = c.getContext('2d'); im = g.createImageData(TW, TH);
  function rnd(){ return (r = r * 16807 % 2147483647) / 2147483647; }
  for(o = 0; o < 5; o++){ var nx = 4 << o, ny = (3 << o) + 2, v = []; for(x = 0; x < nx * ny; x++) v.push(rnd()); n.push([nx, ny, v, 3 << o]); }
  for(y = 0; y < TH; y++) for(x = 0; x < TW; x++){
    var s = 0, amp = .5; for(o = 0; o < 5; o++){ var L = n[o], fx = x / TW * L[0], fy = y / TH * L[3], ix = fx | 0, iy = fy | 0, ux = fx - ix, uy = fy - iy, jx = (ix + 1) % L[0]; ux *= ux * (3 - 2 * ux); uy *= uy * (3 - 2 * uy);
      var p = L[2], a = iy * L[0], b = a + L[0]; s += amp * ((p[a + ix] * (1 - ux) + p[a + jx] * ux) * (1 - uy) + (p[b + ix] * (1 - ux) + p[b + jx] * ux) * uy); amp *= .5; }
    var t = y / TH, e = Math.sin(Math.PI * t), k = Math.max(0, Math.min(1, (s + .22 * e - .5) / .36)), i = (y * TW + x) * 4;
    im.data[i] = 216; im.data[i + 1] = 226; im.data[i + 2] = 236; im.data[i + 3] = 255 * k * k * (3 - 2 * k) * Math.min(1, e * 1.6);
  }
  g.putImageData(im, 0, 0); return c;
}

/* ---- each sky: make(k) sets its parts for a screen, draw(k, seconds, ts, dt) draws a frame ---- */
// A sunny day is the city's own (Nick, Jan 1 2027: "you could also do like Puget Sound... little things that are glittering across the screen. So I
// think it should fit the city that we're in"): sun on the Sound in Seattle, rose petals in Portland, aspen leaves in Denver, jacaranda blossoms in
// Los Angeles, monarchs in Austin, gulls over the Bay. A city with nothing of its own gets soft circles of light. A new city: a line in DAY.
// Everything is worked out from the time and a seed, so live-drop.js can draw the same behind a raindrop: sunny(g, w, h, seconds, seed).
function num(i, j, s){ var v = Math.sin(i * 127.1 + j * 311.7 + s * 74.7) * 43758.5453; return v - Math.floor(v); }
function wrap(a, n){ return ((a % n) + n) % n; }
// n little things that fall and turn over as they go. put(g, size, i) draws one at 0,0.
function falling(g, w, h, t, s, n, size, v, put){
  for(var i = 0; i < n; i++){ var z = num(i, 1, s), p = num(i, 2, s) * TAU, y = wrap(num(i, 3, s) * (h + 60) + t * v * (.6 + z * .8), h + 60) - 30, x = wrap(num(i, 4, s) * (w + 60) - t * v * .35 + Math.sin(t * (.5 + z * .4) + p) * 26, w + 60) - 30;
    g.save(); g.translate(x, y); g.rotate(p + Math.sin(t * .7 + p) * .9 + t * .15 * (i % 2 ? 1 : -1)); g.scale(1, .35 + .65 * Math.abs(Math.cos(t * (.8 + z * .5) + p))); g.globalAlpha = .5 + z * .4; put(g, size * (.65 + z * .7), i); g.restore(); }
}
function petal(g, r, i){ g.fillStyle = ['#f7c3c8', '#fbdcd8', '#ee9fac'][i % 3]; g.beginPath(); g.moveTo(0, r); g.bezierCurveTo(-r * 1.25, r * .2, -r * .95, -r, -r * .1, -r * .78); g.quadraticCurveTo(0, -r * .66, r * .1, -r * .78); g.bezierCurveTo(r * .95, -r, r * 1.25, r * .2, 0, r); g.fill(); }
function aspen(g, r, i){ g.fillStyle = g.strokeStyle = ['#ffd257', '#f7bd3c', '#ffe291'][i % 3]; g.beginPath(); g.moveTo(0, -r * 1.15); g.bezierCurveTo(r * .5, -r * .8, r * 1.15, -r * .3, r * .95, r * .3); g.bezierCurveTo(r * .8, r * .85, r * .2, r * .9, 0, r * .72); g.bezierCurveTo(-r * .2, r * .9, -r * .8, r * .85, -r * .95, r * .3); g.bezierCurveTo(-r * 1.15, -r * .3, -r * .5, -r * .8, 0, -r * 1.15); g.fill();
  g.lineWidth = r * .16; g.beginPath(); g.moveTo(0, r * .6); g.quadraticCurveTo(r * .1, r * 1.2, r * .4, r * 1.7); g.stroke(); g.strokeStyle = 'rgba(122,62,10,.4)'; g.lineWidth = r * .1; g.beginPath(); g.moveTo(0, -r * .8); g.lineTo(0, r * .7); g.stroke(); }
function jacaranda(g, r, i){ g.fillStyle = ['#d3bcff', '#ebdfff', '#bda0f5'][i % 3]; for(var j = 0; j < 5; j++){ var a = j * TAU / 5; g.beginPath(); g.ellipse(Math.cos(a) * r * .58, Math.sin(a) * r * .58, r * .55, r * .36, a, 0, TAU); g.fill(); } g.fillStyle = '#fff4cf'; dot(g, 0, 0, r * .24); }
function monarch(g, x, y, r, a, f){   // f: how open the wings are, 0 to 1
  g.save(); g.translate(x, y); g.rotate(a); for(var d = -1; d < 2; d += 2){ g.save(); g.scale(d * (.18 + .82 * f), 1); g.fillStyle = '#ffb24d'; g.strokeStyle = '#3a1a08'; g.lineWidth = r * .1; g.lineJoin = 'round';
    g.beginPath(); g.moveTo(0, -r * .1); g.bezierCurveTo(r * .4, -r * 1.1, r * 1.5, -r * 1.25, r * 1.35, -r * .5); g.quadraticCurveTo(r * 1.15, 0, 0, r * .12); g.fill(); g.stroke(); g.beginPath(); g.moveTo(0, r * .05); g.bezierCurveTo(r * .9, 0, r * 1.2, r * .55, r * .7, r * .95); g.quadraticCurveTo(r * .2, r * .95, 0, r * .2); g.fill(); g.stroke();
    g.restore(); }
  g.fillStyle = '#2a1206'; g.beginPath(); g.ellipse(0, r * .1, r * .1, r * .55, 0, 0, TAU); g.fill(); g.restore(); }
function gull(g, x, y, s, a, f){ var t = -9 * f; g.save(); g.translate(x, y); g.rotate(a); g.scale(s, s); g.beginPath(); g.moveTo(-24, t); g.quadraticCurveTo(-10, t * .5 - 8, 0, 0); g.quadraticCurveTo(10, t * .5 - 8, 24, t); g.quadraticCurveTo(10, t * .4 - 1, 0, 7); g.quadraticCurveTo(-10, t * .4 - 1, -24, t); g.fill(); g.restore(); }
function gulls(g, w, h, t, s, n, k){   // mostly gliding, with a few wingbeats now and then
  g.fillStyle = '#fff6e0'; g.globalAlpha = .62; for(var i = 0; i < n; i++){ var z = num(i, 5, s), x = wrap((i + num(i, 6, s) * .8) / n * (w + 120) + t * (11 + z * 11), w + 120) - 60, y = h * (.06 + .84 * wrap(i * .382 + .03, 1)) + Math.sin(t * .5 + i * 1.7) * 16, beat = Math.sin(t * .55 + i * 2.3) > .6 ? Math.sin(t * 9 + i) : .3 + .1 * Math.sin(t * 1.3 + i); gull(g, x, y, k * (.6 + z * .5), Math.cos(t * .5 + i * 1.7) * .12, .35 + beat * .6); } }
function water(g, w, h, t, s, n){   // the sun on the Sound: short ripples that slide and fade, and sparks that catch the light
  var i, z, x, y, a, L; g.lineCap = 'round'; g.strokeStyle = '#efe4ff';
  for(i = 0; i < n; i++){ z = num(i, 1, s); y = num(i, 2, s) * h; L = (10 + z * 22) * (.7 + y / h * .7); x = wrap(num(i, 3, s) * (w + 80) + t * (4 + z * 7), w + 80) - 40; a = .5 + .5 * Math.sin(t * (.5 + z * .6) + i * 2.4); g.globalAlpha = (.1 + .26 * a); g.lineWidth = 1.6 + z * 1.2;
    g.beginPath(); g.moveTo(x - L, y); g.quadraticCurveTo(x - L / 2, y - 4 - z * 3, x, y); g.quadraticCurveTo(x + L / 2, y + 4 + z * 3, x + L, y); g.stroke(); }
  for(i = 0; i < n * .8; i++){ z = num(i, 4, s); var T = 2.6 + z * 2.4, u = t / T + num(i, 5, s), c = Math.floor(u); a = Math.pow(Math.sin(Math.PI * (u - c)), 3); x = num(i + c * 17, 6, s) * w; y = num(i + c * 17, 7, s) * h; L = (3 + z * 7) * (.4 + .6 * a);   // each spark comes up somewhere new
    g.globalAlpha = a * .9; g.fillStyle = i % 3 ? '#fff' : '#ffe9b0'; g.beginPath(); g.moveTo(x, y - L); g.quadraticCurveTo(x, y, x + L * 1.5, y); g.quadraticCurveTo(x, y, x, y + L); g.quadraticCurveTo(x, y, x - L * 1.5, y); g.quadraticCurveTo(x, y, x, y - L); g.fill(); }
}
function circles(g, w, h, t, s, n, m){ for(var i = 0; i < n; i++){ var z = num(i, 1, s), r = m ? 20 + z * 34 : 30 + z * 62, W = w + 2 * r, x = wrap((i + num(i, 2, s) * .6) / n * W + t * (3 + z * 5), W) - r, y = wrap(i * 5 / 9 + num(i, 3, s) * .08, 1) * h + Math.sin(t * .2 + i) * 22;
  g.globalAlpha = .06 + .07 * (.5 + .5 * Math.sin(t * .45 + i)); g.fillStyle = '#ffe2a0'; dot(g, x, y, r); g.globalAlpha *= .8; g.lineWidth = 1.5; g.strokeStyle = '#fff0c8'; g.beginPath(); g.arc(x, y, r - 1, 0, TAU); g.stroke(); } }
// few: how many little things suit this much screen.
var DAY = {
  sea: function(g, w, h, t, s, few){ water(g, w, h, t, s, few * 1.5); },
  pdx: function(g, w, h, t, s, few, m){ falling(g, w, h, t, s, few * .8, m ? 7 : 9, 22, petal); },
  den: function(g, w, h, t, s, few, m){ falling(g, w, h, t, s, few * .7, m ? 7 : 9, 26, aspen); },
  lax: function(g, w, h, t, s, few, m){ falling(g, w, h, t, s, few * .8, m ? 6.5 : 8, 20, jacaranda); },
  bay: function(g, w, h, t, s, few, m){ gulls(g, w, h, t, s, m ? 5 : 9, m ? .75 : 1); },
  aus: function(g, w, h, t, s, few, m){ for(var i = 0, n = m ? 5 : 9; i < n; i++){ var z = num(i, 1, s), p = num(i, 2, s) * TAU, v = 13 + z * 9, W = w + 80, x = wrap((i + num(i, 3, s) * .7) / n * W + t * v + Math.sin(t * .7 + p) * 30, W) - 40, y = h * (.07 + .82 * wrap(i * .618 + .05, 1)) + Math.sin(t * .9 + p) * 24 + Math.sin(t * 2.3 + p) * 6, glide = Math.sin(t * .6 + p) > .55; g.globalAlpha = .9; monarch(g, x, y, (m ? 10 : 14) * (.75 + z * .5), 1.1 + Math.cos(t * .9 + p) * .4, glide ? .9 : .5 + .5 * Math.sin(t * (8 + z * 3) + p)); } }
};
function sunny(g, w, h, t, s){
  var m = w < 700, few = Math.min(60, Math.round(w * h / (m ? 15000 : 24000)) + 4), L = Math.max(w * .75, h * .8), q, c = H.getAttribute('data-city') || city(); g.globalAlpha = 1;
  g.save(); g.translate(w * .5, -h * .12); g.scale(w / L * .85, 1); q = g.createRadialGradient(0, 0, 0, 0, 0, L); q.addColorStop(0, 'rgba(255,226,150,.14)'); q.addColorStop(.5, 'rgba(255,222,145,.056)'); q.addColorStop(1, 'rgba(255,214,130,0)'); g.globalAlpha = .82 + .18 * Math.sin(t * .6); g.fillStyle = q; g.fillRect(-L, 0, 2 * L, L * 1.2); g.restore();   // a little warmth at the top
  (DAY[c] || function(){ circles(g, w, h, t, s, m ? 9 : 15, m); })(g, w, h, t, s, few, m); g.globalAlpha = 1;
}
function area(k, a, b, max){ return Math.min(max, Math.round(k.w * k.h / (k.m ? a : b))); }
var SKY = {
  rain: { make: function(k){ k.p = many(area(k, 4200, 4200, 190), function(){ return drop(k, true); }); }, draw: function(k, t, ts, dt){ fall(k, ts, dt, 0, 1); } },
  storm: { make: function(k){ k.p = many(area(k, 2700, 2700, 300), function(){ return drop(k, true); }); puffs(k, k.m ? 3 : 5); k.c.forEach(function(c){ c.y = c.y * .3 - 20; c.s *= 1.5; }); },
    draw: function(k, t, ts, dt){ k.g.globalAlpha = .16; k.g.fillStyle = '#0b1024'; k.g.fillRect(0, 0, k.w, k.h); drift(k, t, .1, 1.6); bolt(k, ts); fall(k, ts, dt, 0, 1.5); } },
  hail: { make: function(k){ k.p = many(area(k, 4600, 5600, 170), function(){ return drop(k, true); }); }, draw: function(k, t, ts, dt){ fall(k, ts, dt, 1, 1.5); } },
  snow: { make: function(k){ k.p = many(area(k, 2600, 5200, 260), function(){ return { x: R() * k.w, y: R() * k.h, z: R(), p: R() * TAU }; }); },   // z: how near, so how big, bright and fast
    draw: function(k, t){ var g = k.g; g.fillStyle = '#fff'; k.p.forEach(function(f){ var y = (f.y + t * (16 + f.z * 34)) % (k.h + 12) - 6, x = (f.x + Math.sin(t * (.5 + f.z * .5) + f.p) * (8 + f.z * 10) + t * 4 + 40) % k.w; g.globalAlpha = .35 + f.z * .5; dot(g, x, y, 1 + f.z * 2.1); }); } },
  stars: { make: function(k){ k.p = many(area(k, 1500, 2600, 300), function(i){ return { x: R() * k.w, y: R() * k.h, big: i % 9 === 0, r: .8 + R() * 1.2, p: R() * TAU, s: [2, 3, 3, 6][i % 4], warm: i % 5 === 0 }; }); },
    draw: function(k, t){ var g = k.g; k.p.forEach(function(s){ var b = .5 + .5 * Math.sin(t * TAU / s.s + s.p), a; b *= b; a = (s.big ? .25 + .75 * b : .15 + .75 * b) * Math.min(1, .35 + s.y / k.h);   // brighter down the page, where the sunset has gone to night
      g.globalAlpha = a; g.fillStyle = s.warm ? '#ffe2b0' : '#fff'; dot(g, s.x, s.y, s.big ? 1.9 : s.r);
      if(s.big){ var L = 4 + 7 * b; g.globalAlpha = a * .85; g.beginPath(); g.moveTo(s.x, s.y - L); g.quadraticCurveTo(s.x, s.y, s.x + L, s.y); g.quadraticCurveTo(s.x, s.y, s.x, s.y + L); g.quadraticCurveTo(s.x, s.y, s.x - L, s.y); g.quadraticCurveTo(s.x, s.y, s.x, s.y - L); g.fill(); } }); } },
  fog: { make: function(){ BANK = BANK || [bank(7), bank(1234)]; }, draw: function(k, t){ t += 40; BANKS.forEach(function(b, i){
      var bh = b[2] * k.h, bw = Math.max(bh * TW / TH * b[3] * .8, k.w * .9), x = (t * b[4] + i * 388) % bw - bw, y = (b[1] + Math.sin(t / 9 + i * 2) * .012) * k.h;
      k.g.globalAlpha = b[5] * (.85 + .15 * Math.sin(t / 7 + i * 1.7)); for(; x < k.w; x += bw) k.g.drawImage(BANK[b[0]], x, y, bw, bh); }); } },
  clouds: { make: function(k){ puffs(k, k.m ? 4 : 5); }, draw: function(k, t){ drift(k, t % 1e5, .15, 1); } },
  sun: { make: function(k){ k.seed = 1 + R() * 900; }, draw: function(k, t){ sunny(k.g, k.w, k.h, t, k.seed); } }
};
function draw(k, ts, dt){ k.g.globalAlpha = 1; k.g.clearRect(0, 0, k.w, k.h); SKY[kind].draw(k, ts / 1000, ts, dt); }
function tick(ts){   // about 30 frames a second; a sky nobody sees (Swipe is closed) is skipped, and if none is seen it only looks again now and then
  raf = 0; if(!kind || !skies.length || document.hidden) return; var dt = ts - last; if(dt < 24){ raf = requestAnimationFrame(tick); return; } last = ts; dt = Math.min(dt, 80) / 1000;
  var seen = skies.filter(function(k){ return k.cv.offsetWidth; }); seen.forEach(function(k){ draw(k, ts, dt); });
  if(seen.length) raf = requestAnimationFrame(tick); else { raf = -1; setTimeout(function(){ raf = 0; go(); }, 300); }
}
function go(){ if(!kind) return; if(calm.matches){ skies.forEach(function(k){ draw(k, 20000, 0); }); return; } if(!raf && skies.length && !document.hidden) raf = requestAnimationFrame(tick); }

/* ---- the switches ---- */
function start(s){ if(typeof s === 'string') sel = s; if(on) return; on = true; document.head.appendChild(css); H.classList.add('raining'); add(document.body); requestAnimationFrame(show); go(); }
function stop(){ on = false; H.classList.remove('raining'); skies = skies.filter(function(k){ if(k.host === document.body) k.cv.remove(); return k.host !== document.body; }); }
function into(el){ add(el); requestAnimationFrame(show); go(); }
window.PageRain = { start: start, stop: stop, into: into, set: set, sunny: sunny, kindOf: kindOf, sunUp: sunUp };
document.addEventListener('visibilitychange', function(){ if(!document.hidden){ weather(); go(); } });
setInterval(function(){ if(!document.hidden) weather(); }, 3e5);
var rz = 0; addEventListener('resize', function(){ clearTimeout(rz); rz = setTimeout(function(){ skies.forEach(function(k){ if(H.clientWidth !== k.w || window.innerHeight > k.h) size(k); }); go(); }, 200); });
if(calm.addEventListener) calm.addEventListener('change', go);
if(H.classList.contains('ros-app')){ var sw = document.getElementById('swOv'); if(sw) into(sw); }   // behind the Swipe cards
if(typeof was.want === 'string') start(was.want);
weather();
})();
