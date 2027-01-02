/* ================= emergency landings on water =================
   Come down gently, slowly, with the wings level and the nose a little up, and the plane skims to a stop and floats.
   Anything else breaks it up. Wheels that are down dig in, so a plane that can fold them away should. */
const DITCH={sink:.55, bank:12, down:-3, up:17, fast:1.02, shore:3.5};         // sink: as a part of the hardest landing on a runway; bank and pitch in degrees; fast: times the approach speed; shore: how fast a beach may lift it, m/s
// what is wrong with this touchdown on the water, or nothing
function wetFault(a,sink){
  const at=attitude(a.q), d=a.def, V=Math.hypot(a.vel[0],a.vel[2])*KT, dug=d.retract&&a.gearAt<.5;
  if(a.broken) return 'You hit the water.';
  if(ship.on&&sink>2){ const [u,s]=shipSide(a.pos); if(s<DECK.bow&&s>DECK.bow-160&&Math.abs(u)<25) return 'You went off the front of the ship and into the sea.'; }
  if(sink>hardest(a)*DITCH.sink*(dug?.6:1)) return 'You hit the water at '+Math.round(sink*196.85)+' feet per minute. Touch down more gently.';
  if(Math.abs(at.roll)>DITCH.bank*DEG) return 'A wingtip caught the water. Keep the wings level.';
  if(at.pitch<DITCH.down*DEG) return 'The nose dug into the water. Hold it a little up.';
  if(at.pitch>DITCH.up*DEG) return 'The tail hit the water.';
  if(V>d.speeds.approach*DITCH.fast) return 'You hit the water at '+Math.round(V)+' knots. Slow down first.';
  if(dug&&rules.landing<LINES.landing.by[NORMAL]) return 'The wheels dug into the water. Keep them up.';
  return '';
}
// the first touch. True if the plane is now afloat
function ditch(a,sink){
  const why=wetFault(a,sink); if(why){ crash(a,why,'water'); return false; }
  swim(a,sink); if(a===S) toast('On the water \u00b7 '+a.landing.fpm+' ft/min');
  return true;
}
function swim(a,sink){
  const at=attitude(a.q), fpm=Math.max(0,Math.round(sink*196.85));
  a.afloat={t:0, way:Math.atan2(a.vel[0],a.vel[2]), top:a.pos[1], sp:0, hdg:at.hdg, pitch:at.pitch, roll:at.roll, dp:a.w[0]*.3, dr:-a.w[2]*.3, turn:clamp(-a.w[1],-.15,.15)}; a.out='water'; a.ease=null; a.onGround=true; a.airTime=0; a.stall=false; a.over='';
  a.landing={fpm,off:0,rw:null,water:true,shown:false,from:[a.pos[0],a.pos[2]]};
  FX.splash(a.pos[0],a.pos[2]); sound.splash(a.pos);
}
// how high its middle is when it floats: the belly a little under water
const floats=a=>{ const b=a.def.shape.hull.belly[0][1]; return -b-.32; };
function adrift(a,dt){
  const w=a.afloat; w.t+=dt; a.time+=dt; a.thr=0; a.brake=false; a.w=[0,0,0]; a.airTime=0; a.onGround=true; a.gload=1; a.alpha=0; a.slip=0; a.stall=false;
  const rest=floats(a), wet=clamp((w.top-a.pos[1])/Math.max(.2,w.top-rest),.15,1), v=Math.hypot(a.vel[0],a.vel[2]);
  // the shore: it slides up a gentle beach and stops there, and a steep one breaks it up
  const f=[Math.sin(w.way),Math.cos(w.way)], reach=a.def.collision.nose, keel=-a.def.shape.hull.belly[0][1], under=k=>terrainHeight(a.pos[0]+f[0]*k,a.pos[2]+f[1]*k);
  const fore=under(reach), sand=Math.max(under(0),(fore+under(-reach))/2)+keel, ashore=sand>a.pos[1]-.05||fore+keel>a.pos[1]+.3, slope=Math.max(0,fore-Math.max(under(0),-.32))/reach;
  if(ashore){ a.landing.beached=true; if(v*slope>DITCH.shore) return crash(a,'You ran into the shore.'); }
  if(v>BUMP_SPEED){ collide(a); if(a.crashed) return; }
  // the water holds it back hard at speed, then it glides out, unless it is broken; a beach stops it
  const slow=Math.max(0,v-(wet*(.9+.0095*v*v)+(ashore?6+9.8*slope:a.landing.down?4:0))*dt), k=v>.01?slow/v:0; a.vel[0]*=k; a.vel[2]*=k;
  // it settles into the water like a cork, and rides the swell
  const calm=ashore?0:1-Math.min(1,v/12), swell=.07*Math.sin(w.t*1.3)*calm; a.vel[1]+=(a.pos[1]>rest+3?-G:(rest+swell-a.pos[1])*9-a.vel[1]*3.6)*dt;          // from higher up it just falls
  for(let i=0;i<3;i++) a.pos[i]+=a.vel[i]*dt;
  if(a.pos[1]<sand){ a.pos[1]=sand; a.vel[1]=Math.max(0,a.vel[1]); }
  const nose=ashore?Math.atan((fore-under(-reach))/2/reach)*clamp((sand-rest)*2,0,1):-.035-.05*Math.min(1,v/25)*wet+.012*Math.sin(w.t*1.05+1)*calm, lean=.022*Math.sin(w.t*.8)*calm;
  w.dp+=((nose-w.pitch)*7-w.dp*3.4)*dt; w.pitch+=w.dp*dt; w.dr+=((lean-w.roll)*7-w.dr*3.4)*dt; w.roll+=w.dr*dt; w.turn*=Math.exp(-.5*dt); w.hdg+=w.turn*dt;
  a.q=qEuler(w.hdg,w.pitch,w.roll); a.floor=a.pos[1];
  w.sp+=v*dt; if(v>5&&w.sp>3.5){ w.sp=0; FX.spray(a.pos,a.vel,Math.min(1,v/28)); }
  if(!a.landing.shown&&v<.8){ a.landing.shown=true; if(a===S) landed(a.landing); }
}
