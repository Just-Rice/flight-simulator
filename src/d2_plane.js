/* ================= the aircraft ================= */
const PVS=`in vec3 aPos,aNor; in vec2 aUV; uniform mat4 uVP,uM; out vec3 vW,vN,vL; out vec2 vUV;
void main(){ vec4 w=uM*vec4(aPos*${(1/1).toFixed(1)},1.0); vW=w.xyz; vN=mat3(uM)*aNor; vL=aPos; vUV=aUV; gl_Position=uVP*w; }`;
const pPlane=program(PVS,COMMON+SHADOWFN+`
in vec3 vW,vN,vL; in vec2 vUV; out vec4 o; uniform sampler2D uTex; uniform vec4 uPaint; uniform vec3 uKey; uniform float uChar,uHeat,uAlpha;
void main(){
  vec4 t=texture(uTex,vUV); vec3 alb=t.rgb; float m=t.a*255.0;
  float glass=1.0-smoothstep(10.0,30.0,abs(m-130.0)), metal=1.0-smoothstep(8.0,22.0,abs(m-190.0)), matte=1.0-smoothstep(8.0,20.0,abs(m-215.0));
  if(uPaint.a>1.5){          // another colour scheme: whatever has the plane's main colour takes the new one, shading and all
    float like=dot(alb,uKey)/max(length(alb)*length(uKey),0.0001);
    alb=mix(alb,uPaint.rgb*dot(alb,uKey)/dot(uKey,uKey),smoothstep(0.93,0.985,like)*(1.0-glass));
  } else if(uPaint.a>0.0){ float red=clamp((alb.r-max(alb.g,alb.b)*1.6)*6.0,0.0,1.0); alb=mix(alb,uPaint.rgb*(alb.r*1.8),red); }
  vec3 V=normalize(uEye-vW); vec3 n=normalize(vN); float back=0.0;
  if(dot(n,V)<-0.12&&!gl_FrontFacing){ n=-n; back=1.0; alb=vec3(0.035,0.033,0.03); glass=0.0; metal=0.0; }
  float rough=mix(mix(0.30,0.34,metal),0.75,max(matte,back)); rough=mix(rough,0.07,glass);
  vec3 emit=vec3(0.0);
  if(uChar>0.0){
    float k=texture(uNoise,vL.xz*0.23+vL.yy*0.31).r, k2=texture(uNoise,vL.xy*0.9+vL.zz*0.7).g;
    float c=clamp(uChar*1.9-k*1.1,0.0,1.0);
    alb=mix(alb,vec3(0.014,0.012,0.011)*(0.5+k2*1.4),c); rough=mix(rough,0.8,c); glass*=1.0-c; metal*=1.0-c*0.8;
    float edge=smoothstep(0.62,0.78,texture(uNoise,vL.xz*0.8+vL.yx*0.6+vec2(uTime*0.012,0.0)).b)*c;
    emit=vec3(3.4,0.8,0.06)*edge*uHeat*(0.65+0.35*sin(uTime*9.0+k*31.0));
  }
  float sh=shadowAt(vW,n)*cloudShade(vW);
  float ndl=max(dot(n,uSun),0.0), ndv=max(dot(n,V),0.001);
  vec3 Hh=normalize(V+uSun); float ndh=max(dot(n,Hh),0.0), a2=max(pow(rough,4.0),0.0004);
  float D=a2/(3.14159*pow(ndh*ndh*(a2-1.0)+1.0,2.0));
  vec3 f0=mix(vec3(0.045),alb*1.4,metal);
  vec3 Fr=f0+(1.0-f0)*pow(1.0-max(dot(Hh,V),0.0),5.0);
  vec3 spec=min(D*Fr*0.22,vec3(8.0));
  vec3 amb=mix(uAmbGnd,uAmbSky,n.y*0.5+0.5);
  vec3 col=alb*(1.0-metal*0.85)*(uSunCol*ndl*sh+amb)+spec*uSunCol*ndl*sh;
  vec3 R=reflect(-V,n);
  vec3 env=R.y>0.0?skyBase(R):mix(uHorizon*0.5,uAmbGnd*0.9,clamp(-R.y*5.0,0.0,1.0));
  float fres=pow(1.0-ndv,5.0);
  col+=env*(f0+(1.0-f0)*fres*0.75)*(1.0-rough*0.9)*mix(1.0,1.7,glass)*(1.0-back);
  col+=alb*flashLight(vW,n)+emit;
  o=vec4(fogged(col,vW),uAlpha);
}`,['aPos','aNor','aUV']);
const pPlaneDepth=program(PVS,'out vec4 o; void main(){ o=vec4(1.0); }',['aPos','aNor','aUV']);

// A model is one file of vertices and triangles at up to three levels of detail, one file about its parts, and its paint.
const MODELS={};          // the ones that are ready to draw, by name
const coming={};
const SKINS=Object.fromEntries(Object.values(DATA.planes).filter(d=>d.skin).map(d=>[d.skin,d.model])), look=d=>d.skin||d.model;      // a second paint for the same shape
const shapes={};
const loadModel=id=>coming[id]=coming[id]||(async()=>{
  const pit=id.startsWith('cockpit/'), at=pit?'assets/cockpits/'+id.slice(8):id.startsWith('props/')?'assets/'+id:'assets/aircraft/'+id, form=SKINS[id]?'assets/aircraft/'+SKINS[id]:at;
  shapes[form]=shapes[form]||Promise.all([readJson(form+'.json'),unz(form+'.bin.gz')]).then(f=>buildModel(...f)).catch(e=>{ delete shapes[form]; throw e; });
  const [shape,paint]=await Promise.all([shapes[form],loadImg(at+'.webp')]), M=Object.assign({},shape,{tex:texture(paint,{srgb:true,aniso:4})}); if(pit) buildScreen(M); return MODELS[id]=M;
})().catch(e=>{ delete coming[id]; throw e; });
const pitOf=def=>def.cockpit?MODELS['cockpit/'+def.cockpit]:null;
const loadPlane=id=>Promise.all([loadModel(look(PLANES[id])),...(PLANES[id].cockpit?[loadModel('cockpit/'+PLANES[id].cockpit)]:[])]);       // all it takes to fly one
function buildModel(info,raw){
  const M={info,parts:{},size:info.size?Math.max(...info.size):10};
  M.lods=info.lods.map((L,level)=>{
    // vertex: int16 xyz (times the plane's own scale), int16 part, int8 normal, uint16 uv
    const n=L.nv, i16=new Int16Array(raw,L.offset,n*8), i8=new Int8Array(raw,L.offset,n*16), u16=new Uint16Array(raw,L.offset,n*8), idx=new Uint16Array(raw,L.offset+n*16,L.nt*3);
    const d=new Float32Array(n*8), per=1/info.scale;
    for(let i=0;i<n;i++){
      const o=i*16, f=i*8;
      d[f]=i16[o/2]/per; d[f+1]=i16[o/2+1]/per; d[f+2]=i16[o/2+2]/per;
      d[f+3]=i8[o+8]/127; d[f+4]=i8[o+9]/127; d[f+5]=i8[o+10]/127;
      d[f+6]=u16[o/2+6]/65535; d[f+7]=1-u16[o/2+7]/65535;
    }
    const vb=buffer(d), ib=buffer(idx,gl.ELEMENT_ARRAY_BUFFER);
    if(!level) for(const [name,[start,count]] of Object.entries(L.ranges)){
      const lo=[1e9,1e9,1e9], hi=[-1e9,-1e9,-1e9];
      for(let k=start;k<start+count;k++) for(let a=0;a<3;a++){ const v=d[idx[k]*8+a]; if(v<lo[a])lo[a]=v; if(v>hi[a])hi[a]=v; }
      M.parts[name]=Object.assign({c:mul(add(lo,hi),.5),e:mul(sub(hi,lo),.5)},info.parts[name]);       // centre, half size, and how it moves
    }
    return {ranges:L.ranges,vao:vao([[vb,0,3,gl.FLOAT,false,32,0],[vb,1,3,gl.FLOAT,false,32,12],[vb,2,2,gl.FLOAT,false,32,24]],ib)};
  });
  info.props.forEach((p,i)=>Object.assign(M.parts[p.part],{spin:{...p,i}}));
  M.spinning=new Set(info.props.map(p=>p.part));
  return wearing(M,Object.keys(info.lods[0].ranges).filter(n=>!(info.optional||[]).includes(n)));
}
// which of its parts a model shows, and what follows from that
function wearing(M,names){
  const info=M.info; M.names=names;
  M.joined={}; for(const n of names) if(M.parts[n].with) (M.joined[M.parts[n].with]=M.joined[M.parts[n].with]||[]).push(n);      // parts that stay with another one in a crash
  const named=list=>new Set(names.filter(n=>list.some(w=>w.endsWith('*')?n.startsWith(w.slice(0,-1)):n===w)));
  M.hidden=named(info.hide||[]); M.hiddenFast=new Set([...M.hidden,...M.spinning]);
  // the part each light is fixed to: the one whose box it is in, or closest to
  const gap=(p,l)=>Math.hypot(...l.p.map((v,k)=>Math.max(0,Math.abs(v-p.c[k])-p.e[k])));
  const solid=names.filter(n=>!M.parts[n].with&&!M.parts[n].spin); M.lights=info.lights.map(l=>({...l,on:solid.reduce((a,b)=>gap(M.parts[b],l)<gap(M.parts[a],l)-1e-6?b:a)}));
  return M;
}
// the same model with its guns fitted
const armed=M=>!M.info.optional?M:M.full||(M.full=wearing(Object.assign({},M),Object.keys(M.info.lods[0].ranges)));
// the lights it can still show: one on a part that broke off has lost its power
const lightsOf=a=>a===hangar.plane?[]:a.lost.size?a.model.lights.filter(l=>!a.lost.has(l.on)):a.model.lights;
const mT=(p)=>[1,0,0,0, 0,1,0,0, 0,0,1,0, p[0],p[1],p[2],1];
function hinge(p0,p1,ang){ const a=norm(sub(p1,p0)); return mMul(mT(p0),mMul(mModel(qAxis(a[0],a[1],a[2],ang),[0,0,0]),mT(mul(p0,-1)))); }
const about=(p,q)=>mMul(mT(p),mMul(mModel(q,[0,0,0]),mT(mul(p,-1))));
// where each moving part is, for a set of control positions such as {roll,pitch,yaw,flap}
function surfaceMatrices(M,state){
  const m={};
  for(const name of M.names){
    const p=M.parts[name]; if(!p.control) continue;
    if(p.pivot){       // a stick leans both ways; a yoke turns, and slides in and out
      const [x,y]=p.gain, turn=qAxis(0,0,1,-(state.roll||0)*(p.control==='yoke'?x:y)), lean=(state.pitch||0);
      m[name]=p.control==='yoke'?mMul(mT([0,0,lean*y]),about(p.pivot,turn)):about(p.pivot,qMul(qAxis(1,0,0,lean*x),turn)); continue;
    }
    const v=(state[p.control]||0)*(p.gain??1);
    m[name]=p.hinge?hinge(p.hinge[0],p.hinge[1],v):mT(mul(p.slide,v));
  }
  return m;
}
const surfacesOf=a=>{ const c=a.air, s=c&&modern(a)?{roll:c.ail,pitch:c.elev,yaw:c.rud}:{roll:a.ctl.roll,pitch:a.ctl.pitch,yaw:a.ctl.yaw}; s.flap=a.flapAng; s.gear=a.gearAt; s.bay=a.mind&&a.mind.bombs>0&&a.mind.wait!=null?1:0; const m=surfaceMatrices(a.model,s); return a.turrets?turretMoves(a,m):m; };
// the levers in its cockpit follow the pilot's hands
const leversOf=a=>surfaceMatrices(pitOf(a.def),{roll:a.ctl.roll,pitch:a.ctl.pitch,yaw:a.ctl.yaw,throttle:a.thr,flap:a.flapAng/(a.def.flaps[a.def.flaps.length-1].deg*DEG||1),gear:a.gearAt});
// the colours it wears: [paint, 2, main colour of the original], or nothing for the paint it came with
const schemeOf=a=>{ const p=a.def.paints, c=p&&p.list[a.paint]; return c&&c[1]?{to:c[1],key:p.key}:null; };

function drawPart(prog,lod,name,model){ const r=lod.ranges[name]; if(!r||!r[1]) return; prog.m('uM',model); gl.drawElements(gl.TRIANGLES,r[1],gl.UNSIGNED_SHORT,r[0]*2); }
function drawPiece(prog,M,lod,name,model){ drawPart(prog,lod,name,model); for(const n of M.joined[name]||[]) drawPart(prog,lod,n,model); }
// how much of the screen's height a model fills decides how detailed it needs to be
const onScreen=(size,dist,fov)=>size/(Math.max(dist,1)*2*Math.tan(fov/2));
function lodFor(M,dist,fov){ const k=onScreen(M.size,dist,fov); return M.lods[Math.min(M.lods.length-1,k>.16?0:k>.05?1:2)]; }
const TOO_SMALL=.0005;      // under half a pixel: not worth drawing. The tower camera zooms in, so distance alone says nothing
// whole aircraft; prop = how far each propeller has turned, skip = set of part names
function drawAircraft(prog,M,lod,model,surf,prop,skip){
  gl.bindVertexArray(lod.vao);
  for(const name of M.names){
    if(skip&&skip.has(name)) continue;
    let m=model; const s=M.parts[name].spin;
    if(surf&&surf[name]) m=mMul(model,surf[name]);
    if(s) m=mMul(model,hinge(s.c,add(s.c,[0,0,1]),(prop?prop[s.i]||0:0)*s.turn));
    drawPart(prog,lod,name,m);
  }
}

/* ================= cockpit interior ================= */
const Cockpit={eye:[-.2,.74,.24]};        // the built-in cockpit, and where its pilot's eye is
function buildCockpit(){
  const m=new Mesh(), dark=[.035,.038,.042], trim=[.10,.10,.11], seat=[.16,.12,.09];
  const bar=(a,b,w)=>{ const d=norm(sub(b,a)), s=norm(cross(d,[0,0,1])), t=cross(d,s);
    const c=(p,i,j)=>add(p,add(mul(s,i*w),mul(t,j*w)));
    for(const [i,j,k,l] of [[-1,-1,1,-1],[1,-1,1,1],[1,1,-1,1],[-1,1,-1,-1]]) m.quad(c(a,i,j),c(a,k,l),c(b,k,l),c(b,i,j),dark); };
  for(const s of [-1,1]){
    bar([s*.60,.40,-1.02],[s*.55,.985,-.47],.028);        // windscreen post
    bar([s*.62,.30,-1.02],[s*.62,.30,.9],.035);           // sill
    bar([s*.56,.99,-.47],[s*.56,.99,.8],.035);            // roof rail
    bar([s*.62,.30,.28],[s*.56,.99,.28],.025);            // door post
    m.quad([s*.64,-.5,-1.0],[s*.64,-.5,.9],[s*.64,.30,.9],[s*.64,.30,-1.0],trim);
  }
  bar([-.56,.985,-.47],[.56,.985,-.47],.035);
  m.box(0,.405,-.83,1.24,.035,.34,dark);                   // glare shield
  m.box(0,.388,-.665,1.24,.05,.025,trim);
  m.box(0,.56,-.9,.008,.0,.0,dark);
  m.box(0,.455,-.90,.05,.06,.05,trim);                      // compass
  m.quad([-.64,-.5,-.70],[.64,-.5,-.70],[.64,.385,-.70],[-.64,.385,-.70],dark);
  m.quad([-.64,1.01,-.47],[-.64,1.01,.9],[.64,1.01,.9],[.64,1.01,-.47],trim);
  m.quad([-.64,-.38,.9],[.64,-.38,.9],[.64,-.38,-1.0],[-.64,-.38,-1.0],trim);                 // floor, just above where the wing struts start
  for(const s of [-.27,.27]) m.box(s,-.05,.55,.42,.5,.1,seat);
  const d=new Float32Array(16); affine(d,0,0,0,0,0);
  Cockpit.frame=instanced(m,d,true);
  Object.assign(Cockpit,screenFor(1024,[232,512,792]));
  const q=[[-.62,-.077,-.695,0,1],[.62,-.077,-.695,1,1],[.62,.348,-.695,1,0],[-.62,.348,-.695,0,0]];        // just low enough for the hood to leave the dials free
  const v=[]; for(const i of [0,1,2,0,2,3]) v.push(...q[i]);
  const b=buffer(new Float32Array(v));
  Cockpit.panel=vao([[b,0,3,gl.FLOAT,false,20,0],[b,1,2,gl.FLOAT,false,20,12]]);
}
// the instruments are drawn on a canvas; at: the middle of each column of dials
function screenFor(w,at){
  const canvas=document.createElement('canvas'); canvas.width=w; canvas.height=352; const o={canvas,g:canvas.getContext('2d'),w,at};
  drawGauges(o,{ias:0,alt:0,vs:0,pitch:0,roll:0,hdg:0,rpm:[0],flaps:0},PLANES[DATA.first].gauges); o.tex=texture(canvas,{srgb:true}); return o;
}
// the live instruments of a cockpit with its own model
function buildScreen(M){
  const I=M.info, w=Math.round(352*I.panelAspect/8)*8, n=w>1050?4:3, left=w>800?130:10, right=w>1000&&n<4?130:10, step=(w-left-right)/n;
  M.screen=screenFor(w,Array.from({length:n},(_,i)=>left+step*(i+.5)));
  const v=[]; for(const i of [0,1,2,0,2,3]) v.push(...I.panel[i],i===1||i===2?1:0,i<2?1:0);
  const b=buffer(new Float32Array(v)); M.screen.panel=vao([[b,0,3,gl.FLOAT,false,20,0],[b,1,2,gl.FLOAT,false,20,12]]);
}
function drawGauges(screen,s,dials){
  const {g,w,at}=screen; g.fillStyle='#1b1d21'; g.fillRect(0,0,w,352);
  const dial=(x,y,label,draw)=>{
    g.save(); g.translate(x,y);
    g.fillStyle='#35383e'; g.beginPath(); g.arc(0,0,80,0,7); g.fill();
    g.fillStyle='#0a0b0d'; g.beginPath(); g.arc(0,0,72,0,7); g.fill();
    g.fillStyle='#9aa0a8'; g.font='bold 11px sans-serif'; g.textAlign='center'; g.textBaseline='middle'; label.split('\n').forEach((t,i)=>g.fillText(t,0,20+i*11));      // small enough to stay inside the ring of numbers
    draw(); g.restore();
  };
  const ticks=(n,a0,sweep,labels)=>{ g.strokeStyle='#e8e8e8'; g.fillStyle='#e8e8e8'; g.font='bold 13px sans-serif'; g.textAlign='center'; g.textBaseline='middle';
    for(let i=0;i<=n;i++){ const a=a0+sweep*i/n; g.lineWidth=2; g.beginPath(); g.moveTo(Math.sin(a)*62,-Math.cos(a)*62); g.lineTo(Math.sin(a)*70,-Math.cos(a)*70); g.stroke();
      if(labels&&labels[i]!==undefined) g.fillText(labels[i],Math.sin(a)*50,-Math.cos(a)*50); } };
  const needle=(a,len,w,col='#fff')=>{ g.strokeStyle=col; g.lineWidth=w; g.lineCap='round'; g.beginPath(); g.moveTo(-Math.sin(a)*12,Math.cos(a)*12); g.lineTo(Math.sin(a)*len,-Math.cos(a)*len); g.stroke(); g.fillStyle='#555'; g.beginPath(); g.arc(0,0,6,0,7); g.fill(); };
  dial(at[0],90,'AIRSPEED',()=>{
    const top=dials.speed, n=top/20;
    dials.arcs.forEach(([a,b,col],i)=>{ g.strokeStyle=col; g.lineWidth=i?6:3; g.beginPath(); g.arc(0,0,i?66:60,a/top*5.2-1.57,b/top*5.2-1.57); g.stroke(); });      // flaps, normal, caution
    ticks(n,0,5.2,Array.from({length:n+1},(_,i)=>top>260&&i%2?'':String(i*20))); needle(clamp(s.ias,0,top)/top*5.2,60,4); });
  dial(at[1],90,'',()=>{
    g.save(); g.beginPath(); g.arc(0,0,72,0,7); g.clip(); g.rotate(-s.roll); const off=s.pitch/DEG*2.4;
    g.fillStyle='#3d86d8'; g.fillRect(-120,-220+off,240,220); g.fillStyle='#8a5a32'; g.fillRect(-120,off,240,220);
    g.strokeStyle='#fff'; g.lineWidth=2; for(let d=-30;d<=30;d+=10){ const y=off-d*2.4, w=d?16:110; g.beginPath(); g.moveTo(-w,y); g.lineTo(w,y); g.stroke(); }
    g.restore(); g.strokeStyle='#ffd23f'; g.lineWidth=5; g.beginPath(); g.moveTo(-40,0); g.lineTo(-14,0); g.lineTo(0,9); g.lineTo(14,0); g.lineTo(40,0); g.stroke(); });
  dial(at[2],90,'ALTITUDE\nft',()=>{ ticks(10,0,6.2832*0.9999,['0','1','2','3','4','5','6','7','8','9']); needle(s.alt/10000*6.2832,38,6); needle((s.alt%1000)/1000*6.2832,62,3); });
  dial(at[0],262,'VERT\nSPEED',()=>{ ticks(8,-3.927,6.2832*.75,['2','1.5','1','.5','0','.5','1','1.5','2']); needle(-1.57+clamp(s.vs,-2000,2000)/2000*2.356,60,4); });
  dial(at[1],262,'HEADING',()=>{ g.save(); g.rotate(-s.hdg); g.fillStyle='#e8e8e8'; g.font='bold 17px sans-serif'; g.textAlign='center'; g.textBaseline='middle';
    for(let i=0;i<12;i++){ const a=i/12*6.2832; g.save(); g.rotate(a); g.fillText(['N','3','6','E','12','15','S','21','24','W','30','33'][i],0,-54); g.restore(); } g.restore();
    g.fillStyle='#ffd23f'; g.beginPath(); g.moveTo(0,-34); g.lineTo(9,8); g.lineTo(0,2); g.lineTo(-9,8); g.fill(); });
  s.rpm.forEach((rpm,k)=>{ if(at[2+k]) dial(at[2+k],262,s.rpm.length>1?(k?'RIGHT\nRPM':'LEFT\nRPM'):'RPM\nx100',()=>{ const n=dials.rpm/500; ticks(n,-2.4,4.8,Array.from({length:n+1},(_,i)=>String(i*5))); needle(-2.4+rpm/dials.rpm*4.8,60,4,'#ff8b5c'); }); });
  g.textAlign='center'; g.font='bold 20px sans-serif';
  if(at[0]>160){ g.fillStyle='#9aa0a8'; g.fillText('FLAPS',72,150); g.fillStyle='#8fd0ff'; g.font='bold 36px sans-serif'; g.fillText(s.flaps+'°',72,190); }
  if(at[3]&&s.gear!=null){ g.fillStyle='#9aa0a8'; g.fillText('WHEELS',at[3],50); [[0,80],[-34,128],[34,128]].forEach(([x,y])=>{ g.fillStyle=s.gear===0?'#35e06f':s.gear===1?'#16241b':'#ff4a3a'; g.beginPath(); g.arc(at[3]+x,y,15,0,7); g.fill(); g.strokeStyle='#565b63'; g.lineWidth=3; g.stroke(); }); }      // green: down and safe, red: moving, dark: up
  if(at[3]||w-at[2]<200) return;       // no room for the radios beside a fourth column
  g.fillStyle='#25282e'; g.fillRect(900,40,96,272); g.fillStyle='#9aa0a8'; g.font='bold 14px sans-serif';
  ['COM 118.30','NAV 110.50','XPDR 1200'].forEach((t,i)=>{ g.fillStyle='#07090b'; g.fillRect(906,56+i*66,84,34); g.fillStyle='#ffa940'; g.fillText(t,948,78+i*66); });
}
