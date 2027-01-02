// The bar along the bottom (Jan 1 2027, Nick: "a floating like radio... like Spotify has the like what's playing now at the
// very bottom of their web player"). It plays one song each from bands with a show here this month and keeps going from
// page to page, because the site never reloads between pages. Songs: assets/radio/<city>.json.
// YouTube's rules shape it: their player has to stay on screen, at least 200 by 200, with nothing on top of it, so the video
// sits above the bar while a song plays, and both stop together. Nothing loads from YouTube until someone presses play.
(function(){
  'use strict';
  var root = document.documentElement, list = [], at = -1, player = null, ready = false, playing = false, bar, hintT, bad = {};
  var esc = function(s){ return String(s == null ? '' : s).replace(/[&<>"']/g, function(c){ return '&#' + c.charCodeAt(0) + ';'; }); };
  var key = function(n){ return ArtistResolver.actKey(n); };
  var I = { play: 'M8 5v14l11-7z', pause: 'M7 5h4v14H7zM13 5h4v14h-4z', next: 'M6 5v14l9-7zM16 5h3v14h-3z', list: 'M4 6h16v2H4zM4 11h16v2H4zM4 16h10v2H4z', x: 'M6.4 5 12 10.6 17.6 5 19 6.4 13.4 12 19 17.6 17.6 19 12 13.4 6.4 19 5 17.6 10.6 12 5 6.4z' };
  var ic = function(k){ return '<svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="' + I[k] + '"/></svg>'; };
  var css = '#rdo{--rb:64px;--rbot:0px;position:fixed;left:0;right:0;bottom:var(--rbot);height:var(--rb);z-index:44;box-sizing:border-box;display:flex;align-items:center;gap:12px;padding:0 20px;background:color-mix(in srgb,var(--water-dd) 45%,#0b0d0c);color:#f6ecd6;box-shadow:0 -3px 14px rgba(0,0,0,.35);font-family:Bitter,Georgia,serif}'
    + '#rdo button{border:0;background:none;color:inherit;width:44px;height:44px;padding:0;display:flex;align-items:center;justify-content:center;cursor:pointer;border-radius:50%;flex:none}'
    + '#rdo button:focus-visible,#rdo a:focus-visible{outline:3px solid #f2b46a;outline-offset:1px}'
    + '#rdo .pp{background:#f6ecd6;color:#22352c}#rdo .tx{flex:1;margin:0;min-width:0;text-align:left}#rdo .tx b,#rdo .tx span{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}'
    + '#rdo .tx b{font:400 18px/1.25 "Alfa Slab One",serif}#rdo .tx span{font-size:15px;line-height:1.3;opacity:.88}'
    + '#rdo .tx em,#rdo .tx u{font-style:normal;text-decoration:none}#rdo .go{color:#fff;background:var(--rust);text-decoration:none;font:500 15px Oswald,sans-serif;letter-spacing:.5px;text-transform:uppercase;border-radius:20px;padding:0 16px;height:40px;display:flex;align-items:center;white-space:nowrap}'
    + '#rdo.idle .rl,#rdo:not(.idle) .ri{display:none}'
    + '#rdoV{position:fixed;z-index:44;left:20px;bottom:calc(var(--rbot,0px) + 76px);width:320px;height:200px;background:#000;border-radius:8px;overflow:hidden;box-shadow:0 8px 26px rgba(0,0,0,.5)}#rdoV iframe{display:block;width:100%;height:100%;border:0}#rdoV[hidden],#rdoL[hidden]{display:none}'
    + '#rdoL{position:fixed;z-index:43;right:20px;bottom:calc(var(--rbot,0px) + 76px);width:380px;max-height:min(60vh,520px);overflow:auto;box-sizing:border-box;padding:14px;background:color-mix(in srgb,var(--water-dd) 45%,#0b0d0c);color:#f6ecd6;border-radius:12px;box-shadow:0 8px 26px rgba(0,0,0,.5);font-family:Bitter,Georgia,serif}'
    + '#rdoL h2{font:400 20px/1.2 "Alfa Slab One",serif;margin:2px 4px 10px;color:inherit}#rdoL button{display:flex;gap:12px;width:100%;text-align:left;align-items:center;border:0;background:none;color:inherit;padding:8px 6px;min-height:52px;cursor:pointer;border-radius:8px;font:inherit}#rdoL button[aria-current]{background:rgba(246,236,214,.16)}#rdoL b,#rdoL span{display:block}#rdoL b{font-size:17px}#rdoL span{font-size:14.5px;opacity:.85}#rdoL i{font:500 14px/1.15 Oswald,sans-serif;width:48px;flex:none;text-align:center;text-transform:uppercase;color:#f2b46a}'
    + 'html.rdo body{padding-bottom:76px}html.ros-app.rdo body{padding-bottom:calc(var(--tabbar) + 76px)}html.rdo-v body{padding-bottom:290px!important}'
    + 'html.ros-app #rdo,html.ros-app #rdoV,html.ros-app #rdoL{--rbot:var(--tabbar)}html.ros-app.ros-detail:not(.ros-peek) #rdo,html.ros-app.ros-detail:not(.ros-peek) #rdoV,html.ros-app.ros-detail:not(.ros-peek) #rdoL{--rbot:calc(56px + var(--tabpad))}'
    + 'html.ros-thread #rdo,html.ros-thread #rdoV,html.ros-thread #rdoL{display:none}'
    + 'html.ros-app.rdo .sw-ov{bottom:calc(var(--tabbar) + 60px)}html.ros-app.rdo-v .sw-ov{bottom:calc(var(--tabbar) + 268px)}'
    + '@media(max-width:699px){#rdo{--rb:60px;padding:0 8px;gap:6px}#rdo .go,#rdo .tx em{display:none}#rdo .tx b{font-size:17px}#rdo button:not(.pp){width:40px}#rdoV{left:auto;right:8px;bottom:calc(var(--rbot,0px) + 64px);width:200px}#rdoL{left:8px;right:8px;width:auto;bottom:calc(var(--rbot,0px) + 66px)}html.rdo-v #rdoL{bottom:calc(var(--rbot,0px) + 272px);max-height:46vh}'
    + 'html:has(#a2hsBar:not([hidden])) :is(#rdo,#rdoV,#rdoL){--rbot:52px}html.ros-app.rdo-v:has(.sw-ov.on) #rdoV{left:8px;width:auto;box-shadow:0 0 0 12px #16201b}}';

  // Only bands with a show still to come this month; each song carries that show.
  function build(rows){
    var t = cityToday(), end = t.slice(0, 7) + '-31', next = {};
    sortShows(state.shows.filter(function(s){ return s.date >= t && s.date <= end; })).forEach(function(s){ showActs(s).forEach(function(a){ var k = key(a); if(!next[k]) next[k] = s; }); });
    return rows.map(function(r){ var s = next[key(r[0])]; return s && !bad[r[2]] ? { band: r[0], song: r[1], id: r[2], show: s } : null; }).filter(Boolean);
  }
  function when(s){ var d = new Date(s.date + 'T12:00:00'); return s.date === cityToday() ? 'Tonight' : d.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' }); }
  function href(s){ return '#/show/' + encodeURIComponent(s._slug || makeSlug(s)); }
  function $(q){ return bar.querySelector(q.replace(/^\.tx/, '.tx.rl')); }   // .tx is the playing one; .ri is the line before that
  function paint(){
    var x = list[at]; bar.classList.toggle('idle', !x);
    var b = $('.pp'); b.innerHTML = ic(playing ? 'pause' : 'play'); b.setAttribute('aria-label', playing ? 'Pause' : 'Play');
    if(x){ $('.tx b').textContent = x.band; $('.tx em').textContent = x.song + ' · '; $('.tx u').textContent = when(x.show) + ', ' + x.show.venue; $('.tx').href = $('.go').href = href(x.show); }
    var L = document.getElementById('rdoL');
    L.innerHTML = '<h2>Playing ' + esc(cityThe()) + ' this month</h2>' + list.map(function(s, i){ var d = new Date(s.show.date + 'T12:00:00'); return '<button type="button" data-i="' + i + '"' + (i === at ? ' aria-current="true"' : '') + '><i>' + d.toLocaleDateString('en-US', { month: 'short' }) + '<br>' + d.getDate() + '</i><div><b>' + esc(s.band) + '</b><span>' + esc(s.song) + ' · ' + esc(s.show.venue) + '</span></div></button>'; }).join('');
  }
  function api(){ return new Promise(function(ok, no){
    if(window.YT && YT.Player) return ok();
    var was = window.onYouTubeIframeAPIReady; window.onYouTubeIframeAPIReady = function(){ if(was) was(); ok(); };
    var s = document.createElement('script'); s.src = 'https://www.youtube.com/iframe_api'; s.onerror = function(){ s.remove(); no(); }; document.head.appendChild(s);
  }); }
  function go(i){
    if(!list.length) return;
    at = (i + list.length) % list.length; var x = list[at], v = document.getElementById('rdoV'); v.hidden = false; root.classList.add('rdo-v');
    if(ready) player.loadVideoById(x.id);
    else if(!v.firstChild){   // made inside the tap itself, so phones are likelier to allow the sound
      v.innerHTML = '<iframe id="rdoF" title="YouTube video" allow="autoplay; encrypted-media; picture-in-picture" referrerpolicy="strict-origin-when-cross-origin" src="https://www.youtube.com/embed/' + x.id + '?enablejsapi=1&autoplay=1&playsinline=1&rel=0&origin=' + encodeURIComponent(location.origin) + '"></iframe>';
      api().then(function(){ player = new YT.Player('rdoF', { events: {
        onReady: function(){ ready = true; if(list[at] && player.getVideoData && (player.getVideoData() || {}).video_id !== list[at].id) player.loadVideoById(list[at].id); else player.playVideo(); },
        onStateChange: function(e){ var was = playing; playing = e.data === 1 || e.data === 3; if(e.data === 1) clearTimeout(hintT); if(e.data === 0) go(at + 1); else if(was !== playing || e.data === 1) paint(); },
        onError: function(){ var d = list[at]; if(!d) return; bad[d.id] = 1; list.splice(at, 1); if(list.length) go(at); else stop(); }   // taken down or not allowed here: on to the next
      } }); }, function(){ stop(); $('.ri b').textContent = 'That didn’t load. Try again.'; });
    }
    clearTimeout(hintT); hintT = setTimeout(function(){ if(!playing && list[at]){ $('.tx em').textContent = ''; $('.tx u').textContent = 'Tap the video to start it'; }; }, 4000);
    paint();
  }
  function stop(){ clearTimeout(hintT); try{ if(player) player.destroy(); }catch(_){} player = null; ready = playing = false; at = -1; var v = document.getElementById('rdoV'); v.innerHTML = ''; v.hidden = true; root.classList.remove('rdo-v'); document.getElementById('rdoL').hidden = true; paint(); }
  function toggle(){ if(at < 0) return go(0); if(ready){ if(playing) player.pauseVideo(); else player.playVideo(); } }
  // Listen, anywhere on the site: a band with a song here plays in the bar. Says false for the rest, and they get what they had.
  function play(title, venue){
    if(!bar) return false;
    var k = key(title), i = list.findIndex(function(x){ return key(x.band) === k || (x.show.title === title && x.show.venue === venue); });
    if(i < 0){ var s = state.shows.find(function(x){ return x.title === title && x.venue === venue; }); if(s){ var a = showActs(s).map(key); i = list.findIndex(function(x){ return a[0] === key(x.band); }); } }
    if(i < 0) return false; go(i); return true;
  }
  function mount(){
    var st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
    bar = document.createElement('section'); bar.id = 'rdo'; bar.className = 'idle'; bar.setAttribute('aria-label', 'Music player');
    bar.innerHTML = '<button type="button" class="pp"></button>'
      + '<div class="tx ri"><b>Hear who’s coming up</b><span>Bands playing ' + esc(cityThe()) + ' this month</span></div><a class="tx rl" style="color:inherit;text-decoration:none"><b></b><span><em></em><u></u></span></a>'
      + '<button type="button" class="nx rl" aria-label="Next song">' + ic('next') + '</button><a class="go rl">See the show</a><button type="button" class="ls" aria-label="All the songs" aria-expanded="false">' + ic('list') + '</button><button type="button" class="cl" aria-label="Close the player">' + ic('x') + '</button>';
    var v = document.createElement('div'); v.id = 'rdoV'; v.hidden = true; var L = document.createElement('div'); L.id = 'rdoL'; L.hidden = true;
    document.body.append(v, L, bar); root.classList.add('rdo');
    bar.addEventListener('click', function(e){
      var b = e.target.closest('button'); if(!b){ if(e.target.closest('.ri')) toggle(); return; }
      if(b.classList.contains('pp')) toggle();
      else if(b.classList.contains('nx')) go(at + 1);
      else if(b.classList.contains('ls')){ L.hidden = !L.hidden; b.setAttribute('aria-expanded', String(!L.hidden)); }
      else if(at >= 0) stop();
      else { bar.remove(); v.remove(); L.remove(); bar = null; root.classList.remove('rdo'); try{ sessionStorage.setItem('ros:radio', 'off'); }catch(_){} }   // back next visit
    });
    L.addEventListener('click', function(e){ var b = e.target.closest('[data-i]'); if(b){ go(+b.dataset.i); if(innerWidth < 700) L.hidden = true; } });
    // A chat has its typing box where the bar sits, so the bar steps out and the music stops with it.
    new MutationObserver(function(){ if(root.classList.contains('ros-thread') && playing && ready) player.pauseVideo(); }).observe(root, { attributes: true, attributeFilter: ['class'] });
    paint();
  }
  window.ROS_RADIO = { play: play };
  (async function(){
    try{ if(sessionStorage.getItem('ros:radio') === 'off') return; }catch(_){}
    for(var i = 0; i < 80 && !(typeof state !== 'undefined' && state.shows && state.shows.length); i++) await new Promise(function(r){ setTimeout(r, 250); });
    try{ var r = await fetch('/assets/radio/' + currentCity() + '.json?v=' + Math.floor(Date.now() / 600000)); if(!r.ok) return; list = build((await r.json()).songs); if(list.length > 2) mount(); }catch(e){ console.warn('[radio]', e); }
  })();
})();
