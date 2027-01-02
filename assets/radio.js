// The bar along the bottom (Jan 1 2027, Nick: "a floating like radio... like Spotify has the like what's playing now at the
// very bottom of their web player"; then, after a video version: "I just thought having a player down there might be cool").
// Sound only, no video: it holds Bandcamp's own thin player, a band at a time, for bands with a show here this month. It keeps
// going from page to page, because the site never reloads between pages. Albums: assets/radio/<city>.json.
// A city switch is a new page load, which would cut the song off. On a computer, once someone has pressed play, the next city opens
// in a full-size frame above the bar instead (travel, below); the address bar, Back and reload work as usual. On a phone the same
// band is waiting in the next city, one press away (Nick, Jan 2: the music persists "but not changing cities").
// Bandcamp's player can't be worked from outside, so its play button is THE play button, and a new band needs a fresh press.
(function(){
  'use strict';
  var root = document.documentElement, list = [], at = -1, cur = null, bar, L, mo = null, started = false, here = '', the = '', F = null, mine = null;
  var esc = function(s){ return String(s == null ? '' : s).replace(/[&<>"']/g, function(c){ return '&#' + c.charCodeAt(0) + ';'; }); };
  var key = function(n){ return ArtistResolver.actKey(n); };
  var I = { next: 'M6 5v14l9-7zM16 5h3v14h-3z', note: 'M9 18V5l11-2v12.5a3 3 0 1 1-2-2.8V7.4L11 8.9V18a3 3 0 1 1-2-2.8z', list: 'M4 6h16v2H4zM4 11h16v2H4zM4 16h10v2H4z', x: 'M6.4 5 12 10.6 17.6 5 19 6.4 13.4 12 19 17.6 17.6 19 12 13.4 6.4 19 5 17.6 10.6 12 5 6.4z' };
  var ic = function(k){ return '<svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="' + I[k] + '"/></svg>'; };
  // On a big screen everything sits together in the middle, with one close button (Nick, Jan 1: pieces in both corners were confusing).
  var css = 'html{--rh:64px}#rdo{--rbot:0px;position:fixed;left:0;right:0;bottom:var(--rbot);height:var(--rh);z-index:44;box-sizing:border-box;display:flex;align-items:center;gap:12px;padding:0 max(20px,calc(50% - 480px));background:color-mix(in srgb,var(--water-dd) 45%,#0b0d0c);color:#f6ecd6;box-shadow:0 -3px 14px rgba(0,0,0,.35);font-family:Bitter,Georgia,serif}'
    + '#rdo button{border:0;background:none;color:inherit;width:44px;height:44px;padding:0;display:flex;align-items:center;justify-content:center;cursor:pointer;border-radius:50%;flex:none}'
    + '#rdo button.ls{width:auto;border-radius:20px;height:40px;padding:0 14px 0 10px;gap:6px;border:1.5px solid rgba(246,236,214,.45);font:500 15px Oswald,sans-serif;letter-spacing:.5px;text-transform:uppercase}#rdo button.ls[aria-expanded=true]{background:#f6ecd6;color:#22352c}#rdo button:focus-visible,#rdo a:focus-visible{outline:3px solid #f2b46a;outline-offset:1px}'
    + '#rdoB{flex:0 1 360px;min-width:0;height:42px;border-radius:6px;overflow:hidden;background:#333}#rdoB iframe{display:block;width:100%;height:42px;border:0}'
    + '#rdo .tx{flex:1 1 200px;margin:0;min-width:0;text-align:left;color:inherit;text-decoration:none}#rdo .tx b,#rdo .tx span{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}'
    + '#rdo .tx b{font:400 18px/1.25 "Alfa Slab One",serif}#rdo .tx span{font-size:15px;line-height:1.3;opacity:.9}#rdo .tx em{display:none}#rdo .tx em{font-style:normal}#rdo .tx u{text-decoration:underline;text-underline-offset:3px;text-decoration-thickness:1.5px}#rdo .tx u::after{content:" \\203A";display:inline-block;padding-left:4px}#rdo .tx:hover b{text-decoration:underline;text-decoration-thickness:2px;text-underline-offset:3px}#rdo .go{color:#fff;background:var(--rust);text-decoration:none;font:500 15px Oswald,sans-serif;letter-spacing:.5px;text-transform:uppercase;border-radius:20px;padding:0 16px;height:40px;display:flex;align-items:center;white-space:nowrap}'
    + '#rdoO{--rbot:0px;position:fixed;right:16px;bottom:calc(var(--rbot) + 16px);z-index:44;width:52px;height:52px;border-radius:50%;border:2px solid #f6ecd6;padding:0;display:flex;align-items:center;justify-content:center;cursor:pointer;background:color-mix(in srgb,var(--water-dd) 45%,#0b0d0c);color:#f6ecd6;box-shadow:0 4px 14px rgba(0,0,0,.4)}#rdoO:focus-visible{outline:3px solid #f2b46a;outline-offset:2px}html.ros-thread #rdoO{display:none}'
    + '#rdoC{position:fixed;inset:0;width:100%;height:calc(100% - var(--rh));border:0;z-index:2147483000;background:var(--water-dd)}html.rdo-c,html.rdo-c body{overflow:hidden}html.rdo-c :is(#rdo,#rdoL){z-index:2147483001}'
    + '#rdoL[hidden]{display:none}#rdoL{--rbot:0px;position:fixed;z-index:43;right:max(20px,calc(50% - 480px));bottom:calc(var(--rbot) + var(--rh) + 10px);width:380px;max-height:min(60vh,520px);overflow:auto;box-sizing:border-box;padding:14px;background:color-mix(in srgb,var(--water-dd) 45%,#0b0d0c);color:#f6ecd6;border-radius:12px;box-shadow:0 8px 26px rgba(0,0,0,.5);font-family:Bitter,Georgia,serif}'
    + '#rdoL h2{font:400 20px/1.2 "Alfa Slab One",serif;margin:2px 4px 10px;color:inherit}#rdoL button{display:flex;gap:12px;width:100%;text-align:left;align-items:center;border:0;background:none;color:inherit;padding:8px 6px;min-height:52px;cursor:pointer;border-radius:8px;font:inherit}#rdoL button[aria-current]{background:rgba(246,236,214,.16)}#rdoL b,#rdoL span{display:block}#rdoL b{font-size:17px}#rdoL span{font-size:15px;opacity:.85}#rdoL i{font:500 14px/1.15 Oswald,sans-serif;width:48px;flex:none;text-align:center;text-transform:uppercase;color:#f2b46a}'
    + 'html.rdo body{padding-bottom:calc(var(--rh) + 12px)}html.ros-app.rdo body{padding-bottom:calc(var(--tabbar) + var(--rh) + 12px)}'
    + 'html.ros-app :is(#rdo,#rdoL){--rbot:var(--tabbar)}html.ros-app.ros-detail:not(.ros-peek) :is(#rdo,#rdoL){--rbot:calc(56px + var(--tabpad))}'
    + 'html.ros-thread :is(#rdo,#rdoL){display:none}html.ros-app.rdo .sw-ov{bottom:calc(var(--tabbar) + var(--rh))}'
    + '@media(max-width:699px){html{--rh:82px}#rdo{display:grid;grid-template-columns:1fr 40px 40px 40px;grid-template-rows:44px 26px;gap:0;align-content:center;padding:0 4px 0 10px}#rdo .go,#rdo .tx b{display:none}#rdoB{margin-right:4px}#rdo button,#rdo button.ls{width:40px;padding:0;border:0}#rdo .ls span{display:none}#rdo .tx{order:9;grid-column:1/-1}#rdo .tx em{display:inline}#rdo .tx span{font-size:16px;line-height:26px}#rdoL{left:8px;right:8px;width:auto;bottom:calc(var(--rbot) + var(--rh) + 6px)}'
    // The phone listings show one show per screen; its words move up by --bar, so they clear this bar too.
    + 'html.px.rdo{--bar:calc(100lvh - 100svh + 74px)}html.px.rdo:has(#a2hsBar:not([hidden])){--bar:calc(100lvh - 100svh + 126px)}'
    + 'html:has(#a2hsBar:not([hidden])) :is(#rdo,#rdoL,#rdoO){--rbot:52px}}';

  // Only bands with a show still to come this month; each one carries that show.
  function build(rows){
    var t = cityToday(), end = t.slice(0, 7) + '-31', next = {};
    var up = sortShows(state.shows.filter(function(s){ return s.date >= t && s.date <= end; }));
    up.forEach(function(s){ showActs(s).forEach(function(a){ var k = key(a); if(!next[k]) next[k] = s; }); });
    // "The Briefs & The Drowns" can be read as one act, so a longer name is also looked for inside the titles.
    var inTitle = function(n){ n = n.toLowerCase(); return n.length > 9 && n.indexOf(' ') > 0 && up.find(function(s){ return (' ' + s.title.toLowerCase().replace(/[^a-z0-9]+/g, ' ') + ' ').indexOf(' ' + n + ' ') >= 0 && !/tribute|music of/i.test(s.title); }); };
    return rows.map(function(r){ var s = next[key(r[0])] || inTitle(r[0]); if(!s) return null; var d = new Date(s.date + 'T12:00:00');
      return { band: r[0], id: r[1], slug: s._slug || makeSlug(s), venue: s.venue, when: when(s), mon: d.toLocaleDateString('en-US', { month: 'short' }), day: d.getDate(), base: cityBase(), city: CITIES[currentCity()].name }; }).filter(Boolean);
  }
  function when(s){ var d = new Date(s.date + 'T12:00:00'); return s.date === cityToday() ? 'Tonight' : d.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' }); }
  function href(x){ return x.base === here ? '#/show/' + encodeURIComponent(x.slug) : location.origin + x.base + '/#/show/' + encodeURIComponent(x.slug); }   // whole address: the site rewrites links that start with / to stay in one city
  function first(){ return Math.floor(Date.parse(cityToday()) / 864e5); }   // a different band first each day
  function go(i){ at = (i + list.length) % list.length; cur = list[at]; load(); }
  function load(){
    started = false;
    // A new frame each time, not a new address in the old one, so the Back button keeps working.
    bar.querySelector('#rdoB').innerHTML = '<iframe title="' + esc(cur.band) + ' on Bandcamp" allow="autoplay" src="https://bandcamp.com/EmbeddedPlayer/' + cur.id + '/size=small/bgcol=333333/linkcol=f2b46a/transparent=true/"></iframe>';
    words();
  }
  function words(){
    bar.querySelector('.tx b').textContent = cur.band; bar.querySelector('.tx em').textContent = cur.band + ' · '; bar.querySelector('.tx u').textContent = cur.when + ', ' + cur.venue + (cur.base === here ? '' : ', ' + cur.city);
    bar.querySelector('.tx').href = bar.querySelector('.go').href = href(cur);
    L.innerHTML = '<h2>Playing ' + esc(the) + ' this month</h2>' + list.map(function(s, i){ return '<button type="button" data-i="' + i + '"' + (i === at ? ' aria-current="true"' : '') + '><i>' + s.mon + '<br>' + s.day + '</i><div><b>' + esc(s.band) + '</b><span>' + esc(s.venue) + '</span></div></button>'; }).join('');
  }
  function hush(){ if(bar) load(); }   // the only way to stop Bandcamp's player from here is to load it again
  // ---- City to city with the music on (computers) ----
  var put = function(how, u){ History.prototype[how].call(history, { rdo: 1 }, '', u); };   // past the site's own rewriting of addresses, which is for one city
  var cityOf = function(p){ var m = /^\/([a-z]+)(?=\/|$)/.exec(p); return m && Object.keys(CITIES).some(function(k){ return CITIES[k].base === m[0]; }) ? m[0] : ''; };
  function travel(u){
    if(!bar || !(F || (started && matchMedia('(min-width:700px) and (hover:hover)').matches))) return false;
    if(F){ F.contentWindow.location.assign(u); return true; }
    mine = { list: list, here: here, the: the, title: document.title, off: [].filter.call(document.body.children, function(x){ return x !== bar && x !== L && !x.inert; }) };
    mine.off.forEach(function(x){ x.inert = true; });
    F = document.createElement('iframe'); F.id = 'rdoC'; F.title = 'Rain Or Shows'; F.src = u;
    put('pushState', u); document.body.append(F); root.classList.add('rdo-c');
    F.tick = setInterval(function(){   // the address bar and the tab follow the page inside
      try{ var l = F.contentWindow.location, a = l.pathname + l.search + l.hash; if(l.origin !== location.origin) return;
        if(a !== location.pathname + location.search + location.hash) put('replaceState', a);
        if(F.contentDocument.title) document.title = F.contentDocument.title; }catch(_){}
    }, 300);
    return true;
  }
  // The page inside hands over its own city's bands and colors. The song goes on; the next pick comes from the new city.
  function take(d){
    if(!bar || !F) return;
    list = JSON.parse(JSON.stringify(d.list)); here = d.here; the = d.the; at = list.findIndex(function(x){ return x.id === cur.id && x.base === cur.base; });
    [bar, L].forEach(function(e){ for(var k in d.look) e.style.setProperty(k, d.look[k]); }); words();
  }
  function leave(){   // Back to the page that was here first
    clearInterval(F.tick); F.remove(); F = null; root.classList.remove('rdo-c'); mine.off.forEach(function(x){ x.inert = false; }); document.title = mine.title;
    list = mine.list; here = mine.here; the = mine.the; at = list.findIndex(function(x){ return x.id === cur.id && x.base === cur.base; });
    [bar, L].forEach(function(e){ e.removeAttribute('style'); }); words();
  }
  // Closing it leaves a small button in the corner that brings it back (Nick, Jan 1: "how do you get it back"). It stays closed on later visits.
  function keep(v){ try{ if(v) localStorage.setItem('ros:radio', 'off'); else localStorage.removeItem('ros:radio'); }catch(_){} }
  function shut(){
    if(F){ keep(true); started = false; location.reload(); return; }   // the address is already the new city's
    keep(true); if(mo) mo.disconnect(); if(bar){ bar.remove(); L.remove(); } bar = mo = null; root.classList.remove('rdo');
    var b = document.createElement('button'); b.type = 'button'; b.id = 'rdoO'; b.setAttribute('aria-label', 'Open the music player'); b.title = 'Music'; b.innerHTML = ic('note');
    b.onclick = function(){ keep(false); b.remove(); mount(); bar.querySelector('.nx').focus({ preventScroll: true }); };
    document.body.append(b);
  }
  function mount(){
    bar = document.createElement('section'); bar.id = 'rdo'; bar.setAttribute('aria-label', 'Music player');
    bar.innerHTML = '<div id="rdoB"></div><button type="button" class="nx" aria-label="Next band">' + ic('next') + '</button><a class="tx"><b></b><span><em></em><u></u></span></a><a class="go">See the show</a>'
      + '<button type="button" class="ls" aria-label="All the bands" aria-expanded="false">' + ic('list') + '<span>Bands</span></button><button type="button" class="cl" aria-label="Close the player">' + ic('x') + '</button>';
    L = document.createElement('div'); L.id = 'rdoL'; L.hidden = true;
    document.body.append(L, bar); root.classList.add('rdo');
    var ls = bar.querySelector('.ls'), open = function(on){ L.hidden = !on; ls.setAttribute('aria-expanded', String(on)); };
    bar.addEventListener('click', function(e){
      var a = e.target.closest('a'); if(a && F && !e.ctrlKey && !e.metaKey && !e.shiftKey){ e.preventDefault(); if(cur.base === here) F.contentWindow.location.hash = href(cur); else travel(href(cur)); return; }
      if(a && cur.base !== here && !e.ctrlKey && !e.metaKey && !e.shiftKey && travel(href(cur))){ e.preventDefault(); return; }
      var b = e.target.closest('button'); if(!b) return;
      if(b.classList.contains('nx')) go(at < 0 ? first() : at + 1);
      else if(b === ls) open(L.hidden);
      else shut();
    });
    L.addEventListener('click', function(e){ var b = e.target.closest('[data-i]'); if(b){ go(+b.dataset.i); open(false); } });
    // A chat has its typing box where the bar sits, so the bar steps out and the music stops with it.
    var inChat = false; mo = new MutationObserver(function(){ var c = root.classList.contains('ros-thread'); if(c && !inChat) hush(); inChat = c; }); mo.observe(root, { attributes: true, attributeFilter: ['class'] });
if(cur) load(); else go(first());
  }
  var up = null; try{ if(window.frameElement && frameElement.id === 'rdoC') up = parent.ROS_RADIO; }catch(_){}
  window.ROS_RADIO = up ? { hush: up.hush, travel: up.travel } : { hush: hush, travel: travel, take: take };   // hush: Listen, elsewhere on the site, quiets the bar first
  document.addEventListener('click', function(e){
    var a = e.target.closest && e.target.closest('a[href]'); if(!a || e.ctrlKey || e.metaKey || e.shiftKey) return;
    if(a.closest('.foot-cities')){ if(ROS_RADIO.travel(a.getAttribute('href'))) e.preventDefault(); }
    else if(up && !a.target && /^https?:$/.test(a.protocol) && a.host !== location.host) a.target = '_top';   // other sites won't open inside a frame
  }, true);
  if(!up){
    window.addEventListener('blur', function(){ setTimeout(function(){ var f = document.activeElement; if(f && f.closest && f.closest('#rdoB')) started = true; }, 0); });   // the only sign that play was pressed
    window.addEventListener('pagehide', function(){ try{ if(started && cur && !F) sessionStorage.setItem('ros:radio-cur', JSON.stringify({ x: cur, t: Date.now() })); }catch(_){} });
    var born = cityOf(location.pathname);
    window.addEventListener('popstate', function(){ var s = history.state; if(F){ if(!(s && s.rdo)) leave(); } else if(cityOf(location.pathname) !== born) location.reload(); });
  }
  (async function(){
    if(root.classList.contains('ros-app')) return;   // website only for now; not yet tried inside the phone apps
    var off = false; try{ off = localStorage.getItem('ros:radio') === 'off'; }catch(_){}
    for(var i = 0; i < 80 && !(typeof state !== 'undefined' && state.shows && state.shows.length); i++) await new Promise(function(r){ setTimeout(r, 250); });
    try{ var r = await fetch('/assets/radio/' + currentCity() + '.json?v=' + Math.floor(Date.now() / 600000)); if(!r.ok) return; list = build((await r.json()).bands); here = cityBase(); the = cityThe();
      if(up){ var cs = getComputedStyle(root); up.take({ list: list, here: here, the: the, look: { '--water-dd': cs.getPropertyValue('--water-dd'), '--rust': cs.getPropertyValue('--rust') } }); return; }
      if(list.length < 3) return;
      try{ var was = JSON.parse(sessionStorage.getItem('ros:radio-cur')); sessionStorage.removeItem('ros:radio-cur'); if(was && Date.now() - was.t < 3e5){ cur = was.x; at = list.findIndex(function(x){ return x.id === cur.id && x.base === cur.base; }); } }catch(_){}
       var st = document.createElement('style'); st.textContent = css; document.head.appendChild(st); if(off) shut(); else mount(); }catch(e){ console.warn('[radio]', e); }
  })();
})();
