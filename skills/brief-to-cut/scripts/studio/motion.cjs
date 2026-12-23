'use strict';
// The renderer replays the measured move list. It never writes to the inference inputs.
const {createCanvas, loadImage} = require('@napi-rs/canvas');
const fs = require('node:fs');
const {once} = require('node:events');
const trial=JSON.parse(fs.readFileSync('trial.json')), clock=JSON.parse(fs.readFileSync('clock.json'));
const {timeline,lines}=clock, {side,key,order,wrong,joins,guesses}=trial;
const two=wrong.length===2, count=key.length, tile=896/side;
const W=1080,H=1920, canvas=createCanvas(W,H), c=canvas.getContext('2d');
const duration=timeline.at(-1)[1], white='#fffdf8', lime='#dbff38', dark='#0a0b0d', red='#ff5739';
const bold='"Arial Black", "DejaVu Sans", sans-serif', mono='Menlo, "DejaVu Sans Mono", monospace';
const clamp=x=>Math.max(0,Math.min(1,x)), smooth=x=>(x=clamp(x),x*x*(3-2*x));
const lerp=(a,b,k)=>a+(b-a)*k;
const out=t=>1-(1-clamp(t))**4;
const xy=id=>[id%side,Math.floor(id/side)];
const pos=id=>xy(id).map(v=>(v+.5)*tile);
const indexOfInput=Array(count), arrival=Array(count).fill(1);
order.forEach((v,i)=>{indexOfInput[v]=i});
joins.forEach(([a,b],n)=>{for(const t of [a,b])arrival[t]=Math.min(arrival[t],n/joins.length)});
// Show an actual seam near the center, where the subject tends to be.
const nearSubject=([i])=>{
  const [x,y]=pos(indexOfInput[i]);return Math.hypot(x-490,y-345);
};
const pair=joins.filter(([a,b,axis])=>!axis && indexOfInput[b]-indexOfInput[a]===1)
  .sort((a,b)=>nearSubject(a)-nearSubject(b))[0] || joins[0];
function box(x,y,w,h,color){c.fillStyle=color;c.fillRect(x,y,w,h)}
function rect(x,y,w,h,color,line=4){c.strokeStyle=color;c.lineWidth=line;c.strokeRect(x,y,w,h)}
function type(s,x,y,size,color=white,width=918,font=bold,shadow=false) {
  c.save();
  c.font='900 '+size+'px '+font;
  const w=c.measureText(s).width;
  if(w>width) c.font='900 '+Math.floor(size*width/w)+'px '+font;
  c.fillStyle=color;c.textAlign='center';c.textBaseline='middle';
  if(shadow) {c.shadowColor='#080a0b';c.shadowBlur=15;c.shadowOffsetY=5;c.strokeStyle='#101013';c.lineWidth=11;c.lineJoin='round';c.strokeText(s,x,y)}
  c.fillText(s,x,y);c.restore();
}
function tag(s,y=157,color=lime){
  const w=Math.min(840,Math.max(210,s.length*18.6+58));
  box(540-w/2,y-29,w,58,color);type(s,540,y+2,29,dark,w-28,mono);
}
function lens(img,sz,x=448,y=448,cy=834){
  const scale=sz/896;
  let xx=Math.max(W-sz,Math.min(0,540-x*scale)),
      yy=Math.max((sz>=H?H-sz:-9999),Math.min((sz>=H?0:9999),cy-y*scale));
  c.drawImage(img,xx,yy,sz,sz);
  return id=>{const [u,v]=pos(id);return [xx+u*scale,yy+v*scale,tile*scale]};
}
function tileAt(pic,id,x,y,size,angle=0) {
  if(size<=0)return;
  const [col,row]=xy(id);
  c.save();c.translate(x,y);c.rotate(angle);
  c.drawImage(pic,col*tile,row*tile,tile,tile,-size/2,-size/2,size,size);c.restore();
}
function glowBar(y,progress){
  const w=780;
  box(540-w/2,y,w,8,'#ffffff44');box(540-w/2,y,w*clamp(progress),8,lime);
}
function shade(a,b,from,to){
  let g=c.createLinearGradient(0,a,0,b);g.addColorStop(0,from);g.addColorStop(1,to);
  box(0,a,W,b-a,g);
}
function lower(t){
  const line=lines.find(([a,b])=>t>=a-1e-6&&t<b-1e-6);
  if(!line)return;
  const [a,b,s]=line,words=s.split(' ');
  let rows=[s];
  if(s.length>19) {
    let best=Infinity;
    for(let i=1;i<words.length;i++){
      const left=words.slice(0,i).join(' '),right=words.slice(i).join(' ');
      const gap=Math.abs(left.length-right.length);
      if(gap<best){best=gap;rows=[left,right]}
    }
  }
  rows.forEach((r,i)=>{
    const y=1453+80*i-40*(rows.length-1)+13*(1-out((t-a)*6));
    type(r,504,y,68,i===rows.length-1&&i>0?lime:white,870,bold,true);
  });
}
function frame(t,images){
  const [mix,end,ref]=images;
  const i=timeline.findIndex(([a,b])=>t>=a-1e-6&&t<b-1e-6);
  const [a,b]=timeline[i], k=clamp((t-a)/(b-a)), dt=t-a;
  const corrected=i===timeline.length-2, replay=i===timeline.length-1;
  let headline='',badge='',accent=lime, overlay=()=>{};
  if(!joins.length)throw Error('No matching edges. Select another input.');
  c.imageSmoothingEnabled=true;c.imageSmoothingQuality='medium';
  box(0,0,W,H,dark);
  // A low-resolution extension of the picture keeps the action inside the vertical safe area.
  c.drawImage(images[i<5?3:4],-510,-90,2100,2100);
  box(0,0,W,H,'#0c1118c7');
  if(i===0 || i===1){
    const size=i===0?1080+470*(1-out(dt/.7)):1080+60*k;
    lens(mix,size);
    badge=i===0?'YOU   /   VS   /   AI':'MOBILENET V2   /   GUESS 01';
    headline=i===0?(trial.sample?'NAME THE ANIMAL':'WHAT IS IT?'):(k<.39?'SCANNING...':guesses.scrambled[0].toUpperCase());
    if(i===1&&k>.39)accent=red;
    overlay=()=>{
      if(i===0)glowBar(1335,1-k);
      if(i===1&&k<.39){
        const y=300+k/.39*1050;
        shade(y-115,y,'#ddff4400','#ddff4455');box(0,y,W,5,lime)
      }
    };
  } else if (i===2){
    badge='01   /   THE SHUFFLE'; headline=count.toLocaleString('en-US')+' TILES';
    const u=smooth(k/.47), spread=Math.sin(Math.PI*k),cell=1080/side;
    c.save();c.translate(540,844);c.rotate(-.08*spread);
    for(let j=0;j<count;j++){
      const [x,y]=xy(j),wave=Math.sin(j*12.98);
      const z=1+spread*(.1+.2*wave);
      tileAt(mix,j,(x+.5-side/2)*cell*z,(y+.5-side/2)*cell*z,cell*(1-.25*spread)*z+.3,.1*spread*wave);
    }
    c.restore();
    if(u===1)overlay=()=>glowBar(1336,1-k);
  } else if(i===3){
    badge='02   /   EDGE MATCHING'; headline='FIND A SEAM';
    const [l,r,axis]=pair || [0,1,0], wide=374, gap=lerp(151,0,smooth((k-.55)/.18));
    c.save();c.translate(540,835);
    const d=(wide+gap)/2;
    for(const [id,f] of [[l,-1],[r,1]]) {
      const px=axis?0:f*d, py=axis?f*d:0;
      const amount=out((k-(f+1)*.045)/.23);
      tileAt(mix,id,px,py,wide*amount);
      if(amount===1){
        rect(px-wide/2,py-wide/2,wide,wide,white,3);
        if(k<.77)box(axis?-wide/2:f*gap/2-5,axis?f*gap/2-5:-wide/2,axis?wide:10,axis?10:wide,lime);
      }
    }
    if(k>.73)rect(axis?-wide/2:-wide,axis?-wide:-wide/2,axis?wide:wide*2,axis?wide*2:wide,lime,6);
    c.restore();
    if(k>.76)tag('MATCH',1313);
  } else if(i===4){
    const progress=smooth(k/.91);
    const cell=1080/side;
    badge='03   /   JOIN ORDER'; headline='REBUILDING';
    const quant=Math.floor(progress*joins.length);
    for(let j=0;j<count;j++){
      const [a1,b1]=xy(j), [a2,b2]=xy(indexOfInput[j]);
      const phase=clamp((progress-arrival[j]*.79)/.21), z=smooth(phase), arc=Math.sin(phase*Math.PI);
      const x=(lerp(a1,a2,z)+.5)*cell,y=294+(lerp(b1,b2,z)+.5)*cell;
      tileAt(mix,j,x,y,cell*(1+.45*arc)+.3,arc*.36);
    }
    if(k>.91)lens(end,1080);
    overlay=()=>{glowBar(1359,progress);type(quant+' / '+joins.length+' JOINS',540,1289,32,lime,750,mono,true)};
  } else if(i===5) {
    lens(end,1080+780*smooth(k),485,340,865);
    badge='MOBILENET V2   /   GUESS 02';headline=k<.55?'SAME PHOTO':guesses.recovered[0].toUpperCase();
    if(k>.55)overlay=()=>{const p=clamp((k-.55)*7);box(0,0,W,H,'rgba(255,255,255,'+.32*(1-p)+')')};
  } else if(replay) {
    const z=smooth((k-.55)/.45);
    lens(ref,lerp(1640,1080,z),lerp(488,448,z),lerp(380,448,z));
    badge='ORIGINAL   /   ANSWER KEY';headline='DID YOU SEE IT?';
    if(z>0){
      const cell=W/side;
      for(let j=0;j<count;j++){
        const [u,v]=xy(j);
        if((j*97%997)/997<z)tileAt(mix,j,(u+.5)*cell,294+(v+.5)*cell,cell+.6);
      }
    }
  } else if(!corrected) {
    lens(end,lerp(1860,1080,smooth(k/.53)),lerp(485,448,smooth(k/.53)),lerp(340,448,smooth(k/.53)));
    badge='04   /   YOUR TURN';headline=k<.23?'LOOK CLOSER':'SPOT THE ERRORS';
    overlay=()=>glowBar(1360,1-k);
  } else {
    badge=wrong.length?'04   /   ANSWER KEY':'04   /   VERIFIED';
    headline='SOLVER   '+(count-wrong.length)+' / '+count;
    if(two) {
      const [p,q]=wrong.map(pos), mid=p.map((v,k)=>(v+q[k])/2);
      const extent=Math.max(Math.abs(p[0]-q[0]),Math.abs(p[1]-q[1]))+tile;
      const peak=Math.min(5600,896*764/extent), focus=smooth(k/.17)*(1-smooth((k-.61)/.34));
      const size=lerp(1080,Math.max(1080,peak),focus),swap=smooth((k-.29)/.22);
      const fn=lens(swap===1?ref:end,size,lerp(448,mid[0],focus),lerp(448,mid[1],focus));
      const points=wrong.map(fn);
      if(swap>0&&swap<1)for(const [x,y,r] of points)box(x-r/2,y-r/2,r,r,dark);
      points.forEach(([x,y,r],j)=>{
        const x1=lerp(x,points[1-j][0],swap),y1=lerp(y,points[1-j][1],swap)+(j?1:-1)*145*Math.sin(swap*Math.PI);
        if(swap>0&&swap<1)tileAt(end,wrong[j],x1,y1,r);
        if(k<.78)rect(x1-r/2,y1-r/2,r,r,swap===1?lime:red,7);
      });
      if(k>.55){badge='ANSWER KEY   /   CORRECTED';headline='BOTH FIXED'}
    } else {
      const fn=lens(k<.72?end:ref,1080);
      if(k<.72)for(const id of wrong){const [x,y,r]=fn(id);rect(x-r/2,y-r/2,r,r,red)}
      if(k>=.72)badge='ORIGINAL';
    }
  }
  shade(0,435,'#04080dfc','#04080d00');shade(1180,1660,'#03060b00','#03060bf5');box(0,1660,W,260,'#03060bf5');
  overlay();tag(badge,154,accent);
  type(headline,529,275,93,white,912,bold,true);
  lower(t);
}
async function main(){
  const imgs=await Promise.all(['scrambled','recovered','original'].map(k=>loadImage(fs.readFileSync(k+'.png'))));
  for (const original of imgs.slice(0,2)){
    const small=createCanvas(8,8);small.getContext('2d').drawImage(original,0,0,8,8);imgs.push(small)
  }
  if(process.argv[2]==='proof'){
    for(let j=0;j<timeline.length;j++){
      const [a,b]=timeline[j];frame(a+(b-a)*[.5,.67,.5,.5,.65,.76,.52,.21,.21][j],imgs);
      fs.writeFileSync('shot'+j+'.jpg',canvas.toBuffer('image/jpeg',86));
    }
    return;
  }
  frame(1,imgs);
  fs.writeFileSync('thumbnail.jpg',canvas.toBuffer('image/jpeg',94));
  for(let f=0;f<Math.round(24*duration);f++){
    frame(f/24,imgs);
    if(!process.stdout.write(canvas.data())) await once(process.stdout,'drain');
  }
}
main().catch(e=>{console.error(e.message);process.exitCode=1});
