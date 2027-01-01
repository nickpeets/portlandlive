// Newsletter header for each city (Dec 31 2026): node og/newsletter/make_headers.js [city]  ->  og/newsletter/header-<city>.jpg
// The city's raindrop, colors and skyline (same art as its Facebook cover) with its masthead lettering (mast/<city>.svg).
// Baked into a picture because email can't load web fonts. A new city: its scene and a line in C.
const {chromium}=require('playwright');const fs=require('fs');const R=require('path').join(__dirname,'../../');
const b64=f=>fs.readFileSync(R+f).toString('base64');
const D="M540 176C598 300 784 412 784 590A244 244 0 0 1 296 590C296 412 482 300 540 176Z";
const portland=(()=>{const CR='#efe2c4',SAGE='#a9c2ad',MID='#7ea389',RIV='#2f6f86',RU='#1f5a45',DK='#22352b';
const fir=(x,y,h,f)=>{const w=h*.42;let o='';for(let k=0;k<4;k++){const t=y-h+k*h*.2,b=t+h*.36,ww=w*(.38+k*.2);o+=`<path d="M${x} ${t}L${x+ww/2} ${b}L${x-ww/2} ${b}Z" fill="${f}"/>`}return o+`<rect x="${x-h*.03}" y="${y-h*.08}" width="${h*.06}" height="${h*.1}" fill="${f}"/>`};
const W=694,DK_Y=640;
const tower=x=>{const c=RU;return `<path d="M${x-17} ${W+8}L${x-13} 512L${x-13} 494L${x-9} 470L${x-5} 494L${x-5} 506L${x+5} 506L${x+5} 494L${x+9} 470L${x+13} 494L${x+13} 512L${x+17} ${W+8}L${x+9} ${W+8}L${x+7} 656A7 12 0 0 0 ${x-7} 656L${x-9} ${W+8}Z" fill="${c}"/><path d="M${x-6} 632L${x-6} 590Q${x-5} 574 ${x} 566Q${x+5} 574 ${x+6} 590L${x+6} 632Z" fill="#a9c2ad"/><path d="M${x-5} 552L${x-5} 534Q${x-4} 524 ${x} 519Q${x+4} 524 ${x+5} 534L${x+5} 552Z" fill="#a9c2ad"/><rect x="${x-24}" y="${W+2}" width="48" height="14" fill="${CR}"/>`};
const a=418,b=662,top=508,low=626;let hang='';
const main=x=>{const t=(x-(a+b)/2)/((b-a)/2);return low-(low-top)*t*t};
for(let x=a+18;x<b-10;x+=17)hang+=`<line x1="${x}" x2="${x}" y1="${main(x)}" y2="${DK_Y}"/>`;
const sideL=x=>top+(DK_Y-6-top)*Math.pow((a-x)/150,.8);
for(let k=1;k<8;k++){const o=17*k;hang+=`<line x1="${a-o}" x2="${a-o}" y1="${sideL(a-o)}" y2="${DK_Y}"/><line x1="${b+o}" x2="${b+o}" y1="${sideL(a-o)}" y2="${DK_Y}"/>`}
const pts=(f)=>Array.from({length:31},(_,i)=>f(i/30)).map(p=>p.join(',')).join(' ');
const cable=`<g fill="none" stroke="${RU}" stroke-width="7"><polyline points="${pts(t=>[a+(b-a)*t,main(a+(b-a)*t)])}"/><polyline points="${pts(t=>[a-150*t,sideL(a-150*t)])}"/><polyline points="${pts(t=>[b+150*t,sideL(a-150*t)])}"/></g><g stroke="${RU}" stroke-width="2.6">${hang}</g><rect x="280" y="${DK_Y-4}" width="520" height="10" fill="${RU}"/>`;
const hood=`<path d="M250 640L330 592L400 566L452 508L496 440L520 398L534 380L548 392L566 420L604 476L650 530L700 566L760 590L830 640Z" fill="${SAGE}"/>
<path d="M534 380L548 392L566 420L604 476L622 498L598 488L586 506L566 470L556 500L540 462L522 496L512 466L490 492L478 468L496 440L520 398Z" fill="#fff"/>`;
const hills=`<path d="M280 700L280 616Q340 588 400 606T520 612T640 604T800 612L800 700Z" fill="${MID}"/>`;
let trees='';for(const [x,h] of [[306,96],[330,74],[352,92],[374,62],[778,100],[752,78],[730,94],[708,60]])trees+=fir(x,W+4,h,DK);
let far='';for(let x=390;x<700;x+=15)far+=fir(x,W+2,26+((x*7)%17),RIV==''?DK:'#5c8670');
const wv=(x,y,w)=>`<rect x="${x}" y="${y}" width="${w}" height="6" rx="3" fill="${SAGE}"/>`;
const scene=`<path d="${D}" fill="#eba663"/><g clip-path="url(#d)">${hood}${hills}${far}<rect x="280" y="${W}" width="520" height="160" fill="${RIV}"/>${trees}${cable}${tower(a)}${tower(b)}${wv(500,728,84)}${wv(340,744,60)}${wv(664,748,70)}${wv(430,776,50)}${wv(560,782,90)}</g>`;
let band=`<path d="M0 560Q180 500 400 548T820 540T1240 520T1640 548V720H0Z" fill="#385245"/><path d="M0 610Q260 560 560 604T1100 596T1640 590V720H0Z" fill="#3f5c4d"/>`;
let k=0;for(let x=-10;x<1660;x+=34){k++;band+=fir(x,668,58+((k*37)%46),'#33503f')}
k=0;for(let x=8;x<1660;x+=52){k++;band+=fir(x,722,92+((k*53)%74),'#22352b')}
return {scene,band}})();
const seattle=(()=>{const CR='#efe2c4',BL='#4b2e83',NV='#2a1a57',RU='#d9a441',LB='#7a5cc0';
const sky=(y,f,hs)=>{let x=0,o='';for(const [w,h] of hs){o+=`<rect x="${x}" y="${y-h}" width="${w+1}" height="${h}" fill="${f}"/>`;x+=w}return o};
const HS=[[70,40],[50,86],[64,60],[40,150],[56,96],[44,190],[66,120],[40,210],[60,130],[74,84],[50,110],[80,54],[60,30],[90,18],[120,10],[140,8]];
const mt=(dx,dy,s,f,snow)=>`<g transform="translate(${dx} ${dy}) scale(${s})"><path d="M-900 420L-620 372L-300 205L-220 232L-60 60L0 0L60 22L150 96L280 215L400 262L620 372L900 420Z" fill="${f}"/><path d="M-60 60L0 0L60 22L150 96L92 84L60 120L18 80L-22 126L-44 74Z" fill="${snow}"/></g>`;
const waves=(y,f,ps)=>ps.map(([x,dy,w])=>`<rect x="${x}" y="${y+dy}" width="${w}" height="6" rx="3" fill="${f}"/>`).join('');
const ferry=(x,y,s,wh,hull,win,ac)=>{const w=(y0,x0,n,g,ww,hh)=>Array.from({length:n},(_,i)=>`<rect x="${x0+i*g}" y="${y0}" width="${ww}" height="${hh}" rx="2" fill="${win}"/>`).join('');
return `<g transform="translate(${x} ${y}) scale(${s})"><path d="M-214 -34L214 -34L190 0L-190 0Z" fill="${hull}"/><rect x="-206" y="-70" width="412" height="37" fill="${wh}"/><rect x="-206" y="-40" width="412" height="7" fill="${ac}"/>${w(-61,-176,9,41,26,15)}<rect x="-160" y="-100" width="320" height="31" fill="${wh}"/>${w(-91,-146,13,23,13,12)}<rect x="-128" y="-120" width="256" height="21" fill="${wh}"/><path d="M-122 -120L-116 -144L-72 -144L-72 -120Z" fill="${wh}"/><path d="M122 -120L116 -144L72 -144L72 -120Z" fill="${wh}"/><rect x="-112" y="-138" width="34" height="9" fill="${win}"/><rect x="78" y="-138" width="34" height="9" fill="${win}"/><rect x="-22" y="-156" width="44" height="37" fill="${ac}"/><rect x="-22" y="-163" width="44" height="8" fill="${hull}"/></g>`};
const scene=`<path d="${D}" fill="${CR}"/><g clip-path="url(#d)">${mt(560,430,.66,'#b9a5e0','#fff')}<g transform="translate(270 0) scale(.6 1)">${sky(660,LB,HS.map(([w,h])=>[w,h*.55]))}</g><rect x="250" y="658" width="600" height="200" fill="${BL}"/>${waves(660,'#b9a5e0',[[340,24,60],[680,26,60],[470,112,120],[400,84,50],[640,86,60]])}${ferry(540,728,.72,CR,NV,NV,RU)}${waves(660,'#b9a5e0',[[392,66,296]])}</g>`;
const band=`<path d="M0 560L130 520L260 548L420 500L600 556L820 530L980 552L1180 528L1290 490L1340 480L1400 496L1520 532L1640 552V720H0Z" fill="#3d2a7c"/><g transform="translate(-60 0)">${sky(640,'#4a3590',HS.map(([w,h])=>[w,h*.55]))}</g><g transform="translate(1720 0) scale(-1 1)">${sky(640,'#4a3590',HS.map(([w,h])=>[w,h*.55]))}</g><rect y="638" width="1640" height="82" fill="#4b2e83"/>${waves(638,'#7a5cc0',[[40,18,90],[640,20,120],[900,14,70],[1130,24,110],[1420,16,90],[170,52,70],[560,56,80],[800,50,130],[1040,58,60],[1290,52,120],[1540,54,70]])}`;
return {scene,band}})();
const austin=(()=>{const CR='#efe2c4';
const W=700,DECK=618,PUR='#7a3300',MID='#bf5700',LIL='#a9cfd2',LAKE='#2f7480',STONE='#efe2c4',SH='#cdb48c';
let sky=`<path d="M280 640L280 570L318 570L318 540L346 540L346 584L372 584L372 512L402 512L402 566L420 566L420 548L446 548L446 590L470 590L470 498L484 480L498 498L498 590L530 590L530 556L566 556L566 584L590 584L590 520L622 520L622 574L648 574L648 536L682 536L682 580L706 580L706 552L738 552L738 590L800 590L800 640Z" fill="${MID}"/>`;
let hills=`<path d="M280 660L280 604Q400 580 540 600T800 592L800 702L280 702Z" fill="${PUR}"/>`;
let br=`<rect x="280" y="${DECK}" width="520" height="16" fill="${STONE}"/><rect x="280" y="${DECK-9}" width="520" height="4" fill="${STONE}"/>`;
for(let x=284;x<800;x+=13)br+=`<rect x="${x}" y="${DECK-9}" width="3" height="10" fill="${STONE}"/>`;
for(let k=-1;k<4;k++){const c=436+k*142-34,r=62;   // open arches: a stone band with the lake showing through, slim posts to the deck
 br+=`<path d="M${c-71} ${W+6}L${c-71} ${DECK+12}L${c+71} ${DECK+12}L${c+71} ${W+6}L${c+r} ${W+6}A${r} ${r-4} 0 0 0 ${c-r} ${W+6}Z" fill="${STONE}"/>`;
 br+=`<path d="M${c-r} ${W+6}A${r} ${r-4} 0 0 1 ${c+r} ${W+6}" fill="none" stroke="${SH}" stroke-width="5"/>`;}
for(let k=-1;k<5;k++){const x=436+k*142-34-71;br+=`<rect x="${x-13}" y="${DECK+14}" width="26" height="${W+14-DECK-14}" fill="${SH}"/><rect x="${x-19}" y="${W+4}" width="38" height="12" fill="${STONE}"/>`}
const bat=(x,y,s,a,f='#3b1a05')=>`<path transform="translate(${x} ${y}) rotate(${a}) scale(${s})" d="M0 -5L3 -10L5 -4Q14 -14 34 -12Q26 -4 27 5Q19 0 14 6Q9 2 0 13Q-9 2 -14 6Q-19 0 -27 5Q-26 -4 -34 -12Q-14 -14 -5 -4L-3 -10Z" fill="${f}"/>`;
let bats='';for(const [x,y,s,a] of [[520,286,.62,-14],[566,330,.8,12],[486,362,.72,-8],[612,392,1.02,16],[536,410,.95,-6],[438,440,.92,-18],[664,466,.88,10],[574,472,.7,8],[494,462,.6,-10],[404,486,.56,-14],[700,506,.56,12],[634,330,.42,10],[460,322,.4,-12]])bats+=bat(x,y,s,a);
const wv=(x,y,w)=>`<rect x="${x}" y="${y}" width="${w}" height="6" rx="3" fill="${LIL}"/>`;
const scene=`<path d="${D}" fill="#ffd9a0"/><g clip-path="url(#d)"><circle cx="540" cy="560" r="86" fill="#fff1cf"/>${sky}${hills}<rect x="280" y="${W}" width="520" height="160" fill="${LAKE}"/>${br}${bats}${wv(500,738,84)}${wv(346,746,60)}${wv(660,752,70)}${wv(430,782,50)}${wv(560,790,90)}</g>`;
const one=sky.replace(MID,'#a95012');
const band=`<path d="M0 590Q300 540 700 584T1640 566V720H0Z" fill="#9c480a"/>${[-60,500,1060].map(x=>`<g transform="translate(${x-280*1.09} ${640-640*.95}) scale(1.09 .95)">${one}</g>`).join('')}<rect y="608" width="1640" height="112" fill="#a95012"/><rect y="640" width="1640" height="80" fill="#2a6472"/>${[[40,658,90],[640,660,120],[900,654,70],[1130,664,110],[1420,656,90],[170,690,70],[560,694,80],[800,690,130],[1290,692,120],[1540,694,70]].map(([x,y,w])=>`<rect x="${x}" y="${y}" width="${w}" height="6" rx="3" fill="#7fb3b8"/>`).join('')}`;
const flock=[[560,96,.8,-10],[650,150,.6,12],[720,82,1.1,-8],[840,128,.8,14],[930,70,.7,-12],[1040,120,1.2,8],[1160,78,.8,-14],[1250,140,.7,10],[1350,88,1.1,-6],[1470,130,.8,12],[1560,78,.6,-10],[1590,190,.9,14],[90,120,.7,10],[60,250,.9,-12]].map(a=>bat(...a,'#3b1a05')).join('');
return {scene,band,flock}})();

const rain=(col,sd,c2)=>{const rnd=()=>(sd=(sd*16807)%2147483647)/2147483647;let o='';for(let i=0;i<(c2||80);i++){const x=rnd()*1660,y=rnd()*470-20,l=28+rnd()*34;
 if(x>570&&x<1590&&y>105&&y<500)continue;if(x>90&&x<570&&y>20)continue;   // keep clear of the words and the drop
 o+=`<line x1="${x}" y1="${y}" x2="${x-l*.28}" y2="${y+l}" stroke="${col}" stroke-width="5" stroke-linecap="round" opacity=".6"/>`}return o};
const mast=(k,h,fill)=>{const s=fs.readFileSync(R+`mast/${k}.svg`,'utf8');const [w,hh]=s.match(/viewBox="0 0 ([\d.]+) ([\d.]+)"/).slice(1).map(Number);
 return s.replace(/<svg[^>]*>/,`<svg x="452" y="${206}" width="${w*h/hh}" height="${h}" viewBox="0 0 ${w} ${hh}">`)};
const FONT=`<style>@font-face{font-family:A;src:url(data:font/ttf;base64,${b64('assets/AlfaSlabOne.ttf')})}body{margin:0}</style>`;
const K=require('../austin/sky.js'),STARS=K.stars(1200,300,75,31,[[430,90,1180,310]]);   // Austin: a sunset with stars, no rain (Jan 1 2027)
// the layers, back to front (make_moving.js puts moving rain, bats and drops between them)
const parts=c=>({back:c.stars?K.back(1200,420):`<rect width="1200" height="420" fill="${c.bg}"/>`,sky:(c.stars?K.svg(STARS):'')+`<g transform="translate(0 -26) scale(.7317)">${c.art.flock||rain(c.rain,c.seed)}</g>`,band:`<g transform="translate(0 -107) scale(.7317)">${c.art.band}</g>`,
ring:c.stars?K.ring(D,420,236-540*.56,18-176*.56,.56):`<path transform="translate(${236-540*.56} ${18-176*.56}) scale(.56)" d="${D}" fill="none" stroke="${c.bg}" stroke-width="24" stroke-linejoin="round"/>`,
drop:`<g transform="translate(${236-540*.56} ${18-176*.56}) scale(.56)">${c.art.scene}</g>`,words:`<text x="448" y="172" font-family="A" font-size="88" fill="#efe2c4">Rain Or Shows</text>${mast(c.key,c.h)}`});
const header=c=>{const p=parts(c);return `${FONT}
<svg width="1200" height="420" style="display:block"><defs><clipPath id="d"><path d="${D}"/></clipPath></defs>${p.back}${p.sky}${p.band}${p.ring}${p.drop}${p.words}</svg>`};
const C=[{key:'portland',bg:'#2f4539',rain:'#4d6f5e',seed:11,art:portland,h:104},
{key:'seattle',bg:'#33206b',rain:'#5a41a3',seed:7,art:seattle,h:92},
{key:'austin',stars:1,bg:'#53290f',art:austin,h:96}];
module.exports={C,parts,FONT,STARS,D};
if(require.main===module)(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1200,height:420}});
for(const c of C){if(process.argv[2]&&process.argv[2]!==c.key)continue;if(!fs.existsSync(R+`mast/${c.key}.svg`))continue;
await p.setContent(header(c));await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:`${__dirname}/header-${c.key}.jpg`,type:'jpeg',quality:88})}await b.close()})();
