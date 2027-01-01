/* Stars behind the whole page, for a city whose sky is a sunset (Jan 1 2027, Nick: "instead of raining, it's like sunset with the
   stars kind of blinking"). Same switches as page-rain.js (PageRain.start / stop), so a page asks for its city's sky, not for rain.
   One canvas behind everything, never takes a tap; PageRain.into(el) gives a full-screen layer, the app's Swipe, its own. Each star blinks on its own beat; a few are bigger and glint. They get brighter
   down the page, where the sunset has gone to night. Stops when the tab is hidden; on a phone set to less motion they hold still. */
(function(){
'use strict';
if(window.PageRain) return;
var H = document.documentElement, skies = [], raf = 0, last = 0, on = false;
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
  var dpr = Math.min(2, window.devicePixelRatio || 1), w = k.w, h = k.h; k.cv.width = Math.round(w * dpr); k.cv.height = Math.round(h * dpr); k.cv.style.width = w + 'px'; k.cv.style.height = h + 'px';
  var n = Math.min(300, Math.round(w * h / (w < 700 ? 1500 : 2600))); k.stars = [];
  for(var i = 0; i < n; i++) k.stars.push({ x: Math.random() * w, y: Math.random() * h, big: i % 9 === 0, r: .8 + Math.random() * 1.2, p: Math.random() * 6.28, s: [2, 3, 3, 6][i % 4], warm: i % 5 === 0 });
  k.g.setTransform(dpr, 0, 0, dpr, 0, 0);
}
function draw(k, ts){
  var g = k.g; g.clearRect(0, 0, k.w, k.h);
  for(var i = 0; i < k.stars.length; i++){
    var s = k.stars[i], b = .5 + .5 * Math.sin(ts / 1000 * 6.2832 / s.s + s.p), up = Math.min(1, .35 + s.y / k.h), a;
    b = b * b; a = (s.big ? .25 + .75 * b : .15 + .75 * b) * up;
    g.globalAlpha = a; g.fillStyle = s.warm ? '#ffe2b0' : '#fff';
    g.beginPath(); g.arc(s.x, s.y, s.big ? 1.9 : s.r, 0, 6.3); g.fill();
    if(s.big){ var L = 4 + 7 * b; g.globalAlpha = a * .85; g.beginPath();
      g.moveTo(s.x, s.y - L); g.quadraticCurveTo(s.x, s.y, s.x + L, s.y); g.quadraticCurveTo(s.x, s.y, s.x, s.y + L); g.quadraticCurveTo(s.x, s.y, s.x - L, s.y); g.quadraticCurveTo(s.x, s.y, s.x, s.y - L); g.fill(); }
  }
}
function tick(ts){   // about 20 frames a second; a sky nobody sees (Swipe is closed) is skipped, and if none is seen it only looks again now and then
  raf = 0; if(!skies.length || document.hidden) return; if(ts - last < 45){ raf = requestAnimationFrame(tick); return; } last = ts;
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
