/* ================= hits you can survive =================
   Not every hit ends the flight. A glancing one knocks the plane clear and it flies on. A harder one brings it down, but it slides to a
   stop and everyone walks away. Only a really hard one is a wreck. Easier levels allow harder hits, and more of them. Only the player's
   own plane has this luck. */
const HITS={           // speeds in m/s, straight into what was hit. off: up to here the plane is knocked clear; most: how many knocks it takes; live: up to here they walk away
  any:{off:26,most:Infinity,live:90}, many:{off:16,most:6,live:55}, some:{off:11,most:4,live:40}, few:{off:8,most:3,live:30}};
const MENDED=20;       // after so many seconds of clean flying one knock is forgotten
const KNOCKED={tree:'Brushed a tree',building:'Clipped something',water:'Skipped off the water',ground:'Hit the ground'};

// Called for every crash of the player's plane. True: it is not the end
function spared(a,why,kind,hit){
  if(a.downed||game.mode==='crash') return false;
  if(a.time<a.spare) return true;                        // still the same hit
  const wet=landAt(a.pos)<.1; if(!kind) kind=wet?'water':'ground';
  if(a.afloat){ a.spare=a.time+.6; a.vel=mul(a.vel,kind==='building'?-.12:.5); sound.clank(a.pos,1); return true; }          // already down and sliding: this only slows it
  const L=HITS[rules.knocks], {n,into}=blow(a,kind,hit), over=attitude(a.q).u[1]<-.2?.5:1;
  if(into>L.live*over) return false;
  a.knocks=Math.max(0,a.knocks-Math.floor((a.time-a.lastHit)/MENDED));
  if(into<=L.off*over&&a.knocks<L.most&&!a.broken&&why!==WHEELS_UP) knock(a,n,into,kind,L); else comeDown(a,n,into,why,kind);
  return true;
}
// which way the hit pushes, and how hard it was
function blow(a,kind,hit){
  const v=a.vel;
  if(kind==='tree'){ const low=hit?clamp((hit[0]+hit[1]-a.pos[1]+1.2)/hit[1],0,1):.3; return {n:[0,1,0],into:rules.knocks==='any'?0:len(v)*(.04+.7*low)}; }          // the top gives way, the trunk does not
  let n=kind==='building'?freeWay(hit||a.pos,v):kind==='water'?[0,1,0]:normalAt(a.pos), into=Math.max(0,-dot(v,n));
  const r=attitude(a.q).r, out=kind==='building'&&hit?dot(sub(hit,a.pos),r):0; if(Math.abs(out)>1){ n=norm(add(mul(n,.35),mul([r[0],0,r[2]],-Math.sign(out)))); into*=.34; }          // only a wing: it swings the plane aside
  return {n,into};
}
// the shortest way out of something solid, back the way the plane came rather than through
function freeWay(p,v){
  const ways=[]; for(let i=0;i<16;i++) ways.push([Math.sin(i*Math.PI/8),0,Math.cos(i*Math.PI/8)]); ways.push([0,1,0]); ways.sort((x,y)=>dot(x,v)-dot(y,v));
  for(let d=.4;d<14;d+=.4) for(const w of ways){ const q=add(p,mul(w,d)); if(dot(w,v)<=0&&!insideSolid(q[0],q[1],q[2],0)) return w; }
  return norm([-v[0],0,-v[2]]);
}
// thrown clear, and turned back towards level over the next half second
function knock(a,n,into,kind,L){
  const at=attitude(a.q), flat0=kind==='building', rw=surfaceOf(a.pos), sink=Math.max(0,-a.vel[1]), rolling=a.onGround&&!flat0;
  a.knocks++; a.lastHit=a.time; a.spare=a.time+.55; a.lastBump=a.time; a.rough=Math.round(sink*196.85);
  if(kind==='tree'){ a.vel=mul(a.vel,.93); a.vel[1]=Math.max(a.vel[1],0)+5.5; } else a.vel=mul(add(a.vel,mul(n,into*1.15+(flat0?3:rolling?.5:1.4))),.95);
  const V=len(a.vel)||1, path=Math.asin(clamp(a.vel[1]/V,-1,1)), h=Math.hypot(a.vel[0],a.vel[2]);
  a.right={until:a.time+.5,pitch:flat0?clamp(at.pitch,-.05,.15):clamp(path+.05,.03,.24),roll:flat0?at.roll*.3:0,hdg:flat0&&h>10?Math.atan2(a.vel[0],-a.vel[2]):at.hdg};
  a.pos=add(a.pos,mul(n,flat0?.8:rolling?.02:.15)); a.w=mul(a.w,.3); a.airTime=0; a.onGround=rolling; a.accY=0; a.ease=null; a.hold=null;
  sound.clank(a.pos,.6+Math.min(.6,into/20)); if(kind==='water') FX.splash(a.pos[0],a.pos[2]); else scrape(a,n,into,kind);
  toast((rw&&kind==='ground'?'Hard knock':KNOCKED[kind])+(a.knocks>=L.most?' \u00b7 the plane can\u2019t take another':rw&&kind==='ground'?' \u00b7 wings level':flat0?' \u00b7 steer away':' \u00b7 climb'));
}
function upright(a,dt){
  const r=a.right; if(a.time>r.until||a.crashed||a.afloat){ a.right=null; return; }
  const at=attitude(a.q), k=1-Math.exp(-7*dt), turn=Math.atan2(Math.sin(r.hdg-at.hdg),Math.cos(r.hdg-at.hdg));
  a.q=qEuler(at.hdg+turn*k,at.pitch+(r.pitch-at.pitch)*k,at.roll+(r.roll-at.roll)*k); a.w=mul(a.w,Math.exp(-5*dt));
}
// dust, leaves or sparks where it touched
function scrape(a,n,into,kind){
  const p=[a.pos[0],a.pos[1]-a.def.gearHeight*.7,a.pos[2]], hard=Math.min(1,.35+into/14), col=kind==='tree'?[.16,.24,.09]:kind==='building'||surfaceOf(a.pos)?[.5,.49,.47]:[.42,.36,.26];
  for(let i=0;i<8+10*hard;i++) FX.puff({p:add(p,[rnd(2,-2),rnd(.6),rnd(2,-2)]),v:add(mul(a.vel,rnd(.35,.1)),mul(n,rnd(4,1)*hard)),life:rnd(1.8,.8),s0:.5,s1:rnd(3.4,1.6),a:.4*hard,col,drag:1.5,rise:-.4,wind:.5,fadeIn:.03});
  if(kind!=='tree'&&kind!=='water') for(let i=0;i<14*hard;i++) FX.spark(p,add(mul(a.vel,rnd(.8,.4)),[rnd(4,-4),rnd(6,1),rnd(4,-4)]),rnd(.7,.25),rnd(1,.6));
}

/* ---------- down, but alive ---------- */
function comeDown(a,n,into,why,kind){
  const at=attitude(a.q), fpm=Math.round(Math.max(0,-a.vel[1])*196.85); a.lastHit=a.time; a.spare=a.time+.6; a.right=null;
  if(kind==='tree'){ a.vel=mul(a.vel,.6); a.vel[1]=Math.min(a.vel[1],0); } else a.vel=mul(add(a.vel,mul(n,into*(kind==='building'?1.1:1))),kind==='building'?.5:.8);
  if(kind==='building') for(let i=0;i<40&&(overDeck(a.pos)?a.pos[1]<DECK.top-.7:insideSolid(a.pos[0],a.pos[1],a.pos[2],1));i++) a.pos=add(a.pos,mul(n,.5));
  if(landAt(a.pos)<.1){ swim(a,into); a.landing.down=why; FX.spray(a.pos,a.vel,1); sound.clank(a.pos,1); return; }
  // the wheels tear off, unless they are folded away, and the belly takes it from here
  if(a.gearAt<.5){ const legs=a.model.names.filter(k=>/^(gear|pant)/.test(k)&&!a.lost.has(k)); for(const k of legs) a.lost.add(k); FX.shed(a,legs); }
  a.gearUp=!!a.def.retract; a.gearAt=a.def.retract?1:0;
  a.afloat={land:true,t:0,way:Math.atan2(a.vel[0],a.vel[2]),sp:0,hdg:at.hdg,pitch:at.pitch,roll:at.roll,dp:a.w[0]*.3,dr:-a.w[2]*.3,turn:clamp(-a.w[1],-.3,.3)}; a.out='down'; a.ease=null; a.onGround=true; a.airTime=0; a.stall=false; a.over='';
  a.landing={fpm,off:0,rw:null,down:why,shown:false,from:[a.pos[0],a.pos[2]]};
  scrape(a,n,into+6,kind); sound.clank(a.pos,1.4); toast('Going down \u00b7 hold on');
}
// sliding on its belly over whatever ground there is, until it stops
function slide(a,dt){
  const w=a.afloat; w.t+=dt; a.time+=dt; a.thr=0; a.brake=false; a.w=[0,0,0]; a.airTime=0; a.onGround=true; a.gload=1; a.alpha=0; a.slip=0; a.stall=false;
  const keel=-a.def.shape.hull.belly[0][1]*.9, reach=a.def.collision.nose, half=a.def.collision.tip[0]*.6, v=Math.hypot(a.vel[0],a.vel[2]), f=[Math.sin(w.way),Math.cos(w.way)], nose=[Math.sin(w.hdg),-Math.cos(w.hdg)];
  const under=(k,s,d)=>landAt([a.pos[0]+d[0]*k-d[1]*s,a.pos[1],a.pos[2]+d[1]*k+d[0]*s]), mid=under(0,0,nose), fore=under(reach,0,nose), aft=under(-reach,0,nose), left=under(0,-half,nose), right=under(0,half,nose), rest=Math.max(mid,(fore+aft)/2,(left+right)/2)+keel;
  if(mid<-.3&&a.pos[1]<keel+.5){ const l=a.landing; swim(a,0); a.landing.down=l.down; a.landing.from=l.from; return; }          // off the shore and into the sea
  const on=a.pos[1]<=rest+.06, slope=(under(reach,0,f)-under(-reach,0,f))/2/reach;
  const slow=on?Math.max(0,v-Math.max(3,7.5+9.8*slope)*dt):v, k=v>.01?slow/v:0; a.vel[0]*=k; a.vel[2]*=k; a.vel[1]-=G*dt;
  for(let i=0;i<3;i++) a.pos[i]+=a.vel[i]*dt; a.onGround=on;
  if(a.pos[1]<rest){ a.pos[1]+=(rest-a.pos[1])*Math.min(1,dt*18); a.vel[1]=Math.max(a.vel[1]*.9,on?slope*v:0,a.vel[1]>-6?-.4:-a.vel[1]*.1); }
  if(v>BUMP_SPEED*.5) collide(a);
  // it follows the ground, leaning a little on one wing, and swings slowly round
  const to=[Math.atan((fore-aft)/2/reach),Math.atan((left-right)/2/half)+(on?.05:0)]; if(on){
    w.dp+=((to[0]-w.pitch)*40-w.dp*9)*dt; w.dr+=((to[1]-w.roll)*40-w.dr*9)*dt; } w.pitch+=w.dp*dt; w.roll+=w.dr*dt; w.turn*=Math.exp(-.9*dt); w.hdg+=w.turn*dt*Math.min(1,v/12);
  a.q=qEuler(w.hdg,w.pitch,w.roll); a.floor=a.pos[1]; w.sp+=v*dt; if(on&&v>4&&w.sp>2.5){ w.sp=0; scrape(a,[0,1,0],v*.25,'ground'); if(v>14) sound.clank(a.pos,.25); }
  if(!a.landing.shown&&v<.8&&on){ a.landing.shown=true; a.vel=[0,0,0]; if(a===S) landed(a.landing); }
}
function walkedAway(l){
  crashes+=1; const out=l.water?' You got out, and the plane floats.':' You climbed out.';
  if(fight.on){ const [title,text,score]=fightEnd(l.down+out); return showResult(fight.kind==='waves'?title:'You walked away',text,false,score); }
  showResult('You walked away',l.down+out,false);
}
