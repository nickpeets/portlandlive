/* Fog rolling through behind the whole page (Jan 2 2027, Nick: "Maybe Bay Area background could be fog"). Same switches as page-rain.js
   (PageRain.start / stop), so a page asks for its city's sky, not for rain. One canvas behind everything, never takes a tap;
   PageRain.into(el) gives a full-screen layer, the app's Swipe, its own. The banks are two soft cloud pictures made once, then slid past each
   other at different speeds, so the fog keeps changing shape. Drawn small and stretched: fog has no edges, and phones hardly notice it.
   Stops when the tab is hidden; on a phone set to less motion it holds still. */
(function(){
'use strict';
if(window.PageRain) return;
var H = document.documentElement, skies = [], raf = 0, last = 0, on = false, TW = 512, TH = 160, tex = null, S = 4;   // S: css px to one drawn px
var css = document.createElement('style');
css.textContent = 'html.raining :is(body,.controls,.results-wrap){background:none!important}';
var calm = window.matchMedia ? matchMedia('(prefers-reduced-motion: reduce)') : { matches: false };
// y, h: where a bank sits and how tall it is (1 = the screen). w: how wide the picture is laid (1 = its own shape). v: css px a second. a: how thick.
var BANKS = [[0, -.12, .62, 1, 7, .3], [1, .2, .6, 1.3, 13, .28], [0, .48, .62, 1.15, 19, .32], [1, .62, .5, .85, 30, .28]];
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
function add(host){
  var cv = document.createElement('canvas'), k = { host: host, cv: cv, g: cv.getContext('2d') }; if(!k.g) return;
  if(!tex) tex = [bank(7), bank(1234)];
  cv.setAttribute('aria-hidden', 'true'); cv.className = 'page-rain';
  cv.style.cssText = 'position:' + (host === document.body ? 'fixed' : 'absolute') + ';left:0;top:0;z-index:-1;pointer-events:none';
  host.insertBefore(cv, host.firstChild); skies.push(k); size(k);
}
function size(k){
  k.w = H.clientWidth; k.h = Math.max(window.innerHeight, H.clientHeight) + 120;
  k.cv.width = Math.ceil(k.w / S); k.cv.height = Math.ceil(k.h / S); k.cv.style.width = k.w + 'px'; k.cv.style.height = k.h + 'px';
}
function draw(k, ts){
  var g = k.g, t = ts / 1000 + 40, W = k.cv.width, h = k.cv.height; g.clearRect(0, 0, W, h);
  for(var i = 0; i < BANKS.length; i++){
    var b = BANKS[i], bh = b[2] * h, bw = Math.max(bh * TW / TH * b[3] * .8, W * .9), x = (t * b[4] / S + i * 97) % bw - bw, y = (b[1] + Math.sin(t / 9 + i * 2) * .012) * h;
    g.globalAlpha = b[5] * (.85 + .15 * Math.sin(t / 7 + i * 1.7)); for(; x < W; x += bw) g.drawImage(tex[b[0]], x, y, bw, bh);
  }
}
function tick(ts){   // about 30 frames a second; fog nobody sees (Swipe is closed) is skipped, and if none is seen it only looks again now and then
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
