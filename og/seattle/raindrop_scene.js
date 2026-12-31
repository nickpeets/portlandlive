// Seattle's raindrop: the mountain and a ferry in purple and gold (Dec 31 2026, Nick picked the University of Washington's color).
// Run: node og/seattle/raindrop_scene.js   -> raindrop-bg.jpg (drop, logo, footer), tonight-bg.jpg (the same without the drop), drop.png
// No Space Needle: its owners protect the silhouette.
const {chromium}=require('playwright');const fs=require('fs');const R=require('path').join(__dirname,'../../');
const b64=f=>fs.readFileSync(R+f).toString('base64');
const BG='#33206b',RAIN='#5a41a3',D="M540 176C598 300 784 412 784 590A244 244 0 0 1 296 590C296 412 482 300 540 176Z";
const seattle=(()=>{const CR='#efe2c4',BL='#4b2e83',NV='#2a1a57',RU='#d9a441',LB='#7a5cc0';
const sky=(y,f,hs)=>{let x=0,o='';for(const [w,h] of hs){o+=`<rect x="${x}" y="${y-h}" width="${w+1}" height="${h}" fill="${f}"/>`;x+=w}return o};
const HS=[[70,40],[50,86],[64,60],[40,150],[56,96],[44,190],[66,120],[40,210],[60,130],[74,84],[50,110],[80,54],[60,30],[90,18],[120,10],[140,8]];
const mt=(dx,dy,s,f,snow)=>`<g transform="translate(${dx} ${dy}) scale(${s})"><path d="M-900 420L-620 372L-300 205L-220 232L-60 60L0 0L60 22L150 96L280 215L400 262L620 372L900 420Z" fill="${f}"/><path d="M-60 60L0 0L60 22L150 96L92 84L60 120L18 80L-22 126L-44 74Z" fill="${snow}"/></g>`;
const waves=(y,f,ps)=>ps.map(([x,dy,w])=>`<rect x="${x}" y="${y+dy}" width="${w}" height="6" rx="3" fill="${f}"/>`).join('');
const ferry=(x,y,s,wh,hull,win,ac)=>{const w=(y0,x0,n,g,ww,hh)=>Array.from({length:n},(_,i)=>`<rect x="${x0+i*g}" y="${y0}" width="${ww}" height="${hh}" rx="2" fill="${win}"/>`).join('');
return `<g transform="translate(${x} ${y}) scale(${s})"><path d="M-214 -34L214 -34L190 0L-190 0Z" fill="${hull}"/><rect x="-206" y="-70" width="412" height="37" fill="${wh}"/><rect x="-206" y="-40" width="412" height="7" fill="${ac}"/>${w(-61,-176,9,41,26,15)}<rect x="-160" y="-100" width="320" height="31" fill="${wh}"/>${w(-91,-146,13,23,13,12)}<rect x="-128" y="-120" width="256" height="21" fill="${wh}"/><path d="M-122 -120L-116 -144L-72 -144L-72 -120Z" fill="${wh}"/><path d="M122 -120L116 -144L72 -144L72 -120Z" fill="${wh}"/><rect x="-112" y="-138" width="34" height="9" fill="${win}"/><rect x="78" y="-138" width="34" height="9" fill="${win}"/><rect x="-22" y="-156" width="44" height="37" fill="${ac}"/><rect x="-22" y="-163" width="44" height="8" fill="${hull}"/></g>`};
const scene=`<path d="${D}" fill="${CR}"/><g clip-path="url(#d)">${mt(560,430,.66,'#b9a5e0','#fff')}<g transform="translate(270 0) scale(.6 1)">${sky(660,LB,HS.map(([w,h])=>[w,h*.55]))}</g><rect x="250" y="658" width="600" height="200" fill="${BL}"/>${waves(660,'#b9a5e0',[[340,24,60],[680,26,60],[470,112,120],[400,84,50],[640,86,60]])}${ferry(540,728,.72,CR,NV,NV,RU)}${waves(660,'#b9a5e0',[[392,66,296]])}</g>`;
return {scene}})();

let rain='',sd=7;const rnd=()=>(sd=(sd*16807)%2147483647)/2147483647;
for(let i=0;i<60;i++){const x=rnd()*1180,y=rnd()*1160,l=30+rnd()*40;if(x>20&&x<1060&&y>520)if(x>110&&x<985)continue;if(y<170&&x<500)continue;rain+=`<line x1="${x}" y1="${y}" x2="${x-l*.28}" y2="${y+l}" stroke="${RAIN}" stroke-width="5" stroke-linecap="round" opacity=".85"/>`}
const defs=`<defs><clipPath id=d><path d="${D}"/></clipPath></defs>`;
const page=drop=>`<style>@font-face{font-family:A;src:url(data:font/ttf;base64,${b64('assets/AlfaSlabOne.ttf')})}@font-face{font-family:B;src:url(data:font/ttf;base64,${b64('assets/BarlowCondensed-SemiBold.ttf')})}body{margin:0;background:${BG};color:#efe2c4;font-family:B}.a{position:absolute}.s{font-family:A}</style>
<svg class=a width=1080 height=1350>${defs}${rain}${drop?`<g transform="translate(${540-540*.56} ${140-176*.56}) scale(.56)">${seattle.scene}</g>`:''}</svg>
<img class=a src="data:image/png;base64,${b64('logo_raindrop.png')}" style="left:72px;top:72px;width:76px"><div class="a s" style="left:166px;top:88px;font-size:36px">RAIN OR SHOWS</div>
<div class="a s" style="left:72px;top:1226px;font-size:36px">GO SEE LIVE MUSIC!</div><div class=a style="right:72px;top:1232px;font-size:36px">rainorshows.com/seattle</div>`;
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1350}});
for(const [f,d] of [['raindrop-bg.jpg',1],['tonight-bg.jpg',0]]){await p.setContent(page(d));await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:__dirname+'/'+f,type:'jpeg',quality:95})}
await p.setContent(`<body style="margin:0"><svg width=496 height=666 viewBox="292 172 496 666">${defs}${seattle.scene}</svg>`);await p.screenshot({path:__dirname+'/drop.png',omitBackground:true,clip:{x:0,y:0,width:496,height:666}});await b.close()})();
