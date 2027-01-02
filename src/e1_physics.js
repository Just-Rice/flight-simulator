/* ================= flight from the shape of the plane =================
   Used by the Standard and Realistic handling levels. Nothing here is a hand-set total: the wings, tail and fin are cut
   into strips, each strip meets the air at its own speed and angle, and the forces add up. So a wing can stall on one side,
   an aileron drags its wing back, and a spin starts and stops the way it does in a real plane.
   Axes as everywhere: x right, y up, z back, metres, from the centre of gravity. */
const SEA=1.225;
const airAt=h=>SEA*Math.pow(Math.max(.1,1-2.2558e-5*h),4.2559);              // how thick the air is at a height
const ELEMENT=(part,kind,r,c,n,area,chord,ar,more,eff=.72)=>Object.assign({part,kind,r,c,n,area,chord,slope:5.9/(1+5.9/(Math.PI*.85*ar)),drop:1/(Math.PI*eff*ar),
  zero:0,up:.27,down:-.24,cd:.0085,cm:0,roll:0,flap:0,pitch:0,yaw:0},more);

// cuts a plane's wing, tail and fin into strips. Done once for each plane.
function shapeOf(def){
  if(def.built) return def.built;
  const s=def.shape, el=[], w=s.wing, t=s.tail, f=s.fin, rad=DEG, side=(k,part)=>part+(k<0?'L':'R');
  // a strip's directions: c points from its back edge to its front edge, n out of its upper side
  const lay=(k,dihedral,incidence)=>{ const c=[0,Math.sin(incidence),-Math.cos(incidence)], d=k*dihedral; const n0=[0,Math.cos(incidence),Math.sin(incidence)]; return [c,[-Math.sin(d)*n0[1],Math.cos(d)*n0[1],n0[2]]]; };
  const wingArea=w.span*(w.root+w.tip)/2, ar=w.span*w.span/wingArea;
  for(const k of [-1,1]) for(let i=0;i<w.strips;i++){
    const u=(i+.5)/w.strips, chord=w.root+(w.tip-w.root)*u, x=u*w.span/2, [c,n]=lay(k,w.dihedral*rad,(w.incidence-w.washout*u)*rad);
    const over=(r,a=i/w.strips,b=(i+1)/w.strips)=>r?clamp((Math.min(b,r[1])-Math.max(a,r[0]))/(b-a),0,1):0;       // how much of this strip has a flap or aileron
    el.push(ELEMENT(side(k,'wing'),0,[k*x,w.at[0]+x*Math.sin(w.dihedral*rad),w.at[1]+(w.sweep||0)*u],c,n,chord*w.span/2/w.strips,chord,ar,
      {zero:w.zeroLift*rad,up:w.stall*rad-(w.tipStall||0)*u*rad,down:-w.stall*.85*rad,cd:w.drag,cm:w.twist,roll:k*over(w.aileron)*w.aileronMost*rad*.5,flap:over(w.flap),k,u},w.eff));
  }
  const tailAr=t.span*2/(t.root+t.tip), twoStabs=!!t.split;
  for(const k of [-1,1]) for(let i=0;i<t.strips;i++){ const u=(i+.5)/t.strips, chord=t.root+(t.tip-t.root)*u, [c,n]=lay(k,0,t.incidence*rad);
    el.push(ELEMENT(twoStabs?side(k,'stab'):'stab',1,[k*u*t.span/2,t.at[0],t.at[1]],c,n,chord*t.span/2/t.strips,chord,tailAr,{up:.33,down:-.33,pitch:t.share,k,u})); }
  const finAr=f.height*2/(f.root+f.tip)*1.55;             // the tail below it acts as an end plate
  for(let i=0;i<f.strips;i++){ const u=(i+.5)/f.strips, chord=f.root+(f.tip-f.root)*u;
    el.push(ELEMENT('fin',2,[0,f.at[0]+u*f.height,f.at[1]+(f.sweep||0)*u],[0,0,-1],[1,0,0],chord*f.height/f.strips,chord,finAr,{up:.35,down:-.35,yaw:f.share*f.rudder*rad,u})); }
  const flapped=el.reduce((v,e)=>v+e.area*e.flap,0)/wingArea||1;         // the plane file gives a flap's effect on the whole wing; here it acts only where the flap is
  for(const e of el) e.flap/=flapped;
  const wash=2/(Math.PI*ar)*(t.wash??1);
  return Object.defineProperty(def,'built',{value:{el,wash,ar,wingArea,n:el.length,span:w.span,pull:t.up*rad,push:t.down*rad},enumerable:false}).built;
}

const AERO={F:[0,0,0],M:[0,0,0],lift:0,cl:0,margin:1,thrust:0,load:[0,0]};
/* The air's push on the plane, in its own axes. c holds the state:
   v the plane's speed through the air and w its turn rates (both in its own axes), elev/ail/rud the surfaces (-1 to 1),
   flap {lift, drag}, thr and alive for the engines, rho, height above the ground, quirks (0 to 1: propeller effects and wing drop), lost parts. */
function aero(def,c,out=AERO){
  const B=shapeOf(def), s=def.shape, el=B.el, [vx,vy,vz]=c.v, [wx,wy,wz]=c.w, rho=c.rho, F=out.F, M=out.M;
  let fx=0,fy=0,fz=0,mx=0,my=0,mz=0;
  const speed=Math.hypot(vx,vy,vz), ahead=-vz;
  const push=(x,y,z,X,Y,Z)=>{ fx+=X; fy+=Y; fz+=Z; mx+=y*Z-z*Y; my+=z*X-x*Z; mz+=x*Y-y*X; };
  // --- propellers first: the wings and tail sit in the air they throw back
  const P=s.props, blow=c.blow||(c.blow=[]); let thrust=0;
  for(let i=0;i<P.length;i++){
    const p=P[i], disc=Math.PI*p.radius*p.radius, on=(c.alive?c.alive[i]!==0:1), sigma=rho/SEA, power=on?c.thr*p.power*Math.max(0,1.132*sigma-.132):0, V=Math.max(ahead,0);
    let vi=8, T=0;
    if(power>0){ for(let k=0;k<7;k++){ T=power*.80/(V+vi); vi=(vi+Math.sqrt(V*V/4+T/(2*rho*disc))-V/2)/2; } const most=p.static*Math.pow(c.thr,.75)*sigma; T=1/Math.pow(Math.pow(T,-4)+Math.pow(most,-4),.25); }
    vi=Math.sqrt(V*V/4+T/(2*rho*disc))-V/2;
    T-=.5*rho*V*V*disc*(p.idle??.045)*(1-Math.min(1,c.thr*2)*(on?1:0));                                            // turned by the air, it holds the plane back
    push(...p.at,0,0,-T); thrust+=T;
    const q=p.turn*c.quirks, torque=power/(p.rpm*.1047*(.55+.45*Math.min(1,V/45)));
    mz+=q*torque; my+=q*T*p.radius*.55*(speed>3?-vy/speed:0);                                                     // torque rolls it, and the blade going down pulls harder
    const b=blow[i]||(blow[i]={}); b.v=vi*1.85; b.r=p.radius*.92; b.x=p.at[0]; b.y=p.at[1]; b.z=p.at[2]; b.turn=q*torque*.5/Math.max(rho*disc*(V+vi)*.7*p.radius,1)/p.radius;
  }
  // --- wings, then tail and fin in the wings' wake
  const near=clamp(c.height/B.span,0,2), ground=near<1.5?(16*near)*(16*near)/(1+(16*near)*(16*near)):1;           // close to the ground the wings drag less
  const lost=c.lost, air=.5*rho, pitch=c.elev*(c.elev>0?B.pull:B.push);
  let cl0=0, area0=0, deep=0, shade=1, wings=true, margin=9, left=0, right=0, lift=0;
  for(let i=0;i<B.n;i++){
    const e=el[i], r=e.r, x=r[0], y=r[1], z=r[2]; if(wings&&e.kind){ wings=false; cl0/=area0||1; shade=1-.7*deep/(area0||1); }        // all the wing strips come first
    if(lost&&lost.size&&lost.has(e.part)) continue;
    // the air coming at this strip
    let ax=-(vx+wy*z-wz*y), ay=-(vy+wz*x-wx*z), az=-(vz+wx*y-wy*x);
    for(let k=0;k<P.length;k++){ const b=blow[k], dx=x-b.x, dy=y-b.y, d=Math.hypot(dx,dy*.8); if(z>b.z&&d<b.r*1.25&&b.v>.1){ const in_=clamp((b.r*1.25-d)/(b.r*.5),0,1); az+=b.v*in_; ax+=b.turn*dy*in_; ay-=b.turn*dx*in_; } }
    if(e.kind===1) ay-=B.wash*cl0*Math.abs(vz)*(.35+.65*ground);                                                          // the wings push the air down on its way to the tail
    const cc=e.c, n=e.n, along=-(ax*cc[0]+ay*cc[1]+az*cc[2]), up=ax*n[0]+ay*n[1]+az*n[2], V2=along*along+up*up; if(V2<.04) continue;
    const V=Math.sqrt(V2), q=air*V2*e.area*(e.kind?e.kind===1?shade:.5+.5*shade:1);           // behind a stalled wing the tail gets little air
    let a=Math.atan2(up,along), more=0, cd=e.cd, top=e.up, low=e.down;
    if(e.kind===0){
      const ail=e.roll*c.ail*-1; more+=e.slope*ail; cd+=.05*ail*ail+.012*Math.abs(ail);
      if(e.flap){ more+=c.flap.lift*e.flap; cd+=c.flap.drag*e.flap; top-=.045*c.flap.lift*e.flap; }
      a+=c.quirks*.004*e.k*-1;                      // no two wings are quite the same
    } else if(e.kind===1){ const d=pitch; more-=e.slope*e.pitch*d; cd+=.06*d*d; }
    else { const d=c.rud*e.yaw; more-=e.slope*d; cd+=.12*d*d; }
    // smooth flow up to the stalling angle, a flat plate beyond it
    const s1=Math.exp(Math.min(40,-46*(a-top))), s2=Math.exp(Math.min(40,46*(a-low))), stalled=Math.min(1,1/(1+s1)+1/(1+s2)), sa=Math.sin(a), ca=Math.cos(a);
    let cl=(1-stalled)*(e.slope*(a-e.zero)+more)+stalled*(.72*2*sa*ca*(Math.abs(a)>1.57?.8:1)+more*.35);
    cd+=(1-stalled)*e.drop*ground*cl*cl+stalled*(1.25*sa*sa+.02);
    if(e.kind===0){ margin=Math.min(margin,top-a); if(e.u<.75){ cl0+=cl*e.area; area0+=e.area; deep+=e.area*smooth(0,.12,a-top); } const N=q*(cl*ca+cd*sa); if(x<0) left+=N; else right+=N; lift+=N; }
    // lift across the air, drag along it
    const L=q*cl/V, D=q*cd/V, X=L*(n[0]*along+cc[0]*up)+D*ax, Y=L*(n[1]*along+cc[1]*up)+D*ay, Z=L*(n[2]*along+cc[2]*up)+D*az;
    fx+=X; fy+=Y; fz+=Z; mx+=y*Z-z*Y+q*e.chord*(e.cm-(e.flap?c.flap.lift*e.flap*.25:0))*(1-stalled); my+=z*X-x*Z; mz+=x*Y-y*X;
  }
  // --- the body: drag along it, and a shove when the air comes from the side or below
  const D=air*speed*(s.body.drag+(c.gear??1)*(s.body.gear||0)+(lost&&lost.size?2:0)); push(0,s.body.at||0,0,-D*vx,-D*vy,-D*vz);
  for(const [z,area,flat] of s.body.side){ const sx=vx+wy*z, sy=vy-wx*z, v=Math.hypot(sx,sy); push(0,0,z,-air*area*v*sx*1.0,-air*area*(flat||.7)*v*sy,0); const k=air*Math.max(ahead,0)*area*.55; push(0,0,z,-k*sx,-k*sy*.5,0); }
  F[0]=fx; F[1]=fy; F[2]=fz; M[0]=mx; M[1]=my; M[2]=mz;
  out.lift=lift; out.cl=cl0; out.margin=margin; out.thrust=thrust; out.load[0]=left; out.load[1]=right;
  return out;
}

// the speed the instruments show: thin air up high presses less on them
const shown=a=>{ const v=len(a.wind?sub(a.vel,a.wind):a.vel); return modern(a)?v*Math.sqrt(airAt(a.pos[1])/SEA):v; };
const massOf=a=>a.def.shape.empty+(a.fuel??a.def.shape.fuel);
// What it takes to hold a steady path: the angle to the air, the elevator, and the power (or the climb, when the power is given).
// guess: an earlier answer for a speed close to this one; gear: how far the wheels are out
function steady(def,{speed,height=0,flaps=0,thr=null,climb=0,mass=def.shape.empty+def.shape.fuel,guess=null,gear=def.retract?0:1}){
  const c={v:[0,0,0],w:[0,0,0],elev:0,ail:0,rud:0,flap:def.flaps[flaps],thr:thr??.5,rho:airAt(height),height:1e3,quirks:0,gear}, W=mass*AIR.g, out={F:[0,0,0],M:[0,0,0],load:[0,0]};
  const x=guess?[guess.alpha,guess.elev,thr===null?guess.thr:guess.climb]:[.05,0,thr===null?.5:climb];
  const miss=x=>{ c.v=[0,-Math.sin(x[0])*speed,-Math.cos(x[0])*speed]; c.elev=x[1]; const g=thr===null?climb:x[2]; c.thr=thr===null?clamp(x[2],0,1.5):thr; aero(def,c,out); const th=x[0]+g;
    return [(out.F[1]-W*Math.cos(th))/W, (-out.F[2]-W*Math.sin(th))/W, out.M[0]/W]; };
  for(let n=0;n<40;n++){
    const f=miss(x); if(Math.hypot(...f)<1e-6) return {ok:true,alpha:x[0],elev:x[1],thr:c.thr,climb:thr===null?climb:x[2],margin:out.margin};
    const J=[0,1,2].map(i=>{ const h=1e-5, y=[...x]; y[i]+=h; return miss(y).map((v,k)=>(v-f[k])/h); });           // column i: how each miss changes with x[i]
    const [A,B,C]=J, det=dot(A,cross(B,C)); if(Math.abs(det)<1e-14) break;
    const d=[dot(f,cross(B,C))/det, dot(A,cross(f,C))/det, dot(A,cross(B,f))/det], k=Math.min(1,.12/Math.max(...d.map(Math.abs)));
    for(let i=0;i<3;i++) x[i]-=d[i]*k;
  }
  return {ok:false};
}

// A real plane is rigged to fly straight in the cruise. This finds the small fixed tabs on aileron and rudder that do it;
// at other speeds and powers the propeller's pull to one side comes back.
function rigOf(def){
  const s=def.shape; if(s.rig) return s.rig;
  const V=def.speeds.cruise*.92/KT, t=steady(def,{speed:V}), c={v:[0,-Math.sin(t.alpha)*V,-Math.cos(t.alpha)*V],w:[0,0,0],elev:t.elev,ail:0,rud:0,flap:def.flaps[0],thr:t.thr,rho:SEA,height:1e3,quirks:1,gear:def.retract?0:1}, out={F:[0,0,0],M:[0,0,0],load:[0,0]};
  const turn=(ail,rud)=>{ c.ail=ail; c.rud=rud; aero(def,c,out); return [out.M[1],out.M[2]]; }, [y,z]=turn(0,0), [ya,za]=turn(.1,0), [yr,zr]=turn(0,.1);
  const a=(ya-y)*10, b=(yr-y)*10, e=(za-z)*10, g=(zr-z)*10, det=a*g-b*e;
  return Object.defineProperty(s,'rig',{value:{ail:(-y*g+z*b)/det,rud:(-z*a+y*e)/det},enumerable:false}).rig;
}

/* ---------- the plane on its wheels ---------- */
// how each wheel's spring is set: every wheel carries its share of the weight when the plane stands still
function gearOf(def){
  const s=def.shape; if(s.gear) return s.gear;
  const W=(s.empty+s.fuel)*AIR.g, main=s.wheels.filter(w=>w.brake), third=s.wheels.filter(w=>!w.brake), zm=main[0].at[2], zt=third.length?third[0].at[2]:1, share=third.length?clamp(zm/(zm-zt),.06,.4):0;
  // a tailwheel turns the other way to swing the nose the same way
  const list=s.wheels.map(w=>{ const load=W*(w.brake?1-share:share)/(w.brake?main.length:third.length), sag=w.sag||.07; return {at:[w.at[0],w.at[1]-sag,w.at[2]],k:load/sag,d:load/sag*.045,sag,brake:w.brake||0,steer:(w.steer||0)*DEG*(!w.brake&&w.at[2]>zm?-1:1),castor:!!w.castor}; });
  const rest=third.length?Math.atan((third[0].at[1]-main[0].at[1])/(zt-zm)):0;       // nose up when it stands on a tailwheel
  return Object.defineProperty(s,'gear',{value:{list,rest,height:zm*Math.sin(rest)-main[0].at[1]*Math.cos(rest)},enumerable:false}).gear;
}
const GRIP={runway:{side:.65,brake:.5,roll:.02},dirt:{side:.6,brake:.42,roll:.035},grass:{side:.52,brake:.34,roll:.07}};
const LEAN=.42;         // the legs and tyres give, so their sideways pull works from this part of the way down: a plane slides or leans before it tips over

const calm=[0,0,0];
/* One tick of a plane under the Standard or Realistic model. */
function flyReal(a,dt){
  if(a.crashed) return;
  const d=a.def, s=d.shape, G=gearOf(d), ctl=a.ctl, real=a.broken||handling(a)==='real', c=a.air||(a.air={v:[0,0,0],w:[0,0,0],elev:0,ail:0,rud:0,blow:[]});
  a.time+=dt;
  const m=massOf(a), W=m*AIR.g, I=s.inertia, rho=airAt(a.pos[1]), wind=a.wind||calm;
  const at=attitude(a.q), ground=floorAt(a.pos), va=sub(a.vel,wind), V=len(va), vb=qRot(qConj(a.q),va);
  a.alpha=V>2?Math.atan2(-vb[1],-vb[2]):at.pitch; a.slip=V>2?Math.asin(clamp(vb[0]/V,-1,1)):0;
  pilot(a,c,at,V,rho,real,dt);
  c.flap=d.flaps[a.flaps]; c.thr=a.thr*(a.out?0:1); c.alive=a.dead; c.rho=rho; c.quirks=real?1:0; c.lost=a.lost; c.gear=1-a.gearAt; c.height=a.pos[1]+s.wing.at[0]-ground;
  const n=2, h=dt/n, steer=(real?ctl.yaw:clamp(ctl.yaw+ctl.roll,-1,1))/(1+V/9);
  let touching=0, hull=null, sinkAt=0, up=0;
  for(let k=0;k<n;k++){
    const v=qRot(qConj(a.q),sub(a.vel,wind)); c.v[0]=v[0]; c.v[1]=v[1]; c.v[2]=v[2]; c.w[0]=a.w[0]; c.w[1]=a.w[1]; c.w[2]=a.w[2]-(a.swirl||0);
    const o=aero(d,c), M=[o.M[0],o.M[1],o.M[2]], Fw=qRot(a.q,o.F);
    up=o.F[1];
    const push=(r,F)=>{ const b=qRot(qConj(a.q),F); Fw[0]+=F[0]; Fw[1]+=F[1]; Fw[2]+=F[2]; M[0]+=r[1]*b[2]-r[2]*b[1]; M[1]+=r[2]*b[0]-r[0]*b[2]; M[2]+=r[0]*b[1]-r[1]*b[0]; };
    touching=0;
    if(a.pos[1]-ground<8){
      const f=qRot(a.q,[0,0,-1]);
      if(a.gearAt<.5) for(const w of G.list){
        const r=qRot(a.q,w.at), x=add(a.pos,r), deep=floorAt(x)-x[1];
        if(deep<=0) continue;
        touching++;
        const nn=normalAt(x), vp=add(a.vel,qRot(a.q,cross(a.w,w.at))), vn=dot(vp,nn), stop=Math.max(0,deep-w.sag*3.2);
        const N=Math.max(0,w.k*deep+w.k*6*stop-w.d*vn); if(N<=0) continue;
        const on=surfaceOf(x), g=on?on.dirt?GRIP.dirt:GRIP.runway:GRIP.grass, turn=w.steer*steer, t=turn?Math.sin(turn):0, tc=turn?Math.cos(turn):1;
        let fx=f[0]*tc-f[2]*t, fz=f[2]*tc+f[0]*t; let F=sub([fx,f[1],fz],mul(nn,dot([fx,f[1],fz],nn))); F=norm(F); const R=cross(F,nn);
        const vf=dot(vp,F), vs=dot(vp,R), most=g.side*N;
        let along=-N*(g.roll+(a.brake?g.brake*w.brake:0))*Math.tanh(vf/.25), side=w.castor&&!w.steer?0:-most*Math.tanh(vs/(.13*Math.abs(vf)+.3));
        const all=Math.hypot(along,side); if(all>most){ along*=most/all; side*=most/all; }
        push(w.at,mul(nn,N)); push([w.at[0],w.at[1]*LEAN,w.at[2]],add(mul(F,along),mul(R,side)));
        sinkAt=Math.max(sinkAt,-vp[1],-vn*.6);         // a slope counts for less, or a smooth touchdown on rising ground would break the gear
      }
      // the rest of the plane meeting the ground: a light scrape slides, a hard knock is a crash
      for(const part in s.hull) for(const p of s.hull[part]){
        if(a.lost.size&&part==='wing'&&a.lost.has(p[0]<0?'wingL':'wingR')) continue;
        const r=qRot(a.q,p), x=add(a.pos,r), deep=floorAt(x)-x[1]; if(deep<=0) continue;
        const nn=normalAt(x), vp=add(a.vel,qRot(a.q,cross(a.w,p))), vn=dot(vp,nn), vt=sub(vp,mul(nn,vn)), st=len(vt);
        if(-vn>SCRAPE[part]||(part!=='tail'&&!(part==='wing'&&a.onGround)&&st>12)||deep>.6) hull=hull||part; else if(st>6&&a.time-a.lastBump>1){ a.lastBump=a.time; sound.clank(a.pos,.5); if(a===S) toast(part==='tail'?'The tail scraped the ground':part==='wing'?'A wingtip scraped the ground':'Scraping the ground'); }
        const N=Math.max(0,W*9*deep-W*.35*vn); push(p,add(mul(nn,N),mul(vt,-.45*N*Math.tanh(st/.5)/(st||1))));
      }
    }
    Fw[1]-=W;
    for(let i=0;i<3;i++) a.vel[i]+=Fw[i]/m*h;
    const [p,q,r]=a.w;
    a.w[0]+=(M[0]-(I[2]-I[1])*q*r)/I[0]*h; a.w[1]+=(M[1]-(I[0]-I[2])*r*p)/I[1]*h; a.w[2]+=(M[2]-(I[1]-I[0])*p*q)/I[2]*h;
    a.accY=Fw[1]/m;
    a.q=qNorm(qMul(a.q,[a.w[0]*h/2,a.w[1]*h/2,a.w[2]*h/2,1]));
    for(let i=0;i<3;i++) a.pos[i]+=a.vel[i]*h;
  }
  a.gload=up/W; a.margin=AERO.margin; { const uneven=(AERO.load[0]-AERO.load[1])/W; a.wing=[a.gload+uneven,a.gload-uneven]; }
  settle(a,dt,touching,sinkAt,hull,G);
}
const SCRAPE={nose:.9,tail:3.4,wing:1.6,belly:1.6,roof:.4};         // how hard each part can touch before it breaks, in metres a second

// what the pilot's hands do to the surfaces, and the help that Standard gives
function pilot(a,c,at,V,rho,real,dt){
  const s=a.def.shape, ctl=a.ctl, q=.5*rho*V*V, heavy=clamp((s.feel||2000)/Math.max(q,1),.12,1);       // the faster it goes, the harder the surfaces are to move
  let e=ctl.pitch<0?ctl.pitch*(.42+.5*clamp((1700-q)/1100,0,1)):ctl.pitch, l=ctl.roll, r=ctl.yaw;      // a hard push at speed would lift the pilot out of the seat and bend the wings
  // down with the power off: a stick still held back from the flare won't throw it into the air again. Add power to go around
  if(a.landing&&a.thr<.3&&e>.25&&(a.onGround||a.airTime<1.2)&&V*KT>a.def.speeds.liftOff*.65) e=.25;
  if(real){
    const rig=rigOf(a.def); c.elev=clamp(a.trim+e*heavy,-1,1); c.ail=l*Math.max(heavy,.3)+rig.ail; c.rud=r*Math.max(heavy,.25)+rig.rud;
  } else {
    // Standard: let go of the stick and the nose stays where it was left, the rudder keeps the turn tidy, and a stall is met half way
    const free=Math.abs(e)<.05&&a.airTime>.5;
    if(free){ if(a.hold===null) a.hold=clamp(at.pitch+a.w[0]*.25,-.6,.5); a.hold-=Math.max(0,.12-a.margin)*2.5*dt; const want=clamp((a.hold-at.pitch)*2.2,-.35,.35)/Math.max(.35,Math.abs(Math.cos(at.roll)))*(a.def.aerobatic&&at.u[1]<0?-1:1); a.trim=clamp(a.trim+(want-a.w[0])*.9*heavy*dt,-.9,.9); e=clamp((want-a.w[0])*1.1,-.7,.7); }
    else { a.hold=null; if(!a.onGround) a.trim=clamp(a.trim+(e>0?e*clamp(a.margin*12,0,1):e)*.16*clamp((1700-q)/1100,.1,1)*dt,-.9,.9); }        // the trim follows the hand, less so at speed, and never further into a stall
    if(!a.onGround&&a.margin<0&&a.trim>0) a.trim*=Math.exp(-1.5*dt);
    const near=clamp((.045-a.margin+Math.max(0,a.w[0]-.15)*.1)*9,0,.75);        // looks a tenth of a second ahead, or a strong tail would swing it in and out of the stall
    if(!a.onGround&&near>0){ e=Math.min(e,1)-near*(1+Math.max(0,e)); }
    c.elev=clamp(a.trim+e*heavy,-1,1);
    c.ail=clamp(l*Math.max(heavy,.35)+(Math.abs(l)<.05&&!a.onGround?clamp(a.w[2]*.6,-.3,.3):0),-1,1);
    if(!a.onGround&&a.margin<0) r*=clamp(1+a.margin*9,0,1);         // a stalled wing and full rudder would make a spin
    c.rud=clamp(r+(a.onGround||Math.abs(r)>.05?0:clamp(a.slip*2.4,-.8,.8)),-1,1);
  }
}

/* ---------- rules the plane obeys ---------- */
const handling=a=>a===S?rules.handling:a.handling||'easy';
const running=(a,i=0)=>!a.out&&!(a.dead&&a.dead[i]===0);          // does engine i turn?
const modern=a=>!!a.def.shape&&(a.broken||handling(a)==='standard'||handling(a)==='real');
const KNOCKS={nose:'You hit nose first.',tail:'The tail hit the ground.',wing:'A wingtip hit the ground.',belly:'You came down on the belly.',roof:'You hit the ground upside down.'};
// landings, crashes and the ground, with the same rules as the Easy model
function settle(a,dt,touching,sink,hull,G){
  const y=a.pos[1], edge=ship.on&&(touching||hull)&&y>DECK.top&&!overDeck(a.pos);          // past the end of the deck, with the last wheel still on it
  const terr=edge?DECK.top:landAt(a.pos), ground=Math.max(0,terr), high=y-ground-G.height, rw=edge?ship.field:surfaceOf(a.pos), slope=edge?0:roughAt(a.pos), T=a.def.landing, slow=slowOnGround(a);
  if(terr<.1 && high<1 && slow) return bump(a,'water');
  if(slope>.45 && high<1 && slow && !rw) return bump(a,'slope');
  if(high<-.9&&a.airTime>.3&&overDeck(a.pos)) return crash(a,RAMMED,'building');
  if(y<ground+.3) hull=hull||'roof';
  if(touching||hull){
    if(terr<.5 && !slow) return ditch(a,sink||Math.max(0,-a.vel[1]));
    if(!a.onGround && a.airTime>.4){
      if(sink>T.crashSink) return crash(a,'You dived into the ground.');
      if(sink>hardest(a)) return crash(a,'You touched down at '+Math.round(sink*196.85)+' feet per minute, too hard for the gear.');
    }
    if(hull) return crash(a,a.gearAt>.5&&(hull==='belly'||hull==='nose')?WHEELS_UP:KNOCKS[hull]);
    if(!rw && slope>.16 && !slow) return crash(a,'You flew into the hillside.');
    if(!a.onGround && a.flown && a.airTime>1.5) touchdown(a,-sink,rw);
    a.onGround=true; a.airTime=0;
  } else if(high>.1||!a.onGround){
    if(high>.1) a.onGround=false;
    a.airTime+=dt; if(a.airTime>2 && high>8) a.flown=true;
  }
  stopped(a,high);
  if(a.crashed||a.afloat) return;
  collide(a);
  if(a.crashed) return;
  if(a.airTime>.6) a.safe=null;
  if(a.onGround && terr>=.1 && slope<=.45) a.safe={pos:[...a.pos],q:[...a.q]};
  const V=len(a.wind?sub(a.vel,a.wind):a.vel);
  a.stall=!a.onGround && a.margin<.04 && V>5;
  strain(a,shown(a),a.wing[0],a.wing[1],dt);
}
// Put a plane at the start of a flight into balance: trimmed for its speed, or standing on its wheels
function ready(a,gamma){
  const d=a.def, V=len(a.vel);
  a.trim=0; a.hold=null; a.holdStick=0;
  if(V<5){ const G=gearOf(d); if(G.rest) a.q=qMul(a.q,qAxis(1,0,0,G.rest)); a.pos[1]+=G.height-d.gearHeight; a.trim=takeoffTrim(a); return; }
  const t=steady(d,{speed:V,height:a.pos[1],flaps:a.flaps,climb:gamma,mass:massOf(a),gear:1-a.gearAt});
  if(!t.ok) return;
  const hdg=attitude(a.q).hdg; a.q=qEuler(hdg,t.alpha+gamma,0); a.trim=t.elev; a.thr=clamp(t.thr,0,1);
}
const takeoffTrim=a=>{ const t=steady(a.def,{speed:a.def.speeds.liftOff*1.2/KT,flaps:a.flaps,thr:1,mass:massOf(a),gear:1}); return t.ok?t.elev:0; };
// changing the handling in the middle of a flight: take over at the speed and attitude it has now
function takeOver(a){
  if(!modern(a)||a.crashed) return;
  a.hold=null; a.air=null;
  if(a.onGround){ const G=gearOf(a.def), at=attitude(a.q); if(at.pitch<G.rest*.5){ a.q=qEuler(at.hdg,G.rest,0); a.pos[1]+=G.height-a.def.gearHeight; } }
  const V=len(a.wind?sub(a.vel,a.wind):a.vel), t=V>20&&!a.onGround?steady(a.def,{speed:V,height:a.pos[1],flaps:a.flaps,thr:a.thr,mass:massOf(a),gear:1-a.gearAt}):null;
  a.trim=t?(t.ok?clamp(t.elev,-.8,.8):0):takeoffTrim(a);
}

/* ---------- fuel, failures, and breaking ---------- */
const refuel=a=>{ a.fuel=fuelOf(a.def); if(a.out==='fuel') a.out=''; };
// a flight on Hard or Expert starts with enough for about 25 minutes of cruising
const ration=a=>{ const s=a.def.shape; return Math.min(s.fuel,s.props.reduce((p,q)=>p+q.power,0)/1000*.65*s.burn*25/60); };
function setFailure(from=0){
  const r=rules.failures; game.failAt=r==='never'?0:Math.random()<(r==='rare'?.06:.2)?from+20+Math.random()*220:0;
  if(!from&&rules.fuel==='burns'&&S.def.shape) S.fuel=ration(S);
}
const SIDES=['Left','Right'];
function engines(a,dt){
  const s=a.def.shape; if(!s) return;
  if(a===S&&game.failAt&&!a.out&&a.time>game.failAt&&rules.failures!=='never'&&!a.onGround){ game.failAt=0;
    if(s.props.length>1&&!a.dead){ const i=Math.random()<.5?0:1; a.dead=s.props.map((_,k)=>+(k!==i)); toast(SIDES[i]+' engine failed \u00b7 hold '+SIDES[1-i].toLowerCase()+' rudder'); }
    else if(!a.dead){ a.out='failed'; toast('Engine failure \u00b7 find somewhere to land'); } }
  if(a!==S||rules.fuel!=='burns'){ if(a.out==='fuel') a.out=''; return; }
  if(a.out) return;
  const kw=s.props.reduce((p,q)=>p+q.power,0)/1000*powerLeft(a);
  const before=a.fuel, low=ration(a)*.2; a.fuel=Math.max(0,a.fuel-(.06+.94*a.thr)*kw*s.burn/3600*dt);
  if(a===S&&before>low&&a.fuel<=low) toast('Fuel is low \u00b7 land soon');
  if(a.fuel<=0){ a.out='fuel'; if(a===S) toast('Out of fuel \u00b7 find somewhere to land'); }
}
// Too fast, or pulling too hard. v: the speed the instruments show; l and r: what each wing carries, in times the plane's weight
function strain(a,v,l,r,dt){
  const s=a.def.shape; a.over=''; if(!s||a!==S||a.broken||rules.strain==='off'||a.onGround) return;
  const fast=v*KT/s.limits.speed, [lo,hi]=s.limits.g, pull=Math.max(l/hi,r/hi,l/lo,r/lo);
  if(fast>1) a.over='TOO FAST'; else if(pull>1) a.over='TOO HARD';
  if(rules.strain!=='damage') return;
  // never at once: from the first warning to the break there is always more than a second to let go, and a rested wing recovers
  const wear=Math.min(.8,(fast>1.06?(fast-1.06)*2.5:0)+(pull>1.1?(pull-1.1)*1.4:0));
  a.strain=Math.max(0,a.strain+(wear||(a.over?0:-.3))*dt);
  if(a.strain>1) breakOff(a,Math.max(l/hi,l/lo)>Math.max(r/hi,r/lo)?'L':'R');
}
// everything fixed to one wing: its own surfaces, and the engines, wheels, booms and guns further out than where it starts
function onWing(a,side){
  const P=a.model.parts, s=side==='L'?-1:1, from=n=>P[n].c[0]*s-P[n].e[0], start=from('wing'+side)-.05, own=new RegExp('^(wing|ail|flap|slat|strut|spoil|tip)\\w*'+side+'\\d?$'), gear=a.def.retract?/^(eng|prop|boom|gear|door|arm_)/:/^(eng|prop|boom|arm_)/;
  const gone=a.model.names.filter(n=>own.test(n)||gear.test(n)&&from(n)>start);
  return gone.includes('boom'+side)?gone.concat(a.model.names.filter(n=>/^(fin|rud)/.test(n)&&n.endsWith(side))):gone;
}
// a wing comes off, with all that
function breakOff(a,side){
  const gone=onWing(a,side), props=a.model.info.props.map(p=>+!gone.includes(p.part)); if(props.includes(0)) a.dead=props.map((on,i)=>on&&(a.dead?a.dead[i]:1));
  a.broken=true; a.air=null; a.over=''; for(const n of gone) a.lost.add(n);
  FX.shed(a,gone); sound.clank(a.pos,1.4); if(a===S) toast('A wing broke off');
}
