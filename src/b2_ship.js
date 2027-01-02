/* ================= the aircraft carrier =================
   It is out at sea only in the flights that use it. A place on it is [u, s]: metres to the right of the middle of the deck, and metres
   towards the stern. Planes leave over the bow and land over the stern. Its measures come from its model file, its place from the world file. */
const SHIP=DATA.world.ship, DECK=SHIP.deck;
const ship={on:false, pos:[0,0,0], hdg:0, c:1, s:0, v:0, pace:0, sailed:0, still:false,          // v: how fast it sails, m/s, and pace: how fast it means to; still: keeps it where it is, for the tests
  field:{id:'ship',name:'the carrier',label:'Carrier',ship:true,elev:DECK.top,len:DECK.stern-DECK.bow,w:2*DECK.half,touch:SHIP.touch,towerView:SHIP.towerView}};
function putShip(on){
  ship.on=on; ship.pos=[SHIP.at[0],0,SHIP.at[1]]; ship.hdg=SHIP.heading*DEG; ship.c=Math.cos(ship.hdg); ship.s=Math.sin(ship.hdg);
  ship.v=ship.pace=0; ship.sailed=0; ship.field.x=ship.pos[0]; ship.field.z=ship.pos[2];
}
// It sails into the wind, slower when there is enough of that already, and comes to rest at the end of its stretch of open water
function setSail(){ if(ship.on&&!ship.still) ship.v=ship.pace=clamp(SHIP.knots+6-(weather.on?weather.speed*KT:0),SHIP.knots*.45,SHIP.knots)/KT; }
function sail(dt){
  if(!ship.on||!ship.v) return;
  if(S.crashed&&carried(S)){ ship.v=0; return; }          // a wreck on the deck stays where it is
  const left=SHIP.range-ship.sailed, d=ship.v*dt, f=shipWay(); ship.v=left<1?0:Math.min(ship.pace,Math.sqrt(left*.05)+.1);
  ship.sailed+=d; ship.pos[0]+=f[0]*d; ship.pos[2]+=f[2]*d; ship.field.x=ship.pos[0]; ship.field.z=ship.pos[2];
}
// On the deck and close above it, a plane is flown as if the ship stood still and the air came towards it: brakes, wheels, wires and the
// launcher then need to know nothing about sailing. Afterwards it gets the speed of the ship back
const carried=a=>{ if(!ship.on||!ship.v||a.afloat||a.pos[1]<DECK.top-3||a.pos[1]>DECK.top+30) return false; const [u,s]=shipSide(a.pos); return Math.abs(u)<80&&s>-170&&s<200; };
function onShip(a,dt,move){
  if(!carried(a)) return move();
  const W=mul(shipWay(),ship.v), wind=a.wind, d=mul(W,dt), on=a.onGround; a.vel=sub(a.vel,W); a.wind=sub(wind||[0,0,0],W);
  move(); a.wind=wind; if(a.crashed) return;
  a.vel=add(a.vel,W); a.pos=add(a.pos,d); if(a.safe&&(on||a.onGround)) a.safe.pos=add(a.safe.pos,d); if(a.landing) a.landing.from=[a.landing.from[0]+d[0],a.landing.from[1]+d[2]];
}
const shipSide=p=>{ const dx=p[0]-ship.pos[0], dz=p[2]-ship.pos[2]; return [dx*ship.c+dz*ship.s, dz*ship.c-dx*ship.s]; };
const shipSpot=(u,s,y)=>[ship.pos[0]+u*ship.c-s*ship.s, y, ship.pos[2]+u*ship.s+s*ship.c];
const shipWay=()=>[ship.s,0,-ship.c];                   // the way it points
const fields=()=>ship.on?[...AIRPORTS,ship.field]:AIRPORTS;
const deckHalf=s=>DECK.half-3.2*Math.pow(clamp((-96-s)/32,0,1),1.6)-2.2*Math.pow(clamp((s-108)/20,0,1),1.5);       // narrower towards both ends
const deckTop=s=>DECK.top-.95*Math.pow(clamp((s-DECK.stern+7)/7,0,1),2)-.35*Math.pow(clamp((DECK.bow+5-s)/5,0,1),2);       // flat, but rounded down at both ends
// Is a point above the deck, or only just under it? Anything lower is beside the ship, over the water
function overDeck(p){
  if(!ship.on||p[1]<DECK.top-2.5) return false;
  const [u,s]=shipSide(p); return s>=DECK.bow&&s<=DECK.stern&&(Math.abs(u)<=deckHalf(s)||DECK.extra.some(e=>u>e[0]&&u<e[1]&&s>e[2]&&s<e[3]));
}
// the solid surface under a point: the deck, the land, or the sea bed (below 0)
const landAt=p=>overDeck(p)?deckTop(shipSide(p)[1]):terrainHeight(p[0],p[2]);
const floorAt=p=>Math.max(0,landAt(p));
const normalAt=p=>overDeck(p)?[0,1,0]:terrainNormal(p[0],p[2]);
const surfaceOf=p=>overDeck(p)?ship.field:onRunway(p[0],p[2]);
const roughAt=p=>overDeck(p)?0:slopeAt(p[0],p[2]);
// the hull under the deck, and what stands on it
function insideShip(x,y,z,pad){
  const [u,s]=shipSide([x,y,z]);
  if(Math.abs(u)>40||Math.abs(s)>140) return null;
  if(y<DECK.top-1.4&&s>DECK.bow+5-pad&&s<DECK.stern-6+pad&&Math.abs(u)<Math.min(deckHalf(s)-1,y<11?4+(s-DECK.bow)*.25:99)+pad) return {what:'ship',top:DECK.top};
  for(const b of SHIP.solid) if(y<b.top+pad&&Math.abs(u-b.at[0])<b.size[0]/2+pad&&Math.abs(s-b.at[1])<b.size[1]/2+pad) return {what:'ship',top:b.top};
  return null;
}
// Coming in to land on it: heights count from the deck then, and it is no water landing
function nearShip(a){
  if(!ship.on) return false;
  const [u,s]=shipSide(a.pos); return s>DECK.bow&&s<3200&&Math.abs(u)<60+Math.max(0,s)*.18&&dot(attitude(a.q).f,shipWay())>.7;
}
const floorFor=a=>nearShip(a)?DECK.top:floorAt(a.pos);

/* ---------- the launcher and the wires ---------- */
const LAUNCH={wait:.8, over:1.15, easy:1.35, nose:8, help:4}, WIRE={run:50, high:{level:1.7,easy:1.1}, low:.5, least:4, hook:3};      // seconds at full power, times the lift-off speed (and on the easy levels), degrees, seconds of help; metres to stop in, how low the hook must be on the easy levels and on the others, the least speed, how far back it hangs
function deckGear(a,dt){
  if(!ship.on||a.crashed||a.afloat) return;
  const f=shipWay(), [u,s]=shipSide(a.pos), was=a.deckS; a.deckS=s;
  const high=a.pos[1]-DECK.top-(modern(a)?gearOf(a.def).height:a.def.gearHeight), along=v=>{ a.vel[0]=f[0]*v; a.vel[2]=f[2]*v; };
  if(a.shoe){
    const g=a.shoe, V=a.def.speeds.liftOff*(modern(a)?LAUNCH.over:LAUNCH.easy)/KT, ahead=weather.on?-dot(a.wind||f,f)-ship.v:0, need=V-ship.v-clamp(ahead*.6,0,6); a.w[1]=0;          // sailing and the wind give it some of its speed, so it lets go earlier
    if(high>.02) a.vel[1]=Math.min(a.vel[1],0);
    if(!g.go){       // held still until the engine has given full power for a moment
      along(0); [a.pos[0],,a.pos[2]]=shipSpot(...g.at,0); g.t=a.thr>.9?g.t+dt:0;
      if(g.t>LAUNCH.wait){ g.go=true; sound.clank(a.pos,.9); }
      return;
    }
    if(!modern(a)){ const at=attitude(a.q); a.q=qEuler(at.hdg,Math.max(at.pitch,LAUNCH.nose*DEG*smooth(.72,1,g.v/need)),at.roll); }      // the easy levels leave the deck with the nose already up
    g.v+=V*V/2/(DECK.track[0]-DECK.track[1])*dt; along(g.v);
    if((g.steam-=g.v*dt)<0){ g.steam=3; const p=shipSpot(rnd(.4,-.4),s+2,DECK.top+.2); FX.puff({p,v:[rnd(.6,-.6),rnd(1.2,.4),rnd(.6,-.6)],life:rnd(2.6,1.4),s0:.5,s1:rnd(3.4,2),a:.34,col:[.86,.88,.9],drag:1.5,rise:.5,fadeIn:.05}); }
    if(s<=DECK.track[1]||g.v>=need){ a.shoe=null; a.away=modern(a)?0:LAUNCH.help; sound.clank(a.pos,.6); }
    return;
  }
  if(a.away>0){     // the easy levels keep the nose up for the first seconds, until somebody takes the stick
    a.away-=dt; if(Math.abs(a.ctl.pitch)>.05) a.away=0; else a.w[0]+=((LAUNCH.nose*DEG-attitude(a.q).pitch)*2.5-a.w[0])*Math.min(1,6*dt);
  }
  if(a.wire){       // it pays out and stops the plane evenly, whatever the engine does
    const w=a.wire; w.v=Math.max(0,w.v-w.slow*dt); const side=(a.vel[0]*ship.c+a.vel[2]*ship.s)*Math.exp(-3*dt);
    along(w.v); a.vel[0]+=ship.c*side; a.vel[2]+=ship.s*side; if(high>.05) a.vel[1]=clamp(a.vel[1],-1.4,-.5);
    if(a.landing) a.landing.wire=w.n;
    if(w.v<.4&&high<.1){ a.wire=null; a.thr=0; }
    return;
  }
  if(a.landing&&!a.landing.shown&&s>DECK.stern-16&&a.thr<.5) a.vel[1]=Math.min(a.vel[1],.8);          // touching the rounded end of the deck nudges it up, no more
  const level=handling(a)==='level', v=dot(a.vel,f);
  if(was==null||!a.flown||a.gearAt>.5||v<WIRE.least||Math.abs(u)>DECK.half-2.2||high>(WIRE.high[handling(a)]||WIRE.low)||high<-1||a.landing&&a.landing.shown) return;
  const hook=s+WIRE.hook, last=was+WIRE.hook;
  let n=DECK.wires.findIndex(w=>w<=last&&w>hook);
  if(n<0&&level&&hook<DECK.wires[DECK.wires.length-1]+6&&hook>-20) n=DECK.wires.reduce((b,w,i)=>Math.abs(w-hook)<Math.abs(DECK.wires[b]-hook)?i:b,0);       // Relaxed: one always rises to meet the hook
  if(n<0) return;
  a.wire={n:DECK.wires.length-n,v,slow:v*v/2/WIRE.run}; sound.clank(a.pos,.8); if(a===S) toast('Caught wire '+a.wire.n);
}
// back on the launcher, mended and with full tanks
function relaunch(a){ place(a,DATA.world.starts.deck); if(fight.on) arm(a); if(a===S){ cam.dir=attitude(a.q).f; cam.up=[0,1,0]; cam.lift=null; setFailure(); } }

/* ---------- how it looks ---------- */
function drawShip(prog,eye,fov,level){
  const M=MODELS[SHIP.model]; if(!ship.on||!M) return;
  const d=Math.max(1,Math.hypot(ship.pos[0]-eye[0],eye[1],ship.pos[2]-eye[2])-100), shoe=S.shoe?shipSide(S.pos)[1]-DECK.track[0]:0, moves={shoe:mT([0,0,shoe])};
  for(const n of ['radar','radar2']){ const p=M.parts[n]; moves[n]=hinge(...p.hinge,T*p.gain); }
  drawAircraft(prog,M,level==null?lodFor(M,d,fov):M.lods[level],mModel(qEuler(ship.hdg,0,0),ship.pos),moves,null,null);
}
// lamps along the deck, and the light that shows the way down: a yellow lamp above the green row is too high, a red one below it too low
function shipLamps(eye){
  if(!ship.on) return;
  const lamp=(p,c,k,least=.5,far=.0045)=>{ const d=len(sub(p,eye)), s=Math.max(least,d*far); sprite(3,p,s,s,0,...c,k); }, dark=TIME===GOLD?1.7:.7;
  for(let s=DECK.bow+6;s<=DECK.stern-2;s+=15.3) for(const t of [-1,1]) lamp(shipSpot(t*(deckHalf(s)-.3),s,DECK.top+.15),[1,.86,.55],dark);
  lamp(shipSpot(SHIP.mast[0],SHIP.mast[2],SHIP.mast[1]),[1,.12,.06],dark*1.4,.6);
  const [x,y,z]=SHIP.ball, at=shipSpot(x,z,y), d=len(sub(at,eye)), [,s]=shipSide(S.pos); if(shipSide(eye)[1]<z||d>4500) return;
  const gap=Math.max(.95,d*.0068), ang=Math.atan2(S.pos[1]-S.def.gearHeight-DECK.top,Math.max(1,s-DECK.stern+ship.field.touch))/DEG, off=clamp((ang-3)/.8,-1,1);
  for(const k of [-3,-2,2,3]) lamp(shipSpot(x+k*gap,z+1,y),[.1,1,.4],2.6,.9,.0075);
  const low=off<-.55; if(!low||T%.5<.32) lamp(shipSpot(x,z+1.1,y+off*gap*(low?1.35:2.2)),low?[1,.04,.02]:[1,.66,.08],low?6:3.4,1.2,low?.014:.0105);
}
