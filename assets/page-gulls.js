/* The Great Salt Lake at dusk behind the whole page, for Salt Lake City (Jan 2 2027): slow ripples of light on the water and a few gulls
   gliding over it, in place of rain. Same switches as page-rain.js (PageRain.start / stop), so a page asks for its city's sky, not for
   rain. One canvas behind everything, never takes a tap; PageRain.into(el) gives a full-screen layer, the app's Swipe, its own. Ripples are
   thin and faint near the top and longer and brighter down the page, the way water looks near and far. Stops when the tab is hidden; on a
   phone set to less motion it holds still. */
(function(){
'use strict';
if(window.PageRain) return;
var H = document.documentElement, skies = [], raf = 0, last = 0, on = false, TAU = Math.PI * 2, sin = Math.sin;
var css = document.createElement('style');
css.textContent = 'html.raining :is(body,.controls,.results-wrap){background:none!important}';
var calm = window.matchMedia ? matchMedia('(prefers-reduced-motion: reduce)') : { matches: false };
function add(host){
  var cv = document.createElement('canvas'), k = { host: host, cv: cv, g: cv.getContext('2d') }; if(!k.g) return;
  cv.setAttribute('aria-hidden', 'true'); cv.className = 'page-rain';
  cv.style.cssText = 'position:' + (host === document.body ? 'fixed' : 'absolute') + ';left:0;top:0;z-index:-1;pointer-events:none';
  host.insertBefore(cv, host.firstChild); skies.push(k); size(k);
}
function size(k){
  k.w = H.clientWidth; k.h = Math.max(window.innerHeight, H.clientHeight) + 120;
  var dpr = Math.min(2, window.devicePixelRatio || 1), w = k.w, h = k.h, i; k.cv.width = Math.round(w * dpr); k.cv.height = Math.round(h * dpr); k.cv.style.width = w + 'px'; k.cv.style.height = h + 'px';
  var n = Math.min(190, Math.round(w * h / (w < 700 ? 3000 : 6500))); k.rip = []; k.gulls = [];
  for(i = 0; i < n; i++){ var d = Math.pow(Math.random(), .8); k.rip.push({ x: Math.random() * w, y: h * (.16 + .84 * d), d: d, l: (10 + 46 * d) * (.5 + Math.random()), p: Math.random() * TAU, s: 3 + Math.random() * 4, warm: i % 6 === 0 }); }
  for(i = 0, n = w < 700 ? 6 : 11; i < n; i++) k.gulls.push({ x: (i + Math.random() * .7) / n, y: .07 + .86 * ((i * .382) % 1), k: .42 + Math.random() * .58, p: Math.random() * TAU, v: i % 4 ? 1 : -1 });
  k.g.setTransform(dpr, 0, 0, dpr, 0, 0);
}
function gull(g, x, y, s, a, f){   // two long bent wings and a small body; f: wing beat, -1 to 1
  var t = -7 - 7 * f; g.save(); g.translate(x, y); g.rotate(a); g.scale(s, s); g.beginPath();
  g.moveTo(-31, t + 5); g.quadraticCurveTo(-17, t - 7, -5, -1); g.quadraticCurveTo(0, -4, 5, -1); g.quadraticCurveTo(17, t - 7, 31, t + 5);
  g.quadraticCurveTo(17, t - 1, 6, 4); g.quadraticCurveTo(0, 8, -6, 4); g.quadraticCurveTo(-17, t - 1, -31, t + 5); g.fill(); g.restore();
}
function draw(k, ts){
  var g = k.g, t = ts / 1000, i, r; g.clearRect(0, 0, k.w, k.h);
  for(i = 0; i < k.rip.length; i++){
    r = k.rip[i]; var b = .5 + .5 * sin(t * TAU / r.s + r.p), w = r.l * (.55 + .45 * b); g.globalAlpha = (.05 + .3 * b * b) * (.45 + .55 * r.d); g.fillStyle = r.warm ? '#ffc9b0' : '#d9eef2';
    g.beginPath(); g.ellipse(r.x + sin(t * .35 + r.p) * 9, r.y, w / 2, .6 + 1.1 * r.d, 0, 0, TAU); g.fill();
  }
  g.fillStyle = '#f4f8f8';
  for(i = 0; i < k.gulls.length; i++){
    r = k.gulls[i]; var run = k.w + 120, x = (((r.x * run + r.v * t * (9 + 13 * r.k)) % run) + run) % run - 60, y = r.y * k.h + sin(t * .45 + r.p) * 16, beat = sin(t * .5 + r.p * 3) > .45 ? sin(t * 5 + r.p) : .25 * sin(t * .9 + r.p);   // mostly gliding, a few beats now and then
    g.globalAlpha = .4 + .45 * (r.k - .42); gull(g, x, y, r.k, r.v * sin(t * .45 + r.p + 1.57) * .1, beat);
  }
  g.globalAlpha = 1;
}
function tick(ts){   // about 30 frames a second; a sky nobody sees (Swipe is closed) is skipped, and if none is seen it only looks again now and then
  raf = 0; if(!skies.length || document.hidden) return; if(ts - last < 30){ raf = requestAnimationFrame(tick); return; } last = ts;
  var seen = skies.filter(function(k){ return k.cv.offsetWidth; }); seen.forEach(function(k){ draw(k, ts); });
  if(seen.length) raf = requestAnimationFrame(tick); else { raf = -1; setTimeout(function(){ raf = 0; go(); }, 300); }
}
function go(){ if(calm.matches){ skies.forEach(function(k){ draw(k, 0); }); return; } if(!raf && skies.length && !document.hidden) raf = requestAnimationFrame(tick); }
function start(){ if(on) return; on = true; document.head.appendChild(css); H.classList.add('raining'); add(document.body); go(); }
function stop(){ on = false; H.classList.remove('raining'); skies = skies.filter(function(k){ if(k.host === document.body) k.cv.remove(); return k.host !== document.body; }); }
function into(el){ add(el); go(); }
document.addEventListener('visibilitychange', go);
var rz = 0; addEventListener('resize', function(){ clearTimeout(rz); rz = setTimeout(function(){ skies.forEach(function(k){ if(H.clientWidth !== k.w || window.innerHeight > k.h) size(k); }); go(); }, 200); });
window.PageRain = { start: start, stop: stop, into: into, recolor: function(){} };
var me = document.currentScript; if(me && me.hasAttribute('data-on')) start();
})();
