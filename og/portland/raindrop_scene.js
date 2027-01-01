// Portland's raindrop: Mt. Hood and the St. Johns Bridge in forest green (the drop is the one in assets/live-drop.js and raindrop-portland.png).
// Run: node og/portland/raindrop_scene.js   -> tonight-bg.jpg (rain, logo, footer, no drop), drop.png
const {chromium}=require('playwright');const fs=require('fs');const R=require('path').join(__dirname,'../../');
const b64=f=>fs.readFileSync(R+f).toString('base64');
const BG='#2f4539',RAIN='#4f7363',D="M540 176C598 300 784 412 784 590A244 244 0 0 1 296 590C296 412 482 300 540 176Z";
const live=fs.readFileSync(R+'assets/live-drop.js','utf8');   // one drawing, used by the site and by this
const art=new Function(live.slice(live.indexOf('function rect('),live.indexOf('/* ---- the moving parts'))+';return portlandArt()')().join('');
const ripple=[[400,24,60],[560,20,90],[690,40,60],[470,66,54],[600,74,90]].map(([x,dy,w])=>`<rect x="${x}" y="${694+dy}" width="${w}" height="6" rx="3" fill="#a9c2ad"/>`).join('');
const scene=`<g clip-path="url(#d)">${art}${ripple}</g>`;

let rain='',sd=7;const rnd=()=>(sd=(sd*16807)%2147483647)/2147483647;
for(let i=0;i<60;i++){const x=rnd()*1180,y=rnd()*1160,l=30+rnd()*40;if(x>20&&x<1060&&y>520)if(x>110&&x<985)continue;if(y<170&&x<500)continue;rain+=`<line x1="${x}" y1="${y}" x2="${x-l*.28}" y2="${y+l}" stroke="${RAIN}" stroke-width="5" stroke-linecap="round" opacity=".85"/>`}
const defs=`<defs><clipPath id=d><path d="${D}"/></clipPath></defs>`;
const page=()=>`<style>@font-face{font-family:A;src:url(data:font/ttf;base64,${b64('assets/AlfaSlabOne.ttf')})}@font-face{font-family:B;src:url(data:font/ttf;base64,${b64('assets/BarlowCondensed-SemiBold.ttf')})}body{margin:0;background:${BG};color:#efe2c4;font-family:B}.a{position:absolute}.s{font-family:A}</style>
<svg class=a width=1080 height=1350>${defs}${rain}</svg>
<img class=a src="data:image/png;base64,${b64('logo_raindrop.png')}" style="left:72px;top:72px;width:76px"><div class="a s" style="left:166px;top:88px;font-size:36px">RAIN OR SHOWS</div>
<div class="a s" style="left:72px;top:1226px;font-size:36px">GO SEE LIVE MUSIC!</div><div class=a style="right:72px;top:1232px;font-size:36px">rainorshows.com</div>`;
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1350}});
await p.setContent(page());await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:__dirname+'/tonight-bg.jpg',type:'jpeg',quality:95});
await p.setContent(`<body style="margin:0"><svg width=496 height=666 viewBox="292 172 496 666">${defs}${scene}</svg>`);await p.screenshot({path:__dirname+'/drop.png',omitBackground:true,clip:{x:0,y:0,width:496,height:666}});await b.close()})();
