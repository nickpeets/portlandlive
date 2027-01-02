// The Bay Area's fog for every still picture, in place of rain (Nick's pick, Jan 1 2027): the same soft banks as assets/page-fog.js, held still.
// Returns an SVG <image> that covers w x h. clear: [x0,y0,x1,y1] boxes (the words) where it thins out; a fifth number is how much is left there (.45). a: how thick (1 = as on the site).
const zlib=require('zlib');
const smooth=u=>u*u*(3-2*u),BANKS=[[7,-.12,.62,.3,60],[1234,.16,.6,.3,210],[7,.46,.62,.34,330],[1234,.66,.5,.3,90]];
const noise=seed=>{let r=seed;const rnd=()=>(r=r*16807%2147483647)/2147483647,N=[];for(let o=0;o<5;o++)N.push(Array.from({length:(4<<o)*((3<<o)+2)},rnd));
 return(x,y)=>{let s=0,a=.5;for(let o=0;o<5;o++){const m=4<<o,fx=(x%1)*m,fy=y*(3<<o),i=fx|0,k=(fy|0)*m,u=smooth(fx-i),v=smooth(fy-(fy|0)),j=(i+1)%m,p=N[o];
  s+=a*((p[k+i]*(1-u)+p[k+j]*u)*(1-v)+(p[k+m+i]*(1-u)+p[k+m+j]*u)*v);a*=.5}return s}};
const crc=b=>{let c=~0;for(const x of b){c^=x;for(let k=0;k<8;k++)c=c&1?c>>>1^0xedb88320:c>>>1}return~c>>>0};
const chunk=(t,d)=>{const b=Buffer.concat([Buffer.from(t),d]),l=Buffer.alloc(4),c=Buffer.alloc(4);l.writeUInt32BE(d.length);c.writeUInt32BE(crc(b));return Buffer.concat([l,b,c])};
module.exports=(w,h,clear=[],a=1.25)=>{const S=5,W=Math.ceil(w/S),H=Math.ceil(h/S),raw=Buffer.alloc(H*(W*4+1)),F={7:noise(7),1234:noise(1234)},soft=Math.min(w,h)*.1;
 for(let y=0;y<H;y++)for(let x=0;x<W;x++){let see=1;
  for(const[sd,top,tall,al,shift]of BANKS){const t=(y/H-top)/tall;if(t<=0||t>=1)continue;const bw=Math.max(tall*h*3.2,w*.9),e=Math.sin(Math.PI*t),d=Math.max(0,Math.min(1,(F[sd]((x*S+shift*w/400)/bw,t)+.22*e-.5)/.36));see*=1-al*a*smooth(d)*Math.min(1,e*1.6)}
  let out=1-see;for(const c of clear){const dx=Math.max(c[0]-x*S,0,x*S-c[2]),dy=Math.max(c[1]-y*S,0,y*S-c[3]),q=Math.min(1,Math.hypot(dx,dy)/soft);out*=(k=>k+(1-k)*smooth(q))(c[4]??.45)}
  raw.set([216,226,236,Math.round(255*out)],y*(W*4+1)+1+x*4)}
 const head=Buffer.alloc(13);head.writeUInt32BE(W);head.writeUInt32BE(H,4);head.set([8,6,0,0,0],8);
 const png=Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),chunk('IHDR',head),chunk('IDAT',zlib.deflateSync(raw)),chunk('IEND',Buffer.alloc(0))]);
 return `<image href="data:image/png;base64,${png.toString('base64')}" width="${w}" height="${h}" preserveAspectRatio="none"/>`};
