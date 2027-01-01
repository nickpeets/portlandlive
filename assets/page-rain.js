/* Rain behind the whole page (Dec 31 2026, Nick: "I kind of want the background of the entire thing to be raining").
   Turn it on:   <script src="/assets/page-rain.js" defer data-on=".scard"></script>
   or by hand:   PageRain.start('.scard')     off: PageRain.stop()
   data-on / start() names what the rain lands on: it splashes on the top edge of those. Leave it empty for plain rain.
   One canvas sits behind everything (z-index -1) and never takes a tap. While it runs, <html> has the class "raining": CSS below makes
   the page's own sections see-through and puts the page color (--px-bg on the dark pages, else --water) on <html> itself.
   Color: the CSS variable --rain on <html> if there is one, else white; it is drawn faintly, so it takes on the city's color.
   It stops when the tab is hidden, and never starts on a phone or computer set to less motion. */
(function(){
'use strict';
if(window.PageRain) return;
var H = document.documentElement, cv = null, g, w, h, dpr, drops = [], raf = 0, last = 0, sel = '', cards = [], seen = 0, splash = [], on = false;
var css = document.createElement('style');
css.textContent = 'html.raining{background:var(--water,#5b8a76)}html.raining.px-bg{background:var(--px-bg)}html.raining :is(body,.controls,.results-wrap){background:none!important}';
var calm = window.matchMedia ? matchMedia('(prefers-reduced-motion: reduce)') : { matches: false };
function one(any){ var z = Math.random(); return { z: z, x: Math.random() * (w + h * .27), y: any ? Math.random() * h : -40 - Math.random() * 120, l: 13 + z * 17, v: 240 + z * 260 }; }
function size(){
  w = H.clientWidth; h = Math.max(window.innerHeight, H.clientHeight) + 120;   // taller than the screen, so a phone's shrinking address bar never bares an edge
  dpr = Math.min(2, window.devicePixelRatio || 1); cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); cv.style.width = w + 'px'; cv.style.height = h + 'px';
  var n = Math.min(190, Math.round(w * h / 4200)); drops = []; while(drops.length < n) drops.push(one(true));
  g.setTransform(dpr, 0, 0, dpr, 0, 0); g.lineCap = 'round'; g.strokeStyle = g.fillStyle = getComputedStyle(H).getPropertyValue('--rain').trim() || '#fff';
}
function look(ts){ seen = ts; cards = []; if(!sel) return; var a = document.querySelectorAll(sel); for(var i = 0; i < a.length && cards.length < 14; i++){ var r = a[i].getBoundingClientRect(); if(r.bottom > 0 && r.top < h && r.width) cards.push(a[i]); } }
function tick(ts){
  raf = 0; if(!on || document.hidden) return; raf = requestAnimationFrame(tick);
  var dt = ts - last; if(dt < 24) return; last = ts; dt = Math.min(dt, 80) / 1000;
  if(ts - seen > 400) look(ts);
  var R = cards.map(function(c){ return c.getBoundingClientRect(); }), i, d, k;
  g.clearRect(0, 0, w, h);
  for(i = 0; i < drops.length; i++){
    d = drops[i]; var y0 = d.y; d.y += d.v * dt; d.x -= d.v * dt * .27;
    if(d.z > .35) for(k = 0; k < R.length; k++) if(d.x > R[k].left + 6 && d.x < R[k].right - 6){ var e = cards[k]._edge, off = e ? e(d.x - R[k].left) : 0, top = R[k].top + off; if(d.y > top && (y0 <= top || (e && d.y < top + 40))){ if(splash.length < 40) splash.push({ c: cards[k], x: d.x, off: off, a: 0, z: d.z }); d.y = h + 99; break; } }
    if(d.y - d.l > h){ drops[i] = one(false); continue; }
    g.globalAlpha = .1 + d.z * .2; g.lineWidth = 1.1 + d.z * 1.1; g.beginPath(); g.moveTo(d.x, d.y); g.lineTo(d.x + d.l * .27, d.y - d.l); g.stroke();
  }
  splash = splash.filter(function(s){ s.a += dt * 3.2; if(s.a >= 1) return false; var y = s.c.getBoundingClientRect().top + s.off; g.globalAlpha = (1 - s.a) * .5;
    for(var j = -1; j < 2; j++){ g.beginPath(); g.arc(s.x + j * 9 * s.a, y - 2 - Math.sin(s.a * Math.PI) * (j ? 7 : 11), 1 + s.z * .6, 0, 6.3); g.fill(); } return true; });
}
function go(){ if(on && !raf && !document.hidden){ last = performance.now(); raf = requestAnimationFrame(tick); } }
function start(s){
  if(typeof s === 'string') sel = s; if(on || calm.matches) return;
  cv = document.createElement('canvas'); g = cv.getContext('2d'); if(!g) return; cv.setAttribute('aria-hidden', 'true'); cv.className = 'page-rain';
  cv.style.cssText = 'position:fixed;left:0;top:0;z-index:-1;pointer-events:none'; document.body.insertBefore(cv, document.body.firstChild); on = true; document.head.appendChild(css); H.classList.add('raining'); size(); go();
}
function stop(){ on = false; if(raf) cancelAnimationFrame(raf); raf = 0; if(cv) cv.remove(); cv = null; splash = []; H.classList.remove('raining'); }
document.addEventListener('visibilitychange', go);
var rz = 0; addEventListener('resize', function(){ clearTimeout(rz); rz = setTimeout(function(){ if(on && (H.clientWidth !== w || window.innerHeight > h)) size(); }, 200); });
if(calm.addEventListener) calm.addEventListener('change', function(){ if(calm.matches) stop(); });
window.PageRain = { start: start, stop: stop, recolor: function(){ if(on) size(); } };
var me = document.currentScript; if(me && me.hasAttribute('data-on')) start(me.getAttribute('data-on'));
})();
