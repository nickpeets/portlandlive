// Los Angeles Facebook cover, newsletter header and link preview. Run after raindrop_scene.js: node og/losangeles/make_kit.js ["90+ venues in all"]
const {chromium}=require('playwright');const fs=require('fs');const R=require('path').join(__dirname,'../../');
const b64=f=>fs.readFileSync(R+f).toString('base64');const ROOMS=process.argv[2]||'90+ venues in all';
const BG='#a62f6b',CR='#efe2c4',INK='#fff0d9',D="M540 176C598 300 784 412 784 590A244 244 0 0 1 296 590C296 412 482 300 540 176Z";
// stars, clear of the words (skip)
const rain=(W,H,skip)=>{let sd=11,o='';const rnd=()=>(sd=(sd*16807)%2147483647)/2147483647;for(let i=0;i<190;i++){const x=rnd()*W,y=rnd()*H,b=rnd(),c=i%5?'#fff':'#ffe2b0',L=i%8?0:10+b*14;if(skip(x,y))continue;
 o+=L?`<path d="M${x} ${y-L}Q${x} ${y} ${x+L} ${y}Q${x} ${y} ${x} ${y+L}Q${x} ${y} ${x-L} ${y}Q${x} ${y} ${x} ${y-L}Z" fill="${c}" opacity="${.6+b*.4}"/>`:`<circle cx="${x}" cy="${y}" r="${1.4+b*2.2}" fill="${c}" opacity="${.35+b*.6}"/>`}return o};
// night above, the last of the sunset along the hills; the same colors as losangelesArt in assets/live-drop.js
const sky=(w,h)=>`<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#321f5c"/><stop offset=".45" stop-color="#7a3585"/><stop offset=".78" stop-color="#d4568c"/><stop offset="1" stop-color="#ffab8f"/></linearGradient></defs><rect width="${w}" height="${h}" fill="url(#g)"/>`;
const towers=[[34,40],[28,62],[36,52],[24,96],[34,128],[22,84],[36,156],[8,176],[34,148],[28,104],[36,134],[24,78],[34,98],[30,60],[36,44]].reduce(([x,o],[w,h])=>[x+w,o+`<rect x="${x}" y="${640-h*.82}" width="${w+.6}" height="${h+70}" fill="#7a2860"/>`],[980,''])[1];
const hills=`<path d="M-300 720V600Q120 520 380 580T860 590T1300 560T1940 590V720Z" fill="#a8447a"/>${towers}<path d="M-300 720V650Q200 600 620 640T1260 636T1940 620V720Z" fill="#4a1d57"/>`;
const bridge=`<path d="M-300 720V696Q300 676 820 694T1940 684V720Z" fill="#1f1240"/>`;
const palm=(x,y,h,l,k)=>{const tx=x+l,ty=y-h;let o=`<path d="M${x} ${y}Q${x+l*.2} ${y-h*.55} ${tx} ${ty}" stroke="#1f1240" stroke-width="${9*k}" fill="none" stroke-linecap="round"/>`;for(let i=0;i<8;i++){const a=-Math.PI*(1.12-i*.177),L=(62-Math.abs(i-3.5)*2)*k,c=Math.cos(a),s=Math.sin(a),ex=tx+c*L,ey=ty+s*L*.62+20*k*Math.abs(c)+4*k,mx=tx+c*L*.55,my=ty+s*L*.95-8*k;o+=`<path d="M${tx} ${ty}Q${mx} ${my-6*k} ${ex} ${ey}Q${mx} ${my+13*k} ${tx} ${ty}Z" fill="#1f1240"/>`}return o};
const rocks=palm(1500,720,400,-26,1.7)+palm(1584,720,290,16,1.4)+palm(40,720,210,-10,1.2);
const edge=palm(1612,720,280,-20,1.3)+palm(40,720,210,-10,1.2);   // where the words run wider: one palm, at the edge
const band=hills+bridge+rocks;
const fonts=`<style>@font-face{font-family:A;src:url(data:font/ttf;base64,${b64('assets/AlfaSlabOne.ttf')})}@font-face{font-family:B;src:url(data:font/ttf;base64,${b64('assets/BarlowCondensed-SemiBold.ttf')})}body{margin:0;background:${BG}}</style>`;
const drop=(x,y,k)=>`<path d="${D}" transform="translate(${x-540*k} ${y-176*k}) scale(${k})" fill="none" stroke="none" stroke-width="22" stroke-linejoin="round"/><image href="data:image/png;base64,${b64('og/losangeles/drop.png')}" x="${x-246*k}" y="${y}" width="${492*k}" height="${658*k}"/>`;
const cover=`${fonts}<svg width="1640" height="720" style="display:block">${sky(1640,720)}${rain(1640,470,(x,y)=>(x>570&&x<1590&&y>105&&y<500)||(x>90&&x<570&&y>20))}${band}${drop(330,66,.85)}
<g fill="${INK}" font-family="B"><text x="600" y="216" font-family="A" font-size="58">Rain Or Shows Los Angeles</text><text x="600" y="304" font-size="58">Every night of live music, plus comedy</text><text x="600" y="378" font-size="42">Troubadour · The Wiltern · Hollywood Bowl · Zebulon</text><text x="600" y="434" font-size="42">Comedy Store · Lodge Room · ${ROOMS}</text></g></svg>`;
const mast=fs.readFileSync(R+'mast/losangeles.svg','utf8'),[mw,mh]=mast.match(/viewBox="0 0 ([\d.]+) ([\d.]+)"/).slice(1).map(Number);
// the header in layers, so og/newsletter/make_moving.js can move the sky between them
const parts={back:sky(1200,420),sky:`<g transform="translate(0 -26) scale(.7317)">${rain(1640,470,(x,y)=>x>140&&y>50&&x<1500)}</g>`,
 band:`<g transform="translate(46 -56) scale(.7317)">${hills}</g><g transform="translate(0 -107) scale(.7317)">${edge}</g><g transform="translate(0 -107) scale(.7317)">${bridge}</g>`,ring:'',
 words:`<text x="448" y="172" font-family="A" font-size="84" fill="${INK}">Rain Or Shows</text>${mast.replace(/<svg[^>]*>/,`<svg x="452" y="206" width="${mw*96/mh}" height="96" viewBox="0 0 ${mw} ${mh}">`)}`};
const header=`${fonts}<svg width="1200" height="420" style="display:block">${parts.back}${parts.sky}${parts.band}${drop(236,18,.56)}${parts.words}</svg>`;
module.exports={parts,fonts};
// the link preview (1200x630), in the cover's look
const link=`${fonts}<svg width="1200" height="630" style="display:block">${sky(1200,630)}${rain(1200,430,(x,y)=>(x>400&&y>90)||(x>30&&x<420&&y>30))}<g transform="translate(0 112) scale(.732)">${hills}</g><g transform="translate(0 112) scale(.732)">${bridge}${edge}</g>${drop(215,56,.66)}
<g fill="${INK}" font-family="B"><text x="425" y="158" font-family="A" font-size="76">Rain Or Shows</text>${mast.replace(/<svg[^>]*>/,`<svg x="428" y="184" width="${mw*92/mh}" height="92" viewBox="0 0 ${mw} ${mh}">`)}<text x="425" y="342" font-size="50">Live music and comedy, every night</text><text x="425" y="404" font-size="36">Troubadour · Hollywood Bowl · Comedy Store</text></g></svg>`;
// the same badge every city uses, a pink drop on LA's sunset
const badge=`${fonts}<svg width="1080" height="1080" style="display:block"><rect width="1080" height="1080" fill="#a62f6b"/><circle cx="540" cy="540" r="380" fill="#f4ead6"/><path d="${D}" transform="translate(${540-540*.525} ${358-176*.56}) scale(.525 .56)" fill="#a62f6b"/></svg>`;
if(require.main===module)(async()=>{const b=await chromium.launch();const go=async(h,w,hh,out)=>{const p=await b.newPage({viewport:{width:w,height:hh}});await p.setContent(h);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:R+out,type:'jpeg',quality:94});await p.close()};
 await go(cover,1640,720,'og/losangeles/facebook-cover.jpg');await go(header,1200,420,'og/newsletter/header-losangeles.jpg');await go(link,1200,630,'og/losangeles/og-losangeles.jpg');await go(badge,1080,1080,'og/losangeles/profile-picture.jpg');await b.close()})();
