/* ================= guns, rockets and damage =================
   Every bullet is a thing that flies: it leaves the gun with the speed of the plane, takes time to arrive and drops on the way.
   What it meets decides what breaks. The same rules count for every aircraft; only `rules` can soften what the player takes. */
const GUN={speed:820, life:1.5, meet:260, spread:.0022, every:3}, ROCKET={speed:45, push:170, burn:1.3, life:6, near:5, blast:15, hit:42};
// the player's help: within this angle of the right spot, bullets turn towards it by this much, and the target counts as this much bigger
const AIMING={strong:{cone:8*DEG,turn:.9,grow:1.3}, light:{cone:5*DEG,turn:.75,grow:.9}, lead:{cone:0,turn:0,grow:1.1}, none:{cone:0,turn:0,grow:.15}};
const AMMO={free:Infinity, plenty:1.6, real:1};
const shots=[], rockets=[], chutes=[], targets=[];      // everything in the air that is not an aircraft, and what can be shot at on the ground or from a rope
const clearGuns=()=>{ shots.length=rockets.length=chutes.length=targets.length=0; };

// guns loaded and nothing broken. Called for everyone in a fight, and again after a landing at home
function arm(a){
  const g=a.def.arms; a.firing=false; a.cool=0; a.gunAt=0; a.rocketAt=0; a.hurt=null; a.downed=null; a.burning=false; a.hitAt=-9; a.struck=-9;
  const k=a===S?AMMO[rules.ammo]:1; a.rounds=g?g.rounds*k:0; a.rockets=g&&g.rockets?a===S&&k===Infinity?Infinity:Math.round(g.rockets*Math.min(k,1.5)):0;
  a.turrets=g&&g.turrets?g.turrets.map(t=>{ const M=a.model.parts; return {...t,at:M[t.gun].turret,yawLim:M[t.gun].yaw,upLim:M[t.gun].pitch,yaw:0,up:0,cool:0,rest:rnd(2),on:false}; }):null;
  return a;
}
// which part of a plane a piece of its model belongs to: engine 0..n, wing L or R, tail, or body. Nothing for wheels, doors and turrets
function zoneOf(def,name){
  const own=def.zones; if(own) for(const z in own) if(own[z].some(w=>w.endsWith('*')?name.startsWith(w.slice(0,-1)):w===name)) return z==='engine'?'e0':z;
  let m; if(/^(gear|door|arm_|tur|prop|pant|strut|bay)/.test(name)||/_in$/.test(name)) return '';
  if(m=/^(wing|ail|flap)\d?([LR])/.exec(name)) return m[2]==='L'?'left':'right';
  if(m=/^eng([LR\d])/.exec(name)) return 'e'+(m[1]==='L'?0:m[1]==='R'?1:m[1]);
  if(/^(tail|stab|elev|fin|rud|boom)/.test(name)) return 'tail';
  return /^nose/.test(name)&&def.shape.props.length<2?'e0':'body';
}
const zonesOf=a=>a.model.zones||(a.model.zones=a.model.names.map(n=>({name:n,zone:zoneOf(a.def,n),c:a.model.parts[n].c,e:a.model.parts[n].e})).filter(z=>z.zone));
const ZONE_NAMES={left:'left wing',right:'right wing',tail:'tail',body:'body'};

// where to point so that a bullet fired now meets b: the way there, seen from a, and how long it takes
function leadOn(a,p,v=[0,0,0],speed=GUN.speed){          // balloons and boats stand still and have no v
  const r=sub(p,a.pos), u=sub(v,a.vel); let t=len(r)/speed;
  for(let k=0;k<3;k++) t=len([r[0]+u[0]*t,r[1]+u[1]*t+4.9*t*t,r[2]+u[2]*t])/speed;
  return {to:[r[0]+u[0]*t,r[1]+u[1]*t+4.9*t*t,r[2]+u[2]*t],t};
}
const foes=(a,b)=>a.team!==b.team;
const shootable=b=>!b.crashed&&!b.downed;

function fireFrom(a,at,dir,hit,big=0){
  shots.push({p:add(a.pos,qRot(a.q,at)),v:add(a.vel,mul(dir,GUN.speed)),t:0,by:a,hit,grow:big,lit:a.gunAt%GUN.every===0}); a.gunAt++;
}
function guns(a,dt){
  const g=a.def.arms; if(!g||a.crashed||a.downed) return;
  a.cool=Math.max(0,a.cool-dt);
  if(a.firing&&g.guns.length&&a.rounds>0&&!a.onGround){
    const help=a===S?AIMING[rules.aim]:null, b=a===S?fight.target:null; let to=null;
    if(help&&help.cone&&b&&shootable(b)){ const l=leadOn(a,b.pos,b.vel), d=norm(l.to), f=attitude(a.q).f, off=Math.acos(clamp(dot(d,f),-1,1)); if(off<help.cone&&len(l.to)<900) to=norm(add(mul(f,1-help.turn),mul(d,help.turn))); }
    while(a.cool<=0){
      const at=g.guns[a.gunAt%g.guns.length], miss=GUN.spread*(a.spread||1), dir=to?norm(sub(mul(to,GUN.meet),mul(qRot(a.q,at),.6))):qRot(a.q,norm([-at[0],-at[1]+4.9*(GUN.meet/GUN.speed)**2,-GUN.meet]));
      fireFrom(a,at,norm(add(dir,[rnd(miss,-miss),rnd(miss,-miss),rnd(miss,-miss)])),g.hit,help?help.grow:0); a.rounds--; a.cool+=1/(g.rate*g.guns.length); if(a===S) fight.fired++;
    }
    a.struck=a.time; sound.shot(a.pos,a===S);
    if(a===S&&a.rounds<=0) toast('Out of ammunition \u00b7 land to fill up');
  }
  if(a.turrets) for(const t of a.turrets) turret(a,t,dt);
}
// a gunner: turns the turret at his own speed, and fires in short bursts at whoever comes into reach
function turret(a,t,dt){
  const sk=SKILLS[rules.enemies], from=add(a.pos,qRot(a.q,t.at)); let best=null, near=520;
  for(const b of aircraft) if(foes(a,b)&&shootable(b)&&!b.onGround){ const d=len(sub(b.pos,from)); if(d<near){ near=d; best=b; } }
  let want=[0,0]; t.on=false;
  if(best){
    const l=leadOn(a,best.pos,best.vel), d=qRot(qConj(a.q),norm(l.to)), yaw=Math.atan2(-d[0],-d[2]), up=Math.asin(clamp(d[1],-1,1)), back=t.yawLim[1]<1.5, y=back?Math.atan2(d[0],d[2]):yaw;
    if(y>=t.yawLim[0]&&y<=t.yawLim[1]&&up>=t.upLim[0]&&up<=t.upLim[1]){ want=[y,up]; t.on=Math.hypot(Math.atan2(Math.sin(y-t.yaw),Math.cos(y-t.yaw)),up-t.up)<.07; }
  }
  const turn=Math.atan2(Math.sin(want[0]-t.yaw),Math.cos(want[0]-t.yaw)), fast=1.3*dt; t.yaw+=clamp(turn,-fast,fast); t.up+=clamp(want[1]-t.up,-fast,fast);
  t.rest-=dt; if(t.rest<-.9) t.rest=rnd(1.6,.8)*(1+sk.react);         // a burst, then a pause
  t.cool-=dt; if(!t.on||t.rest>0||t.cool>0) return;
  t.cool=1/t.rate; const back=t.yawLim[1]<1.5, c=Math.cos(t.up), m=sk.gunner, d=back?[Math.sin(t.yaw)*c,Math.sin(t.up),Math.cos(t.yaw)*c]:[-Math.sin(t.yaw)*c,Math.sin(t.up),-Math.cos(t.yaw)*c];
  fireFrom(a,add(t.at,mul(d,t.length)),norm(add(qRot(a.q,d),[rnd(m,-m),rnd(m,-m),rnd(m,-m)])),t.hit); a.struck=a.time; sound.shot(a.pos);
}
// how the turrets stand, for drawing
function turretMoves(a,m){
  for(const t of a.turrets){ const back=t.yawLim[1]<1.5, y=qAxis(0,1,0,t.yaw), p=a.model.parts[t.base].turret; m[t.base]=about(p,y); m[t.gun]=about(t.at,qMul(y,qAxis(1,0,0,back?-t.up:t.up))); }
  return m;
}
// which way a rocket has to leave so that it comes to p: the plane's own speed carries it along, and it drops on the way
function rocketWay(a,p,v=[0,0,0]){
  const d=sub(p,a.pos), u=sub(v,a.vel), need=t=>[d[0]+u[0]*t,d[1]+u[1]*t+AIR.g*.25*t*t,d[2]+u[2]*t], reach=t=>{ const k=Math.min(t,ROCKET.burn); return ROCKET.speed*t+ROCKET.push*(k*k/2+k*(t-k)); };
  let lo=0, hi=ROCKET.life; for(let i=0;i<22;i++){ const t=(lo+hi)/2; if(reach(t)<len(need(t))) lo=t; else hi=t; }
  return norm(need(hi));
}
function launchRocket(a){
  const g=a.def.arms; if(!g||!g.rails||!(a.rockets>0)||a.onGround||a.crashed||a.downed) return false;
  const at=g.rails[a.rocketAt++%g.rails.length], f=attitude(a.q).f; a.rockets--; let dir=rocketWay(a,add(a.pos,mul(f,600)));         // it meets the circle of the sight 600 metres away
  if(a===S){ const help=AIMING[rules.aim], b=fight.target, p=b&&(b.item||shootable(b)?b.pos:null); if(help.cone&&p&&angleTo(norm(sub(p,a.pos)),f)<help.cone) dir=rocketWay(a,p,b.vel); }
  rockets.push({p:add(a.pos,qRot(a.q,at)),v:add(a.vel,mul(dir,ROCKET.speed)),d:dir,t:0,by:a,smoke:0}); sound.rocket(a.pos); return true;
}

/* ---------- what flies meets something ---------- */
// where the line from p to q enters a box round c, half sizes e, made bigger by g: 0 to 1, or 2 for a miss
function enters(p,q,c,e,g){
  let a=0, b=1; for(let i=0;i<3;i++){ const d=q[i]-p[i], lo=c[i]-e[i]-g-p[i], hi=c[i]+e[i]+g-p[i]; if(Math.abs(d)<1e-9){ if(lo>0||hi<0) return 2; continue; } let s=lo/d, t=hi/d; if(s>t) [s,t]=[t,s]; if(s>a) a=s; if(t<b) b=t; if(a>b) return 2; }
  return a;
}
function strikes(s,from,to){
  for(const b of aircraft){
    if(b===s.by||b.crashed||b.downed&&b.downed.t>1||!foes(s.by,b)||b===hangar.plane) continue;
    const R=b.model.size*.6+3, mx=(from[0]+to[0])/2-b.pos[0], my=(from[1]+to[1])/2-b.pos[1], mz=(from[2]+to[2])/2-b.pos[2]; if(mx*mx+my*my+mz*mz>(R+5)*(R+5)) continue;
    const q=qConj(b.q), p0=qRot(q,sub(from,b.pos)), p1=qRot(q,sub(to,b.pos)); let best=1.5, zone=null; for(const z of zonesOf(b)){ if(b.lost.has(z.name)) continue; const t=enters(p0,p1,z.c,z.e,s.grow); if(t<best){ best=t; zone=z; } }
    if(zone) return {b,zone:zone.zone,p:add(from,mul(sub(to,from),best))};
  }
  for(const g of targets) if(!g.gone&&s.by.team===0){ const d=sub(to,from), L=dot(d,d)||1, k=clamp(dot(sub(g.pos,from),d)/L,0,1); if(len(sub(add(from,mul(d,k)),g.pos))<g.r+s.grow) return {g,p:add(from,mul(d,k))}; }
  return null;
}
function weapons(dt){
  for(let i=0;i<shots.length;i++){
    const s=shots[i], from=s.p; s.t+=dt; s.v[1]-=AIR.g*dt; const to=[from[0]+s.v[0]*dt,from[1]+s.v[1]*dt,from[2]+s.v[2]*dt]; let end=s.t>GUN.life;
    const h=strikes(s,from,to);
    if(h){ end=true; if(h.b) hit(h.b,h.zone,s.hit,s.by,h.p); else hitTarget(h.g,s.hit,s.by,h.p); }
    else if(to[1]<60){ const y=floorAt(to); if(to[1]<y){ end=true; if(i%2===0) dustAt([to[0],y,to[2]]); } else if(to[1]<45&&ship.on&&insideShip(...to,0)){ end=true; FX.spark(to,[rnd(6,-6),rnd(6),rnd(6,-6)],.5,1); } }
    s.p=to; if(end){ shots[i]=shots[shots.length-1]; shots.pop(); i--; }
  }
  for(let i=0;i<rockets.length;i++){
    const r=rockets[i], from=r.p; r.t+=dt; if(r.bomb) r.v[1]-=AIR.g*dt; else { if(r.t<ROCKET.burn) r.v=add(r.v,mul(r.d,ROCKET.push*dt)); r.v[1]-=AIR.g*.5*dt; } r.p=add(from,mul(r.v,dt)); if(r.bomb||r.t>ROCKET.burn) r.d=norm(r.v);
    if(!r.bomb&&r.t<ROCKET.burn*1.6&&(r.smoke-=dt)<0){ r.smoke=.022; FX.puff({p:[...from],v:mul(r.v,.04),life:rnd(2.6,1.5),s0:1.5,s1:rnd(4,2.8),a:.42,col:[.72,.72,.73],drag:1,rise:.2,fadeIn:.02}); }
    let bang=r.t>(r.bomb?30:ROCKET.life)||r.p[1]<floorAt(r.p)||r.p[1]<90&&!!insideSolid(...r.p,.3);
    for(const b of aircraft) if(!bang&&foes(r.by,b)&&shootable(b)&&b!==hangar.plane&&len(sub(b.pos,r.p))<b.model.size*.38+ROCKET.near) bang=true;
    for(const g of targets) if(!bang&&!g.gone&&r.by.team===0&&len(sub(g.pos,r.p))<g.r+4) bang=true;
    if(bang){ if(r.bomb||r.t<=ROCKET.life) blast(r.p,r.by,r.bomb?1.6:1); if(r.bomb) fieldHit(r.p); rockets.splice(i--,1); }
  }
  for(const c of chutes){ c.t+=dt; const y=floorAt(c.p); if(c.p[1]>y+1){ const open=smooth(.3,1.6,c.t), w=weather.on?weather.speed*.8:1.6; for(let k=0;k<3;k++) c.v[k]+=([-Math.sin(weather.from)*w,-5.2,Math.cos(weather.from)*w][k]-c.v[k])*(.35+open*1.6)*dt; c.v[1]-=9.8*(1-open)*dt; c.p=add(c.p,mul(c.v,dt)); } else c.down=(c.down||0)+dt; }
  for(let i=chutes.length-1;i>=0;i--) if(chutes[i].down>5) chutes.splice(i,1);
  for(const a of aircraft) if(a.hurt&&!a.crashed) trail(a,dt);
}
const seenFrom=p=>len(sub(p,view.eye||S.pos));
function dustAt(p){
  if(seenFrom(p)>1800) return; const wet=landAt(p)<0;
  FX.puff({mist:wet,p:add(p,[0,.4,0]),v:[rnd(1,-1),wet?rnd(7,4):rnd(4,2),rnd(1,-1)],life:rnd(.9,.5),s0:.4,s1:wet?rnd(2.2,1.4):rnd(3,1.8),a:wet?.5:.45,col:wet?[.86,.9,.95]:[.34,.28,.19],drag:1.6,rise:-4,wind:.3,fadeIn:.02});
}
function blast(p,by,size=1){
  FX.burst(p,1.15*size); sound.boom(p,.55*size);
  for(const b of aircraft) if(foes(by,b)&&shootable(b)&&b!==hangar.plane){ const d=Math.max(0,len(sub(b.pos,p))-b.model.size*.3); if(d<ROCKET.blast){ const q=qRot(qConj(b.q),sub(p,b.pos)); let best=1e9, z='body'; for(const o of zonesOf(b)){ const g=len(sub(o.c,q)); if(g<best&&!b.lost.has(o.name)){ best=g; z=o.zone; } } hit(b,z,ROCKET.hit*(1-d/ROCKET.blast*.7),by,p); } }
  for(const g of [...targets]) if(!g.gone&&by.team===0&&len(sub(g.pos,p))<g.r+ROCKET.blast*.7) hitTarget(g,ROCKET.hit,by,p);
}
// a balloon, or something on the ground
function hitTarget(g,n,by,p){
  if(g.soft===false&&n<10){ FX.spark(p,[rnd(5,-5),rnd(5),rnd(5,-5)],.4,.9); return; }      // too strong for guns
  g.life-=n; if(by===S) struckIt(p); if(g.life>0) return;
  g.gone=true; if(g.item==='balloon'){ FX.tatters(g.pos,g.col||[.8,.1,.06]); sound.pop(g.pos); } else { FX.burst(g.pos,2.6); sound.boom(g.pos,.8); }
  fight.scored(g,by);
}

/* ---------- damage ---------- */
const struckIt=()=>{ S.hitAt=S.time; fight.hits++; sound.tick(); };
const wholeEngine=a=>a.hurt.e.reduce((p,q)=>p+Math.min(1,q),0)/a.hurt.e.length;
// how much of a plane is broken, 0 to 1, by its worst part
const worst=a=>a.hurt?Math.max(...a.hurt.e.map(v=>v*(a.hurt.e.length>2?.5:1)),a.hurt.left,a.hurt.right,a.hurt.tail,a.hurt.body):0;
function hit(a,zone,n,by,p){
  if(a.crashed) return;
  const T=a.def.tough; if(!T) return;
  const H=a.hurt||(a.hurt={e:a.def.shape.props.map(()=>0),left:0,right:0,tail:0,body:0,puff:0}), e=zone[0]==='e', i=e?Math.min(+zone[1],H.e.length-1):0, k=(a===S?rules.hits:1)*n/(e?T.engine:zone==='left'||zone==='right'?T.wing:T[zone]);
  const was=e?H.e[i]:H[zone], now=was+k; if(e) H.e[i]=now; else H[zone]=now;
  a.foe=by; a.alarm=a.time; if(by===S&&a!==S) struckIt();
  for(let q=0;q<(n>5?14:3);q++) FX.spark(p,add(mul(a.vel,.8),mul(rndDir(),rnd(14,4))),rnd(.5,.2),rnd(1,.7));
  if(seenFrom(p)<1500) FX.puff({p:[...p],v:mul(a.vel,.55),life:rnd(.7,.35),s0:.3,s1:rnd(1.6,.9),a:.4,col:[.5,.5,.52],drag:2,rise:0,fadeIn:.01});
  if(a===S){ sound.clank(p,rnd(1.1,.6)); if(was<.5&&now>=.5&&now<1) toast((e?'Engine':ZONE_NAMES[zone][0].toUpperCase()+ZONE_NAMES[zone].slice(1))+' badly hit'); }
  if(now<1||was>=1) return;
  if(e){
    if(H.e.length>1){ a.dead=a.dead||H.e.map(()=>1); a.dead[i]=0; if(a===S) toast(SIDES[i]+' engine is out'); if(a.dead.some(Boolean)) return; }
    a.out='hit'; if(a===S) toast('The engine is out \u00b7 glide down and land'); else down(a,by,'engine');
  } else if(zone==='body'){ a.burning=true; if(a!==S&&Math.random()<.45) return burstApart(a,by); down(a,by,'fire'); }
  else if(zone==='tail'){ loseTail(a); down(a,by,'tail'); }
  else { if(a.broken){ a.broken=false; } breakOff(a,zone==='left'?'L':'R'); down(a,by,'wing'); }
}
function loseTail(a){
  const gone=a.model.names.filter(n=>/^(stab|elev|fin|rud)/.test(n)); a.broken=true; a.air=null; a.over=''; for(const n of gone) a.lost.add(n); FX.shed(a,gone); sound.clank(a.pos,1.4); if(a===S) toast('The tail is gone');
}
// out of the fight. The pilot gets out if there is room for the parachute
function down(a,by,how){
  if(a.downed||a.crashed) return; a.downed={t:0,by,how,out:false}; a.firing=false; fight.fell(a,by,how);
}
// gone in one blast, high up: nothing is left but parts and a parachute. Close to the ground it is a crash like any other
function burstApart(a,by){
  const p=a.pos, high=p[1]-floorAt(p)>25; down(a,by,'fire'); a.downed.out=true; if(high) bail(a); if(!high||a===S) return;
  a.crashed=true; FX.burst(p,1.5*clamp(a.model.size/10,1,2)); FX.shed(a,a.model.names.filter(n=>a.model.parts[n].e.some(v=>v>.25))); sound.boom(p,.8);
}
const shotDown=by=>by&&by!==S?'Shot down by '+(by.name||'a '+by.def.name.toLowerCase())+'. You got out by parachute.':'The plane broke up. You got out by parachute.';
const bail=a=>{ chutes.push({p:add(a.pos,qRot(a.q,[0,2,0])),v:add(mul(a.vel,.5),qRot(a.q,[0,9,0])),t:0,turn:rnd(6.28),sway:rnd(6.28)}); };
// nobody is flying it any more
const empty=a=>!!(a.downed&&a.downed.out);
// what follows after a plane is beaten: it falls, trailing smoke
function falling(a,dt){
  const d=a.downed; d.t+=dt; if(a!==S||d.out){ a.thr=d.how==='engine'?0:a.thr*Math.exp(-dt); a.ctl.pitch*=Math.exp(-3*dt); a.ctl.yaw*=Math.exp(-3*dt); a.ctl.roll+=((a.seat||.12)-a.ctl.roll)*dt*.8; a.flaps=0; }
  if(!d.out&&d.t>(a===S?1.4:.9)){ d.out=true; if(a.pos[1]-floorAt(a.pos)>40) bail(a); }
}
// where the smoke comes from: the engine that is worst hit and still there, or the middle of the plane
function burns(a,middle){
  const H=a.hurt, P=a.model.info.props, i=H.e.reduce((b,v,k)=>!a.lost.has(P[k].part)&&(b<0||v>H.e[b])?k:b,-1);
  return i<0||H.body>H.e[i]?middle:a.def.shape.props[i].at;
}
// smoke from what is hit, and flames when it burns
function trail(a,dt){
  const H=a.hurt, out=a.downed, far=seenFrom(a.pos); if(far>5000) return;
  H.puff-=dt; const bad=Math.max(wholeEngine(a),H.body*.9); if(bad<.35&&!a.burning&&!out||H.puff>0) return;
  const hot=a.burning||out; H.puff=(hot?.045:.14-.07*bad)*(far>1500?2:1);
  const at=burns(a,[0,0,0]), dark=hot||bad>.7?.05:.28;
  FX.puff({p:add(a.pos,qRot(a.q,[at[0]+rnd(.3,-.3),at[1]+rnd(.3,-.3),at[2]+.8])),v:mul(a.vel,.12),life:hot?rnd(5,3):rnd(3,1.6),s0:hot?2:1,s1:hot?rnd(8,5.5):rnd(4.4,2.8),a:hot?.62:.25+.3*bad,col:[dark,dark,dark*1.02],drag:1.3,rise:.35,wind:.6,fadeIn:.05});
  if(a.burning) FX.spark(add(a.pos,qRot(a.q,at)),add(mul(a.vel,.6),mul(rndDir(),5)),rnd(.7,.3),rnd(.8,.5));
}
// mended and loaded, after a landing on the ship or a runway
function mend(a){ const was=worst(a), r=a.rounds; if(a.lost.size||a.broken) return; if(a.out==='hit') a.out=''; if(a.hurt&&a.hurt.e.length>1) a.dead=null; arm(a); return was>.02||r<a.rounds; }

/* ---------- how it looks ---------- */
function drawArms(eye){
  for(const s of shots) if(s.lit){ const d=len(sub(s.p,eye)), v=len(s.v), w=Math.max(.09,d*.0019); sprite(4,s.p,w,Math.min(16,4+s.t*90),0,s.v[0]/v,s.v[1]/v,s.v[2]/v,clamp(1.5-s.t,0,1),s.by.team?1:0,1); }
  for(const r of rockets) if(!r.bomb){ sprite(3,sub(r.p,mul(r.d,1)),3.2,3.2,0,1,.55,.16,r.t<ROCKET.burn?1.6:.25); }
  for(const a of aircraft) if(a.def.arms&&a.struck>a.time-.03&&!a.crashed&&!(a===S&&cam.mode===1)){ const list=a.firing&&a.def.arms.guns.length?a.def.arms.guns:[]; list.forEach((g,i)=>{ if((a.gunAt+i)%2) sprite(3,add(a.pos,qRot(a.q,[g[0],g[1],g[2]-.5])),1.5,1.5,0,1,.62,.22,1.6); }); }
  for(const a of aircraft) if(a.burning&&!a.crashed){ const at=burns(a,[0,.2,.2]), back=norm(mul(a.vel,-1)); for(let k=0;k<4;k++){ const p=add(add(a.pos,qRot(a.q,at)),mul(back,k*1.1)), s=2.4-k*.35; sprite(2,sub(p,[0,s*.5,0]),s,s*1.5,0,1,1,1,.85-k*.17,(T*24+k*7)%24,1.05,k%2); } sprite(3,a.pos,9,9,0,1,.42,.08,.3); }
}
// balloons, targets, parachutes and rockets
function drawItems(prog,eye,fov){
  const C=MODELS['props/combat'], R=MODELS['props/ordnance'];
  const item=(M,name,model,d)=>{ if(onScreen(4,d,fov)<TOO_SMALL) return; const lod=M.lods[d<90?0:d<300?1:2]; gl.bindVertexArray(lod.vao); for(const n of M.info.items[name].parts) drawPart(prog,lod,n,model); };
  if(C){ const list=targets.filter(g=>!g.gone); if(list.length||chutes.length) paintWith(C);
    for(const g of list) item(C,g.item,mModel(g.q||qAxis(0,1,0,g.turn||0),g.at||g.pos),len(sub(g.pos,eye)));
    for(const c of chutes){ const s=Math.sin(c.t*1.7+c.sway)*.16, k=smooth(.2,1.3,c.t); if(c.t<.2) continue; item(C,'parachute',mMul(mModel(qMul(qAxis(0,1,0,c.turn),qAxis(0,0,1,s)),c.p),[k,0,0,0, 0,.35+.65*k,0,0, 0,0,k,0, 0,0,0,1]),len(sub(c.p,eye))); } }
  if(R&&rockets.length){ paintWith(R); for(const r of rockets) item(R,r.bomb?'bomb':'rocket',mModel(qEuler(Math.atan2(r.d[0],-r.d[2]),Math.asin(clamp(r.d[1],-1,1)),0),r.p),len(sub(r.p,eye))*.4); }
}
