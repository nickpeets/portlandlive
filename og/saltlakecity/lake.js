// Salt Lake City's lake at dusk for still pictures: ripples of light and a few gulls, as in assets/page-gulls.js.
// (w, h, how many ripples, seed, gulls as [x, y, size, tilt], boxes kept clear for words as [x1, y1, x2, y2]) -> SVG
module.exports=(w,h,n,seed,gulls=[],clear=[])=>{let s=seed;const R=()=>(s=s*16807%2147483647)/2147483647;let o='';
 for(let i=0;i<n;i++){const d=Math.pow(R(),.8),l=(18+70*d)*(.5+R()),b=R(),x=R()*w,y=h*(.14+.86*d);if(clear.some(c=>x+l/2>c[0]&&x-l/2<c[2]&&y>c[1]&&y<c[3]))continue;o+=`<ellipse cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" rx="${(l/2).toFixed(1)}" ry="${(.9+1.7*d).toFixed(1)}" fill="${i%6?'#d9eef2':'#ffc9b0'}" opacity="${((.07+.3*b*b)*(.45+.55*d)).toFixed(2)}"/>`}
 for(const [x,y,k,a] of gulls)o+=`<path transform="translate(${x} ${y}) rotate(${a||0}) scale(${k})" d="M-31 -4Q-17 -16 -5 -1Q0 -4 5 -1Q17 -16 31 -4Q17 -10 6 4Q0 8 -6 4Q-17 -10 -31 -4Z" fill="#f4f8f8" opacity=".85"/>`;
 return o};
