'use strict';
// Each solver input is an anonymous tile. No filenames, source IDs or drawing coordinates.
function borders(pixels, n) {
  function edge(x, y, dx, dy) {
    const v = new Int16Array(n * 3);
    for (let i=0; i<n; i++) {
      const p=4*((y+i*dy)*n+x+i*dx);
      for (let j=0; j<3; j++) v[3*i+j]=pixels[p+j];
    }
    return v;
  }
  return [edge(0,0,0,1), edge(n-1,0,0,1), edge(0,0,1,0), edge(0,n-1,1,0)];
}

function distance(a,b) {
  let total=0;
  for(let i=0;i<a.length;i++) total+=Math.abs(a[i]-b[i]);
  return total;
}

// Rank plausible joins by how distinctive each edge is relative to alternatives.
// Grow disjoint groups without overlaps. Every tile stays upright.
function solve(edges) {
  const count=edges.length, side=Math.sqrt(count);
  if(!Number.isInteger(side)||side<2||side>32) throw Error('Expected 2–32 rows of square tiles');
  const links=[];
  for(let axis=0;axis<2;axis++) {
    const pairs=new Float64Array(count*count);
    const out=new Float64Array(count).fill(Infinity), into=out.slice();
    const out2=out.slice(), into2=out.slice();
    for(let i=0;i<count;i++) for(let j=0;j<count;j++) if(i!==j) {
      const d=distance(edges[i][2*axis+1],edges[j][2*axis]);
      pairs[i*count+j]=d;
      if(d<out[i]) {out2[i]=out[i];out[i]=d} else if(d<out2[i]) out2[i]=d;
      if(d<into[j]) {into2[j]=into[j];into[j]=d} else if(d<into2[j]) into2[j]=d;
    }
    for(let i=0;i<count;i++) for(let j=0;j<count;j++) if(i!==j) {
      const d=pairs[i*count+j];
      if(d!==out[i] && d!==into[j]) continue;
      const penalty=(1+d)/Math.sqrt((1+(out[i]===d?out2[i]:out[i]))*(1+(into[j]===d?into2[j]:into[j])));
      links.push({i,j,axis,penalty});
    }
  }
  links.sort((a,b)=>a.penalty-b.penalty);
  const groups=Array.from({length:count},(_,id)=>[{x:0,y:0,id}]);
  const xy=groups.map(g=>g[0]), log=[];
  for(const {i,j,axis} of links) {
    const a=groups[i],b=groups[j];
    if(a===b) continue;
    const dx=xy[i].x+1-axis-xy[j].x, dy=xy[i].y+axis-xy[j].y;
    const next=a.concat(b.map(t=>({x:t.x+dx,y:t.y+dy,id:t.id})));
    const xs=next.map(t=>t.x), ys=next.map(t=>t.y);
    const x0=Math.min(...xs),y0=Math.min(...ys);
    if(Math.max(...xs)-x0>=side||Math.max(...ys)-y0>=side) continue;
    if(new Set(next.map(t=>(t.y-y0)*side+t.x-x0)).size!==next.length) continue;
    for(const t of next) {groups[t.id]=next;xy[t.id]=t}
    log.push([i,j,axis]);
    if(next.length===count) break;
  }
  // Anchor the largest connected patch in the top left. Fill holes in input order.
  const large=groups.reduce((a,b)=>a.length>=b.length?a:b);
  const x0=Math.min(...large.map(t=>t.x)),y0=Math.min(...large.map(t=>t.y));
  const order=Array(count).fill(-1);
  for(const t of large) order[(t.y-y0)*side+t.x-x0]=t.id;
  const leftover=xy.filter(t=>groups[t.id]!==large).map(t=>t.id);
  return {order:order.map(i=>i<0?leftover.shift():i),connected:large.length,joins:log};
}
function shuffle(count,seed) {
  const ids=Array.from({length:count},(_,i)=>i);
  let state=seed>>>0;
  for(let i=count-1;i>0;i--) {
    state=(Math.imul(state,1664525)+1013904223)>>>0;
    const j=Math.floor((state/4294967296)*(i+1));
    [ids[i],ids[j]]=[ids[j],ids[i]];
  }
  return ids;
}
module.exports={borders,solve,shuffle};
