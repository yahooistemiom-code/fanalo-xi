// Fanalo FC card engine. One spec in, one HTML page out. Every template is built from the same parts:
//   scene (photo) -> behind (crest | number | circle) -> man (cut-out, same place as the photo) -> shade -> words
// Canvas 1080x1350, drawn at 2x. No network. Rules live here once, not in each template.
import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const DIR = path.dirname(fileURLToPath(import.meta.url)), url = p => pathToFileURL(path.isAbsolute(p) ? p : path.join(DIR, p)).href;
export const C = { lav: '#B3A1F2', dark: '9,10,20', red: '#FF4B4B', green: '#2ED47A', white: '#fff', grey: '#DEDDE8' };
// layout warnings found while building; page() writes them into <title>, kapi.sh prints them
export const warn = [];
export const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
// **words** in a line become the accent colour
const rich = (s, col = 'var(--acc)') => esc(s).replace(/\*\*(.+?)\*\*/g, `<b style="color:${col}">$1</b>`);

// where the photo goes so that the face lands at cx / headTop with the wanted width
export function place(f, { cx = 540, top = 150, face = 250 }) {
  const k = face / f.yuz[2], hx = f.kafa_x ?? f.yuz[0] + f.yuz[2] / 2, ht = f.kafa_ust ?? f.yuz[1] - f.yuz[3] * .35;
  return { k, w: f.w * k, h: f.h * k, l: cx - hx * k, t: top - ht * k };
}
const img = (src, p, st = '', cls = '') => `<img class="${cls}" src="${url(src)}" style="left:${p.l.toFixed(1)}px;top:${p.t.toFixed(1)}px;width:${p.w.toFixed(1)}px;${st}">`;
const ease = t => t * t * t * (t * (6 * t - 15) + 10);
export function shade(from, to, max = .97, dir = 'bottom') {
  const s = []; for (let i = 0; i <= 20; i++) s.push(`rgba(${C.dark},${(ease(i / 20) * max).toFixed(3)}) ${(from + (to - from) * i / 20).toFixed(0)}px`);
  return `linear-gradient(to ${dir},${s.join(',')})`;
}
// the cut-out man, on the same place as his photo
export const man = (f, p, st = '') => {
  const end = p.t + p.h, m = end < 1350 ? `-webkit-mask-image:linear-gradient(to bottom,#000 ${p.h - 170}px,transparent ${p.h - 6}px);` : '';
  return img(f.kesik, p, st + m, 'adam');
};
export const crest = (src, { cx, cy, w }) => `<img data-arma="1" src="${url(src)}" style="left:${cx - w / 2}px;top:${cy}px;width:${w}px;transform:translateY(-50%)">`;
// circle behind the main man; the head of the person inside comes out over the ring
export function circle(f, { cx, cy, r, face = .62, up = .30, bg = null, ring = 9 }) {
  // the man must fill the ring down to its bottom: move closer (at most 1.5 times) until his photo reaches it; the drawn card is measured once more (data-yuv)
  const D = 2 * r, ht = f.kafa_ust ?? f.yuz[1] - f.yuz[3] * .35, hx = f.kafa_x ?? f.yuz[0] + f.yuz[2] / 2, az = Math.max((2 + up) * r * 1.01 / (f.h - ht), bg ? 0 : Math.max(r / hx, r / (f.w - hx))), k0 = face * r / f.yuz[2], p = place(f, { cx: r, top: -up * r, face: f.yuz[2] * Math.max(k0, Math.min(az, k0 * 1.5)) });
  if (az > k0 * 1.5) warn.push('YUVARLAK BOS x' + (az / k0).toFixed(2));
  const inner = bg ? `<div class="full" style="background:${bg}"></div>` : `<img src="${url(f.dosya)}" style="left:${p.l}px;top:${p.t}px;width:${p.w}px;">`;
  return `<div data-yuv="${f.kesik && bg ? 1 : ''}" data-yuz="${[p.l + f.yuz[0] * p.k, p.t + f.yuz[1] * p.k, f.yuz[2] * p.k, f.yuz[3] * p.k].map(Math.round)}" style="position:absolute;left:${cx - r}px;top:${cy - r}px;width:${D}px;height:${D}px">
   <div class="full" style="border-radius:50%;overflow:hidden;background:#15131f">${inner}${f.kesik ? img(f.kesik, p) : ''}</div>
   <div class="full halka" data-kalin="${ring}" style="border-radius:50%;box-shadow:inset 0 0 0 ${ring}px #fff"></div>
   ${f.kesik ? `<div style="position:absolute;left:0;top:${-r}px;width:${D}px;height:${2 * r}px;overflow:hidden;-webkit-mask-image:linear-gradient(to bottom,#000 ${2 * r - 60}px,transparent ${2 * r - 6}px)"><div style="position:absolute;left:0;top:${r}px;width:${D}px;height:${D}px">${img(f.kesik, p)}</div></div>` : ''}</div>`;
}
// a block of lines, each fitted to `width` (all the same size, or each its own size with each:true)
export const words = (lines, { x = 64, y, width = 952, max = 200, min = 40, lh = .92, each = false, align = 'left', font = 'head', color = '#fff', acc = C.lav, bottom = false, track = -.035, gap = 0, cls = '' }) =>
  `<div class="fit ${font} ${cls}" data-w="${width}" data-max="${max}" data-min="${min}" data-each="${each ? 1 : ''}" style="--acc:${acc};left:${align === 'center' ? 540 - width / 2 : x}px;${bottom ? `bottom:${1350 - y}px` : `top:${y}px`};width:${width}px;text-align:${align};line-height:${lh};color:${color};letter-spacing:${track}em;--gap:${gap}px">${lines.map(l => `<div class="l"><span>${rich(l)}</span></div>`).join('')}</div>`;
export const small = (html, { x = 64, y, size = 32, align = 'left', width = 952, color = C.grey }) => `<div class="small" style="left:${align === 'center' ? 540 - width / 2 : x}px;top:${y}px;width:${width}px;text-align:${align};font-size:${size}px;color:${color}">${html}</div>`;
export const byline = (name, topic, o) => small(`<b>${esc(name)}</b>${topic ? `<i></i>${esc(topic)}` : ''}`, o);
// words that belong together: a column that grows upward from the bottom edge; the dark shade follows its height
export const stack = (parts, { align = 'left', bottom = 76, gap = 26, x = 64, width = 952 } = {}) => `<div class="stack ${align}" style="left:${x}px;width:${width}px;bottom:${bottom}px;gap:${gap}px">${parts.filter(Boolean).join('')}</div>`;
// capitals with an accent need air above them
const airy = (ls, lh) => ls.slice(1).some(l => /[ÁÀÂÃÄÅÉÈÊËÍÌÎÏİÓÒÔÕÖØÚÙÛÜŠČŽÇĞŞ]/i.test(l.normalize('NFC'))) ? Math.max(lh, 1.04) : lh;
export const lines = (ls, { width = 952, max = 200, min = 40, lh = .93, each = false, font = 'head', color = '#fff', acc = C.lav, track = -.03, st = '' } = {}) => `<div class="fit in ${font}" data-w="${width}" data-max="${max}" data-min="${min}" data-each="${each ? 1 : ''}" style="--acc:${acc};width:${width}px;line-height:${airy(ls, lh)};color:${color};letter-spacing:${track}em;${st}">${ls.map(l => `<div class="l"><span>${rich(l)}</span></div>`).join('')}</div>`;
export const by = (name, topic, { size = 36, two = false } = {}) => `<div class="by${two ? ' two' : ''}" style="font-size:${size}px"><b>${esc(name)}</b>${topic ? (two ? '' : '<i></i>') + `<span>${esc(topic)}</span>` : ''}</div>`;
export const badge = `<div class="badge"><i></i><svg width="74" height="46" viewBox="0 0 74 46"><rect width="74" height="46" rx="10" fill="${C.lav}"/><path d="M20 31V22q0-8 8-9v5q-3 1-3 4h4v9zM39 31V22q0-8 8-9v5q-3 1-3 4h4v9z" fill="#0A0A14" transform="translate(3 1)"/></svg><i></i></div>`;
export const quote = (ls, name, topic, { bottom = 64 } = {}) => {
  const cap = { 1: 100, 2: 84, 3: 68 }[ls.length] || 60;       // three lines = the posted Klopp card (24 Dec); 2 and 1 a step bigger
  return stack([`<div class="chip"><i></i><b>“ ”</b><i></i></div>`, `<div class="qt">${lines(ls, { max: cap, lh: 1.06, track: -.013 })}</div>`, `<div class="who"><b>${esc(name)}</b>${topic ? `<span>${esc(topic)}</span>` : ''}</div>`], { align: 'center', gap: 0, bottom });
};
// first number = how bright the ground behind words may stay (0..1), second = how far above the words the shade starts
export const autoShade = (max = .14, from = 240) => `<div class="full" data-shade="${max},${from}"></div>`;
// real, sharp photo as the ground; it must cover the card, so the place is corrected when an edge would show
export function cover(f, o) { const W0 = o.W || 1080; if (f.w * o.face / f.yuz[2] < W0) o = { ...o, face: W0 / f.w * f.yuz[2] }; const p = place(f, o), fix = []; if (p.t > 0) { fix.push('t'); p.t = 0; } if (p.l > 0) { fix.push('l'); p.l = 0; } const W = o.W || 1080; if (p.l + p.w < W) { fix.push('r'); p.l = W - p.w; } if (p.w < W) fix.push('SMALL'); p.fix = fix.join(''); return p; }
// the real, sharp photo as the ground. Nothing is blurred. A gap above it is filled with its own stands, mirrored; below it the card is simply dark.
export const photo = (f, p, { dim = 1, sat = 1.08, con = 1.04, tint = null, tintK = .8 } = {}) => {
  const fl = `filter:brightness(${dim}) saturate(${sat}) contrast(${con});`, end = p.t + p.h;
  if (p.k > (p.enk ?? 1.62)) warn.push('KUCUK FOTO x' + p.k.toFixed(2)); const chin = p.t + (f.yuz[1] + f.yuz[3]) * p.k;
  return `<div class="full" data-end="${Math.round(end)}" data-chin="${Math.round(chin)}">${p.t > 0 ? img(f.zemin || f.dosya, { ...p, t: p.t - p.h + 1 }, fl + `height:${p.h.toFixed(1)}px;transform:scaleY(-1);`).replace('<img ', `<img data-tavan="${Math.round(p.t)}" data-boy="${Math.round(p.h)}" `) : ''}${img(f.dosya, p, fl)}</div>${tint ? `<div class="full" style="background:${tint};mix-blend-mode:color;opacity:${tintK}"></div>` : ''}`; };
// giant number that runs behind the man and goes on as a thin line over him, so no digit is ever lost
export const through = (txt, middle, o) => words([txt], o) + middle + words([txt], { ...o, cls: 'line' });
export const logo = (dark = false) => process.env.LOGOSUZ ? '' : `<img class="logo" data-koyu="${url('fanalo-siyah.png')}" src="${url(dark ? 'fanalo-siyah.png' : 'fanalo-beyaz.png')}">`;
export const top = `<div class="full" style="background:linear-gradient(to bottom,rgba(${C.dark},.45),rgba(${C.dark},0) 250px)"></div>`;
export const over = g => `<div class="full" style="background:${g}"></div>`;
export const grain = `<div class="full" style="opacity:.09;mix-blend-mode:overlay;background-image:url('data:image/svg+xml;utf8,<svg xmlns=%22http://www.w3.org/2000/svg%22 width=%22300%22 height=%22300%22><filter id=%22n%22><feTurbulence type=%22fractalNoise%22 baseFrequency=%22.9%22 numOctaves=%222%22/><feColorMatrix type=%22saturate%22 values=%220%22/></filter><rect width=%22300%22 height=%22300%22 filter=%22url(%23n)%22/></svg>')"></div>`;
export const page = body => `<!doctype html><meta charset="utf-8"><title>CALISMADI ${warn.splice(0).join(' | ')}</title><style>
@font-face{font-family:IT;src:url(${url('font/InterTight-wght.ttf')});font-weight:100 900}
@font-face{font-family:AR;src:url(${url('font/Archivo-wdth-wght.ttf')});font-weight:100 900;font-stretch:62% 125%}
@font-face{font-family:UB;src:url(${url('font/Unbounded-wght.ttf')});font-weight:200 900}
*{margin:0;box-sizing:border-box}body{width:1080px;height:1350px;overflow:hidden;position:relative;background:rgb(${C.dark});color:#fff;font-family:IT;-webkit-font-smoothing:antialiased}
.full{position:absolute;inset:0;overflow:hidden}img{position:absolute;max-width:none}
.fit{position:absolute;white-space:nowrap;text-transform:uppercase}.fit .l+.l{margin-top:var(--gap)}.fit b{font-weight:inherit}.fit{word-spacing:.07em}.fit.in{position:relative}
.stack{position:absolute;display:flex;flex-direction:column}.stack.center{align-items:center;text-align:center}.badge{display:flex;align-items:center;gap:0;width:640px}.badge i{flex:1;height:3px;background:${C.lav}}.badge svg{display:block}

.chip{display:flex;align-items:center;width:620px}.chip i{flex:1;height:2px;background:${C.lav}}.chip b{font:900 26px/1 UB;color:#0A0A14;background:${C.lav};border-radius:8px;padding:13px 16px 3px;height:42px}
.qt{margin:29px 0 40px}.qt .head{font-weight:800}
.who{text-align:center;white-space:nowrap}.who b{display:block;font:900 28px/1.2 UB;color:${C.lav};text-transform:uppercase;letter-spacing:.02em}.who span{display:block;font-weight:800;font-size:20px;letter-spacing:.26em;margin:8px -.26em 0 0;text-transform:uppercase;color:#fff}
.by{white-space:nowrap;font-weight:600;color:${C.grey};letter-spacing:.005em}.by b{color:#fff;font-weight:900;letter-spacing:-.005em}.by i{display:inline-block;width:3px;height:.78em;background:${C.lav};margin:0 .5em -.05em}.by.two b{display:block;font-size:1.28em;line-height:1.15}
.head{font-family:IT;font-weight:900}.num{font-family:AR;font-weight:900;font-stretch:78%}.cond{font-family:AR;font-weight:900;font-stretch:66%}.wide{font-family:UB;font-weight:900}
.fit.line{-webkit-text-fill-color:transparent;-webkit-text-stroke:7px currentColor;paint-order:stroke}
.small{position:absolute;font-weight:600;letter-spacing:.005em;white-space:nowrap}.small b{color:#fff;font-weight:800}.small i{display:inline-block;width:2px;height:.8em;background:#ffffff66;margin:0 .55em -.06em}
.logo{left:60px;top:58px;width:84px}</style><body>${body}<script>
let logoYeni=null;const YUK=()=>document.fonts.ready.then(async()=>{for(const e of document.querySelectorAll('[data-arma]')){const r=e.getBoundingClientRect(),H=r.width*1.02;if(r.height>H){const c=r.left+r.width/2,w=r.width*H/r.height;e.style.width=w+'px';e.style.left=(c-w/2)+'px'}}
 for(const e of document.querySelectorAll('.fit')){const W=+e.dataset.w,X=+e.dataset.max,N=+e.dataset.min,S=[...e.querySelectorAll('.l span')];
 const w=S.map(s=>{e.style.fontSize='100px';s.parentNode.style.fontSize='';return s.getBoundingClientRect().width});
 if(e.dataset.each)S.forEach((s,i)=>s.parentNode.style.fontSize=Math.max(N,Math.min(X,W/w[i]*100))+'px');else e.style.fontSize=Math.max(N,Math.min(X,W/Math.max(...w)*100))+'px';
 for(const s of S)if(s.getBoundingClientRect().width>W+2)document.title+=' | TASTI '+s.textContent}
 for(const e of document.querySelectorAll('.by')){const w=e.scrollWidth,W=e.parentNode.clientWidth;if(w>W){const z=parseFloat(getComputedStyle(e).fontSize)*W/w;e.style.fontSize=z+'px';if(z<30)document.title+=' | TASTI '+e.textContent}}
 const st=document.querySelector('.stack');for(let n=0;n<12&&st.getBoundingClientRect().top<836;n++)for(const e of st.querySelectorAll('.fit'))for(const z of e.dataset.each?e.querySelectorAll('.l'):[e])z.style.fontSize=parseFloat(getComputedStyle(z).fontSize)*.94+'px';
 const y=st.getBoundingClientRect().top,E=Math.min(1350,...[...document.querySelectorAll('[data-end]')].map(e=>+e.dataset.end));
 const YZ=[...document.querySelectorAll('[data-yuzler]')].flatMap(m=>m.dataset.yuzler.split(';').filter(Boolean).map(q=>q.split(',').map(Number))),deger=(q,r)=>q[0]+q[2]>r[0]-6&&q[0]<r[0]+r[2]+6&&q[1]+q[3]>r[1]-10&&q[1]<r[1]+r[3];
 // the table piece: right or left, where it hides less of the people (never a face). Right wins unless left is clearly better
 for(const e of document.querySelectorAll('[data-tablo]')){const h=e.getBoundingClientRect().height,w=e.offsetWidth,T=y-h-30,sag=[1024-w,T,w,h],sol=[56,T,w,h],yuz=r=>YZ.some(q=>deger(q,r)),govde=r=>YZ.reduce((n,[a,b,k,H])=>n+Math.max(0,Math.min(a+1.7*k,r[0]+r[2])-Math.max(a-.7*k,r[0]))*Math.max(0,r[1]+r[3]-Math.max(r[1],b+H)),0);
  const solda=!yuz(sol)&&(yuz(sag)||govde(sol)<.6*govde(sag)),r=solda?sol:sag;e.style.top=T+'px';e.style.right='auto';e.style.left=r[0]+'px';document.body.dataset.tabloYer=(solda?'sol ':'sag ')+Math.round(govde(sag)/1e3)+' '+Math.round(govde(sol)/1e3);if(yuz(r))document.title+=' | TABLO YUZDE';
  for(const s of e.querySelectorAll('[data-sig]'))if(s.getBoundingClientRect().right>s.nextElementSibling.getBoundingClientRect().left+2)document.title+=' | TASTI '+s.textContent}
 // the club's crest on a card about the past: under our logo, else top right, never on a face or on something bright and busy (the cup); no good place = no crest
 for(const e of document.querySelectorAll('[data-armaust]')){const g=document.querySelector('[data-end] img:not([data-tavan])'),c=document.createElement('canvas');c.width=432;c.height=540;const x=c.getContext('2d',{willReadFrequently:true}),G=parseFloat(g.style.width)/2.5;x.drawImage(g,parseFloat(g.style.left)/2.5,parseFloat(g.style.top)/2.5,G,G*g.naturalHeight/g.naturalWidth);const D=x.getImageData(0,0,432,540).data,L=(X,Y)=>{const i=(Y*432+X)*4;return .3*D[i]+.59*D[i+1]+.11*D[i+2]},not=[];let sec=null;
  const duz=new Image();await new Promise(r=>{duz.onload=duz.onerror=r;duz.src=e.dataset.duz});const k=Math.min(150/e.naturalWidth,206/e.naturalHeight),w=Math.round(e.naturalWidth*k),h=Math.round(e.naturalHeight*k);
  for(const [ad,X,Y] of [['sol',60,182],['sag',1020-w,58]]){if(sec)break;if(YZ.some(q=>deger([q[0]-.2*q[2],q[1]-.5*q[3],1.4*q[2],1.5*q[3]],[X,Y,w,h]))){not.push(ad+' yuz');continue}
   const a=X/2.5|0,b=Y/2.5|0,W=w/2.5|0,H=h/2.5|0;let kenar=0,n=0,parlak=0;for(let j=b;j<b+H;j++)for(let i=a;i<a+W;i++){n++;if(Math.abs(L(i+1,j)-L(i-1,j))+Math.abs(L(i,j+1)-L(i,j-1))>60)kenar++;if(L(i,j)>150)parlak++}kenar/=n;parlak/=n;
   for(const m of [e,duz]){if(!m.naturalWidth)continue;const z=document.createElement('canvas');z.width=W;z.height=H;const q=z.getContext('2d');q.drawImage(m,0,0,W,H);const A=q.getImageData(0,0,W,H).data;let t=0,far=0;for(let j=0;j<H;j++)for(let i=0;i<W;i++){const u=(j*W+i)*4,v=((b+j)*432+a+i)*4;if(A[u+3]<200)continue;t++;if(Math.hypot(A[u]-D[v],A[u+1]-D[v+1],A[u+2]-D[v+2])>110)far++}far/=t;not.push(ad+(m===e?'':' duz')+' g'+far.toFixed(2)+' k'+kenar.toFixed(2)+' p'+parlak.toFixed(2));if(far>=.8&&(kenar<=.3&&parlak<=.12||kenar<=.05)){sec=[m,X,Y];break}}}
  document.body.dataset.armaust=not.join(', ');if(sec){if(sec[0]!==e)e.replaceWith(duz);sec[0].style.cssText='position:absolute;left:'+sec[1]+'px;top:'+sec[2]+'px;width:'+w+'px;height:'+h+'px'}else e.remove()}
 // shade: only as dark as THIS photo needs behind the words. measured on the photo itself (bright shirt more, dark shirt hardly any), so the shirt stays visible
 for(const d of document.querySelectorAll('[data-shade]')){const [t0,a]=d.dataset.shade.split(',').map(Number),c=document.createElement('canvas');c.width=108;c.height=135;const x=c.getContext('2d',{willReadFrequently:true});x.fillStyle='rgb(${C.dark})';x.fillRect(0,0,108,135);
  let dim=1;for(const g of document.querySelectorAll('[data-end] img')){const s=g.style;if(s.transform)continue;dim=+(s.filter.match(/brightness.([0-9.]+)/)||[0,1])[1];x.drawImage(g,parseFloat(s.left)/10,parseFloat(s.top)/10,parseFloat(s.width)/10,parseFloat(s.width)/10*g.naturalHeight/g.naturalWidth)}
  for(const e of document.querySelectorAll('[data-arma]')){const r=e.getBoundingClientRect(),w=Math.round(r.width/10),h=Math.round(r.height/10),X=Math.round(r.left/10),Y=Math.max(0,Math.round(r.top/10)),b=x.getImageData(X,Y,w,h).data,k=document.createElement('canvas');k.width=w;k.height=h;const z=k.getContext('2d');z.drawImage(e,0,0,w,h);const a=z.getImageData(0,0,w,h).data;let n=0,far=0;
   for(let i=0;i<a.length;i+=4){if(a[i+3]<200)continue;n++;if(Math.hypot(a[i]-b[i]*dim,a[i+1]-b[i+1]*dim,a[i+2]-b[i+2]*dim)>90)far++}if(far/n<.5)document.title+=' | ARMA SILIK '+(far/n).toFixed(2);
   let ort=0;for(const m of document.querySelectorAll('img.adam')){const R=m.getBoundingClientRect();z.clearRect(0,0,w,h);z.drawImage(m,(R.left-r.left)/10,(R.top-r.top)/10,R.width/10,R.height/10);const o=z.getImageData(0,0,w,h).data;let c=0;for(let i=0;i<a.length;i+=4)if(a[i+3]>199&&o[i+3]>127)c++;ort=Math.max(ort,c/n)}if(ort>.22)document.title+=' | ARMA KAPALI '+ort.toFixed(2)} // his head hides the crest: another photo
  {const e=document.querySelector('.logo');if(e){const q=x.getImageData(5,5,11,10).data,o=[];for(let i=0;i<q.length;i+=4)o.push((.2126*q[i]+.7152*q[i+1]+.0722*q[i+2])/255*dim);o.sort((p,r)=>p-r);if(o[o.length>>1]>.74){e.src=e.dataset.koyu;logoYeni=e.decode().catch(()=>0)}}} // white logo on a white sky: the black one
  for(const e of document.querySelectorAll('[data-yuv]')){const R=e.getBoundingClientRect(),r=R.width/2,h=e.querySelector('.halka'),o=[];for(let a=0;a<360;a+=10){const X=Math.round((R.left+r+Math.cos(a/57.3)*(r+22))/10),Y=Math.round((R.top+r+Math.sin(a/57.3)*(r+22))/10);if(X<0||Y<0||X>107||Y>134)continue;const p=x.getImageData(X,Y,1,1).data;o.push((.2126*p[0]+.7152*p[1]+.0722*p[2])/255*dim)}o.sort((p,r)=>p-r);
   if(o[o.length>>1]>.74)h.style.boxShadow='inset 0 0 0 '+h.dataset.kalin+'px rgb(${C.dark})'; // a white ring is lost on a white ground
   {const [fx,fy,fw,fh]=e.dataset.yuz.split(',').map(v=>v/5),z=document.createElement('canvas');z.width=Math.ceil(fw);z.height=Math.ceil(fh);const c2=z.getContext('2d');for(const m of document.querySelectorAll('img.adam')){const Q=m.getBoundingClientRect();c2.drawImage(m,(Q.left-R.left)/5-fx,(Q.top-R.top)/5-fy,Q.width/5,Q.height/5)}const d=c2.getImageData(0,0,z.width,z.height).data;let k=0;for(let i=3;i<d.length;i+=4)if(d[i]>127)k++;if(k*4/d.length>.05)document.title+=' | YUVARLAKTAKI YUZ KAPALI '+(k*4/d.length).toFixed(2)} // the big head may not cover the face in the circle
   const g=e.dataset.yuv&&e.querySelector('.full img');if(g){const z=document.createElement('canvas');z.width=z.height=100;const c2=z.getContext('2d'),s=100/R.width;c2.drawImage(g,parseFloat(g.style.left)*s,parseFloat(g.style.top)*s,parseFloat(g.style.width)*s,parseFloat(g.style.width)*s*g.naturalHeight/g.naturalWidth);let bos=0;for(const a of [60,75,90,105,120])if(c2.getImageData(Math.round(50+Math.cos(a/57.3)*44),Math.round(50+Math.sin(a/57.3)*44),1,1).data[3]<128)bos++;if(bos)document.title+=' | YUVARLAK BOS '+bos}}
  const v=[],y0=Math.max(0,Math.floor(y/10)-1),q=x.getImageData(6,y0,96,135-y0).data;for(let i=0;i<q.length;i+=4)v.push((.2126*q[i]+.7152*q[i+1]+.0722*q[i+2])/255*dim);v.sort((p,r)=>p-r);
  const L=v[Math.floor(v.length*.92)],red=[...st.querySelectorAll('.fit b,.fit,.num')].some(e=>{const c=getComputedStyle(e).color;return c==='rgb(255, 75, 75)'}),T0=red?Math.min(t0,.14):t0,L2=v[Math.floor(v.length*.975)],need=(l,t)=>l<=t?0:(l-t)/(l-.045),A=Math.max(.70,Math.min(.90,need(L,T0)),Math.min(.81,need(L2,.19))),f=y-a,t=y+24,g=[];for(let i=0;i<=24;i++){const k=i/24,e=k*k*(3-2*k);g.push('rgba(${C.dark},'+(e*A).toFixed(3)+') '+(f+(t-f)*k).toFixed(0)+'px')}g.push('rgba(${C.dark},'+Math.min(.92,A+.08).toFixed(3)+') 1350px');
  const bg=['linear-gradient(to bottom,'+g.join(',')+')'];if(E<1350){const h=[];for(let i=0;i<=16;i++){const k=i/16;h.push('rgba(${C.dark},'+(k*k*(3-2*k)).toFixed(3)+') '+(E-250+248*k).toFixed(0)+'px')}bg.push('linear-gradient(to bottom,'+h.join(',')+')')}
  d.style.background=bg.join(',');d.dataset.sonuc=A.toFixed(2)+' L'+L.toFixed(2)+' E'+E}
 /* the mirrored fill above the photo: soft stands pass, a sharp wall (lettering upside down, Luis Enrique 25 Dec) does not */
 for(const m of document.querySelectorAll('[data-tavan]')){const H=Math.min(+m.dataset.tavan,+m.dataset.boy)/2.5|0;if(H<12)continue;const c=document.createElement('canvas');c.width=432;c.height=H;const x=c.getContext('2d',{willReadFrequently:true}),W=parseFloat(m.style.width)/2.5;x.drawImage(m,parseFloat(m.style.left)/2.5,0,W,W*m.naturalHeight/m.naturalWidth);const d=x.getImageData(0,0,432,H).data,l=(X,Y)=>{const k=(Y*432+X)*4;return .3*d[k]+.59*d[k+1]+.11*d[k+2]};let n=0,g=0;for(let Y=1;Y<H-1;Y++)for(let X=1;X<431;X++){if(X<72&&H-Y<48)continue;n++;if(Math.abs(l(X+1,Y)-l(X-1,Y))+Math.abs(l(X,Y+1)-l(X,Y-1))>45)g++}const o=100*g/n;document.body.dataset.tavan=o.toFixed(2)+' '+H*2.5;if(o>1.2)document.title+=' | TERS YAZI '+o.toFixed(1)}
 {const k=[...st.children].map(c=>{const r=document.createRange();r.selectNodeContents(c);return r.getBoundingClientRect()}),w=k.length?Math.max(...k.map(r=>r.right))-Math.min(...k.map(r=>r.left)):0,b=[];const N=Math.max(0,...[...document.querySelectorAll('[data-chin]')].map(e=>+e.dataset.chin));if(y<830)b.push('YUKSEK '+Math.round(y));if(y<N+24)b.push('YAZI YUZDE cene '+N+' yazi '+Math.round(y));for(const s of document.querySelectorAll('.fit .l span'))if(parseFloat(getComputedStyle(s).fontSize)<38)b.push('KUCUK YAZI '+s.textContent.slice(0,20));if(E<y&&k.length&&st.innerText.trim())b.push('BOS foto '+Math.round(E)+' yazi '+Math.round(y));if(w&&st.innerText.trim()&&w<620)b.push('DAR '+Math.round(w));if(b.length)document.title=(document.title+' '+b.join(' | ')).trim()}

 await logoYeni;document.title=document.title.replace('CALISMADI','').trim();document.body.dataset.ready=1}).catch(e=>{document.title='HATA '+e.message;document.body.dataset.ready=1});document.readyState==='complete'?YUK():addEventListener('load',YUK)</script>`;
