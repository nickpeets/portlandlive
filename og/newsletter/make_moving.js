// The moving newsletter header (Nick, Jan 1 2027: "can this be motion in newsletter", "Do that on all newsletters").
// node og/newsletter/make_moving.js [city]  ->  og/newsletter/header-<city>.gif, a seamless 3.2 second loop. Needs ffmpeg and gifsicle.
// Rain falls and splashes off the drop in every city but Austin, which has a sunset with blinking stars; Portland's swifts circle, Seattle's gulls cross and its ferry bobs, Austin's bats fly out
// from under the bridge, the Bay Area's low fog drifts (the fog in its sky holds still: moving it made a 1.5 MB picture), Denver's hawks circle. Some email apps show only the first frame, so every frame is a complete picture.
// The still header-<city>.jpg stays: the website uses it. A new city: its header layers (parts) and a line in MOVE.
// Everything here must end where it began after T seconds: things step into the next one's place, or swing a whole number of times.
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');const {execFileSync:run}=require('child_process');
const R=path.join(__dirname,'../../');const H=require('./make_headers.js'),B=require('../bayarea/make_kit.js'),D=require('../denver/make_kit.js');
const T=3.2,FPS=12.5,W=+(process.env.GIF_W||1200),LOSSY=process.env.GIF_LOSSY||'10',COLORS=process.env.GIF_COLORS||'128';
const cities={bayarea:{code:'bay',parts:{...B.parts,back:B.parts.back+B.parts.sky},rain:'#fff3d6'},denver:{code:'den',parts:D.parts,rain:'#cfe6f5'}};
for(const c of H.C)cities[c.key]={code:{portland:'pdx',seattle:'sea',austin:'aus'}[c.key],parts:H.parts(c),rain:{portland:'#6f9482',seattle:'#7a5cc0',austin:'#8a5230'}[c.key]};

const inPage=()=>{   // runs in the browser, after assets/live-drop.js
 const TAU=Math.PI*2,sin=Math.sin,cos=Math.cos,T=3.2,L=window.LiveDrop,mix=(a,b,u)=>a+(b-a)*u;
 const pill=(g,x,y,w,h)=>{g.beginPath();g.roundRect(x,y,w,h,h/2);g.fill()};
 const cloud=(g,x,y,s)=>{pill(g,x,y,120*s,20*s);pill(g,x+22*s,y-15*s,66*s,26*s)};
 // clouds in a ring: each slides into the next one's place, taking its height and size, so the loop has no jump
 const fog=(g,u,x0,step,list)=>list.forEach((c,i)=>{const n=list[(i+1)%list.length];cloud(g,x0+step*(i+u),mix(c[0],n[0],u),mix(c[1],n[1],u))});
 const water=(g,u,c,list)=>{g.fillStyle=c;list.forEach((l,i)=>{const w=l[2]*(.84+.16*sin(TAU*u+i*1.9));pill(g,l[0]+sin(TAU*u+i*1.7)*12+(l[2]-w)/2,l[1],w,6)})};
 const bat=(g,x,y,s,a,f)=>{const t=-12*f,m=1-.12*Math.abs(f);g.save();g.translate(x,y);g.rotate(a);g.scale(s,s);g.beginPath();g.moveTo(0,-5);g.lineTo(3,-10);g.lineTo(5,-4);
  for(const k of [1,-1]){if(k<0){g.lineTo(0,13);g.lineTo(0,-5);g.lineTo(-3,-10);g.lineTo(-5,-4)}g.quadraticCurveTo(k*14,t*.7-6,k*34*m,t);g.quadraticCurveTo(k*26*m,t*.6+4,k*27*m,t*.5+11);g.quadraticCurveTo(k*19,1+t*.3,k*14,6);g.quadraticCurveTo(k*9,2,0,13)}
  g.closePath();g.fill();g.restore()};
 const bird=(g,x,y,s,a,f)=>{const t=-9*f;g.save();g.translate(x,y);g.rotate(a);g.scale(s,s);g.beginPath();g.moveTo(-24,t);g.quadraticCurveTo(-10,t*.5-8,0,0);g.quadraticCurveTo(10,t*.5-8,24,t);g.quadraticCurveTo(10,t*.4-1,0,7);g.quadraticCurveTo(-10,t*.4-1,-24,t);g.fill();g.restore()};
 const C=L.CITY;
 C.pdx.draw=(g,t,P)=>{const u=t/T;P(0);g.fillStyle='#f8e3c0';g.globalAlpha=.8;fog(g,u,180,150,[[470,.7],[424,.5],[512,.6],[446,.45]]);g.globalAlpha=1;P(1);P(2);water(g,u,'#a9c2ad',[[500,728,84],[340,744,60],[664,748,70],[430,776,50],[560,782,90]])};
 C.pdx.fly=(g,t)=>{const u=t/T;for(let k=0;k<4;k++)for(let i=0;i<5;i++){const a=(i+u)*TAU/5+k*.8,r=60+k*26,near=.5+.5*sin(a);g.globalAlpha=.62+.38*near;bird(g,556+cos(a)*r,470-k*44+sin(a)*r*.3,.42+.34*near,-sin(a)*.5+.1,.3+.7*sin(TAU*u*(5+k%2)+i*3+k))}g.globalAlpha=1};
 C.pdx.out=null;
 C.sea.draw=(g,t,P)=>{const u=t/T;P(0);g.fillStyle='#fff';g.globalAlpha=.75;fog(g,u,180,150,[[440,.7],[400,.5],[480,.6],[420,.45]]);g.globalAlpha=1;P(1);g.fillStyle='#2a1a57';
  const G=[[392,.8],[452,.95],[420,.7],[486,.85],[404,.9]];G.forEach((c,i)=>{const n=G[(i+1)%5];bird(g,250+124*(i+u),mix(c[0],n[0],u)+sin(TAU*u+i*2)*7,mix(c[1],n[1],u),sin(TAU*u+i*2)*.14,.35+.6*sin(TAU*u*3+i*TAU/5*0+i))});
  water(g,u,'#b9a5e0',[[340,684,60],[680,686,60]]);const x=sin(TAU*u)*5;g.save();g.translate(540+x,728+sin(TAU*u*2)*2.6);g.rotate(sin(TAU*u+1)*.012);g.translate(-540,-728);P(2);g.restore();
  water(g,u,'#b9a5e0',[[392,741,296],[400,758,50],[640,762,60],[470,790,120]])};
 const path=(k,v)=>{const arch=[402,544,686,544][k],way=k%2?1:-1,e=Math.min(1,v*1.6);return[arch+(540-arch)*e*.75+sin(v*5.2+k*1.7)*78*v+way*(v>.55?(v-.55)**2*950:0),684-560*Math.pow(v,.92)+sin(v*11+k*2)*9]};
 C.aus.draw=(g,t,P)=>{P(0);P(1);water(g,t/T,'#a9cfd2',[[500,738,84],[346,746,60],[660,752,70],[430,782,50],[560,790,90]])};
 C.aus.out='#3b1a05';C.aus.fly=(g,t)=>{const u=t/T;for(let k=0;k<4;k++)for(let i=0;i<4;i++){const v=(i+u)/4*.999+0,w=(v+k*.0625)%1,p=path(k,w),q=path(k,Math.min(1,w+.012)),s=(.28+Math.min(1,w*1.7))*(.75+k*.1);g.globalAlpha=Math.min(1,w*14,(1-w)*7);bat(g,p[0],p[1],s,Math.max(-.6,Math.min(.6,(q[0]-p[0])*.05)),sin(TAU*u*(6+k%2)+k*2+i*0))}g.globalAlpha=1};
 C.bay.draw=(g,t,P)=>{const u=t/T;P(0);P(1);g.fillStyle='#fff6e2';g.globalAlpha=.7;fog(g,u,90,190,[[604,1.5],[566,1],[596,1.2],[572,.9]]);g.globalAlpha=1;P(2);g.fillStyle='#fff6e2';g.globalAlpha=.92;fog(g,u,90,170,[[684,1.7],[692,1.3],[680,1.5],[690,1.2],[686,1.4]]);g.globalAlpha=1;
  water(g,u,'#7fb0d3',[[500,744,84],[346,752,60],[660,756,70],[430,786,50],[560,796,90]])};
 C.den.draw=(g,t,P)=>{const u=t/T;P(0);g.fillStyle='#fff6e6';g.globalAlpha=.8;fog(g,u,180,150,[[470,.7],[424,.5],[512,.6],[446,.45]]);g.globalAlpha=1;P(1);g.fillStyle='#4a2018';
  for(let i=0;i<2;i++){const a=TAU*u+i*2.6;bird(g,520+i*54+cos(a)*74,330+i*40+sin(a)*20,1.1-i*.28,-sin(a)*.3,.25+.2*sin(TAU*u*2+i))}P(2)};
 const FLOCK=[[560,96,.8],[650,150,.6],[720,82,1.1],[840,128,.8],[930,70,.7],[1040,120,1.2],[1160,78,.8],[1250,140,.7],[1350,88,1.1],[1470,130,.8],[1560,78,.6],[1590,190,.9],[90,120,.7],[60,250,.9]];
 window.frame=async(cv,city,t,rain,w,imgs)=>{const g=cv.getContext('2d'),u=t/T;L.CITY[city].rain=rain;const A=L.art(city,2);await A.wait;
  const o={cx:236/1200,cy:(18+(505-176)*.56)/420,h:658*.56/420,clear:1,loop:T};   // the drop sits where the still header has it
  const layer=(rn)=>{const k=document.createElement('canvas');k.width=w;k.height=w*.35;const q=k.getContext('2d');q.scale(w/400,w/400);L.paint(q,city,400,140,{...o,rain:rn},t,2,A);return k};
  const im=i=>i&&g.drawImage(i,0,0,w,w*.35),big=f=>{g.save();g.scale(w/1200,w/1200);f();g.restore()};
  im(imgs.back);if(city==='bay');else if(city!=='aus')g.drawImage(layer(1.8),0,0);
  else big(()=>{window.STARS.forEach(s=>{const b=(.5+.5*sin(TAU*u*s.k+s.p))**2,a=s.a*(.2+.8*b);g.globalAlpha=a;g.fillStyle=s.warm?'#ffe2b0':'#fff';g.beginPath();g.arc(s.x,s.y,s.r,0,TAU);g.fill();
   if(s.big){const l=5+(3+s.r*3)*b,x=s.x,y=s.y;g.beginPath();g.moveTo(x,y-l);g.quadraticCurveTo(x,y,x+l,y);g.quadraticCurveTo(x,y,x,y+l);g.quadraticCurveTo(x,y,x-l,y);g.quadraticCurveTo(x,y,x,y-l);g.fill()}});g.globalAlpha=1});
  if(city==='aus')big(()=>{g.translate(0,-26);g.scale(.7317,.7317);g.fillStyle='#3b1a05';FLOCK.forEach((b,i)=>bat(g,b[0]+sin(TAU*u+i*1.3)*16,b[1]+sin(TAU*u*2+i)*6,b[2],cos(TAU*u+i*1.3)*.15,sin(TAU*u*(5+i%3)+i*2)))});
  im(imgs.band);if(city==='bay')big(()=>{g.translate(372,24);g.scale(.55,.55);g.fillStyle='#dbe6ee';g.globalAlpha=.9;fog(g,u,-860,290,[[676,1.7],[690,1.2],[668,1.9],[682,1.5],[676,1.3],[688,1.7],[670,1.4],[684,1.8],[678,1.2]]);g.globalAlpha=1});
  im(imgs.ring);g.drawImage(layer(0),0,0);im(imgs.words)};
};

(async()=>{const b=await chromium.launch();
 for(const key of Object.keys(cities)){if(process.argv[2]&&process.argv[2]!==key)continue;const c=cities[key],tmp=fs.mkdtempSync('/tmp/hdr-');
  const p=await b.newPage({viewport:{width:1200,height:420}});const pic={};
  for(const k of ['back','band','ring','words']){await p.setContent(`${H.FONT}<svg width="1200" height="420" style="display:block">${c.parts[k]}</svg>`);await p.evaluate(()=>document.fonts.ready);pic[k]='data:image/png;base64,'+(await p.screenshot({omitBackground:true})).toString('base64')}
  await p.setContent('<body></body>');await p.addScriptTag({content:fs.readFileSync(R+'assets/live-drop.js','utf8')});await p.evaluate(inPage);await p.evaluate(s=>{window.STARS=s},H.STARS);
  await p.evaluate(async([pic,w])=>{window.I={};for(const k in pic){const i=new Image();i.src=pic[k];await i.decode();I[k]=i}window.cv=document.createElement('canvas');cv.width=w;cv.height=w*.35},[pic,W]);
  for(let f=0;f<Math.round(T*FPS);f++){const d=await p.evaluate(async([city,t,rain,w])=>{await frame(cv,city,t,rain,w,I);return cv.toDataURL()},[c.code,f/FPS,c.rain,W]);fs.writeFileSync(`${tmp}/${String(f).padStart(3,'0')}.png`,Buffer.from(d.split(',')[1],'base64'))}
  await p.close();const out=`${__dirname}/header-${key}.gif`;
  run('ffmpeg',['-y','-loglevel','error','-framerate',''+FPS,'-i',`${tmp}/%03d.png`,'-vf',`split[a][b];[a]palettegen=max_colors=${COLORS}:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle`,'-loop','0',`${tmp}/a.gif`]);
  run('gifsicle',['-O3',`--lossy=${LOSSY}`,'--loopcount=forever',`${tmp}/a.gif`,'-o',out]);console.log(key,Math.round(fs.statSync(out).size/1024)+' KB',tmp)}
 await b.close()})();
