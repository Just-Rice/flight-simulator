/* ================= readouts and guidance ================= */
const mapCv=$('map'), mapG=mapCv.getContext('2d');
let chart=null;
const ui={};   // last values written, so the page is only touched when something changes
const put=(id,v,prop='textContent')=>{ const k=id+prop; if(ui[k]!==v){ ui[k]=v; $(id)[prop]=v; } };
const show=(id,on)=>{ const k=id+'vis'; if(ui[k]!==on){ ui[k]=on; $(id).classList.toggle('hidden',!on); } };
function pill(id,text,kind){ put(id,text||''); put(id,'pill'+(text?(kind?' '+kind:''):' off'),'className'); }
const K=(...keys)=>keys.map(k=>'<kbd>'+k+'</kbd>').join('');
const hint=(keys,text)=>'<span>'+K(...keys)+text+'</span>';
const FLY=hint(['←','→'],'turn')+hint(['↓'],'climb')+hint(['↑'],'go down');
const km=d=>d>=950?(d/1000).toFixed(1)+' km':Math.round(d/10)*10+' m';

function minimap(at,target){
  const size=mapCv.clientWidth||150, px=Math.round(size*DPR);
  if(mapCv.width!==px){ mapCv.width=mapCv.height=px; }
  const g=mapG, cx=size/2, cy=size/2, r=size/2-2;
  g.setTransform(DPR,0,0,DPR,0,0); g.clearRect(0,0,size,size);
  g.save(); g.beginPath(); g.arc(cx,cy,r,0,7); g.fillStyle='#1f4f7c'; g.fill(); g.clip();
  const range=fight.on?4200:2800, k=r/range;
  const map=(x,z)=>{ const dx=x-S.pos[0], dz=z-S.pos[2], c=Math.cos(at.hdg), s=Math.sin(at.hdg);
    return [cx+(dx*c+dz*s)*k, cy+(-dx*s+dz*c)*k]; };
  g.save(); g.translate(cx,cy); g.rotate(-at.hdg); g.scale(k,k); g.drawImage(chart,-HALF-S.pos[0],-HALF-S.pos[2],2*HALF,2*HALF); g.restore();
  for(const ap of fields()){
    const end=s=>{ const p=runwayPoint(ap,s*ap.len/2,0,0); return map(p[0],p[2]); }, a=end(-1), b=end(1);
    if(ap.ship){ g.strokeStyle='#26313c'; g.lineWidth=11; g.beginPath(); g.moveTo(...a); g.lineTo(...b); g.stroke(); }
    g.strokeStyle='#fff'; g.lineWidth=ap.ship?3:5; g.beginPath(); g.moveTo(...a); g.lineTo(...b); g.stroke();
  }
  if(game.mode==='box'){ const p=[[-1,-1],[1,-1],[1,1],[-1,1]].map(([u,v])=>map(BOX.at[0]+u*BOX.half,BOX.at[1]+v*BOX.half)); g.strokeStyle='#ffd23f'; g.lineWidth=2.5; g.beginPath(); p.forEach((q,i)=>i?g.lineTo(...q):g.moveTo(...q)); g.closePath(); g.stroke(); }
  if(game.mode==='rings') RINGS.forEach((o,i)=>{ if(i<game.ring) return; const p=map(o.p[0],o.p[2]); g.fillStyle=i===game.ring?'#ffd23f':'#ff8a50'; g.beginPath(); g.arc(p[0],p[1],i===game.ring?5.5:3,0,7); g.fill(); });
  if(target){    // dashed line to the current goal, pinned to the rim when far away
    const p=map(target[0],target[2]); let dx=p[0]-cx, dy=p[1]-cy; const d=Math.hypot(dx,dy), m=r-7; if(d>m){ dx*=m/d; dy*=m/d; }
    g.strokeStyle='#ffd23f'; g.lineWidth=2; g.setLineDash([5,4]); g.beginPath(); g.moveTo(cx,cy); g.lineTo(cx+dx,cy+dy); g.stroke(); g.setLineDash([]);
    g.fillStyle='#ffd23f'; g.beginPath(); g.arc(cx+dx,cy+dy,4.5,0,7); g.fill();
  }
  if(fight.on) mapDots(g,map,cx,cy,r);
  g.restore();
  g.strokeStyle='rgba(255,255,255,.8)'; g.lineWidth=2.5; g.beginPath(); g.arc(cx,cy,r,0,7); g.stroke();
  g.fillStyle='#ffd23f'; g.strokeStyle='#111'; g.lineWidth=1.2; g.beginPath(); g.moveTo(cx,cy-11); g.lineTo(cx+9,cy+10); g.lineTo(cx,cy+5); g.lineTo(cx-9,cy+10); g.closePath(); g.fill(); g.stroke();
  if(weather.on){      // the blue arrow blows the way the wind does
    const a=weather.from-at.hdg, x=cx+Math.sin(a)*(r-9), y=cy-Math.cos(a)*(r-9); g.save(); g.translate(x,y); g.rotate(a+Math.PI);
    g.fillStyle='#8fe3ff'; g.strokeStyle='#08263a'; g.lineWidth=1.5; g.beginPath(); g.moveTo(0,-15); for(const [u,v] of [[6,-3],[2,-3],[2,8],[-2,8],[-2,-3],[-6,-3]]) g.lineTo(u,v); g.closePath(); g.stroke(); g.fill(); g.restore();
  }
  const nx=cx-Math.sin(at.hdg)*(r-10), ny=cy-Math.cos(at.hdg)*(r-10);
  g.fillStyle='#0c1b30'; g.beginPath(); g.arc(nx,ny,9,0,7); g.fill(); g.fillStyle='#fff'; g.font='800 12px sans-serif'; g.textAlign='center'; g.textBaseline='middle'; g.fillText('N',nx,ny+.5);
}
// which runway end is the plane lined up with, if any
function approach(at){
  if(S.onGround) return null;
  for(const ap of fields()) for(const end of ap.ship?[1]:[1,-1]){
    const [u,s]=ap.ship?shipSide(S.pos):ap.axis==='z'?[S.pos[0]-ap.x,S.pos[2]-ap.z]:[S.pos[2]-ap.z,ap.x-S.pos[0]];
    const aim=end*(ap.len/2-touchZone(ap)), dist=(s-aim)*end;
    const rwHdg = ap.ship ? ship.hdg : ap.axis==='z' ? (end>0?0:Math.PI) : (end>0?Math.PI/2:-Math.PI/2);
    const dh=Math.atan2(Math.sin(at.hdg-rwHdg),Math.cos(at.hdg-rwHdg));
    if(dist>-60 && dist<5500 && Math.abs(u)<60+Math.max(dist,0)*.18 && Math.abs(dh)<50*DEG && S.pos[1]-ap.elev<600){
      const ang=Math.atan2(S.pos[1]-S.def.gearHeight-ap.elev,Math.max(dist,1))/DEG;
      return {ap, end, aim, ang, dist};
    }
  }
  return null;
}
const runwayPoint=(ap,s,u,y)=>ap.ship?shipSpot(u,s,y):ap.axis==='z'?[ap.x+u,y,ap.z+s]:[ap.x-s,y,ap.z+u];

/* ---------- markers drawn over the world ---------- */
function project(p){
  const m=view.vp, w=m[3]*p[0]+m[7]*p[1]+m[11]*p[2]+m[15];
  return [((m[0]*p[0]+m[4]*p[1]+m[8]*p[2]+m[12])/Math.abs(w)+1)/2*W, (1-(m[1]*p[0]+m[5]*p[1]+m[9]*p[2]+m[13])/Math.abs(w))/2*Hh, w];
}
function tag(x,y,label,bg,fg){
  ctx.font='800 15px -apple-system,Segoe UI,Roboto,sans-serif'; const w=ctx.measureText(label).width+24;
  ctx.fillStyle=bg; ctx.beginPath(); ctx.moveTo(x-w/2+14,y-37); ctx.arcTo(x+w/2,y-37,x+w/2,y-9,14); ctx.arcTo(x+w/2,y-9,x-w/2,y-9,14); ctx.arcTo(x-w/2,y-9,x-w/2,y-37,14); ctx.arcTo(x-w/2,y-37,x+w/2,y-37,14); ctx.fill();
  ctx.beginPath(); ctx.moveTo(x-7,y-10); ctx.lineTo(x+7,y-10); ctx.lineTo(x,y); ctx.fill();
  ctx.fillStyle=fg; ctx.textAlign='center'; ctx.textBaseline='middle'; ctx.fillText(label,x,y-22.5);
}
// The landing in progress, if the gates and the runway sign should show
function landingAhead(at){
  const ap=approach(at);
  if(fight.on) return comingHome(ap)?ap:null;
  return ap && (toLand() || (game.mode==='rings'?game.ring>=RINGS.length:game.mode==='free'||S.time>40)) ? ap : null;
}
// The green gates down to the runway, as flat triangles for the graphics card: part of the scene, so the plane and the hills can
// stand in front of them, but with lines of the same width at any distance. Returns [x,y,z,w, r,g,b,a] for each corner, far gates first.
function gateLines(ap,vp,bright,dark){
  const list=[], slope=Math.tan(3*DEG), out=[];
  for(let d=170;d<=Math.min(ap.dist-60,1900);d+=170){
    const s=ap.aim+ap.end*d, y=ap.ap.elev+S.def.gearHeight+slope*d;
    const c=[[-15,-8],[15,-8],[15,8],[-15,8]].map(([u,v])=>{ const p=runwayPoint(ap.ap,s,u,y+v); return [0,1,2,3].map(r=>vp[r]*p[0]+vp[4+r]*p[1]+vp[8+r]*p[2]+vp[12+r]); });
    if(c.every(q=>q[3]>25)) list.push(c);
  }
  // a frame of even width around four corners, joined without overlaps so it can be see-through
  const frame=(c,width,col,a)=>{
    const p=c.map(q=>[q[0]/q[3]*W/2,q[1]/q[3]*Hh/2]), side=p.map((q,k)=>{ const n=p[(k+1)%4], l=Math.hypot(n[0]-q[0],n[1]-q[1])||1; return [(n[1]-q[1])/l,(q[0]-n[0])/l]; });
    const edge=p.map((q,k)=>{ const m=side[(k+3)%4], n=side[k], f=width/2/Math.max(.3,1+m[0]*n[0]+m[1]*n[1]), x=(m[0]+n[0])*f, y=(m[1]+n[1])*f, w=c[k][3];
      return [1,-1].map(t=>[(q[0]+x*t)*2/W*w,(q[1]+y*t)*2/Hh*w,c[k][2],w,...col,a]); });
    for(let k=0;k<4;k++){ const [A,B]=edge[k], [C,D]=edge[(k+1)%4]; out.push(...A,...B,...C,...C,...B,...D); }
  };
  for(let i=list.length-1;i>=0;i--){
    const near=i===list.length-1, a=.35+.6*(i+1)/list.length;
    frame(list[i],near?7:5,dark,1-Math.pow(1-a*.55,2.2)); frame(list[i],near?4:2.4,bright,Math.pow(a,1.3));      // mixed before tone mapping, which takes a stronger dark and a weaker light
  }
  return new Float32Array(out);
}
function pointer(p,label){
  const [sx,sy,w]=project(p);
  if(w>0 && sx>40 && sx<W-40 && sy>70 && sy<Hh-60){ tag(sx,sy,label,'#ffd23f','#2b2100'); return; }
  // off screen: a big arrow toward it
  let dx=sx-W/2, dy=sy-Hh/2; if(w<0){ dx=-dx; dy=-dy; if(Math.abs(dx)<W*.1) dx=W*(dx<0?-.5:.5); }
  const a=Math.atan2(dy,dx), x=W/2+Math.cos(a)*Math.min(W*.30,360), y=Hh*.45+Math.sin(a)*Hh*.22;
  ctx.save(); ctx.translate(x,y); ctx.rotate(a); ctx.beginPath(); ctx.moveTo(30,0); ctx.lineTo(-6,-22); ctx.lineTo(-6,-9); ctx.lineTo(-26,-9); ctx.lineTo(-26,9); ctx.lineTo(-6,9); ctx.lineTo(-6,22); ctx.closePath();
  ctx.fillStyle='#ffd23f'; ctx.strokeStyle='#2b2100'; ctx.lineWidth=2.5; ctx.fill(); ctx.stroke(); ctx.restore();
  tag(x,y+66,label,'#ffd23f','#2b2100');
}

// coming down to land with the wheels still folded away
function wheelsForgotten(){
  if(!S.def.retract||!S.gearUp||S.onGround||S.crashed||rules.handling==='level') return false;
  if(overSea(S)) return false;
  const h=S.pos[1]-floorFor(S); return h<170&&shown(S)*KT<S.def.speeds.approach+15&&S.vel[1]<-.8||h<60&&S.vel[1]<-1;
}

/* ---------- the one instruction shown at the top ---------- */
function coaching(ias,agl,ap){
  const t=document.body.classList.contains('touching'), kn=S.def.speeds, own=S.def.tips||{};
  const c=(title,msg,keys='',tip='')=>({title,msg,keys,tip});
  if(S.afloat) return c(S.landing&&S.landing.down?'Going down':'On the water','Hold on until it stops');
  if(S.shoe) return S.shoe.go?c('Launch','Hold on, then ease the nose up',t?'':hint(['↓'],'gently')):c('Carrier takeoff',t?'Slide POWER to the top':'Full power',t?'':hint(['W'],'hold'),'The launcher fires by itself once the engine gives full power.');
  if(S.wire) return c('Caught wire '+S.wire.n,'Power off',t?'':hint(['S'],'power off'),'The wire does the braking.');
  if(ship.on&&!(S.landing&&S.landing.shown)){
    const [u,s]=shipSide(S.pos), low=agl<9&&Math.abs(u)<DECK.half&&s>DECK.bow;
    if(low&&S.landing&&S.onGround&&s<DECK.wires[0]-4) return c('Missed the wires','Full power, go round',t?'':hint(['W'],'full power'),'The deck is short. Take off again and come back.');
    if(low&&s<DECK.stern+60&&S.time>2&&ap) return c('Over the deck','Keep coming down onto the wires',t?'':hint(['S'],'power off'),'No need to hold it off as on a runway: the wheels can take it.');
  }
  if(!S.onGround && agl<160 && (S.out||S.thr<.3) && S.vel[1]<-.5 && overSea(S) && game.mode!=='crash') return c('Emergency water landing',S.def.retract&&!S.gearUp&&rules.handling!=='level'?'Wheels up':agl<25?'Nose a little up, gently down':'Wings level, slow to '+Math.round(kn.liftOff*1.1)+' knots',S.def.retract&&!S.gearUp&&rules.handling!=='level'?t?'':hint(['L'],'wheels'):FLY,'Come down as softly as on a runway. Hold it just above the water until it stops flying.');
  if(S.out && !S.onGround) return c(S.out==='fuel'?'Out of fuel':'Engine failure','Glide at '+kn.approach+' knots and land',FLY,'Pick a runway or a flat field now, and do not pull up to stretch the glide.');
  const sick=S.dead&&!S.onGround&&!S.broken?S.dead.indexOf(0):-1, good=sick<0?'':SIDES[1-sick].toLowerCase(), far=!ap||ap.dist>1800;
  if(sick>=0&&!(S.thr<.35)&&far&&(S.time<14||Math.abs(S.slip)>.07)) return c(SIDES[sick]+' engine is out',t?'Hold RUD '+(sick?'◀':'▶')+' to fly straight':'Hold '+good+' rudder to fly straight',t?'':hint([sick?'A':'D'],'hold'),'The working engine pushes the nose round. The more power, the more rudder.');
  if(S.def.retract&&S.gearUp&&rules.handling!=='level'&&ap&&ap.dist<2600) return c('Landing · '+km(Math.max(ap.dist,0))+' to go','Wheels down',t?'':hint(['L'],'wheels'),'They take four seconds.');
  if(S.def.retract&&!S.gearUp&&rules.handling!=='level'&&!S.onGround&&!ap&&!toLand()&&agl>40&&S.vel[1]>1&&game.mode!=='crash') return c('Airborne','Wheels up',t?'':hint(['L'],'wheels'),'The plane is faster without them in the wind.');
  if(S.landing && !S.landing.shown && S.onGround && S.thr<.8) return c('Touched down','Slow to a stop',t?'':hint(['S'],'power off')+hint(['Space'],'brake'),own.stop||'Hold the brake, and steer with small taps.');
  if(fight.on){ const say=fightCoach(ias,agl,ap,t,c); if(say) return say; if(!S.onGround&&!comingHome(ap)) return null; }
  if(S.onGround){
    const name=game.mode==='rings' && game.ring<RINGS.length?'Ring course':'Takeoff';
    if(S.thr<.8) return c(name+' · step 1 of 3',t?'Slide POWER to the top':'Full power',t?'':hint(['W'],'hold'),'The plane rolls by itself once it has power.');
    if(ias<kn.liftOff) return c(name+' · step 2 of 3','Stay on the runway',t?'':hint(['A','D'],'steer'),own.roll||'Small taps keep it on the white line.');
    return c(name+' · step 3 of 3',t?'Pull the stick down to lift off':'Lift off now',t?'':hint(['↓'],'pull up'),own.lift||'A gentle pull is enough. Let go once it climbs.');
  }
  if(game.mode==='crash') return c('Crash test','Brace for impact');
  if(game.mode==='box'){
    const s=game.show, f=figure(), sum=s.points.reduce((a,b)=>a+b,0); if(!f) return c('Routine complete','Fly on, or go again',t?'':hint(['R'],'again'));
    if(s.away>.5) return c('Outside the box',S.pos[1]<BOX.low?'Too low: climb':S.pos[1]>BOX.high?'Too high: go down':'Turn back into the box',FLY,'Every second outside costs four points.');
    return c(`Figure ${s.n+1} of ${FIGURES.length} · ${sum} points`,ias<kn.slow&&s.most<.5?'Too slow: add power':t?f.touch:f.say,t?'':'<span>'+K(...f.keys)+f.how+'</span>',f.tip);
  }
  const slow=ias<kn.addPower, fast=ap && ap.dist<2500 && ias>kn.approachFast;
  if(game.mode==='rings' && game.ring<RINGS.length) return c(`Ring ${game.ring+1} of ${RINGS.length} · ${fmt(game.ringStart==null?0:S.time-game.ringStart)}`,slow?'Too slow: add power':'Fly through the yellow ring',slow?hint(['W'],'more power'):FLY,'Turn toward the next ring before you reach this one.');
  if(ap && !ap.ap.ship && agl<14 && ap.dist<500) return c('Touchdown',t?'Power off, pull gently':'Power off, ease the nose up',t?'':hint(['S'],'power off')+hint(['↓'],'gently'),'Hold it just above the runway and let it settle.');
  if(ap && ap.ap.ship && ap.dist>0 && (toLand()||S.time>40||fight.on)){
    const low=ap.ang<2.1, high=ap.ang>4.1;
    return c('Carrier · '+km(ap.dist)+' to go',slow?'Too slow: add power':low?'Too low: add power':high?'Too high: less power':fast?'Too fast: less power':'Follow the gates to the deck',slow||low?hint(['W'],'more power'):high||fast?hint(['S'],'less power'):FLY,'On the left of the deck, the yellow light should stay level with the green ones.');
  }
  if(toLand() || (ap && (game.mode!=='takeoff' || S.time>40))){
    if(ap) return c(`${game.mode==='strip'?'Bush strip':'Landing'} · ${km(Math.max(ap.dist,0))} to go`, slow?'Too slow: add power':fast?'Too fast: less power':'Fly through the green gates', slow?hint(['W'],'more power'):fast?hint(['S'],'less power'):FLY,own.land||'Keep the gates in the middle and the speed near '+(kn.approach-7)+' knots. Flaps help you slow down.');
    if(game.mode==='trap') return c('Carrier landing','Line up with the back of the ship',FLY,'Follow the yellow arrow. Turn wide and come in from a few kilometres out.');
    return c('Landing','Line up with the runway',FLY,'Follow the yellow arrow. Turn wide and come in from a few kilometres out.');
  }
  if(game.mode==='rings') return c('Course complete · '+fmt(game.ringTime||0),'Now land back on a runway',FLY);
  if((game.mode==='takeoff'||game.mode==='deck') && S.time<60 && agl<150) return c('Airborne','Climb gently, keep above '+kn.liftOff+' knots',FLY,'If it slows down, lower the nose a little.');
  if(S.time<9) return c(game.mode==='free'?'Free flight':'Airborne','Explore the island',FLY,'White lines on the map are runways. Fly toward one to practise a landing.');
  return null;
}

function drawHud(){
  ctx.setTransform(DPR,0,0,DPR,0,0); ctx.clearRect(0,0,W,Hh);
  const root=$('ui');
  if(ui.crashed!==!!S.crashed){ ui.crashed=!!S.crashed; root.classList.toggle('crashed',ui.crashed); }
  const inCockpit=cam.mode===1; if(ui.cockpit!==inCockpit){ ui.cockpit=inCockpit; root.classList.toggle('cockpit',inCockpit); }
  if(!started) return;
  const b=document.body.classList, war=fight.on?(S.def.arms?' armed':'')+(S.def.arms&&S.def.arms.rockets?' rockets':'')+(S.onGround||S.shoe?' grounded':''):null; if(ui.war!==war){ ui.war=war; for(const [k,on] of [['fighting',war!=null],['armed',/armed/.test(war)],['rockets',/rockets/.test(war)],['grounded',/grounded/.test(war)]]) b.toggle(k,on); }
  const toasting=performance.now()<toastUntil;
  show('toast',toasting); if(toasting) put('toast',toastMsg);
  if(S.crashed) return;
  const at=attitude(S.q), ias=shown(S)*KT, full=rules.help==='full'||rules.help==='tips', bare=rules.help==='none';
  if(ui.help!==rules.help){ ui.help=rules.help; root.classList.toggle('quiet',!full); root.classList.toggle('bare',bare); root.classList.toggle('tips',rules.help==='tips'); }
  const agl=Math.max(0,S.pos[1]-floorFor(S)-S.def.gearHeight), vs=S.vel[1]*196.85;
  const ap=approach(at);
  const landingNow=landingAhead(at);

  // goal markers
  let target=null, label='';
  if(game.mode==='rings' && game.ring<RINGS.length){
    const g=RINGS[game.ring]; target=g.p; label='Ring '+km(len(sub(g.p,S.pos)));
    if(full) pointer([g.p[0],g.p[1]+g.R+4,g.p[2]],km(len(sub(g.p,S.pos))));
  } else if(figure()){
    const d=Math.hypot(BOX.at[0]-S.pos[0],BOX.at[1]-S.pos[2]), mid=[BOX.at[0],500,BOX.at[1]]; label=inBox(S.pos)?'Inside the box':'Box '+km(d); if(!inBox(S.pos)){ target=mid; if(full) pointer(mid,'Box'); }
  } else if(fight.on&&!landingNow&&!needsHome()&&!S.onGround){
    const t=fight.target; if(t&&(bare?false:marked(t))){ target=t.pos; label=nameOf(t)+' '+km(len(sub(t.pos,S.pos))); }
  } else {
    const best=nearestField(S.pos);
    const aimEnd=ap?ap.aim:null, port=ap?ap.ap:toLand()?homeField():best;
    target=aimEnd!=null?runwayPoint(port,aimEnd,0,port.elev):[port.x,port.elev,port.z];
    const d=Math.hypot(target[0]-S.pos[0],target[2]-S.pos[2]);
    label=port.label+(port.ship?' ':' runway ')+km(d);
    if(!S.onGround&&full){
      if(landingNow){ if(d>350){ const q=project([target[0],port.elev,target[2]]); if(q[2]>0 && q[0]>60 && q[0]<W-60) tag(q[0],q[1]-Math.min(46,9000/d+14),port.ship?'CARRIER':'RUNWAY','#fff','#0c1b30'); } }
      else if((toLand()||needsHome()) && d>350) pointer([target[0],port.elev+30,target[2]],port.ship?'Carrier':'Runway');
    }
  }
  if(fight.on) fightMarks(at);
  if(!bare) minimap(at,full?target:null); put('mapLbl',label);
  // what the chosen difficulty adds: fuel, wind and trim
  const sys=fight.on?fightLines():[];
  if(figure()&&!full) sys.push('Next: '+figure().name.toLowerCase()+' · '+game.show.points.reduce((a,b)=>a+b,0));
  if(rules.fuel==='burns'&&S.def.shape){ const left=Math.round(S.fuel/ration(S)*100), txt='Fuel '+left+'%'; sys.push(left<20?'<b>'+txt+'</b>':txt); }
  if(weather.on) sys.push('Wind '+String(Math.round(weather.from/DEG/10)*10%360).padStart(3,'0')+'° '+Math.round(weather.speed*KT)+' kt');
  if(rules.handling==='real'){ const t=Math.round(S.trim*100); sys.push('Trim '+(t>0?'▲ '+t:t<0?'▼ '+-t:'0')+(document.body.classList.contains('touching')?'':' (T / G)')); }
  put('sys',sys.join('<br>'),'innerHTML');

  // coach card
  const msg=full?coaching(ias,agl,ap):null;
  show('coach',!!msg);
  if(msg){ put('coachTitle',msg.title); put('coachMsg',msg.msg); put('coachKeys',msg.keys,'innerHTML'); put('coachTip',rules.help==='tips'?msg.tip:''); }

  // speed, with a plain verdict
  const kn=S.def.speeds, [lo,top]=kn.scale, per=(top-lo)/100, approaching=toLand()||landingNow, hi=approaching?kn.approach:kn.cruise, zone=S.plane+hi;
  put('spdVal',String(Math.round(ias)));
  if(ui.zone!==zone){ ui.zone=zone; const edges=[lo,kn.stall,kn.slow,hi,top]; for(let i=0;i<4;i++){ const e=$('z'+i); e.style.left=(edges[i]-lo)/per+'%'; e.style.width=(edges[i+1]-edges[i])/per+'%'; } }
  $('spdMark').style.left=clamp((ias-lo)/per,0,100)+'%';
  if(S.onGround) pill('spdState',S.thr>.8&&ias>=kn.liftOff?'Lift off!':'');
  else if(ias<kn.stall) pill('spdState','Too slow','bad');
  else if(ias<kn.slow) pill('spdState','Slow','warn');
  else if(ias>hi+kn.margin) pill('spdState','Too fast','bad');
  else if(ias>hi) pill('spdState','Fast','warn');
  else pill('spdState','Good');

  // height above the ground
  const ft=agl*FT;
  put('hgtVal',String(ft<100?Math.round(ft):Math.round(ft/10)*10));
  if(S.onGround) pill('hgtState',S.afloat&&!S.afloat.land?'On water':'On ground');
  else if(landingNow && ap.dist>150){ const low=ap.ang<2.5, high=ap.ang>3.6; pill('hgtState',low?'Low':high?'High':'On path',low?'bad':high?'warn':''); }
  else pill('hgtState','');
  put('trend',S.onGround?'':vs>300?'▲ climbing':vs<-900?'▼ dropping fast':vs<-200?'▼ going down':'● level');

  // power and flaps
  const pc=Math.round(S.thr*100), flaps=S.def.flaps[S.flaps].deg;
  put('powLbl',`Power ${pc}%`+(S.brake?' · brake on':'')+(rules.handling!=='easy'||assist?'':' · no assist'));
  const has=S.def.flaps.length>1; if(ui.flaps!==has){ ui.flaps=has; document.body.classList.toggle('noflaps',!has); }
  const folds=!!S.def.retract, legs=!folds?'':S.gearAt===0?'down':S.gearAt===1?'up':'moving'; if(ui.folding!==(folds&&!S.onGround)){ ui.folding=folds&&!S.onGround; document.body.classList.toggle('folding',ui.folding); }
  if(folds) put('bWheels',S.gearUp?'WHEELS ▼':'WHEELS ▲');
  put('flapLbl',(folds?'Wheels '+legs+(Hh>0&&W>900?' (L)':'')+' · ':'')+(has?`Flaps ${flaps}°  (F / V)`:'No flaps'));
  $('powFill').style.width=pc+'%';
  $('thrFill').style.height=(S.thr*100)+'%';
  put('thrLbl',pc+'%'); put('flapNow','Flaps '+flaps+'°');

  // warnings
  let warn='';
  const sink=-S.vel[1], touching=document.body.classList.contains('touching'), turn=S.w[1];
  const wings=rules.strain==='damage', now=performance.now();
  if(S.over) ui.over={say:S.over,until:now+600}; else if(ui.over&&(now>ui.over.until||S.onGround||S.broken)) ui.over=null;      // long enough to read
  const fast=ui.over&&ui.over.say==='TOO FAST', over=!ui.over?wings&&S.strain>.45&&!S.broken?'WEAK WING<small>Fly gently for a moment</small>':'':wings&&S.strain>.45?'WING BREAKING<small>'+(fast?'Power off, raise the nose gently':'Let go of the stick')+'</small>':
    ui.over.say+'<small>'+(fast?'Less power, raise the nose gently':'Ease off the stick')+'</small>';
  const fold=wheelsForgotten()?'WHEELS UP<small>'+(touching?'Tap WHEELS ▼':'Press L to put them down')+'</small>':'';
  if(bare) warn=S.broken?'BROKEN WING':wings&&over||fold;           // no instrument shows this, so Expert gets it too
  else if(S.broken) warn='BROKEN WING';
  else if(modern(S) && !S.onGround && S.alpha>.3 && Math.abs(turn)>.7) warn='SPIN<small>'+(touching?'Power off, stick up, RUD '+(turn<0?'◀':'▶'):'Power off, hold ↑ and '+(turn<0?'A':'D'))+'</small>';
  else if(over) warn=over;
  else if(S.stall) warn=document.body.classList.contains('touching')?'STALL<small>Push the stick up</small>':'STALL<small>Press ↑ to lower the nose</small>';
  else if(fold) warn=fold;
  else if(!S.onGround && game.mode!=='crash' && sink>5 && agl/sink<4.5 && !(ap && ap.dist<600 && sink<7)) warn='PULL UP';
  show('warn',!!warn); if(warn) put('warn',warn,'innerHTML');
}
