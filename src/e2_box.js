/* ================= aerobatic box =================
   Five figures in a cube of air beside Home Field, judged as they are flown. Nothing is scripted: each figure is recognised
   from how the plane has turned since it was last flying level. Points come off for ending in another direction or at
   another height than it should, and for leaving the box. */
const BOX=DATA.world.box;              // {at:[x,z], half, low, high}
const FIGURES=[
  {name:'Roll', say:'Roll all the way round', touch:'Roll: hold the stick right', keys:['→'], how:'hold', tip:'Lift the nose a little first, then hold the stick hard over.'},
  {name:'Loop', say:'Fly a loop', touch:'Loop: hold the stick down', keys:['↓'], how:'hold, all the way round', tip:'Start at 120 knots or more with full power.'},
  {name:'Upside down', say:'Upside down for 5 seconds', touch:'Roll over, then stick up for 5 seconds', keys:['→','↑'], how:'half a roll, then push', tip:'Pushing keeps the nose up while you hang in the straps.'},
  {name:'Half loop', say:'Half a loop, then roll upright', touch:'Stick down to the top, then roll upright', keys:['↓','→'], how:'over the top, then roll', tip:'It ends higher, and going the other way.'},
  {name:'Pull through', say:'Roll over, then pull through', touch:'Roll over, then hold the stick down', keys:['→','↓'], how:'half a roll, then pull', tip:'It ends lower, and going the other way. Be high enough to start.'}
];
const newShow=()=>({n:0,points:[],out:0,away:0,time:0,from:null,roll:0,loop:0,over:0,most:0,least:0,inv:false,flat:false});
const inBox=p=>Math.abs(p[0]-BOX.at[0])<BOX.half&&Math.abs(p[2]-BOX.at[1])<BOX.half&&p[1]>BOX.low&&p[1]<BOX.high;
const figure=()=>game.mode==='box'&&game.show&&FIGURES[game.show.n];
function judge(a,dt){
  const s=game.show; if(!s||s.n>=FIGURES.length||a.onGround) return;
  const at=attitude(a.q), up=at.u[1], f=at.f, flat=Math.hypot(f[0],f[2])||1, head=[f[0]/flat,f[2]/flat], p=-a.w[2], q=a.w[0];
  s.time+=dt; if(inBox(a.pos)) s.away=0; else { s.out+=dt; s.away+=dt; }
  // straight, level and steady: whatever comes next is measured from here
  if(up>.9&&Math.abs(f[1])<.34&&Math.abs(p)<.35&&Math.abs(q)<.2||!s.from) Object.assign(s,{from:{head,y:a.pos[1]},roll:0,loop:0,most:0,least:0,inv:false,flat:false});
  s.roll+=p*dt; s.loop+=q*dt; s.most=Math.max(s.most,f[1]); s.least=Math.min(s.least,f[1]);
  if(up<-.6){ s.inv=true; if(Math.abs(f[1])<.5) s.flat=true; }
  s.over=up<-.55?s.over+dt:0;
  const same=head[0]*s.from.head[0]+head[1]*s.from.head[1], off=Math.acos(clamp(Math.abs(same),0,1))/DEG, rise=a.pos[1]-s.from.y, level=up>.86&&Math.abs(f[1])<.5;
  let lost=null;
  if(s.n===0&&Math.abs(s.roll)>5.9&&level&&same>.5) lost=off*1.3+Math.max(0,Math.abs(rise)-15)*.5;
  if(s.n===1&&s.loop>5.2&&s.most>.8&&s.least<-.8&&s.inv&&level&&same>.5) lost=off*1.3+Math.max(0,Math.abs(rise)-20)*.35;
  if(s.n===2&&s.over>=5) lost=Math.max(0,Math.abs(rise)-20)*.4;
  if(s.n===3&&s.most>.8&&level&&same<-.5&&rise>40) lost=off*1.3;
  if(s.n===4&&s.flat&&s.least<-.8&&s.most<.75&&level&&same<-.5&&rise<-40) lost=off*1.3;
  if(lost===null) return;
  const got=Math.round(clamp(100-lost,30,100)); s.points.push(got); s.n++; s.from=null; s.over=0; sound.ding();
  const next=FIGURES[s.n]; toast(FIGURES[s.n-1].name+' · '+got+' points'+(next?' · next: '+next.name.toLowerCase():'')); if(!next) routine(s);
}
function routine(s){
  const off=Math.min(100,Math.round(s.out*4)), sum=Math.max(0,s.points.reduce((a,b)=>a+b,0)-off), x=SCORE[game.rank], pts=Math.round(sum*x), old=bests('box',game.rank)[S.plane]||0;
  if(pts>old){ saveBest('box',game.rank,pts); showBest(); }
  crashes=0;
  showResult(sum>=430?'What a show':sum>=330?'A good routine':'Routine complete',FIGURES.map((f,i)=>f.name+' '+s.points[i]).join(', ')+'.'+(off?' Outside the box: −'+off+'.':''),true,'Score '+pts+(x===1?'':' (×'+x+' for '+LEVEL_NAMES[LEVELS[game.rank]]+')')+(pts>old?old?' · your best yet':'':' · best '+old));
}
// the edges of the box as lines of even width, in short pieces so the ones beside the plane can be drawn too
function boxLines(vp,bright){
  const out=[], [x,z]=BOX.at, h=BOX.half, c=[]; for(const y of [BOX.low,BOX.high]) for(const [u,v] of [[-1,-1],[1,-1],[1,1],[-1,1]]) c.push([x+u*h,y,z+v*h]);
  const clip=p=>[0,1,2,3].map(r=>vp[r]*p[0]+vp[4+r]*p[1]+vp[8+r]*p[2]+vp[12+r]);
  for(let i=0;i<4;i++) for(const [a,b] of [[i,(i+1)%4],[i+4,(i+1)%4+4],[i,i+4]]) for(let k=0;k<24;k++){
    const p=clip(add(mul(c[a],1-k/24),mul(c[b],k/24))), q=clip(add(mul(c[a],1-(k+1)/24),mul(c[b],(k+1)/24))); if(p[3]<8||q[3]<8) continue;
    const dx=(q[0]/q[3]-p[0]/p[3])*W, dy=(q[1]/q[3]-p[1]/p[3])*Hh, l=Math.hypot(dx,dy)||1, nx=-dy/l*1.3*2/W, ny=dx/l*1.3*2/Hh, P=[1,-1].map(t=>[p[0]+nx*t*p[3],p[1]+ny*t*p[3],p[2],p[3],...bright,.5]), Q=[1,-1].map(t=>[q[0]+nx*t*q[3],q[1]+ny*t*q[3],q[2],q[3],...bright,.5]);
    out.push(...P[0],...P[1],...Q[0],...Q[0],...P[1],...Q[1]);
  }
  return new Float32Array(out);
}
