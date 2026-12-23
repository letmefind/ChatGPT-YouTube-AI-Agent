'use strict';
const fs=require('node:fs');
const {createCanvas,loadImage}=require('@napi-rs/canvas');
const {borders,shuffle,solve}=require('./jigsaw.cjs');
async function prepare(file,side,seed) {
  if(![8,14,16,28,32].includes(side)) throw Error('Unsupported grid');
  const edge=896, size=edge/side;
  const src=await loadImage(fs.readFileSync(file));
  const short=Math.min(src.width,src.height);
  const base=createCanvas(edge,edge), ctx=base.getContext('2d');
  ctx.fillStyle='#FFFFFF';ctx.fillRect(0,0,edge,edge);
  ctx.imageSmoothingQuality='high';
  ctx.drawImage(src,(src.width-short)/2,(src.height-short)/2,short,short,0,0,edge,edge);
  const key=shuffle(side*side,seed), x=i=>(i%side)*size,y=i=>Math.floor(i/side)*size;
  const input=key.map(id=>borders(ctx.getImageData(x(id),y(id),size,size).data,size));
  const solved=solve(input);
  const output=solved.order.map(id=>key[id]);
  const wrong=output.flatMap((id,pos)=>id===pos?[]:[pos]);
  function save(name,order) {
    const pic=createCanvas(edge,edge),c=pic.getContext('2d');
    order.forEach((v,i)=>c.drawImage(base,x(v),y(v),size,size,x(i),y(i),size,size));
    fs.writeFileSync(name+'.png',pic.toBuffer('image/png'));
    const low=createCanvas(224,224),q=low.getContext('2d');
    q.imageSmoothingQuality='high';q.drawImage(pic,0,0,224,224);
    fs.writeFileSync(name+'.rgba',q.getImageData(0,0,224,224).data);
  }
  save('scrambled',key);save('recovered',output);save('original',key.map((_,i)=>i));
  const report={side,seed,key,...solved,wrong};
  fs.writeFileSync('trial.json',JSON.stringify(report));
  console.log(side,seed,'patch',solved.connected,'correct',key.length-wrong.length);
}
prepare(process.argv[2],Number(process.argv[3]),Number(process.argv[4])).catch(e=>{console.error(e.message);process.exitCode=1});
