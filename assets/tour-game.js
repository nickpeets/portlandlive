/* The tour planner (Jan 1 2027, Nick). It began as a game with gas money and a nine-night calendar; Nick found both confusing
   and "artists take this seriously", so now it is a map: tap towns in order, get a tour poster. Loaded by renderTourRoute in
   index.html the first time #/tour opens, on the website and in the app. Hours are rough. Nothing here is saved anywhere.
   A new city shows up by itself once its key is in CITIES (index.html) and assets/drop-<key>.png exists. Its place on the map
   and its roads are below: Salt Lake City, Boise and Vancouver are in already. Roads with an `until` are the long way
   around, used only until that city opens. */
(function(){
'use strict';
var MAP = {van:[112,52], sea:[78,138], pdx:[78,234], boi:[206,214], bay:[66,392], slc:[252,318], den:[340,262], lax:[136,490], aus:[336,500]};
var SHORT = {lax:'L.A.', slc:'Salt Lake'};
// from, to, miles, hours at the wheel, until
var ROADS = [['van','sea',140,3],['sea','pdx',175,3],['sea','boi',500,8],['pdx','boi',430,7],['pdx','bay',635,10],['bay','lax',380,6],['bay','slc',735,11],['boi','slc',340,5],
  ['slc','den',520,8],['slc','lax',690,10],['den','aus',930,14],['lax','aus',1380,20],['pdx','den',1260,19,'slc'],['bay','den',1250,19,'slc'],['lax','den',1015,15,'slc']];
var CSS = `.tg{max-width:1000px;margin:0 auto;padding:6px 0 40px;color:var(--cream);font:400 19px/1.4 Bitter,Georgia,serif}.tg *{box-sizing:border-box;min-width:0}.tg [hidden]{display:none!important}
.tg h1,.tg h2,.tg h3{font-family:'Alfa Slab One',serif;font-weight:400;line-height:1.1;margin:0;color:inherit;text-wrap:balance}.tg h1{font-size:38px;color:#f0b04f}.tg h2{font-size:29px}.tg h3{font-size:23px}.tg p{margin:10px 0 0;color:inherit}
.tg button,.tg input,.tg .tg-btn{font:600 20px/1.2 Oswald,sans-serif;color:inherit}.tg button{cursor:pointer;min-height:50px}.tg button:focus-visible,.tg input:focus-visible,.tg a:focus-visible{outline:3px solid #fff;outline-offset:2px}
.tg .tg-go{display:block;width:100%;min-height:60px;border:0;border-radius:30px;background:var(--rust);color:#fff;font-size:22px;margin-top:18px;padding:8px 18px}.tg .tg-go.done{background:#1f6a45}
.tg .tg-ghost{display:flex;align-items:center;justify-content:center;width:100%;min-height:52px;border:2px solid currentColor;border-radius:28px;background:none;margin-top:12px;padding:8px 18px;text-align:center;text-decoration:none}
.tg label,.tg .tg-lab{display:block;font:600 20px/1.2 Oswald,sans-serif;margin:22px 0 8px}
.tg input{width:100%;height:56px;border-radius:12px;border:0;background:#fbf3e0;color:#2b2420;padding:0 16px;font-size:21px}.tg input::placeholder{color:#75685b}
.tg-map{background:#ead9b0;border-radius:16px;overflow:hidden;box-shadow:0 10px 26px rgba(0,0,0,.35)}.tg-map svg{display:block;width:100%;height:auto}
.tg-node text{font:400 18px 'Alfa Slab One',serif;fill:#2b2420;paint-order:stroke;stroke:#ead9b0;stroke-width:5px;stroke-linejoin:round}.tg-node{cursor:pointer}.tg-node .ring{fill:transparent}.tg-node.on .ring{fill:#fffdf3;stroke:#a84d25;stroke-width:4}.tg-node .no{display:none}.tg-node.on .no{display:block}.tg-node .no text{font:600 17px Oswald,sans-serif;fill:#fff;stroke:none}.tg-node:focus{outline:none}.tg-node:focus-visible .ring{stroke:#2b2420;stroke-width:5}
.tg-head{max-width:640px}.tg-play{display:grid;gap:16px;margin-top:16px;scroll-margin-top:110px}.tg-stops{list-style:none;margin:10px 0 0;padding:0}.tg-stops li{display:flex;justify-content:space-between;align-items:center;gap:12px;border-top:1px solid rgba(255,255,255,.3);padding:6px 0}.tg-stops b{font:400 22px/1.2 'Alfa Slab One',serif}.tg-stops span{display:block;font-size:18px}.tg .tg-stops button{background:none;border:0;min-width:48px;font-size:30px;line-height:1}
.tg-poster{background:#e9a13b;color:#2b2420;padding:26px 20px;text-align:center;max-width:440px;width:100%;margin:10px auto 0;box-shadow:0 12px 30px rgba(0,0,0,.4);transform:rotate(-1deg)}.tg .tg-poster h2{font-size:42px;overflow-wrap:anywhere}.tg-sub{font:400 24px/1.1 'Permanent Marker',cursive;margin:10px 0 18px}
.tg-leg{display:grid;grid-template-columns:28px 1fr;gap:10px;text-align:left;border-top:3px solid #2b2420;padding:9px 0;font:600 20px/1.2 Oswald,sans-serif}.tg-leg b{font:400 21px/1.15 'Alfa Slab One',serif;text-align:right}.tg-drops{display:flex;justify-content:center;flex-wrap:wrap;gap:6px;margin-top:16px}.tg-drops img{width:44px;height:auto}
.tg-real{max-width:440px;width:100%;margin:34px auto 0}.tg-msg{min-height:1.4em}
@media(min-width:700px){.tg h1{color:var(--cream)}}@media(min-width:860px){.tg-play{grid-template-columns:1fr 1fr;gap:34px;align-items:start}.tg-end{display:grid;grid-template-columns:1fr 1fr;gap:46px;align-items:center}.tg-real{margin-top:0}}`;
function esc(s){ return String(s).replace(/[&<>"']/g, function(c){ return '&#' + c.charCodeAt(0) + ';'; }); }

/* host: where to draw. o: {cities: {key: {name}}, band (a name or ''), end: function(box, run)} fills the box beside the
   finished poster; run = {band, named, towns, names}. */
function mount(host, o){
  if(!document.getElementById('tgCss')){ var st = document.createElement('style'); st.id = 'tgCss'; st.textContent = CSS; document.head.appendChild(st); }
  var open = Object.keys(MAP).filter(function(k){ return o.cities[k]; }), nm = function(k){ return SHORT[k] || o.cities[k].name; };
  var roads = ROADS.filter(function(r){ return o.cities[r[0]] && o.cities[r[1]] && !(r[4] && o.cities[r[4]]); });
  var pic = function(k){ return '/assets/drop-' + k + '.png'; }, stops = [], moving = 0;
  host.innerHTML = '<div class="tg"><section class="tg-plan"><div class="tg-head"><h1>' + (o.band ? 'Plan a ' + esc(o.band) + ' tour' : 'Plan a tour') + '</h1>'
    + (o.band ? '' : '<label for="tgBand">Which band?</label><input id="tgBand" maxlength="40" autocomplete="off" placeholder="Any band">') + '</div>'
    + '<div class="tg-play"><div class="tg-map"><svg viewBox="0 12 390 540" role="group" aria-label="Map. Tap the towns in order."><path d="M0 0H62C84 40 40 70 36 120S26 210 30 260 16 330 22 400 60 470 92 520L104 560H0z" fill="#7fb0b5"/><path fill="none" stroke="#c6b384" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" d="M150 96l14-24 14 24M168 92l12-18 12 18M128 300l12-20 12 20M146 352l14-24 14 24M292 196l14-26 14 26M312 188l12-20 12 20M262 402l12-18 12 18M206 126l12-20 12 20"/>'
    + roads.map(function(r){ var a = MAP[r[0]], b = MAP[r[1]]; return '<line x1="' + a[0] + '" y1="' + a[1] + '" x2="' + b[0] + '" y2="' + b[1] + '" stroke="#7a5b3a" stroke-width="4" stroke-dasharray="2 9" stroke-linecap="round"/>'; }).join('')
    + '<polyline data-trail fill="none" stroke="#a84d25" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"/>'
    + open.map(function(k){ var x = MAP[k][0], y = MAP[k][1]; return '<g class="tg-node" data-n="' + k + '" role="button" tabindex="0" aria-pressed="false" aria-label="' + esc(nm(k)) + '"><circle class="ring" cx="' + x + '" cy="' + y + '" r="32"/><image href="' + pic(k) + '" x="' + (x - 19) + '" y="' + (y - 30) + '" width="38" height="51"/><text x="' + x + '" y="' + (y + 40) + '" text-anchor="middle">' + esc(nm(k)) + '</text><g class="no"><circle cx="' + (x + 27) + '" cy="' + (y - 20) + '" r="14" fill="#a84d25"/><text x="' + (x + 27) + '" y="' + (y - 14) + '" text-anchor="middle"></text></g></g>'; }).join('')
    + '<g data-van><g transform="translate(-24,-16)"><path d="M2 8q0-6 6-6h24q5 0 8 5l6 9v10H2z" fill="#fffdf3" stroke="#2b2420" stroke-width="3"/><path d="M31 6h3l6 9h-9zM8 7h8v8H8zM19 7h8v8h-8z" fill="#2b4437"/><path d="M3 19h42" stroke="#a84d25" stroke-width="4"/><circle cx="12" cy="27" r="5.5" fill="#2b2420"/><circle cx="36" cy="27" r="5.5" fill="#2b2420"/></g></g></svg></div>'
    + '<div><h2 data-next></h2><ol class="tg-stops"></ol><button type="button" class="tg-go" data-done>See the poster</button></div></div></section><section class="tg-end" hidden></section></div>';
  var root = host.firstChild, $ = function(s){ return root.querySelector(s); }, all = function(s){ return [].slice.call(root.querySelectorAll(s)); };

  // The quickest way between two towns, by road: {hrs, path}.
  function drive(a, b){
    var d = {}, via = {}, left = open.slice(), p = [b]; d[a] = 0;
    while(left.length){
      left.sort(function(x, y){ return (x in d ? d[x] : 1e9) - (y in d ? d[y] : 1e9); });
      var u = left.shift(); if(!(u in d)) break;
      roads.forEach(function(r){ var v = r[0] === u ? r[1] : r[1] === u ? r[0] : ''; if(v && !(d[v] <= d[u] + r[3])){ d[v] = d[u] + r[3]; via[v] = u; } });
    }
    while(via[p[0]] && p[0] !== a) p.unshift(via[p[0]]);
    return {hrs: d[b], path: p};
  }
  function van(x, y){ $('[data-van]').setAttribute('transform', 'translate(' + x + ',' + (y - 34) + ')'); }
  function paint(){
    var n = stops.length, pts = [];
    stops.forEach(function(k, i){ (i ? drive(stops[i - 1], k).path : [k]).forEach(function(c){ pts.push(MAP[c].join(',')); }); });
    $('[data-trail]').setAttribute('points', pts.join(' '));
    $('[data-van]').style.display = n ? '' : 'none'; if(n && !moving) van(MAP[stops[n - 1]][0], MAP[stops[n - 1]][1]);
    all('.tg-node').forEach(function(g){ var i = stops.indexOf(g.getAttribute('data-n')); g.classList.toggle('on', i >= 0); g.setAttribute('aria-pressed', i >= 0); g.querySelector('.no text').textContent = i + 1; });
    $('[data-next]').textContent = n === 0 ? 'Tap the first town' : n < open.length ? 'Tap the next town' : 'That\u2019s every town';
    $('.tg-stops').innerHTML = stops.map(function(k, i){ return '<li><div><b>' + (i + 1) + '. ' + esc(nm(k)) + '</b><span>' + (i ? drive(stops[i - 1], k).hrs + ' hours from ' + esc(nm(stops[i - 1])) : 'First show') + '</span></div><button type="button" data-off="' + k + '" aria-label="Take off ' + esc(nm(k)) + '">\u00d7</button></li>'; }).join('');
    all('[data-off]').forEach(function(b){ b.addEventListener('click', function(){ tap(b.getAttribute('data-off')); }); });
    $('[data-done]').hidden = n < 2;
  }
  function tap(k){
    var i = stops.indexOf(k), from = stops[stops.length - 1], me = ++moving;
    if(i >= 0) stops.splice(i, 1); else stops.push(k);
    if(i >= 0 || !from || matchMedia('(prefers-reduced-motion:reduce)').matches){ moving = 0; paint(); return; }
    paint();
    var path = drive(from, k).path, legs = path.length - 1, t0 = performance.now(); van(MAP[from][0], MAP[from][1]);
    (function f(now){
      if(!root.isConnected || moving !== me) return;
      var p = Math.min(1, Math.max(0, (now - t0) / (500 * legs))) * legs, l = Math.min(legs - 1, Math.floor(p)), a = MAP[path[l]], b = MAP[path[l + 1]];
      van(a[0] + (b[0] - a[0]) * (p - l), a[1] + (b[1] - a[1]) * (p - l)); if(p < legs) requestAnimationFrame(f); else moving = 0;
    })(t0);
  }
  all('.tg-node').forEach(function(g){ var k = g.getAttribute('data-n'); g.addEventListener('click', function(){ tap(k); }); g.addEventListener('keydown', function(e){ if(e.key === 'Enter' || e.key === ' '){ e.preventDefault(); tap(k); } }); });
  $('[data-done]').addEventListener('click', function(){
    var typed = o.band || $('#tgBand').value.trim(), band = typed || 'Your band', E = $('.tg-end');
    $('.tg-plan').hidden = true; E.hidden = false;
    E.innerHTML = '<div class="tg-poster"><h2>' + esc(band) + '</h2><div class="tg-sub">on tour</div>' + stops.map(function(k, i){ return '<div class="tg-leg"><span>' + (i + 1) + '</span><b>' + esc(nm(k)) + '</b></div>'; }).join('')
      + '<div class="tg-drops">' + stops.map(function(k){ return '<img src="' + pic(k) + '" alt="">'; }).join('') + '</div></div>'
      + '<div class="tg-real"><div data-box></div><button type="button" class="tg-ghost" data-again>Change the route</button></div>';
    o.end(E.querySelector('[data-box]'), {band: band, named: !!typed, towns: stops.slice(), names: stops.map(nm)});
    $('[data-again]').addEventListener('click', function(){ E.hidden = true; $('.tg-plan').hidden = false; top0(); });
    top0();
  });
  function top0(){ try{ window.scrollTo({top: 0, behavior: 'instant'}); }catch(_){ window.scrollTo(0, 0); } }
  paint();
}
window.TourGame = {mount: mount};
})();
