/* ================= aircraft and flight ================= */
const AIR={rho:1.225, g:9.81};
const PLANES=DATA.planes;            // every plane definition, by id
// Each aircraft owns its state, its controls and its damage. `def` holds the numbers it flies by, `model` how it looks.
function newAircraft(id){ const a={ctl:{pitch:0,roll:0,yaw:0}}; become(a,id); return refresh(a); }
function become(a,id){ a.plane=id; a.def=PLANES[id]; const M=MODELS[look(a.def)]; a.model=M&&a.def.arms&&a.def.enemy?armed(M):M; a.flaps=Math.min(a.flaps||0,a.def.flaps.length-1); return a; }
function refresh(a){
  Object.assign(a,{pos:[0,0,0], q:[0,0,0,1], vel:[0,0,0], w:[0,0,0], thr:0, flaps:0, brake:false, onGround:false, crashed:false, stall:false, airTime:0, accY:0,
    landing:null, shoe:null, wire:null, away:0, deckS:null, time:0, flown:false, alpha:0, gload:1, slip:0, flapAng:0, turned:a.def.shape?a.def.shape.props.map(()=>0):[0], paint:a.paint||0, gearUp:false, gearAt:0, safe:null, lastBump:-9, holdStick:0, assist:true, lost:new Set(), wreck:null, afloat:null, pushed:0, wild:0,
    trim:0, hold:null, fuel:fuelOf(a.def), out:'', dead:null, strain:0, over:'', wind:null, swirl:0, margin:1, wing:null, broken:false, ease:null, air:null, floor:-1e9,
    knocks:0, lastHit:-99, spare:-9, right:null, rough:0, firing:false, hurt:null, downed:null, burning:false, rounds:0, rockets:0, turrets:null, foe:null, alarm:-9, struck:-9, hitAt:-9});
  a.ctl.pitch=a.ctl.roll=a.ctl.yaw=0;
  return a;
}
const fuelOf=d=>d.shape?d.shape.fuel:0;
const S=newAircraft(DATA.first);     // the player's own
const ctl=S.ctl;                     // smoothed control surfaces
const aircraft=[S];                  // everything that flies
const game={mode:'takeoff', ring:0, ringStart:null, ringTime:null, prevSide:null, rank:NORMAL, failAt:0};
let assist=true;
const toLand=()=>['landing','strip','engine','trap'].includes(game.mode);       // flights that start on the way down to a runway or the ship
const homeField=()=>{ const st=DATA.world.starts[game.mode]; return st.ship?ship.field:fieldById(st.field); };        // where they land

// put an aircraft at one of the places in the world file
function place(a,st){
  const d=a.def, V0=st.as?d.starts[st.as].speed:0, near=st.ship&&st.glide?clamp(1-(ship.v+(weather.on?weather.speed*1.2:0))/V0,.4,1):1;          // behind a ship that sails away, into the wind, a slow plane starts closer
  const f=st.ship?ship.field:st.field?fieldById(st.field):{x:0,z:0,elev:0}, [x,,z]=st.ship?shipSpot(st.at[0],st.at[1]-(st.glide||0)*(1-near),0):[f.x+st.at[0],0,f.z+st.at[1]], hdg=st.heading*DEG+(st.ship?ship.hdg:0);
  const how=st.as?d.starts[st.as]:{speed:0,pitch:0,power:0,flaps:0}, {speed,pitch}=how;
  const y = st.atLeast ? Math.max(st.atLeast,surfaceHeight(x,z)+st.above) : st.height ? f.elev+st.height : f.elev+d.gearHeight+(st.glide?Math.tan(3*DEG)*st.glide*near:0);
  refresh(a);
  a.pos=[x,y,z]; a.q=qEuler(hdg,pitch,0); a.thr=how.power; a.flaps=how.flaps; a.holdStick=how.stick||0;
  a.gearUp=how.wheels==='up'; a.gearAt=+a.gearUp;
  if(st.dead!=null&&d.shape.props.length>1) a.dead=d.shape.props.map((_,i)=>+(i!==st.dead));
  const gamma = st.glide ? -3*DEG : st.as==='dive' ? pitch : 0;
  a.vel=[Math.sin(hdg)*Math.cos(gamma)*speed, Math.sin(gamma)*speed, -Math.cos(hdg)*Math.cos(gamma)*speed];
  a.onGround=!speed; a.airTime=a.onGround?0:10; a.flown=!a.onGround;
  if(modern(a)) ready(a,gamma);
  if(weather.on&&speed){ windAt(a,a.pos[1]-floorAt(a.pos)); a.vel=add(a.vel,a.wind); }      // the start speed is through the air
  if(st.launch) a.shoe={at:st.at,t:0,v:0,steam:0,go:false};
  if(a.onGround){ a.safe={pos:[...a.pos],q:[...a.q]}; a.floor=a.pos[1]; ease(a,0); if(st.ship) a.vel=mul(shipWay(),ship.v); }
  return a;
}
const freshWind=hdg=>ship.on?newWeather(ship.hdg,.25):newWeather(hdg);          // a carrier is turned into the wind
function reset(mode){
  Object.assign(game,{mode, ring:0, ringStart:null, ringTime:null, prevSide:null, rank:rankOf(rules,fighting(mode)), show:mode==='box'?newShow():null});
  FX.reset(); aircraft.length=1; document.body.classList.remove('crashed');
  putShip(!!DATA.world.starts[mode].ship);
  freshWind(DATA.world.starts[mode].heading*DEG); setSail(); place(S,DATA.world.starts[mode]); setFailure();
  fight.on=false; clearGuns(); if(fighting(mode)) beginFight();
  cam.dir=attitude(S.q).f; cam.up=[0,1,0]; cam.lift=null;
}

// Taxiing into something is a knock, not a fireball: below this speed, on the ground, the plane stops and rolls back.
const BUMP_SPEED=15;                                   // m/s, about 30 knots
const slowOnGround=a=>len(a.vel)<BUMP_SPEED && a.airTime<.6 && a.safe;
const slopeAt=(x,z)=>{ const h=terrainHeight(x,z); return Math.hypot(terrainHeight(x+8,z)-h, terrainHeight(x,z+8)-h)/8; };
const BUMPS={tree:'Bumped a tree', building:'Bumped a building', plane:'Bumped a parked plane', truck:'Bumped the fuel truck', pole:'Bumped the windsock', water:'That\u2019s water', slope:'Too steep here', ship:'Bumped the ship'};
const HIT={building:'a building', plane:'a parked plane', truck:'the fuel truck', pole:'the windsock', ship:'the ship'};
function bump(a,what){
  const v=[a.vel[0],0,a.vel[2]], sp=len(v), f=attitude(a.q).f;
  const back = sp>.3 ? mul(v,-1/sp) : norm([-f[0],0,-f[2]]);
  if(a.time-a.lastBump>1){
    if(what==='water'){ FX.splash(a.pos[0]-back[0]*2.5, a.pos[2]-back[2]*2.5); sound.splash(a.pos); } else sound.clank(a.pos,.7);
    if(a===S) toast(BUMPS[what]+' \u00b7 add power and steer away');
  }
  a.lastBump=a.time;
  a.pos=[...a.safe.pos]; a.q=[...a.safe.q]; a.vel=mul(back,clamp(sp*.35,2.5,4.5));
  a.w=[0,0,0]; a.thr=0; a.onGround=true; a.airTime=0; a.accY=0; a.ease=null;
}

let crashes=0;                 // in a row, without a landing in between
function crash(a,why,kind,hit){
  if(a.crashed||a===S&&spared(a,why,kind,hit)) return;
  a.crashed=true;
  const vel=[...a.vel], pos=[...a.pos];
  if(!kind) kind=landAt(pos)<0?'water':'ground';
  a.wreck=FX.crash({model:a.model,paint:schemeOf(a),how:a.def.wreck,pos,q:[...a.q],vel,kind,lost:a.lost},S.wreck);
  a.vel=[0,0,0]; a.w=[0,0,0]; a.thr=0;
  if(a===S){ document.body.classList.add('crashed'); startCrashCam(vel); }
  sound.boom(a.wreck.impact,1,kind==='water');
  if(a!==S) return;
  if(fight.on){ const [title,text,score]=fightEnd(a.downed?shotDown(a.downed.by):why); crashes+=1; return showResult(a.downed||fight.kind==='waves'?title:'Crashed',text,false,score); }
  if(a.broken) why='A wing broke off in the air. You got out by parachute.';
  if(game.mode==='crash') why='Impact at '+Math.round(len(vel)*KT)+' knots. That one was on purpose.';
  crashes+=game.mode==='crash'?0:1;
  showResult('Crashed', why, false);
}

// one tick of the whole world
function step(dt){
  const flying=!S.crashed;
  weather.t+=dt; if(fight.on) pilots(dt);
  for(const a of aircraft){ if(!a.crashed){ windAt(a,a.pos[1]-floorAt(a.pos)); engines(a,dt); undercarriage(a,dt); } onShip(a,dt,()=>{ fly(a,dt); deckGear(a,dt); }); if(a.right) upright(a,dt); ease(a,dt); }
  sail(dt);
  if(fight.on) combat(dt);
  if(flying && game.mode==='rings') rings();
  if(flying && game.mode==='box') judge(S,dt);
}
// wheels that fold away: four seconds up or down. On Relaxed they look after themselves
function undercarriage(a,dt){
  if(!a.def.retract) return;
  if(a===S&&rules.handling==='level'&&!a.onGround){
    const v=shown(a)*KT, near=a.def.speeds.approach, h=a.pos[1]-floorFor(a), sea=overSea(a); if(h>70&&v>near+14||sea) a.gearUp=true; else if(h<45||v<near+6) a.gearUp=false;
  }
  a.gearAt=clamp(a.gearAt+(a.gearUp?dt:-dt)/4,0,1);
}
function moveWheels(){
  if(paused||S.crashed||!S.def.retract) return;
  if(S.onGround) return toast('The wheels stay down on the ground');
  S.gearUp=!S.gearUp; toast(S.gearUp?'Wheels up':'Wheels down'); sound.clank(S.pos,.35);
}
// nothing but water for the next half minute of gliding, so the wheels are better up
const overSea=a=>{ if(a.pos[1]>140||nearShip(a)) return false; const f=attitude(a.q).f; for(let k=0;k<=12;k++) if(terrainHeight(a.pos[0]+f[0]*k*110,a.pos[2]+f[2]*k*110)>-.3) return false; return true; };
// how much of its power is left, and which way the working engines push the nose: 1 = all of it on the right, turning it left
const powerLeft=a=>a.dead?a.dead.reduce((p,q)=>p+q,0)/a.dead.length:1;
const uneven=a=>a.dead?a.dead.reduce((p,q,i)=>p+q*Math.sign(a.def.shape.props[i].at[0]),0):0;
// Easy handling: one set of totals for the whole plane. The other levels work it out from the plane's shape, in e1_physics.js
function fly(a,dt){
  if(a.crashed) return;
  if(a.afloat) return a.afloat.land?slide(a,dt):adrift(a,dt);
  if(modern(a)) return flyReal(a,dt);
  const d=a.def, L=d.lift, D=d.drag, E=d.engine, C=d.handling, G=d.ground, ctl=a.ctl;
  a.time+=dt;
  const va=a.wind?sub(a.vel,a.wind):a.vel, at=attitude(a.q), V=len(va);          // what counts is the speed through the air
  const vb=qRot(qConj(a.q),va);
  const alpha = V>2 ? Math.atan2(-vb[1],-vb[2]) : at.pitch;
  const beta = V>2 ? Math.asin(clamp(vb[0]/V,-1,1)) : 0;
  a.alpha=alpha; a.slip=beta;
  const ground=floorAt(a.pos), agl=a.pos[1]-ground-d.gearHeight;
  const flap=d.flaps[a.flaps];

  // --- aerodynamics
  const aS=L.stallAngle, low=L.lowAngle;
  const wing=Math.abs(alpha)>Math.PI/2 ? 0 : alpha;
  let cl=L.atZero+flap.lift+L.perRadian*clamp(wing,low,aS), cdStall=0;
  if(wing>aS){ cl=Math.max(L.stallFloor, L.atZero+flap.lift+L.perRadian*aS-(wing-aS)*L.stallDrop); cdStall=(wing-aS)*D.stalled; }
  if(wing<low) cl=Math.max(L.lowFloor, cl+(low-wing)*L.lowRise);
  if(agl<L.groundHeight) cl*=1+L.groundBoost*(1-Math.max(agl,0)/L.groundHeight);       // ground effect
  const cd=D.atZero+flap.drag+(D.gear||0)*(1-a.gearAt)+D.induced*cl*cl+cdStall+D.slip*beta*beta+(Math.abs(alpha)>.6?D.broadside:0);
  const qS=.5*AIR.rho*V*V*d.wingArea, weight=d.mass*AIR.g;
  let F=[0,0,0], lift=0;
  if(V>1){
    const vd=mul(vb,1/V);
    const ld=norm(cross([1,0,0],vd));
    lift=qS*cl;
    F=add(mul(ld,lift), mul(vd,-qS*cd));
    F[0]-=qS*D.sideForce*beta;
  }
  if(!a.out) F[2]-=a.thr*powerLeft(a)*Math.min(E.thrust,E.power/Math.max(V,1));
  const Fw=qRot(a.q,F);
  a.gload=lift/weight;
  Fw[1]-=weight;
  const acc=mul(Fw,1/d.mass);
  a.accY=acc[1];

  // --- control inputs (with optional assist)
  let de=ctl.pitch, da=ctl.roll, dr=ctl.yaw;
  if(a.holdStick && Math.abs(de)<.05) de=a.holdStick;
  const level=a===S&&rules.handling==='level'&&!empty(a), helped=level||(a===S?assist&&!empty(a):a.assist);
  // An aerobatic plane goes right round if the stick is held hard over (at once in the box, elsewhere after a moment at the usual
  // limit), loops if it is fast and high enough, and then the help holds whichever way up it is
  let wild=false, over=false;
  if(d.aerobatic && !a.onGround){
    a.pushed=Math.abs(ctl.roll)>.6?a.pushed+dt:0; if(a.pushed>(game.mode==='box'?0:.7)||Math.abs(ctl.pitch)>.6&&V>46&&agl>90) a.wild=.5; else a.wild=Math.max(0,a.wild-dt);
    over=at.u[1]<-.3; wild=a.wild>0||over;
  }
  // A fighter turns as steeply as the pull needs to stay level, and keeps its bank while the stick is held back. A pull with the wings level is a loop
  const sharp=helped&&d.nimble&&!a.onGround, steep=sharp?clamp(Math.acos(1/Math.max(a.gload,1.05))/DEG+6,62,84)*DEG:50*DEG;
  if(sharp){ a.pushed=Math.abs(ctl.pitch)>.6?a.pushed+dt:0; a.wild=a.pushed>(level?.9:0)&&V>55&&agl>90&&(Math.abs(at.roll)<35*DEG&&Math.abs(ctl.roll)<.4||a.wild>0&&Math.abs(at.f[1])>.4)?.5:Math.max(0,a.wild-dt); over=at.u[1]<-.3; wild=a.wild>0||over; }
  if(helped && !a.onGround){
    const bank=over?at.roll-Math.sign(at.roll)*Math.PI:at.roll;
    if(wild&&Math.abs(at.f[1])>.8){ if(Math.abs(da)<.05) da=clamp(a.w[2]*.25,-.45,.45); }
    else if(Math.abs(da)<.05) da=clamp(-bank*(sharp&&ctl.pitch>.3&&!over?.08:1.1)+a.w[2]*.25,-.45,.45);
    else if(wild){}
    else if(sharp){ const soon=Math.abs(bank)-Math.sign(bank)*a.w[2]*.22; if(soon>steep&&da*bank>0) da=-Math.sign(bank)*clamp((soon-steep)/(20*DEG),0,.6); }
    else if(Math.abs(bank)>steep && da*bank>0) da*=clamp(1-(Math.abs(bank)-steep)/(12*DEG),0,1) || -.1;
    if(Math.abs(bank)<65*DEG&&!wild) de=clamp(de+.45*(1/Math.cos(bank)-1),-1,1);
    if(over&&Math.abs(ctl.pitch)<.05&&Math.abs(ctl.roll)<.05&&Math.abs(at.f[1])<.7) de=clamp(a.vel[1]*.05+at.f[1]*1.2-a.w[0]*.5-.25,-.8,.5);
  }
  const held=helped&&(wild||sharp);
  if(sharp&&!wild&&!a.holdStick){         // let go and it settles into level flight, at once on Relaxed; there the nose also stays below 40 degrees until a pull is meant as a loop
    if(Math.abs(ctl.pitch)<.05) de=clamp(de+(level?-a.vel[1]*.05-at.pitch*.6:-a.vel[1]*.012-at.pitch*.3)-a.w[0]*.8,-.5,.5); if(level) de-=clamp((at.pitch-.7)*4,0,1.6)-clamp((-.8-at.pitch)*4,0,1.2);
  }
  if(held) de-=clamp((alpha-(L.warnAngle-.03))*9,0,1.4)-clamp((-alpha+L.lowAngle*.8)*9,0,1.4);
  else if(level && !a.onGround){          // Relaxed: let go and it flies level by itself, and it will not be pulled into a stall
    if(Math.abs(ctl.pitch)<.05 && !a.holdStick) de=clamp(de+(-a.vel[1]*.07-at.pitch*.35)-a.w[0]*.8,-.5,.5);
    de+=clamp((-.6-at.pitch)*4,0,1.2)-clamp((at.pitch-.35)*4,0,1.6)-clamp((alpha-(L.warnAngle-.06))*9,0,1.4);
  }
  if(C.mostG&&!a.onGround) de-=clamp((Math.abs(a.gload)-C.mostG)*.5,0,1.6)*Math.sign(a.gload);          // its stick gets heavy before the wings are in danger
  const vr=V/C.speed, eta=Math.min(vr*vr,C.most), damp=Math.max(vr,C.leastDamping);
  const pitchAcc = eta*(C.pitch*de - C.pitchStability*clamp(alpha-C.trimAngle,-.5,.5)) - C.pitchDamping*damp*a.w[0];

  if(a.onGround){
    let e={p:at.pitch, h:at.hdg, r:at.roll};
    a.w[0]+=(pitchAcc - (e.p>.002?G.noseDrop:0))*dt;
    e.p+=a.w[0]*dt;
    if(e.p<=0){ e.p=0; a.w[0]=Math.max(0,a.w[0]); }
    if(e.p>G.noseUpMost){ e.p=G.noseUpMost; a.w[0]=Math.min(0,a.w[0]); }
    e.r*=Math.exp(-7*dt);
    const steer=clamp(ctl.yaw+ctl.roll,-1,1);
    const turn=steer*(G.steering*clamp(Math.max(V/5, a.thr>.05&&!a.out?.45:0),0,1)/(1+V/14));   // with some power on, it can pivot from a standstill
    e.h+=turn*dt; a.w[1]=-turn; a.w[2]=0;
    a.q=qEuler(e.h,e.p,e.r);
  } else {
    // angular accelerations in body axes: x = pitch up, y = yaw left, z = roll left
    const p=-a.w[2], r=-a.w[1];
    let pAcc = eta*(C.roll*da - C.rollFromSlip*beta) - C.rollDamping*damp*p;
    // one engine pushes the nose round; Relaxed holds most of that by itself
    const swing=a.dead&&!a.out?uneven(a)*a.thr*(level?.1:.45):0;
    const rAcc = eta*(C.yaw*dr + C.yawStability*beta) - C.yawDamping*damp*r - swing;
    let qAcc=pitchAcc;
    if(alpha>aS){ qAcc-=(alpha-aS)*C.stallNoseDrop; pAcc+=Math.sin(a.time*5.3)*(alpha-aS)*C.stallWobble; }
    a.w[0]+=qAcc*dt; a.w[1]+=-rAcc*dt; a.w[2]+=-pAcc*dt;
    const h=dt/2;
    a.q=qNorm(qMul(a.q,[a.w[0]*h,a.w[1]*h,a.w[2]*h,1]));
  }

  // --- integrate position
  a.vel=add(a.vel,mul(acc,dt));
  if(a.onGround){
    const na=attitude(a.q);
    const fh=norm([na.f[0],0,na.f[2]]), rh=[-fh[2],0,fh[0]];
    let fwd=dot(a.vel,fh), side=dot(a.vel,rh);
    const normal=Math.max(0,weight-lift)/d.mass, on=surfaceOf(a.pos);
    const mu=G.rolling+(a.brake?G.brakes:0)+(on?on.dirt?.02:0:.06)+(fwd<-.1?.16:0);   // a roll backwards dies out quickly
    fwd=Math.sign(fwd)*Math.max(0,Math.abs(fwd)-mu*normal*dt);
    side*=Math.exp(-8*dt*clamp(normal/AIR.g*2,0,1));
    a.vel=[fh[0]*fwd+rh[0]*side, a.vel[1], fh[2]*fwd+rh[2]*side];
  }
  a.pos=add(a.pos,mul(a.vel,dt));
  contact(a,dt);
  if(a.afloat) return;
  if(!a.crashed) collide(a);
  // the last clear spot on dry, gentle ground: where a bump puts the plane back
  if(a.airTime>.6) a.safe=null;          // properly airborne, so that spot is old news
  if(!a.crashed && a.onGround && landAt(a.pos)>=.1 && roughAt(a.pos)<=.45) a.safe={pos:[...a.pos],q:[...a.q]};
  a.stall = !a.onGround && alpha>(held?L.stallAngle:L.warnAngle) && V>5;       // in a figure the help holds it at the edge, which is no stall
  if(!a.crashed) strain(a,V,a.gload,a.gload,dt);
}

function contact(a,dt){
  const x=a.pos[0], z=a.pos[2], deck=overDeck(a.pos), terr=landAt(a.pos), ground=Math.max(0,terr), T=a.def.landing;
  const folded=a.gearAt>.5, floor=a.floor=ground+(folded?a.def.belly:a.def.gearHeight);
  const slope=deck?0:Math.hypot(terrainHeight(x+8,z)-terr, terrainHeight(x,z+8)-terr)/8;
  if(deck && a.airTime>.3 && a.pos[1]<floor-.7) return crash(a,RAMMED,'building');
  if(terr<.1 && a.pos[1]<floor+1 && slowOnGround(a)) return bump(a,'water');   // at taxi speed, roll right to the water's edge and stop
  // creeping onto ground too steep to stand on, whether or not the wheels have quite reached it
  if(slope>.45 && a.pos[1]<floor+1 && slowOnGround(a) && !surfaceOf(a.pos)) return bump(a,'slope');
  if(a.pos[1]<=floor){
    const at=attitude(a.q), vs=a.vel[1], rw=surfaceOf(a.pos);
    if(terr<.5 && !slowOnGround(a)) return ditch(a,-vs);
    if(!a.onGround && a.airTime>.4){
      if(vs<-T.crashSink) return crash(a,'You dived into the ground.');
      if(folded) return crash(a,WHEELS_UP);
      if(vs<-hardest(a)) return crash(a,'You touched down at '+Math.round(-vs*196.85)+' feet per minute, too hard for the gear.');
      if(Math.abs(at.roll)>T.mostBank*DEG) return crash(a,'A wingtip hit the ground. Level the wings before touchdown.');
      if(at.pitch<T.leastPitch*DEG) return crash(a,'You hit nose first.');
      if(at.pitch>T.mostPitch*DEG) return crash(a,'The tail hit the ground.');
    }
    if(!rw && slope>.16 && !slowOnGround(a)) return crash(a,'You flew into the hillside.');
    if(!a.onGround && a.flown && a.airTime>1.5) touchdown(a,vs,rw);
    a.pos[1]=floor;
    if(vs<-T.bounceSink && a.airTime>.4){ a.vel[1]=-vs*T.bounce; a.airTime=0; }
    else if(a.vel[1]<0) a.vel[1]=0;
    if(!a.onGround){ a.onGround=true; a.w=[0,0,0]; }
    if(a.vel[1]<=0) a.airTime=0;
  } else if(a.onGround && a.pos[1]-floor<.25 && a.accY<=0 && a.vel[1]<=.35){
    a.pos[1]=floor; a.vel[1]=0;            // follow the ground while rolling
  } else {
    if(a.pos[1]-floor>.06) a.onGround=false;
    if(!a.onGround){
      a.airTime+=dt;
      if(a.airTime>2 && a.pos[1]-floor>8) a.flown=true;
    }
  }
  stopped(a,a.pos[1]-floor);
}
// Easy handling stops the descent and levels the nose in a single tick, which looked like a snap onto the runway. What is
// drawn settles instead, as a body on sprung wheels would. Nothing here goes back into the flying.
const SPRING=[10,8,8,8];                               // how fast height, pitch, bank and heading settle, 1/s
// how much higher the plane must stand than when level, so that no wheel is under the ground (lower, for one that sits on its tail)
function wheelsUp(d,pitch,roll){
  if(!d.shape) return 0;
  const q=qEuler(0,pitch,roll); let up=gearOf(d).rest?-1:0;
  for(const w of d.shape.wheels) up=Math.max(up,-qRot(q,w.at)[1]-d.gearHeight);
  return up;
}
function ease(a,dt){
  if(a.crashed||modern(a)){ a.ease=null; return; }     // the other levels have real springs
  const e=a.ease||(a.ease={p:null,u:[0,0,0,0],x:[0,0,0,0],v:[0,0,0,0],up:0,sit:0,held:false}), at=attitude(a.q), high=a.pos[1]-a.floor;
  // p: where the flying puts it (height, pitch, bank, heading); u: how fast that changes; x and v: how far what is drawn is from it
  const p=[a.pos[1],at.pitch,at.roll,at.hdg], rate=[0,a.w[0],-a.w[2],-a.w[1]], by=e.p&&p.map((v,k)=>k>1?Math.atan2(Math.sin(v-e.p[k]),Math.cos(v-e.p[k])):v-e.p[k]-(k?0:e.up));
  const moved=!by||by.some(v=>Math.abs(v)>.9);         // put there, not flown there
  if(moved) for(const k of ['u','x','v']) e[k]=[0,0,0,0];
  const spring=(k,by,u,held)=>{
    const w=SPRING[k]; if(held){ e.v[k]+=e.u[k]-u; e.x[k]-=by-u*dt; }          // a sudden stop or a jump goes into the spring
    e.v[k]-=(w*w*e.x[k]+2*w*e.v[k])*dt; e.x[k]+=e.v[k]*dt; e.u[k]=u;
  };
  if(!moved) for(const k of [1,2,3]) spring(k,by[k],rate[k],a.onGround||e.held);
  // the easy levels roll along level; a plane with a tailwheel is drawn sitting on it until the tail has enough air to fly
  const rest=a.def.shape?gearOf(a.def).rest:0, sit=rest&&a.onGround?clamp(rest-at.pitch,0,rest)*(1-smooth(.25,.6,len(a.vel)*KT/a.def.speeds.liftOff)):0;
  e.sit=moved?sit:e.sit+(sit-e.sit)*(1-Math.exp(-4*dt));
  const need=high<1?wheelsUp(a.def,at.pitch+e.x[1]+e.sit,at.roll+e.x[2])-high:0, up=a.onGround&&rest?need:Math.max(0,need), held=a.onGround||up>0;
  if(!moved) spring(0,by[0]+up,(by[0]+up)/dt,held||e.held);
  e.p=p; e.up=up; e.held=held;
}
// where to draw an aircraft
function poseOf(a){
  const e=a.ease; if(!e) return a;
  const up=e.up+e.x[0], [,x,r,h]=e.x, p=x+e.sit, turned=Math.max(Math.abs(p),Math.abs(r),Math.abs(h))>1e-5;
  if(!turned&&Math.abs(up)<1e-5) return a;
  const at=attitude(a.q); return {pos:[a.pos[0],a.pos[1]+up,a.pos[2]],q:turned?qEuler(at.hdg+h,at.pitch+p,at.roll+r):a.q};
}
const WHEELS_UP='The wheels were still up.', RAMMED='You came in too low and hit the back of the ship.';
const hardest=a=>a.def.landing.hardSink*(a===S?rules.landing/LINES.landing.by[NORMAL]:1)*(overDeck(a.pos)?1.35:1);       // on a ship planes are flown onto the deck, and their wheels are made for it
function stopped(a,high){
  const l=a.landing;
  if(l && a.onGround && !l.shown && len(a.vel)<2){ l.shown=true; if(a===S) landed(l); }
  if(l && !a.onGround && high>15) a.landing=null;   // took off again
}
function touchdown(a,vs,rw){
  const off = rw ? Math.abs(rw.ship?shipSide(a.pos)[0]:rw.axis==='z'?a.pos[0]-rw.x:a.pos[2]-rw.z) : 0;
  const fpm=Math.max(0,Math.round(-vs*196.85),a.time-a.lastHit<12?a.rough:0);          // after a knock on the runway the knock is what counts
  if(!a.landing){ a.landing={fpm,off,rw,shown:false,from:[a.pos[0],a.pos[2]]}; if(a===S) toast('Touchdown · '+fpm+' ft/min'); }
  if(a===S) sound.chirp();
}
function landed(l){
  if(l.down) return walkedAway(l);
  crashes=0; S.knocks=0; if(aboard(l)) return;
  let title = l.water?l.beached?'Safe on the shore':'Safe on the water':!l.rw ? 'Down off the runway' : l.fpm<120?'Butter landing':l.fpm<300?'Smooth landing':l.fpm<600?'Firm landing':'Hard landing';
  let text='Touchdown at '+l.fpm+' ft/min'+(l.rw?', '+l.off.toFixed(1)+' m from the centreline of '+l.rw.name+'.':l.water?l.beached?' on the water, then up onto the shore. Everyone is out.':' on the water. Everyone is out, and the plane floats.':'.');
  if(game.ringTime!=null) text+=' Ring course time: '+fmt(game.ringTime)+'.';
  if(l.rw&&l.rw.ship){       // on a ship the right wire counts as well: the two in the middle
    title='Back aboard'; text=text.replace(/\.$/,l.wire?', and you caught wire '+l.wire+' of '+DECK.wires.length+'.':', and you stopped without a wire.');
    const pts=Math.round((300*clamp(1-(l.fpm-60)/1020,0,1)*+!!l.wire+300*clamp(1-l.off/9,0,1)+(l.wire?400-60*Math.floor(Math.abs(l.wire-(DECK.wires.length+1)/2)):0))*SCORE[game.rank]), old=bests('ship',game.rank)[S.plane]||0;
    if(pts>old) saveBest('ship',game.rank,pts); showBest();
    return showResult(title,text,true,'Score '+pts+(pts>old?old?' \u00b7 your best yet':'':' \u00b7 best '+old),'Take off again');
  }
  // softness and the centreline make the score, the difficulty multiplies it
  const pts=Math.round((700*clamp(1-(l.fpm-60)/1020,0,1)*(l.rw?1:.5)+(l.rw?300*clamp(1-l.off/12,0,1):0))*SCORE[game.rank]), old=bests('landings',game.rank)[S.plane]||0;
  if(pts>old&&!l.water) saveBest('landings',game.rank,pts);          // a landing on water is no record for a runway
  if(game.mode==='strip'&&l.rw&&l.rw.dirt){        // here the shortest stop wins
    const ran=Math.max(1,Math.round(Math.hypot(S.pos[0]-l.from[0],S.pos[2]-l.from[1]))), best=bests('strip',game.rank)[S.plane];
    if(!(best<=ran)) saveBest('strip',game.rank,ran); showBest();
    return showResult('Stopped in '+ran+' m',text,true,best?best<=ran?'Your shortest is '+best+' m':'Your shortest yet, was '+best+' m':'Now try to stop shorter');
  }
  if(game.mode==='engine'&&S.dead&&l.rw){ const was=bests('engine',game.rank)[S.plane]||0; if(pts>was) saveBest('engine',game.rank,pts); showBest(); title='Home on one engine'; }
  const x=SCORE[game.rank]; showResult(title,text,!l.water,'Score '+pts+(x===1?'':' (\u00d7'+x+' for '+LEVEL_NAMES[LEVELS[game.rank]]+')')+(l.water?'':pts>old?old?' \u00b7 your best yet':'':' \u00b7 best '+old));
  if(rules.fuel==='burns'&&l.rw&&S.def.shape){ S.fuel=ration(S); if(S.out==='fuel') S.out=''; }      // filled up again after a landing on a runway
}
// best times and scores are kept apart for each difficulty; Normal keeps the names they always had
const bestKey=(kind,rank)=>rank===NORMAL?kind:kind+'-'+LEVELS[rank];
const bests=(kind,rank)=>saved.get(bestKey(kind,rank),{});
const saveBest=(kind,rank,v)=>saved.set(bestKey(kind,rank),Object.assign({},bests(kind,rank),{[S.plane]:v}));
function collide(a){
  const [x,y,z]=a.pos, K=a.def.collision;
  const fwd=attitude(a.q).f, right=qRot(a.q,[1,0,0]);
  // the body, the nose, and points along the whole wing, close enough together that a thin post cannot slip between
  for(const p of [a.pos, add(a.pos,mul(fwd,K.nose)), ...K.wing.map(k=>add(a.pos,mul(right,k)))]){
    const s=insideSolid(p[0],p[1]-K.drop,p[2],K.pad);
    if(s){ const what=s.what||'building'; return slowOnGround(a) ? bump(a,what) : crash(a,'You hit '+HIT[what]+'.','building',p); }
  }
  // a banked wing can reach the ground while the wheels are still clear of it
  if(!a.onGround && a.airTime>.4 && !modern(a)){
    const up=qRot(a.q,[0,1,0]);
    for(const side of [K.tip[0],-K.tip[0]]){
      const t=add(add(a.pos,mul(right,side)),mul(up,K.tip[1]));
      if(t[1]<floorAt(t)-.15){ const wet=landAt(t)<0; return crash(a,overDeck(t)?t[1]<DECK.top-.7?RAMMED:'A wingtip hit the deck.':wet?'A wingtip caught the water.':'A wingtip hit the ground.', wet?'water':'ground'); }
    }
  }
  let tree=null;
  if(y-surfaceHeight(x,z)<26 && treesNear(x,z,9,(ch,i,o,d)=>d<ch.data[o+3]*.2+1.4 && y-1.2<ch.data[o+1]+ch.data[o+3]*.93 && (tree=[ch.data[o+1],ch.data[o+3]])))
    return slowOnGround(a) && y-surfaceHeight(x,z)<a.def.gearHeight+1.5 ? bump(a,'tree') : crash(a,'You clipped a tree.','tree',tree);
}
function rings(){
  const g=game;
  if(g.ringStart==null && len(S.vel)>3) g.ringStart=S.time;
  if(g.ring>=RINGS.length) return;
  const r=RINGS[g.ring], d=sub(S.pos,r.p), side=dot(d,r.n);
  if(g.prevSide!=null && g.prevSide<0 && side>=0 && len(sub(d,mul(r.n,side)))<r.R+2){
    g.ring++; g.prevSide=null; sound.ding();
    if(g.ring===RINGS.length){
      g.ringTime=S.time-g.ringStart; toast('Course complete · '+fmt(g.ringTime)+' · now land');
      if(!(bests('rings',g.rank)[S.plane]<=g.ringTime)){ saveBest('rings',g.rank,Math.round(g.ringTime*100)/100); showBest(); }
    }
    else toast('Ring '+g.ring+' of '+RINGS.length);
    return;
  }
  g.prevSide=side;
}
const fmt=t=>{ const d=Math.round(t*10); return Math.floor(d/600)+':'+(d%600/10).toFixed(1).padStart(4,'0'); };   // round first, so it never reads 0:60.0

