/* Gas Money, the tour game (Jan 1 2027, Nick: "think about the tour scheduling as sort of like a mini game"). Loaded by
   renderTourRoute in index.html the first time #/tour opens, on the website and in the app.
   Nine nights, one van: drive city to city, play each night, get home with money. Pay, luck and gas are game money; miles and
   hours are rough. Nothing played here is saved anywhere.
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
var D = ['Fri','Sat','Sun','Mon','Tue','Wed','Thu','Fri','Sat'], PAY = [300,300,100,80,80,80,160,300,300], RATE = .35, FUND = 100;
var LUCK = [['Somebody\u2019s aunt buys six shirts',90],['Flat tire outside of nowhere',-80],['The opener lets you crash on the floor',50],['You left the kick pedal at the last show',-40],['The bartender passes the hat',70],
  ['Drummer finds a casino',-60],['Free burritos for the whole band',30],['You sell out of stickers',40],['Parking ticket during load-in',-50],['A kid buys your whole catalog on vinyl',80]];
var CSS = `.tg{max-width:1000px;margin:0 auto;padding:6px 0 40px;color:var(--cream);font:400 19px/1.4 Bitter,Georgia,serif}.tg *{box-sizing:border-box;min-width:0}.tg [hidden]{display:none!important}
.tg h1,.tg h2,.tg h3{font-family:'Alfa Slab One',serif;font-weight:400;line-height:1.05;margin:0;color:inherit;text-wrap:balance}.tg h1{font-size:50px;color:#f0b04f}.tg h2{font-size:29px}.tg h3{font-size:23px}.tg p{margin:10px 0 0;color:inherit}
.tg button,.tg input,.tg .tg-btn{font:600 20px/1.2 Oswald,sans-serif;color:inherit}.tg button{cursor:pointer;min-height:50px}.tg button:focus-visible,.tg input:focus-visible,.tg a:focus-visible{outline:3px solid #fff;outline-offset:2px}
.tg .tg-go{display:block;width:100%;min-height:60px;border:0;border-radius:30px;background:var(--rust);color:#fff;font-size:22px;margin-top:18px;padding:8px 18px}.tg .tg-go.done{background:#1f6a45}
.tg .tg-ghost{display:flex;align-items:center;justify-content:center;width:100%;min-height:52px;border:2px solid currentColor;border-radius:28px;background:none;margin-top:12px;padding:8px 18px;text-align:center;text-decoration:none}
.tg label,.tg .tg-lab{display:block;font:600 20px/1.2 Oswald,sans-serif;margin:22px 0 8px}
.tg input{width:100%;height:56px;border-radius:12px;border:0;background:#fbf3e0;color:#2b2420;padding:0 16px;font-size:21px}.tg input::placeholder{color:#75685b}
.tg-homes{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}.tg-homes button{background:none;border:2px solid transparent;border-radius:14px;padding:10px 2px}.tg-homes img{display:block;width:58px;height:auto;margin:0 auto 6px}.tg-homes [aria-pressed=true]{border-color:#f0b04f;background:rgba(0,0,0,.28)}
.tg-start{max-width:520px;margin:0 auto}.tg-play{display:grid;gap:14px;scroll-margin-top:110px}
.tg-bar{display:flex;justify-content:space-between;align-items:end;gap:10px}.tg-bar b{display:block;font:400 28px/1 'Alfa Slab One',serif}.tg-bar span{font:500 17px/1.2 Oswald,sans-serif}.tg-bar div:last-child{text-align:right}.tg-cash{color:#f6c75a}
.tg-nights{display:grid;grid-template-columns:repeat(9,1fr);gap:4px;margin-top:10px}.tg-nights i{font:600 15px/28px Oswald,sans-serif;text-align:center;background:rgba(0,0,0,.35);border-radius:5px;height:28px}.tg-nights .wk{box-shadow:inset 0 -4px #f0b04f}.tg-nights .played{background:#a84d25}.tg-nights .road{background:#6b7570}.tg-nights .now{outline:2px solid #fff}
.tg-map{background:#ead9b0;border-radius:16px;overflow:hidden;box-shadow:0 10px 26px rgba(0,0,0,.35)}.tg-map svg{display:block;width:100%;height:auto}
.tg-node text{font:400 18px 'Alfa Slab One',serif;fill:#2b2420;paint-order:stroke;stroke:#ead9b0;stroke-width:5px;stroke-linejoin:round}.tg-node.can{cursor:pointer}.tg-node .ring{fill:none}.tg-node.can .ring{fill:#fffdf3;stroke:#a84d25;stroke-width:4}.tg-node.far image{opacity:.45}.tg-node .tick{display:none}.tg-node.seen .tick{display:block}
.tg-towns{display:grid;gap:10px;margin-top:12px}.tg .tg-town{display:grid;grid-template-columns:1fr auto;gap:2px 12px;text-align:left;background:#fbf3e0;color:#2b2420;border:0;border-radius:12px;padding:12px 16px;width:100%}
.tg-town b{font:400 21px/1.15 'Alfa Slab One',serif}.tg-town span{font:400 17px/1.3 Bitter,serif}.tg-town em{font:600 20px/1.2 Oswald,sans-serif;color:#1f6a45;text-align:right;align-self:start}.tg-town .gas{color:#9a3412;text-align:right;font:500 17px/1.3 Oswald,sans-serif}
.tg .tg-town:disabled{background:rgba(0,0,0,.32);color:#e2dfd0;cursor:default}.tg-town:disabled em,.tg-town:disabled .gas{color:#e2dfd0}
.tg-ov{position:fixed;inset:0;background:rgba(10,18,14,.72);display:flex;align-items:flex-end;justify-content:center;z-index:9000}.tg-sheet{background:#fbf3e0;color:#2b2420;width:100%;max-width:520px;border-radius:24px 24px 0 0;padding:26px 22px calc(24px + env(safe-area-inset-bottom,0px));max-height:92dvh;overflow:auto}
.tg-sheet h2{color:#9a3c17}.tg-ln{display:flex;justify-content:space-between;gap:16px;padding:12px 0;border-top:2px dashed #cdb993}h2+.tg-ln{margin-top:16px}.tg-ln b{font:400 21px/1.2 'Alfa Slab One',serif;white-space:nowrap}.tg-ln .up{color:#1f6a45}.tg-ln .dn{color:#9a3412}
.tg-poster{background:#e9a13b;color:#2b2420;padding:26px 20px;text-align:center;max-width:440px;width:100%;margin:10px auto 0;box-shadow:0 12px 30px rgba(0,0,0,.4);transform:rotate(-1deg)}.tg .tg-poster h2{font-size:42px;overflow-wrap:anywhere}.tg-sub{font:400 24px/1.1 'Permanent Marker',cursive;margin:10px 0 18px}
.tg-leg{display:grid;grid-template-columns:112px 1fr;gap:10px;text-align:left;border-top:3px solid #2b2420;padding:9px 0;font:600 20px/1.2 Oswald,sans-serif}.tg-leg b{font:400 21px/1.15 'Alfa Slab One',serif;text-align:right}.tg-drops{display:flex;justify-content:center;flex-wrap:wrap;gap:6px;margin-top:16px}.tg-drops img{width:44px;height:auto}
.tg-real{max-width:440px;width:100%;margin:34px auto 0}.tg-msg{min-height:1.4em}
@media(min-width:700px){.tg h1{color:var(--cream)}}@media(min-width:860px){.tg-play{grid-template-columns:1fr 1fr;grid-template-rows:auto 1fr;gap:14px 34px;align-items:start}.tg-play .tg-map{grid-column:1;grid-row:1/3}.tg-ov{align-items:center}.tg-sheet{border-radius:24px}.tg-end{display:grid;grid-template-columns:1fr 1fr;gap:46px;align-items:center}.tg-real{margin-top:0}}`;
function esc(s){ return String(s).replace(/[&<>"']/g, function(c){ return '&#' + c.charCodeAt(0) + ';'; }); }
function money(n){ return (n < 0 ? '-$' : '$') + Math.abs(n); }

/* host: where to draw. o: {cities: {key: {name}}, home, band (a name or ''), end: function(box, run)} fills the box beside
   the finished poster; run = {band, named, home, towns}. */
function mount(host, o){
  if(!document.getElementById('tgCss')){ var st = document.createElement('style'); st.id = 'tgCss'; st.textContent = CSS; document.head.appendChild(st); }
  var open = Object.keys(MAP).filter(function(k){ return o.cities[k]; }), nm = function(k){ return SHORT[k] || o.cities[k].name; };
  var roads = ROADS.filter(function(r){ return o.cities[r[0]] && o.cities[r[1]] && !(r[4] && o.cities[r[4]]); });
  var home = open.indexOf(o.home) >= 0 ? o.home : open[0], g, busy = false;
  var pic = function(k){ return '/assets/drop-' + k + '.png'; };
  host.innerHTML = '<div class="tg"><section class="tg-start"><h1>Gas Money</h1><p>Nine nights, one van. Play as many towns as you can without going broke.</p>'
    + '<label for="tgBand">Who\u2019s in the van?</label><input id="tgBand" maxlength="40" autocomplete="off" placeholder="Any band" value="' + esc(o.band || '') + '">'
    + '<div class="tg-lab" id="tgHl">Where\u2019s home?</div><div class="tg-homes" role="group" aria-labelledby="tgHl">' + open.map(function(k){ return '<button type="button" data-h="' + k + '" aria-pressed="' + (k === home) + '"><img src="' + pic(k) + '" alt="">' + esc(nm(k)) + '</button>'; }).join('') + '</div>'
    + '<button type="button" class="tg-go" data-begin>Load the van</button></section><section class="tg-play" hidden></section><section class="tg-end" hidden></section></div>';
  var root = host.firstChild, $ = function(s){ return root.querySelector(s); }, all = function(s){ return [].slice.call(root.querySelectorAll(s)); };
  all('[data-h]').forEach(function(b){ b.addEventListener('click', function(){ home = b.getAttribute('data-h'); all('[data-h]').forEach(function(x){ x.setAttribute('aria-pressed', x === b); }); }); });

  function pay(c, d){ return PAY[d] / (g.seen[c] ? 2 : 1); }
  function trip(a, b){
    var r = roads.filter(function(x){ return x[0] === a && x[1] === b || x[0] === b && x[1] === a; })[0]; if(!r) return null;
    var at = g.day + 1 + (r[3] > 16 ? 2 : r[3] > 8 ? 1 : 0);
    return {gas: Math.round(r[2] * RATE / 5) * 5, hrs: r[3], at: at, pay: at < 9 ? pay(b, at) : 0};
  }
  function homeGas(){
    var d = {}, left = open.slice(); d[g.city] = 0;
    while(left.length){
      left.sort(function(a, b){ return (a in d ? d[a] : 1e9) - (b in d ? d[b] : 1e9); });
      var u = left.shift(); if(!(u in d)) break;
      roads.forEach(function(r){ var v = r[0] === u ? r[1] : r[1] === u ? r[0] : ''; if(v) d[v] = Math.min(v in d ? d[v] : 1e9, d[u] + r[2]); });
    }
    return Math.round((d[g.home] || 0) * RATE / 5) * 5;
  }
  function board(){
    $('.tg-play').innerHTML = '<div><div class="tg-bar"><div><span data-where></span><b data-date></b></div><div><span>In the glovebox</span><b class="tg-cash"></b></div></div><div class="tg-nights" aria-hidden="true"></div></div>'
      + '<div class="tg-map"><svg viewBox="0 12 390 540" role="img" aria-label="Map of the route"><path d="M0 0H62C84 40 40 70 36 120S26 210 30 260 16 330 22 400 60 470 92 520L104 560H0z" fill="#7fb0b5"/><path fill="none" stroke="#c6b384" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" d="M150 96l14-24 14 24M168 92l12-18 12 18M128 300l12-20 12 20M146 352l14-24 14 24M292 196l14-26 14 26M312 188l12-20 12 20M262 402l12-18 12 18M206 126l12-20 12 20"/>'
      + roads.map(function(r){ var a = MAP[r[0]], b = MAP[r[1]]; return '<line x1="' + a[0] + '" y1="' + a[1] + '" x2="' + b[0] + '" y2="' + b[1] + '" stroke="#7a5b3a" stroke-width="4" stroke-dasharray="2 9" stroke-linecap="round"/>'; }).join('')
      + '<polyline data-trail fill="none" stroke="#a84d25" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"/>'
      + open.map(function(k){ var x = MAP[k][0], y = MAP[k][1]; return '<g class="tg-node" data-n="' + k + '"><circle class="ring" cx="' + x + '" cy="' + y + '" r="32"/><image href="' + pic(k) + '" x="' + (x - 19) + '" y="' + (y - 30) + '" width="38" height="51"/><g class="tick"><circle cx="' + (x + 18) + '" cy="' + (y - 22) + '" r="10" fill="#1f6a45"/><path d="M' + (x + 13) + ' ' + (y - 22) + 'l4 4 7-8" fill="none" stroke="#fff" stroke-width="3"/></g><text x="' + x + '" y="' + (y + 40) + '" text-anchor="middle">' + esc(nm(k)) + '</text></g>'; }).join('')
      + '<g data-van><g transform="translate(-24,-16)"><path d="M2 8q0-6 6-6h24q5 0 8 5l6 9v10H2z" fill="#fffdf3" stroke="#2b2420" stroke-width="3"/><path d="M31 6h3l6 9h-9zM8 7h8v8H8zM19 7h8v8h-8z" fill="#2b4437"/><path d="M3 19h42" stroke="#a84d25" stroke-width="4"/><circle cx="12" cy="27" r="5.5" fill="#2b2420"/><circle cx="36" cy="27" r="5.5" fill="#2b2420"/></g></g></svg></div>'
      + '<div><h3 data-next></h3><div class="tg-towns"></div><button type="button" class="tg-ghost" data-stay></button><button type="button" class="tg-ghost" data-home></button></div>';
    all('.tg-node').forEach(function(n){ n.addEventListener('click', function(){ var b = $('.tg-town[data-c="' + n.getAttribute('data-n') + '"]'); if(b && !b.disabled) b.click(); }); });
    $('[data-stay]').addEventListener('click', function(){ if(!busy){ g.day++; play(g.city, 0); } });
    $('[data-home]').addEventListener('click', function(){ if(busy) return; var hg = homeGas(), broke = hg > g.cash; g.cash = Math.max(0, g.cash - hg); finish(broke); });
  }
  function van(x, y){ var v = $('[data-van]'); if(v) v.setAttribute('transform', 'translate(' + x + ',' + (y - 34) + ')'); }
  function toTop(){ if(innerWidth < 860){ var p = $('.tg-play'); if(p) p.scrollIntoView({block: 'start'}); } }
  function paint(){
    var last = g.day >= 8, can = {}, h = '', hg = homeGas();
    $('[data-where]').textContent = 'Played ' + nm(g.city); $('[data-date]').textContent = D[g.day] + ', night ' + (g.day + 1); $('.tg-cash').textContent = money(g.cash);
    $('.tg-nights').innerHTML = D.map(function(d, i){ return '<i class="' + (i < 2 || i > 6 ? 'wk ' : '') + (g.log[i] || '') + (i === g.day ? ' now' : '') + '">' + d[0] + '</i>'; }).join('');
    $('[data-trail]').setAttribute('points', g.path.map(function(k){ return MAP[k].join(','); }).join(' ')); van(MAP[g.city][0], MAP[g.city][1]);
    $('[data-next]').textContent = last ? 'That\u2019s the last night.' : 'Where to next?';
    if(!last) open.map(function(k){ return [k, trip(g.city, k)]; }).filter(function(x){ return x[1]; }).sort(function(a, b){ return a[1].hrs - b[1].hrs; }).forEach(function(x){
      var k = x[0], t = x[1], late = t.at > 8, poor = t.gas > g.cash; can[k] = !late && !poor;
      h += '<button type="button" class="tg-town" data-c="' + k + '"' + (can[k] ? '' : ' disabled') + '><b>' + esc(nm(k)) + '</b><em>' + (late ? '' : '+' + money(t.pay)) + '</em><span>'
        + (late ? 'Too far to make a show' : poor ? 'Not enough gas money' : t.hrs + ' hours, play ' + D[t.at]) + (g.seen[k] && can[k] ? '. Been there, so half pay' : '') + '</span><span class="gas">' + money(t.gas) + ' gas</span></button>';
    });
    $('.tg-towns').innerHTML = h;
    all('.tg-town').forEach(function(b){ b.addEventListener('click', function(){ drive(b.getAttribute('data-c')); }); });
    all('.tg-node').forEach(function(n){ var k = n.getAttribute('data-n'); n.classList.toggle('can', !!can[k]); n.classList.toggle('far', !can[k] && k !== g.city); n.classList.toggle('seen', !!g.seen[k]); });
    $('[data-stay]').hidden = last; if(!last) $('[data-stay]').textContent = 'Play ' + nm(g.city) + ' again, +' + money(PAY[g.day + 1] / 2);
    $('[data-home]').textContent = hg ? 'Head home, ' + money(hg) + ' gas' : last ? 'Unload the van' : 'Call it a tour';
  }
  function sheet(title, rows, btn, f){
    var v = document.createElement('div'); v.className = 'tg-ov';
    v.innerHTML = '<div class="tg-sheet" role="dialog" aria-modal="true" aria-label="' + esc(title) + '"><h2>' + esc(title) + '</h2>' + rows.map(function(r){ return '<div class="tg-ln"><span>' + esc(r[0]) + '</span><b class="' + (r[1] < 0 ? 'dn' : 'up') + '">' + (r[1] < 0 ? '' : '+') + money(r[1]) + '</b></div>'; }).join('') + '<button type="button" class="tg-go">' + btn + '</button></div>';
    root.appendChild(v); var b = v.querySelector('button'); b.focus({preventScroll: true});
    b.addEventListener('click', function(){ v.remove(); f(); });
  }
  function play(k, gas){
    var p = pay(k, g.day), rows = [], l = 0, c;
    if(gas) rows.push(['Gas', -gas]);
    if(!g.stops.length){ rows.push(['The band fund', FUND]); g.cash = FUND; }
    rows.push([g.seen[k] ? 'The door, same crowd as before' : 'The door', p]);
    if(gas && (c = g.deck.pop())){ l = c[1]; rows.push(c); }
    g.cash = Math.max(0, g.cash - gas + p + l); g.seen[k] = 1; g.log[g.day] = 'played'; g.stops.push([g.day, k]); paint(); busy = true;
    sheet(nm(k) + ', ' + D[g.day] + ' night', rows, g.day >= 8 ? 'Last call' : 'Load out', function(){ busy = false; toTop(); });
  }
  function drive(k){
    if(busy) return; busy = true;
    var t = trip(g.city, k), a = MAP[g.city], b = MAP[k], t0 = performance.now(), ms = 600 + t.hrs * 60;
    var go = function(){ for(var i = g.day + 1; i < t.at; i++) g.log[i] = 'road'; g.day = t.at; g.city = k; g.path.push(k); play(k, t.gas); };
    toTop();
    if(matchMedia('(prefers-reduced-motion:reduce)').matches){ go(); return; }
    (function f(n){
      if(!root.isConnected) return;
      var p = Math.min(1, Math.max(0, (n - t0) / ms)), e = p * p * (3 - 2 * p); van(a[0] + (b[0] - a[0]) * e, a[1] + (b[1] - a[1]) * e - Math.abs(Math.sin(p * 25)) * 2);
      if(p < 1) requestAnimationFrame(f); else go();
    })(t0);
  }
  $('[data-begin]').addEventListener('click', function(){
    var deck = LUCK.slice(), i, j, x; for(i = deck.length - 1; i; i--){ j = Math.floor(Math.random() * (i + 1)); x = deck[i]; deck[i] = deck[j]; deck[j] = x; }
    var named = $('#tgBand').value.trim();
    g = {city: home, home: home, day: 0, cash: 0, seen: {}, log: [], stops: [], path: [home], deck: deck, band: named || 'Your band', named: !!named};
    $('.tg-start').hidden = true; $('.tg-play').hidden = false; board(); play(home, 0);
  });
  function finish(broke){
    var seen = Object.keys(g.seen), n = seen.length, rank = n >= open.length ? 'Road dogs' : n > 4 ? 'A real tour' : n > 2 ? 'A good long week' : n > 1 ? 'A long weekend' : 'Hometown heroes', E = $('.tg-end');
    $('.tg-play').hidden = true; E.hidden = false;
    E.innerHTML = '<div class="tg-poster"><h2>' + esc(g.band) + '</h2><div class="tg-sub">' + rank + '</div>' + g.stops.map(function(s){ return '<div class="tg-leg"><span>' + D[s[0]] + '</span><b>' + esc(nm(s[1])) + '</b></div>'; }).join('')
      + '<div class="tg-drops">' + seen.map(function(k){ return '<img src="' + pic(k) + '" alt="">'; }).join('') + '</div><p><b>' + n + (n > 1 ? ' towns, ' : ' town, ') + (broke ? 'home on borrowed gas money' : 'home with ' + money(g.cash)) + '</b></p></div>'
      + '<div class="tg-real"><div data-box></div><button type="button" class="tg-ghost" data-again>Play again</button></div>';
    o.end(E.querySelector('[data-box]'), {band: g.band, named: g.named, home: g.home, towns: seen});
    $('[data-again]').addEventListener('click', function(){ E.hidden = true; $('.tg-start').hidden = false; $('#tgBand').value = g.named ? g.band : ''; top0(); });
    top0();
  }
  function top0(){ try{ window.scrollTo({top: 0, behavior: 'instant'}); }catch(_){ window.scrollTo(0, 0); } }
}
window.TourGame = {mount: mount};
})();
