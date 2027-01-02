/* ================= world definition ================= */
const HALF=10000, N=512, CELL=2*HALF/N;
const AIRPORTS=DATA.world.airfields;          // the order means nothing: no airfield is special
const fieldById=id=>AIRPORTS.find(f=>f.id===id);
const nearestField=p=>fields().reduce((best,f)=>Math.hypot(p[0]-f.x,p[2]-f.z)<Math.hypot(p[0]-best.x,p[2]-best.z)?f:best);
const H=new Float32Array((N+1)*(N+1));
function hash(ix,iz){
  let h=(Math.imul(ix,374761393)+Math.imul(iz,668265263)+1013904223)|0;
  h=Math.imul(h^(h>>>13),1274126177);
  return ((h^(h>>>16))>>>0)/4294967296;
}
function approachInfo(ap,x,z){
  const along = ap.axis==='z' ? Math.abs(z-ap.z)-ap.len/2 : Math.abs(x-ap.x)-ap.len/2;
  return [along, ap.axis==='z' ? Math.abs(x-ap.x) : Math.abs(z-ap.z)];
}
// same triangle split as the mesh, so what you see is what you hit
function terrainHeight(x,z){
  const gx=(x+HALF)/CELL, gz=(z+HALF)/CELL;
  if(gx<0||gz<0||gx>=N||gz>=N) return -45;
  const i=gx|0, j=gz|0, fx=gx-i, fz=gz-j, k=j*(N+1)+i;
  const a=H[k], b=H[k+1], c=H[k+N+1], d=H[k+N+2];
  return fx+fz<=1 ? a+(b-a)*fx+(c-a)*fz : d+(c-d)*(1-fx)+(b-d)*(1-fz);
}
const surfaceHeight=(x,z)=>Math.max(0,terrainHeight(x,z));
function terrainNormal(x,z){
  if(terrainHeight(x,z)<0) return [0,1,0];
  return norm([terrainHeight(x-2,z)-terrainHeight(x+2,z), 4, terrainHeight(x,z-2)-terrainHeight(x,z+2)]);
}
function onRunway(x,z){
  for(const ap of AIRPORTS){
    const hw = ap.axis==='z'?ap.w/2:ap.len/2, hl = ap.axis==='z'?ap.len/2:ap.w/2;
    if(Math.abs(x-ap.x)<=hw+2 && Math.abs(z-ap.z)<=hl+2) return ap;
  }
  return null;
}
// The ground under a small strip is made flat here, and runs back into the hills over ap.level metres
function levelGround(){
  for(const ap of AIRPORTS) if(ap.level) for(let j=0;j<=N;j++) for(let i=0;i<=N;i++){
    const [along,lat]=approachInfo(ap,-HALF+i*CELL,-HALF+j*CELL), off=Math.hypot(Math.max(0,along),Math.max(0,lat-ap.w/2));
    if(off<ap.level+CELL){ const k=j*(N+1)+i; H[k]+=(ap.elev-H[k])*(1-smooth(CELL,CELL+ap.level,off)); }
  }
}
// where a landing should touch down: this far in from the end of the runway
const touchZone=ap=>ap.touch||Math.min(270,ap.len*.3);
function clearOfAirports(x,z,pad){
  for(const ap of AIRPORTS){
    if(ap.cut){        // a strip in the woods: only a narrow lane is free of trees
      const [side,end,lane]=ap.cut, [along,lat]=approachInfo(ap,x,z);
      if(along<lane&&lat<side+Math.max(0,along-end)*.05) return false;
      for(const [x0,z0,x1,z1] of ap.clear||[]) if(x>ap.x+x0&&x<ap.x+x1&&z>ap.z+z0&&z<ap.z+z1) return false;
      continue;
    }
    if(Math.abs(x-ap.x)<(ap.axis==='z'?150:ap.len/2+90)+pad && Math.abs(z-ap.z)<(ap.axis==='x'?150:ap.len/2+90)+pad) return false;
    const [along,lat]=approachInfo(ap,x,z);
    if(along>0 && along<2200 && lat<125+along*.08) return false;
    for(const [x0,z0,x1,z1] of ap.clear||[]) if(x>ap.x+x0&&x<ap.x+x1&&z>ap.z+z0&&z<ap.z+z1) return false;
  }
  return true;
}
const RINGS=[];
function initRings(){
  const course=DATA.world.rings;
  course.at.forEach(p=>RINGS.push({p:[p[0],Math.max(p[1],surfaceHeight(p[0],p[2])+55),p[2]],R:course.radius}));
  RINGS.forEach((r,i)=>{
    const prev=i?RINGS[i-1].p:course.from, next=i<RINGS.length-1?RINGS[i+1].p:course.to;
    const d=sub(next,prev); d[1]=0; r.n=norm(d);
    r.q=qAxis(0,1,0,Math.atan2(r.n[0],r.n[2]));
  });
}

/* ================= trees + solid obstacles ================= */
const CH=16, CSIZE=2*HALF/CH, TREE_F=8;   // floats per tree: x y z size type tint char lean
const treeChunks=Array.from({length:CH*CH},()=>({list:[],data:null,n:0,buf:null}));
const solids=[];   // oriented boxes: {x,z,c,s,hw,hd,top,house,idx}
function addTree(x,z,seed){
  const y=terrainHeight(x,z); if(y<3.2||y>540) return;
  const cx=clamp(((x+HALF)/CSIZE)|0,0,CH-1), cz=clamp(((z+HALF)/CSIZE)|0,0,CH-1);
  const h1=hash(seed,5), high=smooth(60,260,y)+(hash((x/420)|0,(z/420)|0)-.5)*1.2;
  const type = high>.45 ? (h1<.55?0:1) : (h1<.55?2:h1<.8?3:0);
  const size=(type<2?10:9)+hash(seed,9)*7;
  treeChunks[cz*CH+cx].list.push(x,y-.35,z,size,type,hash(seed,13),0,0);
}
function buildTrees(forest,extra){
  const c=2*HALF/512;
  for(let j=0;j<512;j++) for(let i=0;i<512;i++){
    const b=forest[j*256+(i>>1)], d=(i&1)?b>>4:b&15; if(!d) continue;
    const n=(d/15*6.2+hash(i,j))|0;
    for(let k=0;k<n;k++){
      const s=(j*512+i)*8+k, x=-HALF+(i+hash(s,1))*c, z=-HALF+(j+hash(s,2))*c;
      if(clearOfAirports(x,z,10)) addTree(x,z,s);
    }
  }
  for(let i=0;i<extra.length;i+=2) addTree(extra[i]/1.6,extra[i+1]/1.6,9000000+i);
  // a few trees around an airfield
  for(const ap of AIRPORTS){ const w=ap.woods; if(w) for(let i=0;i<w.count;i++){
    const k=w.seed*40, side=hash(i,401+k)<.5?-1:1, x=side<0?-w.west[0]-hash(i,403+k)*w.west[1]:w.east[0]+hash(i,403+k)*w.east[1], z=(hash(i,405+k)*2-1)*w.along;
    if(Math.sin(z*.014+side)+Math.sin(z*.037)>.3) addTree(ap.x+x,ap.z+z,9500000+w.seed*10000+i);
  } }
  for(const ch of treeChunks){
    // shuffle so that drawing only the first half thins the forest evenly
    const n=ch.list.length/TREE_F, order=new Int32Array(n);
    for(let i=0;i<n;i++) order[i]=i;
    for(let i=n-1;i>0;i--){ const j=(hash(i,777)*(i+1))|0, t=order[i]; order[i]=order[j]; order[j]=t; }
    ch.data=new Float32Array(n*TREE_F); ch.n=n;
    for(let i=0;i<n;i++) for(let k=0;k<TREE_F;k++) ch.data[i*TREE_F+k]=ch.list[order[i]*TREE_F+k];
    ch.list=null;
  }
}
function treesNear(x,z,r,fn){
  const x0=clamp(((x-r+HALF)/CSIZE)|0,0,CH-1), x1=clamp(((x+r+HALF)/CSIZE)|0,0,CH-1);
  const z0=clamp(((z-r+HALF)/CSIZE)|0,0,CH-1), z1=clamp(((z+r+HALF)/CSIZE)|0,0,CH-1);
  for(let cz=z0;cz<=z1;cz++) for(let cx=x0;cx<=x1;cx++){
    const ch=treeChunks[cz*CH+cx], d=ch.data;
    for(let i=0;i<ch.n;i++){
      const o=i*TREE_F, dx=d[o]-x, dz=d[o+2]-z;
      if(dx*dx+dz*dz<r*r) if(fn(ch,i,o,Math.hypot(dx,dz))) return true;
    }
  }
  return false;
}
function insideSolid(x,y,z,pad){
  for(const s of solids){
    const dx=x-s.x, dz=z-s.z;
    if(Math.abs(dx)>50||Math.abs(dz)>50||y>s.top+pad) continue;
    const u=dx*s.c+dz*s.s, v=-dx*s.s+dz*s.c;
    if(Math.abs(u)<s.hw+pad && Math.abs(v)<s.hd+pad) return s;
  }
  return ship.on?insideShip(x,y,z,pad):null;
}
