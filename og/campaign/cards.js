// A new city's launch-campaign pictures (Jan 2027). One look for every city: its raindrop, a calm headline, plain lists.
//   node og/campaign/cards.js og/campaign/<city>.js <output folder>
// The city file gives name, colors, its raindrop pictures and the posts. No headline over about 75px (Nick, Dec 30 2026).
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
const ROOT=path.join(__dirname,'../../');const file=path.resolve(process.argv[2]);const C=require(file);const OUT=process.argv[3];const only=process.argv[4];
const b64=f=>fs.readFileSync(path.isAbsolute(f)?f:path.join(ROOT,f)).toString('base64');
const CR='#efe2c4',D='M540 176C598 300 784 412 784 590A244 244 0 0 1 296 590C296 412 482 300 540 176Z';
const T=`translate(${540-540*.56} ${140-176*.56}) scale(.56)`;
// little scenes any city can use in place of its own
const brick=()=>{let o='';for(let r=0;r<24;r++)for(let c=-1;c<9;c++)o+=`<rect x="${290+c*62+(r%2)*31}" y="${180+r*28}" width="58" height="24" fill="#8c3f2b"/>`;return o};
const SCENES={
 comedy:`<rect x="280" y="170" width="520" height="680" fill="#6f2f20"/>${brick()}<path d="M540 150L372 770L708 770Z" fill="#ffe9a8" opacity=".42"/><rect x="280" y="742" width="520" height="120" fill="#3a2418"/><ellipse cx="540" cy="768" rx="168" ry="26" fill="#ffe9a8" opacity=".55"/>
  <g stroke="#241637" stroke-linecap="round" fill="none"><path d="M500 770L500 470" stroke-width="12"/><path d="M462 774L500 756L538 774" stroke-width="11"/><path d="M500 474L524 446" stroke-width="12"/></g><g transform="translate(540 428) rotate(42)"><rect x="-13" y="-4" width="26" height="62" rx="9" fill="#241637"/><circle r="27" cy="-16" fill="#efe2c4"/><path d="M-26 -10L26 -10M-22 -26L22 -26M-8 -42L-8 8M8 -42L8 8" stroke="#a99" stroke-width="3"/></g>
  <g fill="#efe2c4"><rect x="592" y="606" width="112" height="18" rx="8"/><path d="M606 622L592 770L603 770L620 622Z"/><path d="M690 622L704 770L693 770L676 622Z"/><rect x="600" y="690" width="96" height="9"/></g><path d="M632 562L666 562L661 606L637 606Z" fill="#9cc0ec"/>`,
 piano:`<rect x="280" y="170" width="520" height="700" fill="#b5562b"/><path d="M420 170L330 640L560 640Z" fill="#ffe9a8" opacity=".3"/><path d="M660 170L520 640L770 640Z" fill="#ffe9a8" opacity=".3"/>
  <path d="M330 640L330 560Q332 520 380 516L560 512Q640 508 668 440Q690 392 748 404L748 640Z" fill="#1c1420"/><path d="M392 512L640 330Q700 300 716 352L700 420Q680 400 654 446Q632 496 560 502Z" fill="#33243a"/><path d="M600 500L640 372" stroke="#efe2c4" stroke-width="5"/>
  <rect x="280" y="640" width="520" height="26" fill="#1c1420"/><rect x="280" y="666" width="520" height="200" fill="#efe2c4"/>${Array.from({length:14},(_,i)=>`<rect x="${280+i*40}" y="666" width="3" height="200" fill="#1c1420"/>`).join('')}${Array.from({length:14},(_,i)=>[2,6].includes(i%7)?'':`<rect x="${308+i*40}" y="666" width="25" height="96" rx="3" fill="#1c1420"/>`).join('')}`,
 dancehall:`<rect x="280" y="170" width="520" height="700" fill="#e98a4f"/><rect x="280" y="170" width="520" height="250" fill="#5a3a86"/><rect x="280" y="400" width="520" height="90" fill="#b5608a"/><circle cx="640" cy="372" r="36" fill="#f8e3b4"/><rect x="280" y="700" width="520" height="160" fill="#3a2418"/>
  <path d="M352 712L352 566L540 470L728 566L728 712Z" fill="#7b2f22"/><path d="M334 578L540 470L746 578L740 594L540 490L340 594Z" fill="#efe2c4"/><rect x="484" y="600" width="112" height="112" fill="#ffd98a"/><rect x="537" y="600" width="6" height="112" fill="#7b2f22"/>
  <rect x="388" y="618" width="58" height="46" fill="#ffd98a"/><rect x="634" y="618" width="58" height="46" fill="#ffd98a"/><path d="M540 512l9 19 21 3-15 15 3 21-18-10-18 10 3-21-15-15 21-3z" fill="#ffe9a8"/>
  <path d="M290 540Q420 640 540 660" stroke="none" fill="none"/><path d="M286 640Q330 690 372 700M708 700Q752 690 796 640" stroke="#241637" stroke-width="4" fill="none"/>${[[300,656],[322,678],[348,692],[732,692],[758,678],[780,656]].map(([x,y])=>`<circle cx="${x}" cy="${y+8}" r="8" fill="#ffe9a8"/>`).join('')}
  <path d="M484 712L440 862L640 862L596 712Z" fill="#ffd98a" opacity=".35"/>`};
const css=`@font-face{font-family:A;src:url(data:font/ttf;base64,${b64('assets/AlfaSlabOne.ttf')})}@font-face{font-family:B;src:url(data:font/ttf;base64,${b64('assets/BarlowCondensed-SemiBold.ttf')})}*{box-sizing:border-box}body{margin:0;width:1080px;height:1350px;position:relative;overflow:hidden;background:${C.bg};color:${CR};font-family:B;text-align:center}.a{position:absolute;left:0;right:0}.s{font-family:A}`;
const recolor=s=>Object.entries(C.scene||{}).reduce((t,[a,b])=>t.split(a).join(b),s);   // a city whose background is close to a scene's colors swaps them here
function card(p){
 const big=p.big,top=big?862:540;let h=`<img class=a style="top:0" width=1080 height=1350 src="data:image/jpeg;base64,${b64(p.screen&&C.plain?C.plain:big?C.bigDrop:C.drop)}">`;
 if(p.scene)h+=`<svg class=a style="top:0" width=1080 height=1350><defs><clipPath id=d><path d="${D}"/></clipPath></defs><g transform="${T}"><g clip-path="url(#d)">${recolor(SCENES[p.scene])}</g></g></svg>`;
 if(p.phone)h+=`<div style="position:absolute;left:${540-172}px;top:168px;width:332px;height:705px;border-radius:44px;overflow:hidden;border:6px solid ${CR}"><img src="data:image/png;base64,${b64(p.screen)}" style="width:320px;display:block"></div>`;
 else if(p.screen)h+=`<div class=a style="top:0;height:560px;background:${C.plain?"none":C.bg};left:${p.wipe||320}px;right:${p.wipe||320}px;top:140px"></div><div style="position:absolute;left:225px;top:176px;width:630px;height:640px;border-radius:34px;overflow:hidden;border:6px solid ${CR}"><img src="data:image/png;base64,${b64(p.screen)}" style="width:618px;display:block"></div>`;
 let y=p.phone?896:p.screen?866:top;
 const lines=p.title.split('|');h+=`<div class="a s" style="top:${y}px;font-size:${p.size||66}px;line-height:1.1">${lines.join('<br>')}</div>`;y+=lines.length*(p.size||66)*1.1+16;
 if(p.sub){h+=`<div class=a style="top:${y}px;font-size:42px;color:${C.accent}">${p.sub}</div>`;y+=68}
 if(p.text)h+=`<div class=a style="top:${y+10}px;left:110px;right:110px;font-size:${p.tsize||41}px;line-height:1.32">${p.text}</div>`;
 if(p.rows){const n=p.rows.length,gh=Math.min(104,(1196-y-14)/n);h+=`<div class=a style="top:${y+14}px;left:130px;right:90px;text-align:left">${p.rows.map(([d,a,r])=>`<div style="display:grid;grid-template-columns:200px 1fr;height:${gh}px"><div style="font-size:36px;color:${C.accent};line-height:46px">${d}</div><div><div style="font-size:42px;line-height:46px">${a}</div><div style="font-size:33px;line-height:38px;opacity:.88">${r}</div></div></div>`).join('')}</div>`;}
 if(p.foot)h+=`<div style="position:absolute;left:60px;top:1215px;width:470px;height:66px;background:${C.footBg||C.bg}"></div><div class=s style="position:absolute;left:72px;top:1226px;font-size:36px;white-space:nowrap">${p.foot}</div>`;
 return `<style>${css}</style>${h}`;}
(async()=>{fs.mkdirSync(OUT,{recursive:true});const b=await chromium.launch();const pg=await b.newPage({viewport:{width:1080,height:1350}});
 for(const p of C.posts){if(only&&!p.file.includes(only))continue;await pg.setContent(card(p));await pg.evaluate(()=>document.fonts.ready);
  const over=await pg.evaluate(()=>[...document.querySelectorAll('.a:not(img):not(svg)')].filter(e=>e.getBoundingClientRect().bottom>1216||e.scrollWidth>e.clientWidth+1).map(e=>e.innerText.slice(0,40)));
  if(over.length)console.log('TOO LONG',p.file,over);await pg.screenshot({path:path.join(OUT,p.file+'.jpg'),type:'jpeg',quality:93});}
 await b.close()})();
