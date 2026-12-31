// Austin raindrop background: the Congress Avenue bridge at dusk with the bats coming out, Lady Bird Lake under it
const {chromium}=require('playwright');const fs=require('fs');const R=require('path').join(__dirname,'../../');const OUT=process.argv[2];
const b64=f=>fs.readFileSync(R+f).toString('base64');
const CR='#efe2c4',BG='#2f2148',RAIN='#574083',D="M540 176C598 300 784 412 784 590A244 244 0 0 1 296 590C296 412 482 300 540 176Z";
let rain='',sd=23;const rnd=()=>(sd=(sd*16807)%2147483647)/2147483647;
for(let i=0;i<60;i++){const x=rnd()*1180,y=rnd()*1160,l=30+rnd()*40;if(x>20&&x<1060&&y>520)if(x>110&&x<985)continue;if(y<170&&x<500)continue;rain+=`<line x1="${x}" y1="${y}" x2="${x-l*.28}" y2="${y+l}" stroke="${RAIN}" stroke-width="5" stroke-linecap="round" opacity=".85"/>`}
const W=700,DECK=618,PUR='#4a3470',MID='#7d5aa8',LIL='#b79ad6',LAKE='#3f5f9e',STONE='#efe2c4',SH='#cdb48c';
let sky=`<path d="M280 640L280 570L318 570L318 540L346 540L346 584L372 584L372 512L402 512L402 566L420 566L420 548L446 548L446 590L470 590L470 498L484 480L498 498L498 590L530 590L530 556L566 556L566 584L590 584L590 520L622 520L622 574L648 574L648 536L682 536L682 580L706 580L706 552L738 552L738 590L800 590L800 640Z" fill="${MID}"/>`;
let hills=`<path d="M280 660L280 604Q400 580 540 600T800 592L800 702L280 702Z" fill="${PUR}"/>`;
let br=`<rect x="280" y="${DECK}" width="520" height="16" fill="${STONE}"/><rect x="280" y="${DECK-9}" width="520" height="4" fill="${STONE}"/>`;
for(let x=284;x<800;x+=13)br+=`<rect x="${x}" y="${DECK-9}" width="3" height="10" fill="${STONE}"/>`;
for(let k=-1;k<4;k++){const c=436+k*142-34,r=62;   // open arches: a stone band with the lake showing through, slim posts to the deck
 br+=`<path d="M${c-71} ${W+6}L${c-71} ${DECK+12}L${c+71} ${DECK+12}L${c+71} ${W+6}L${c+r} ${W+6}A${r} ${r-4} 0 0 0 ${c-r} ${W+6}Z" fill="${STONE}"/>`;
 br+=`<path d="M${c-r} ${W+6}A${r} ${r-4} 0 0 1 ${c+r} ${W+6}" fill="none" stroke="${SH}" stroke-width="5"/>`;}
for(let k=-1;k<5;k++){const x=436+k*142-34-71;br+=`<rect x="${x-13}" y="${DECK+14}" width="26" height="${W+14-DECK-14}" fill="${SH}"/><rect x="${x-19}" y="${W+4}" width="38" height="12" fill="${STONE}"/>`}
const bat=(x,y,s,a,f='#241637')=>`<path transform="translate(${x} ${y}) rotate(${a}) scale(${s})" d="M0 -5L3 -10L5 -4Q14 -14 34 -12Q26 -4 27 5Q19 0 14 6Q9 2 0 13Q-9 2 -14 6Q-19 0 -27 5Q-26 -4 -34 -12Q-14 -14 -5 -4L-3 -10Z" fill="${f}"/>`;
let bats='';for(const [x,y,s,a] of [[520,286,.62,-14],[566,330,.8,12],[486,362,.72,-8],[612,392,1.02,16],[536,410,.95,-6],[438,440,.92,-18],[664,466,.88,10],[574,472,.7,8],[494,462,.6,-10],[404,486,.56,-14],[700,506,.56,12],[634,330,.42,10],[460,322,.4,-12]])bats+=bat(x,y,s,a);
const wv=(x,y,w)=>`<rect x="${x}" y="${y}" width="${w}" height="6" rx="3" fill="${LIL}"/>`;
const scene=`<path d="${D}" fill="#f0a35f"/><g clip-path="url(#d)"><circle cx="540" cy="560" r="86" fill="#f8cf8a"/>${sky}${hills}<rect x="280" y="${W}" width="520" height="160" fill="${LAKE}"/>${br}${bats}${wv(500,738,84)}${wv(346,746,60)}${wv(660,752,70)}${wv(430,782,50)}${wv(560,790,90)}</g>`;
const html=`<style>@font-face{font-family:A;src:url(data:font/ttf;base64,${b64('assets/AlfaSlabOne.ttf')})}@font-face{font-family:B;src:url(data:font/ttf;base64,${b64('assets/BarlowCondensed-SemiBold.ttf')})}body{margin:0;background:${BG};color:${CR};font-family:B}.a{position:absolute}.s{font-family:A}</style>
<svg class=a width=1080 height=1350><defs><clipPath id=d><path d="${D}"/></clipPath></defs>${rain}<g transform="${process.argv[3]==='big'?'':`translate(${540-540*.56} ${140-176*.56}) scale(.56)`}">${scene}</g></svg>
<img class=a src="data:image/png;base64,${b64('logo_raindrop.png')}" style="left:72px;top:72px;width:76px"><div class="a s" style="left:166px;top:88px;font-size:36px">RAIN OR SHOWS</div>
<div class="a s" style="left:72px;top:1226px;font-size:36px">GO SEE LIVE MUSIC!</div><div class=a style="right:72px;top:1232px;font-size:36px">rainorshows.com/austin</div>`;
// Add the word big for the large drop the launch posts use (save as raindrop-big.jpg). Run: node og/austin/raindrop_scene.js bg.png, then save as og/austin/raindrop-bg.jpg. A new city copies this file and draws
// its own scene and BG/RAIN colors; the drop, logo and text stay put. No trademarked landmarks.
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1350}});await p.setContent(html);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:OUT});await b.close()})();
