'use strict';
// Each visual is driven by the same frame clock as the voice, captions and shot list.
const fs = require('node:fs');
const {spawn} = require('node:child_process');
const {once} = require('node:events');
const {createCanvas, loadImage} = require('@napi-rs/canvas');
const {width:W, height:H, shots, frames, lines, direction:D, cover, lang, finalPart=true} =
  JSON.parse(fs.readFileSync('cut.json', 'utf8'));
const vertical = H > W, S = Math.min(W,H), X = W/2, Y = H/2;
const canvas = createCanvas(W,H), c = canvas.getContext('2d');
const mono = 'Menlo, "DejaVu Sans Mono", monospace', sans = 'Arial, "DejaVu Sans", sans-serif';
const headline = D.look === 'print' ? 'Georgia, "DejaVu Serif", serif' :
  D.look === 'electric' ? '"Arial Black", "DejaVu Sans", sans-serif' : '"Helvetica Neue", Arial, "DejaVu Sans", sans-serif';
const [bg,ink,muted,accent,alt] = {
  cinematic:['#071b21','#fff6df','#a2c2c1','#ffbc52','#53e0ce'],
  electric:['#130e42','#fbfaff','#b5b8f5','#d0ff4d','#71ceff'],
  print:['#f3ead4','#132124','#47585c','#bf381c','#006865']
}[D.look];
const light=D.look==='print', hot=light?'#ffcd63':accent, paper='#fffdf3';
const clamp=t=>Math.max(0,Math.min(1,t));
const ease=t=>(t=clamp(t),t*t*(3-2*t));
const out=t=>1-(1-clamp(t))**4;
const lerp=(a,b,t)=>a+(b-a)*t;
const speed={kinetic:1.55, smooth:1, restrained:.75}[D.animation];
const inset = vertical?68:108;
const rtl = ['fa','ar'].includes(lang);
function box(x,y,w,h,tint){c.fillStyle=tint;c.fillRect(x,y,w,h)}
function path(points,tint,width=3,dash=[]){
  c.save();c.beginPath();c.setLineDash(dash);c.lineJoin='round';c.lineCap='round';
  for(const [x,y] of points)c.lineTo(x,y);
  c.strokeStyle=tint;c.lineWidth=width;c.stroke();c.restore();
}
function oval(x,y,rx,ry,tint,stroke,w=2){
  c.beginPath();c.ellipse(x,y,rx,ry,0,0,Math.PI*2);c.fillStyle=tint;c.fill();
  if(stroke){c.lineWidth=w;c.strokeStyle=stroke;c.stroke()}
}
function gradient(x1,y1,x2,y2,colors){
  const g=c.createLinearGradient(x1,y1,x2,y2);
  colors.forEach((s,i)=>g.addColorStop(i/(colors.length-1),s));return g;
}
function text(value,x,y,size,color=ink,align='left',max=W-inset*2,font=sans,weight=700){
  if(!value)return;
  c.save();c.font=weight+' '+size+'px '+font;
  const w=c.measureText(value).width;
  if(w>max)c.font=weight+' '+Math.floor(size*max/w)+'px '+font;
  c.textAlign=align;c.textBaseline='middle';c.fillStyle=color;c.fillText(value,x,y);c.restore();
}
function appear(t,fn){
  if(t<=0)return;c.save();c.globalAlpha*=clamp(t);fn();c.restore();
}
function tag(value,x,y,color=accent,on=bg){
  if(!value)return;
  c.font='bold 27px '+mono;
  const w=Math.min(W-2*inset,c.measureText(value).width+44);
  box(x,y-26,w,52,color);text(value,x+21,y+1,27,on,'left',w-40,mono);
}
// A deterministic stipple texture for the matte and cross-section diagrams.
const tile=createCanvas(172,172), tc=tile.getContext('2d'), pixels=tc.createImageData(172,172);
let seed=241;
for(let i=0;i<pixels.data.length;i+=4){
  seed=(Math.imul(seed,1664525)+1013904223)>>>0;
  pixels.data[i]=pixels.data[i+1]=pixels.data[i+2]=seed%2?255:0;
  pixels.data[i+3]=(seed>>>24)%15;
}
tc.putImageData(pixels,0,0);
const grain=c.createPattern(tile,'repeat');
function field(u){
  box(0,0,W,H,bg);
  let g=c.createRadialGradient(W*(.72-.12*u),Y,0,W*.72,Y,W*.85);
  g.addColorStop(0,alt+'22');g.addColorStop(1,bg+'00');box(0,0,W,H,g);
  box(0,0,W,H,grain);
}
function credit(s,dark){
  if(!s.credit)return;
  const color=dark?'#f8f6ea':muted;
  const y=vertical?H-210:H-54;
  if(dark){c.save();c.shadowColor='#000';c.shadowBlur=6}
  text(s.credit,inset,y,vertical?24:25,color,'left',W-inset*2,mono,500);
  if(dark)c.restore();
}
function footer(){
  box(0,H-.22*H,W,.22*H,gradient(0,.78*H,0,H,['#020f1800','#020f18d9']));
}
function reveal(s,t,onPhoto=true){
  if(!s.title && !s.label && !s.detail)return;
  const align=s.align || (rtl?'right':'left'),right=align==='right',center=align==='center';
  const x=right?W-inset:center?X:inset, y=vertical?H*.59:H*.635;
  const max=W*(vertical?.87:center?.88:.59);
  const k=out((t-.05)*speed*1.35);
  if(onPhoto && (s.title||s.detail)) {
    const g=vertical || center ? gradient(0,Y*.62,0,H,['#05121700','#051217b0','#051217c9']) :
      gradient(right?W:0,0,right?W*.29:W*.71,0,['#041017d4','#04101788','#04101700']);
    box(0,0,W,H,g);
  }
  const main=onPhoto?paper:ink, spot=onPhoto?hot:accent;
  if(onPhoto&&s.label&&!s.detail&&!s.title){
    appear(k,()=>tag(s.label,inset,vertical?175:98,hot,'#08151e'));return;
  }
  appear(k,()=>text(s.label,x,y-118+(1-k)*40,31,spot,align,max,mono));
  const f=out((t-.14)*speed*1.55);
  c.save();c.beginPath();c.rect(0,y-87,W,175*f);c.clip();
  text(s.title,x,y+(1-f)*75,vertical?127:157,main,align,max,headline,800);c.restore();
  appear((t-.43)*speed*2.7,()=>text(s.detail,x,y+117,vertical?43:48,main,align,max,sans,500));
}
function photograph(img,s,u){
  const motion=D.animation==='restrained'?.025:D.animation==='kinetic'?.19:.096;
  let cam=s.camera || [.5,.5,1,.5,.5,1+motion];
  const k=D.animation==='kinetic'?out(u):ease(u);
  const [a,b,z]=cam.slice(0,3).map((v,i)=>lerp(v,cam[i+3],k));
  let scale=Math.max(W/img.width,H/img.height)*z;
  const w=img.width*scale,h=img.height*scale;
  const x=Math.min(0,Math.max(W-w,X-a*w)), y=Math.min(0,Math.max(H-h,Y-b*h));
  c.drawImage(img,x,y,w,h);
  return ([m,n])=>[x+m*w,y+n*h];
}
function pin(x,y,t,color=hot){
  const k=out(t*2.5);
  oval(x,y,20*k,20*k,'#03141cca',color,4);
  oval(x,y,9*k,9*k,color);
  if(D.animation!=='restrained'){
    const a=clamp(t/1.35);
    appear(1-a,()=>oval(x,y,25+85*a,25+85*a,'#00000000',color,5));
  }
}
function documentShot(img,s,t,u){
  const coords=photograph(img,s,.1*u+.9*ease(u*1.55));
  const [a,b,w,h]=s.highlight,[x,y]=coords([a,b]),[r,d]=coords([a+w,b+h]);
  box(0,0,W,H,'#d7c09d24');
  c.save();c.globalCompositeOperation='multiply';
  box(x,y,(r-x)*ease((u-.24)*2.65),d-y,'#ffcb41');c.restore();
  box(0,H*.39,W,H*.61,gradient(0,H*.39,0,H*.89,['#06131a00','#06131aee','#06131aff']));
  const px=inset,py=H*(D.captions==='burn'?.63:.735);
  appear((t-.16)*2,()=>text(s.label,px,py-103,28,hot,'left',W-2*inset,mono));
  appear((t-.38)*2,()=>text(s.title,px,py+20,140,paper,'left',W-2*inset,headline,800));
  text(s.detail,px,py+135,39,paper);
  credit(s,true);
}
function portion(points,k){
  const lens=points.slice(1).map(([x,y],i)=>Math.hypot(points[i][0]-x,points[i][1]-y));
  let left=clamp(k)*lens.reduce((a,b)=>a+b,0);const result=[points[0]];
  for(let i=0;i<lens.length;i++){
    const f=clamp(left/(lens[i]||1));
    result.push(points[i].map((v,n)=>lerp(v,points[i+1][n],f)));
    left-=lens[i];if(left<=0)break;
  }
  return result;
}
function mapShot(img,s,t,u){
  const xy=photograph(img,s,u);
  const [west,south,east,north]=s.bounds;
  const geo=([a,b])=>xy([(a-west)/(east-west),(north-b)/(north-south)]);
  box(0,0,W,H,'#01152466');
  if(s.via?.length>1)path(s.via.map(geo),'#fff9e0aa',5,[13,15]);
  const route=portion(s.route.map(geo),ease(u*1.32));
  path(route,'#10151ccb',17);path(route,hot,9);
  pin(...route.at(-1),t);
  const [x0,y0]=route[0];oval(x0,y0,9,9,paper);
  for(const [j,row] of (s.places||[]).entries()){
    const [x,y]=geo(row);
    if(x<0||x>W||y<0||y>H)continue;
    const label=row[2],size=vertical?34:37;
    c.font='bold '+size+'px '+sans;
    const w=Math.min(W*.45,c.measureText(label).width+36);
    const l=Math.max(26,Math.min(W-w-26,x-w/2)),top=y>110?y-98:y+38;
    appear((t-j*.14)*2.9,()=>{
      path([[x,y],[x,y>110?top+60:top]],paper,2);oval(x,y,6,6,paper);
      box(l,top,w,60,'#04151ded');text(label,l+w/2,top+30,size,paper,'center',w-30);
    });
  }
  footer();credit(s,true);
}
function chart(s,t,u){
  field(u);
  const [min,max]=s.range;
  const l=vertical?174:300,r=W-(vertical?110:175), top=H*(vertical?.29:.38),bottom=H*(D.captions==='burn'?.70:.76);
  const y=v=>lerp(bottom,top,(v-min)/(max-min));
  const pts=s.points.map((d,i)=>[lerp(l,r,i/(s.points.length-1)),y(d[1])]);
  const width=(r-l)/(pts.length-1);
  tag(s.label,inset,vertical?180:92);
  text(s.title,inset,vertical?310:199,99,ink,'left',W-inset*2,headline,800);
  text(s.detail,inset,vertical?416:290,36,muted,'left',W-inset*2,sans,500);
  const fmt=v=>(s.prefix||'')+v+(s.suffix||'');
  for(let j=0;j<=3;j++){
    const val=lerp(min,max,j/3),yy=y(val);
    path([[l-17,yy],[r+38,yy]],muted+'66',2,[5,10]);
    text(fmt(+val.toPrecision(5)),l-(vertical?67:109),yy,28,muted,'right',l-48,mono);
  }
  const progress=clamp((u-.14)/.69);
  const front=lerp(l,r,progress), index=progress*(pts.length-1);
  const n=Math.min(pts.length-2,Math.floor(index));
  const endY=lerp(pts[n][1],pts[n+1][1],index-n);
  const partial=[...pts.slice(0,n+1),[front,endY]];
  c.beginPath();c.moveTo(l,bottom);for(const pt of partial)c.lineTo(...pt);
  c.lineTo(front,bottom);c.fillStyle=gradient(0,top,0,bottom,[accent+'4d',accent+'05']);c.fill();
  path(partial,accent,8);oval(front,endY,12,12,accent);
  for(const [j,[x,yy]] of pts.entries()){
    text(s.points[j][0],x,bottom+53,32,muted,'center',width*.85,mono);
    appear(j===0?3*t:(index-j+.07)*12,()=>{
      oval(x,yy,16,16,bg,accent,6);
      text(fmt(s.points[j][1]),x,yy-67,vertical?52:58,ink,'center',Math.min(width*.93,2*(W-x)-15),headline);
    });
  }
  credit(s,false);
}
// Inventory is a conceptual cross-section. No percentage or measured level is implied.
function tank(x,y,w,h,fill,t) {
  const rim=w*.117, left=x-w/2;
  const metal=gradient(left,0,left+w,0,['#48626b','#c4dbd9','#759294','#436174','#142e3a']);
  oval(x+22,y+21,w*.57,rim*1.25,'#00000034');
  oval(x,y,w/2,rim,metal,'#213e4a',3);box(left,y-h,w,h,metal);
  for(let i=0;i<5;i++){
    c.beginPath();c.ellipse(x,y-h*i/5,w/2,rim,0,0,Math.PI);
    c.strokeStyle='#03232e77';c.lineWidth=3;c.stroke();
  }
  const front=x-w*.37, span=w*.74, base=y+rim*.59,top=base-h*.93;
  box(front-6,top-6,span+12,base-top+12,'#bcdad7');
  box(front,top,span,base-top,'#10252b');
  const level=lerp(base,top,fill);
  box(front,level,span,base-level,gradient(0,level,0,base,['#ffcb51','#f28e28','#822f11']));
  for(let i=0;i<28;i++){
    const fy=base-((i*37+45*t)%Math.max(1,base-level));
    if(fy<base-4)oval(front+9+(i*61)%(span-18),fy,2.7,2.7,'#ffecb966');
  }
  path([[front,level],[front+span,level]],'#fff9be',4);
  for(let i=1;i<13;i++)box(front+span-(i%3?16:33),base-(base-top)*i/13,i%3?16:33,3,'#fffbddba');
  oval(x,y-h,w/2,rim,'#9fb8ba','#dae9e1');
  for(const a of [0,.5,1,1.5,2,2.5,3,3.5,4,4.5,5,5.5,6]){
    const xx=x+w*.45*Math.cos(a), yy=y-h+rim*.9*Math.sin(a);
    path([[xx,yy],[xx,yy-w*.075]],'#e4edda',2);
  }
  oval(x,y-h-w*.075,w*.45,rim*.9,'#00000000','#e4edda',2);
  oval(x,y-h,w*.095,rim*.23,'#263f4c');
}
function stock(s,t,u,continuing) {
  field(u);
  const x=vertical?X:W*.733,y=vertical?H*.59:H*.54;
  c.save();c.translate(x,y);
  const z=(vertical?.88:1)*(continuing?1.06+ease(u)*.15:1+.06*ease(u));c.scale(z,z);
  for(let i=-12;i<=12;i++){
    for(let d of [1,-1])path([[-820*d,i*80-180],[820*d,i*80+640]],muted+'24',1);
  }
  const f=continuing?.53+.32*ease(u*1.3):.13+.4*ease((u-.22)*1.3);
  tank(205,-5,300,282,f*.86,t);tank(-188,67,276,268,f*.78,t);
  tank(30,218,429,384,f,t);
  const pipe=[[-362,-290],[-268,-290],[-230,-331],[4,-331],[30,-305],[30,-168]];
  path(pipe,'#102f3a',45);path(pipe,'#a5c9c4',34);path(pipe,'#071e28',23);
  c.save();c.lineDashOffset=-t*85;path(pipe,hot,12,[25,22]);c.restore();
  c.restore();
  const py=vertical?H*.14:H*.35;
  tag(s.label,inset,py);
  const max=vertical?W-2*inset:W*.437;
  appear(t*2.7,()=>text(s.title,inset,py+132,vertical?100:148,ink,'left',max,headline,800));
  appear((t-.55)*2,()=>text(s.detail,inset,py+236,42,muted,'left',max,sans,500));
  credit(s,false);
}
function subtitles(line){
  if(!line)return;
  const max=vertical?W*.82:W*.81, size=vertical?50:47;
  c.font='bold '+size+'px '+sans;
  let rows=[''];
  for(const token of line.split(' ')){
    const row=(rows.at(-1)+' '+token).trim();
    if(rows.at(-1)&&c.measureText(row).width>max)rows.push(token);else rows[rows.length-1]=row;
  }
  rows.reverse().forEach((v,j)=>{
    const y=H-(vertical?322:130)-j*(size+20),w=Math.min(c.measureText(v).width,max)+42;
    box(X-w/2,y-size*.72,w,size*1.44,'#040c12ed');
    text(v,X,y,size,paper,'center',max);
  });
}
function transition(s,t,u,last){
  if(s.transition==='fade'&&t<.42)appear(1-ease(t/.42),()=>box(0,0,W,H,bg));
  if(s.transition==='wipe' && D.animation!=='restrained'){
    const a=out(t/.62*speed);
    if(a<1){box(W*a,0,W,H,bg);box(W*a,0,34,H,accent)}
  }
  if(last)appear(ease((u-.932)/.068),()=>box(0,0,W,H,'#050a0d'));
}
async function* footage(s,count){
  const w=Math.ceil(W*(s.zoom||1)/2)*2,h=Math.ceil(H*(s.zoom||1)/2)*2;
  const child=spawn('ffmpeg',['-nostdin','-v','error','-protocol_whitelist','file',
    '-f',s.path.toLowerCase().endsWith('.webm')?'matroska':'mov','-ss',String(s.start||0),
    '-i',s.path,'-an','-sn','-vf','fps=24,scale='+w+':'+h+':force_original_aspect_ratio=increase,crop='+W+':'+H+',setsar=1',
    '-frames:v',String(count),'-threads','2','-pix_fmt','rgba','-f','rawvideo','pipe:1'],
    {stdio:['ignore','pipe','inherit']});
  const done=once(child,'close');const frame=c.createImageData(W,H);
  let offset=0,j=0;
  try {
    for await(const buf of child.stdout){
      let i=0;
      while(i<buf.length){
        const n=Math.min(buf.length-i,frame.data.length-offset);
        frame.data.set(buf.subarray(i,i+n),offset);i+=n;offset+=n;
        if(offset===frame.data.length){offset=0;j++;yield frame}
      }
    }
    const [code]=await done;
    if(code||j!==count)throw new Error('Clip too short or unreadable. Need '+count+' frames, got '+j);
  } finally {if(child.exitCode===null)child.kill()}
}
function thumbnail(){
  const thumb=createCanvas(1280,720), q=thumb.getContext('2d');
  if(vertical){q.fillStyle=bg;q.fillRect(0,0,1280,720);q.drawImage(canvas,740,-135,540,960)}
  else q.drawImage(canvas,0,0,1280,720);
  const fade=q.createLinearGradient(0,0,1030,0);
  fade.addColorStop(0,'#021116ef');fade.addColorStop(1,'#02111600');
  q.fillStyle=fade;q.fillRect(0,0,1280,720);
  const words=cover.split(' '),rows=words.length>1?[words.slice(0,-1).join(' '),words.at(-1)]:words;
  q.textBaseline='middle';
  rows.forEach((v,i)=>{
    q.font='900 157px '+headline;
    if(q.measureText(v).width>660)q.font='900 '+Math.floor(157*660/q.measureText(v).width)+'px '+headline;
    q.fillStyle=i?hot:paper;q.fillText(v,66,rows.length>1?288+i*164:360);
  });
  fs.writeFileSync('thumbnail.jpg',thumb.toBuffer('image/jpeg',92));
}
async function run(){
  let absolute=0, cue=0;
  for(const [i,s] of shots.entries()){
    const n=frames[i], video=s.video?footage(s,n):null;
    // Load only bytes already approved by the local resolver. Never resolve a URL in a plan.
    const img=s.path&&!video?await loadImage(fs.readFileSync(s.path)):null;
    for(let j=0;j<n;j++,absolute++){
      const u=j/(n-1),t=j/24;
      c.save();c.clearRect(0,0,W,H);
      if(s.kind==='media'){
        let coords;
        if(video)c.putImageData((await video.next()).value,0,0);
        else coords=photograph(img,s,u);
        box(0,0,W,H,light?'#e8993f14':D.look==='electric'?'#310def1f':'#06283526');
        if(s.pin)pin(...coords(s.pin),t);
        if(!i&&j===Math.floor(n/2))thumbnail();
        if(t>=(s.delay||0))reveal(s,t-(s.delay||0));footer();credit(s,true);
      }else if(s.kind==='chart')chart(s,t,u);
      else if(s.kind==='map')mapShot(img,s,t,u);
      else if(s.kind==='document')documentShot(img,s,t,u);
      else if(s.kind==='stock')stock(s,t,u,shots[i-1]?.kind==='stock');
      else {field(u);reveal({...s,align:s.align||'center'},t,false);credit(s,false)}
      if(!i&&s.kind!=='media'&&j===Math.floor(n*.82))thumbnail();
      transition(s,t,u,finalPart&&i===shots.length-1);
      while(cue<lines.length && lines[cue][1]<=absolute/24)cue++;
      if(D.captions==='burn'&&cue<lines.length&&lines[cue][0]<=absolute/24)subtitles(lines[cue][2]);
      c.restore();
      if(!process.stdout.write(canvas.data()))await once(process.stdout,'drain');
    }
    if(video)await video.next();
  }
}
run().catch(e=>{console.error(e.message);process.exitCode=1});
