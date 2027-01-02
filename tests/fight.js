// node tests/fight.js [--page flight-simulator-offline.html] [groups]
// Combat: guns, rockets and damage by part, the five kinds of flight from the menu to the result card, landing to mend and load,
// the other pilots (an hour of flying without hitting anything), a beginner's chances on Relaxed, and what eight aircraft cost.
'use strict';
const path=require('path'), {open,ROOT}=require('./browser.js');
const args=process.argv.slice(2), at=args.indexOf('--page'), page=path.join(ROOT,at>=0?args.splice(at,2)[1]:'index.html');
let bad=0; const check=(ok,what,more='')=>{ console.log((ok?'  ok   ':'  FAIL ')+what+(ok?'':'  '+(typeof more==='string'?more:JSON.stringify(more)))); if(!ok) bad++; };
const LV=['relaxed','normal','hard','expert'];

// helpers that run inside the game's page
const INSIDE=()=>{
  let seed=7; Math.random=()=>{ seed=(Math.imul(seed,1103515245)+12345)&0x7fffffff; return seed/0x7fffffff; };
  window.DUEL={
    seed:n=>{ seed=n; },
    async begin(kind,level,setup={},rival=0){ chooseLevel(level); setRule('failures','never'); await loadPlane(setup.plane||'fighter'); become(S,setup.plane||'fighter'); Object.assign(fight,{kind,rival}); Object.assign(fight.setup,{foe:'scout',n:1,mates:0,from:'air'},setup); const mode=fight.setup.from==='air'?'fightair':'fight'; for(const m of missingFor(mode)) await loadModel(m); start(mode); paused=true; $('rTitle').textContent=''; },
    // a plane that hangs still ahead of yours, seen from behind
    async still(id,level,far=200){ await this.begin('duel',level,{foe:id}); const b=fight.foes()[0]; b.mind=null; S.pos=[-9000,900,5000]; S.q=qEuler(0,0,0); S.vel=[0,0,-80]; b.pos=[-9000,900,5000-far]; b.q=qEuler(0,0,0); b.vel=[...S.vel]; fight.target=b; return b; },
    // flies for sec seconds with fn(t) for the hands
    fly(sec,fn){ for(let i=0;i<sec*120;i++){ const c=fn&&fn(i/120)||{}; for(const k of ['pitch','roll','yaw']) ctl[k]=c[k]||0; if(c.thr!=null) S.thr=c.thr; S.brake=!!c.brake; S.firing=!!c.fire; step(1/120); if(c.stop) return i/120; } return sec; },
    // somebody with a keyboard: turns towards the yellow ring, climbs and dives a little, holds the trigger when it is close
    keys(sec){ let K={p:0,r:0}; const key=(c,t)=>c+clamp(t-c,-(t===0||t*c<0?6:2.6)/120,(t===0||t*c<0?6:2.6)/120), hist=[]; let want={p:0,r:0}, next=0, side=1;
      return this.fly(sec,t=>{ const b=fight.target, done=fight.over||S.crashed||S.downed; if(done) return {stop:true}; if(!b) return {thr:1};
        const at=attitude(S.q), lead=leadOn(S,b.pos,b.vel).to, L=len(lead), d=mul(lead,1/L); hist.push({t,x:dot(d,at.r),y:dot(d,at.u),z:dot(d,at.f),L}); while(hist.length>1&&hist[1].t<=t-.3) hist.shift(); const o=hist[0];          // seen 0.3 seconds late
        if(t>=next){ next=t+.12; const low=S.pos[1]<floorAt(S.pos)+160, phi=Math.atan2(o.x,Math.max(.05,o.y)), off=Math.atan2(Math.hypot(o.x,o.y),o.z)/DEG, turn=o.z<.5||off>12;
          if(o.z>0||Math.abs(o.x)>.5) side=Math.sign(o.x)||1; const bank=low?0:turn?side*Math.min(1,Math.max(Math.abs(o.x)*3,o.z<0?1:.3))*62*DEG:clamp(phi,-1,1)*Math.min(1,off/4)*40*DEG, e=bank-at.roll; want.r=Math.abs(e)<5*DEG?0:Math.sign(e);          // one side, and round
          want.p=low?+(at.f[1]<.15):turn?Math.abs(at.roll)>35*DEG?at.pitch<(o.y>0&&d[1]>.1?25:8)*DEG?1:0:clamp(Math.round((d[1]-at.f[1])*5),-1,1):Math.abs(o.y)<.012?0:Math.sign(o.y); }
        K.p=key(K.p,want.p); K.r=key(K.r,want.r); return {thr:1,pitch:K.p,roll:K.r,fire:o.L<520&&o.z>.985}; }); }
  };
};
const ready=async(opt={})=>{ const b=await open(page,{width:360,height:240,offline:/offline/.test(page),...opt}); await b.page.evaluate(INSIDE); return b; };
const finish=async b=>{ check(!b.errors.length,'no errors in the page',b.errors.slice(0,3).join(' | ')); await b.close(); };

// bullets and rockets go where the circle points, and each part breaks in its own way
async function shooting(){
  const b=await ready(), p=b.page;
  const aim=await p.evaluate(async LV=>{ const o={}; for(const lv of LV){ const e=await DUEL.still('enemy',lv,240); e.def=Object.assign({},e.def,{tough:{engine:1e4,wing:1e4,tail:1e4,body:1e4}}); let n=0; for(let i=0;i<120*2;i++){ S.pos=[-9000,900,5000]; S.vel=[0,0,-80]; S.q=qEuler(0,0,0); S.w=[0,0,0]; e.pos=[-9000,900,4760]; e.vel=[0,0,-80]; e.q=qEuler(0,0,0); S.firing=true; guns(S,1/120); weapons(1/120); S.time+=1/120; n++; } o[lv]={fired:fight.fired,hits:fight.hits,left:S.rounds}; } return o; },LV);
  for(const lv of LV) check(aim[lv].fired>70&&aim[lv].hits>aim[lv].fired*(lv==='relaxed'?.7:.35),`${lv}: ${aim[lv].hits} of ${aim[lv].fired} bullets hit a plane in the middle of the sight`,aim[lv]);
  const parts=await p.evaluate(async()=>{ const o={}; for(const z of ['left','right','tail','e0','body']){ DUEL.seed(z==='body'?5:3); const e=await DUEL.still('enemy','hard'); let n=0; while(!e.downed&&!e.crashed&&n<400){ hit(e,z,1,S,e.pos); n++; } const how=e.downed&&e.downed.how, lost=[...e.lost]; DUEL.fly(200,()=>({pitch:0,thr:.5,stop:S.crashed||e.crashed||e.afloat||!aircraft.includes(e)})); o[z]={n,how,lost,out:e.out,fire:e.burning,down:e.crashed||e.afloat||!aircraft.includes(e)?'down':'flying',kills:fight.kills}; } return o; });
  check(parts.left.how==='wing'&&parts.left.lost.some(n=>/L$/.test(n))&&!parts.left.lost.some(n=>/R$/.test(n)),'a broken left wing comes off, and only that one',parts.left); check(parts.right.how==='wing'&&parts.right.lost.some(n=>/R$/.test(n)),'so does the right one',parts.right);
  check(parts.tail.how==='tail'&&parts.tail.lost.length>0,'a broken tail comes off',parts.tail); check(parts.e0.how==='engine'&&parts.e0.out,'a broken engine stops',parts.e0); check(parts.body.fire,'a broken body burns',parts.body);
  check(Object.values(parts).every(x=>x.kills===1&&x.down!=='flying'),'each of them counts once and comes down',parts);
  // nothing that hung on a lost wing may stay behind in the air, and nothing else may go with it. Fixed wheels and air intakes sit on the body
  const hung=await p.evaluate(async()=>{ const o={}; for(const id of ['gunship','bomber','interceptor','enemy','scout']){ const e=await DUEL.still(id,'hard'), P=e.model.parts, all=[...e.model.names]; breakOff(e,'L'); const edge=P.wingL.c[0]+P.wingL.e[0];
    o[id]={left:all.filter(n=>!e.lost.has(n)&&P[n].c[0]+P[n].e[0]<edge&&!/^(stab|elev|fin|rud|pant|intake)/.test(n)), right:[...e.lost].filter(n=>P[n].c[0]>=0), turning:e.model.info.props.filter((q,i)=>e.lost.has(q.part)&&running(e,i)).length, engines:e.model.info.props.filter(q=>e.lost.has(q.part)).length}; } return o; });
  check(Object.values(hung).every(x=>!x.left.length&&!x.right.length&&!x.turning)&&hung.gunship.engines===1&&hung.bomber.engines===2,'engines, wheels and guns go with the wing they hang on',hung);
  const me=await p.evaluate(async LV=>{ const o=[]; for(const lv of LV){ await DUEL.begin('duel',lv); let n=0; while(!S.downed&&!S.crashed&&n<900){ hit(S,'left',1,fight.foes()[0],S.pos); n++; } o.push(n); } return o; },LV);
  check(me[0]>me[1]&&me[1]>me[2]&&me[2]===me[3]&&me[0]/me[2]>2.2,`you take ${me.join(', ')} hits in a wing from Relaxed to Expert`,me);
  const rocket=await p.evaluate(async LV=>{ const o=[]; for(const lv of LV) for(const [far,dive] of [[600,15],[450,22],[800,12]]){ await DUEL.begin('targets',lv); lesson(2); const g=targets[0]; targets.length=1; fight.target=g; const d=norm([Math.cos(dive*DEG),-Math.sin(dive*DEG),0]); S.pos=sub(g.pos,mul(d,far)); S.q=qEuler(Math.PI/2,-dive*DEG,0); S.vel=mul(d,85); launchRocket(S); for(let i=0;i<800&&rockets.length;i++) weapons(1/120); o.push({lv,far,sunk:!!g.gone}); } return o; },LV);
  check(rocket.every(x=>x.sunk),'a rocket hits the boat in the circle, from 450 to 800 metres',rocket);
  const pop=await p.evaluate(async()=>{ await DUEL.begin('targets','normal'); const g=fight.target; S.pos=add(g.pos,[0,0,260]); S.q=qEuler(0,0,0); S.vel=[0,0,-70]; takeOver(S); DUEL.fly(1.2,()=>({fire:true,stop:g.gone})); return {gone:!!g.gone,item:g.item}; }); check(pop.gone&&pop.item==='balloon','a balloon pops',pop);
  const empty=await p.evaluate(async LV=>{ const o=[]; for(const lv of LV){ await DUEL.begin('duel',lv); o.push(S.rounds===Infinity?'no end':S.rounds); } S.rounds=3; S.firing=true; for(let i=0;i<60;i++) guns(S,1/120); o.push(S.rounds); return o; },LV); check(empty[0]==='no end'&&empty[1]>empty[2]&&empty[2]===empty[3]&&empty[4]===0,`rounds from Relaxed to Expert: ${empty.slice(0,4).join(', ')}`,empty);
  await finish(b);
}

// every kind of flight, through the menu, to its result card
async function kinds(){
  const b=await ready({width:900,height:560}), p=b.page; await p.evaluate(()=>{ chooseLevel('normal'); setRule('failures','never'); openMenu(); });
  const go=async(kind,from='air')=>{ await p.click('#bCombat'); await p.click(`[data-fight=${kind}]`); await p.selectOption('#f-from',from); await p.click('#fGo'); await p.waitForFunction(()=>fight.on&&!paused&&$('combat').classList.contains('hidden'),null,{timeout:60000}); await p.evaluate(()=>{ paused=true; }); };
  // shoots down whatever comes, and waits for the card
  const clear=(sec=90)=>p.evaluate(async sec=>{ let t=0; const was=[]; S.assist=false; for(;t<sec*120&&!fight.over&&!S.crashed;t++){ S.pos=[S.pos[0],700,S.pos[2]]; S.vel=[0,0,-80]; S.q=qEuler(0,0,0); S.w=[0,0,0]; S.hurt=null; if(t%120===60){ const g=targets.find(g=>!g.gone); if(g) hitTarget(g,99,S,g.pos); else for(const e of fight.foes()){ hit(e,'body',200,S,e.pos); was.push(e.plane); } } step(1/120); } await new Promise(r=>setTimeout(r,900)); frameOnce(); const shown=!$('result').classList.contains('hidden'); return {was,over:fight.over,shown,title:$('rTitle').textContent,text:$('rText').textContent,score:$('rScore').textContent,next:$('rCont').textContent,step:fight.step,wave:fight.wave,gl:gl.getError()}; },sec);
  await go('targets'); let r=await clear(); check(r.over&&r.shown&&r.step===2&&r.title==='All targets down'&&/^Score \d+/.test(r.score)&&!r.gl,'target practice: balloons, the drone, the boats, and a score',r);
  await p.evaluate(()=>openMenu()); await go('duel'); r=await clear(); check(r.over&&r.title==='You won'&&/1 of 1/.test(r.text)&&/Score/.test(r.score),'a dogfight is won when the enemy is down',r);
  await p.evaluate(()=>openMenu()); await go('defend'); r=await clear(); check(r.over&&/untouched/.test(r.title)&&r.was.includes('bomber'),'the field is saved when the bombers are down',r);
  await p.evaluate(()=>openMenu()); await go('defend'); r=await p.evaluate(async()=>{ S.pos=[9000,1500,9000]; let t=0; for(;t<330*120&&!fight.over;t++){ S.pos=[9000,1500,9000]; S.vel=[0,0,-80]; S.q=qEuler(0,0,0); S.hurt=null; S.crashed=false; S.downed=null; step(1/120); } return {t:Math.round(t/120),title:$('rTitle').textContent||'',field:fight.field,over:fight.over,mates:fight.log.length}; }); check(r.over&&(r.field<100||r.mates>0),`bombers that nobody meets reach the field (${Math.round(r.field)}% left after ${r.t} s)`,r);
  await p.evaluate(()=>openMenu()); await go('waves'); r=await p.evaluate(async()=>{ let best=0; for(let t=0;t<150*120&&fight.wave<5;t++){ S.pos=[S.pos[0],900,S.pos[2]]; S.vel=[0,0,-80]; S.q=qEuler(0,0,0); S.w=[0,0,0]; S.hurt=null; if(t%120===60) for(const e of fight.foes()) hit(e,'body',200,S,e.pos); best=Math.max(best,fight.foes().length); step(1/120); } const o={wave:fight.wave,best,score:fight.score}; S.hurt=null; for(let i=0;i<400&&!S.downed;i++) hit(S,'body',9,fight.foes()[0]||null,S.pos); let t=0; for(;t<90*120&&!S.crashed&&!S.afloat;t++) step(1/120); await new Promise(r=>setTimeout(r,5600)); o.end=S.crashed||!!S.afloat; o.title=$('rTitle').textContent; o.points=$('rScore').textContent; o.shown=!$('result').classList.contains('hidden'); return o; });
  check(r.wave===5&&r.best>=2&&r.end&&r.title==='Wave 5'&&/Score \d/.test(r.points)&&r.shown,'waves grow, and end with the wave you reached',r);
  await p.evaluate(()=>openMenu()); await go('ladder'); r=await clear(); check(/Sparrow is beaten/.test(r.title)&&r.next==='Fight Old Stone','the ladder: one rival beaten, the next one is offered',r);
  await p.click('#rCont'); const next=await p.evaluate(()=>{ paused=true; return {rival:fight.rival,foe:fight.foes().map(a=>a.name+' '+a.plane),on:fight.on}; }); check(next.rival===1&&next.foe[0]==='Old Stone gunship','and comes at once',next);
  const menu=await p.evaluate(()=>{ openMenu(); openCombat(); const o={best:{},locked:[...$('f-rival').options].map(x=>x.disabled)}; document.querySelectorAll('[data-fight]').forEach(q=>o.best[q.dataset.fight]=q.querySelector('i').textContent); $('fBack').click(); return o; });
  check(/\d/.test(menu.best.targets)&&/\d/.test(menu.best.duel)&&/\d/.test(menu.best.defend)&&/\d/.test(menu.best.waves)&&/^1 of 5/.test(menu.best.ladder)&&menu.locked.join()==='false,false,true,true,true','best scores and locked rivals are in the menu',menu);
  const back=await p.evaluate(()=>{ const o={flew:S.plane,own:ownPlane()}; start('free'); paused=true; o.now=S.plane; o.on=fight.on; o.n=aircraft.length; o.armed=!!S.rounds; for(let i=0;i<240;i++) step(1/120); o.shots=shots.length; return o; }); check(back.flew==='fighter'&&back.own==='classic'&&back.now==='classic'&&!back.on&&back.n===1&&!back.armed&&!back.shots,'every other flight stays peaceful, in the plane you had',back);
  await p.reload(); await p.waitForFunction(()=>window.frameOnce); const kept=await p.evaluate(()=>{ openCombat(); return {kind:picks.kind,best:document.querySelector('[data-fight=ladder] i').textContent}; }); check(kept.kind==='ladder'&&/1 of 5/.test(kept.best),'choices and records are still there after a reload',kept);
  await finish(b);
}

// landing in the middle of a fight mends and loads the plane; a player on the deck, or just off it, is left alone
async function home(){
  const b=await ready(), p=b.page;
  for(const lv of ['normal','hard']){ const r=await p.evaluate(async lv=>{ await DUEL.begin('waves',lv); const f=fieldById('home'), o={}; S.hurt={e:[.6],left:.7,right:0,tail:0,body:.2,puff:0}; S.rounds=10; S.rockets=0; o.needs=needsHome(); S.pos=[f.x,f.elev+S.def.gearHeight+.02,f.z+200]; S.q=qEuler(0,0,0); S.vel=[0,-.6,-34]; S.w=[0,0,0]; S.gearUp=false; S.gearAt=0; S.flown=true; S.airTime=9; S.thr=0; takeOver(S); for(const a of aircraft) if(a!==S) a.pos=[9000,900,-9000]; o.t=DUEL.fly(40,()=>({thr:0,brake:true,stop:S.crashed||S.onGround&&len(S.vel)<1&&!S.hurt})); Object.assign(o,{crashed:S.crashed&&$('rText').textContent,hurt:!!S.hurt,rounds:S.rounds,rockets:S.rockets,on:fight.on&&!fight.over,foes:fight.foes().length,card:!$('result').classList.contains('hidden'),spare:sparesS()}); return o; },lv);
    check(r.needs&&!r.crashed&&!r.hurt&&r.rounds>500&&r.rockets>0&&r.on&&r.foes>0&&!r.card&&r.spare,`${lv}: landing at Home Field mends and loads the plane, and the fight goes on`,r); }
  const d=await p.evaluate(async()=>{ await DUEL.begin('duel','hard',{from:'deck',foe:'enemy'}); const o={shoe:!!S.shoe}; for(let i=0;i<60*120;i++) step(1/120); o.hurt=worst(S); o.near=Math.min(...fight.foes().map(a=>len(sub(a.pos,S.pos)))); o.aim=fight.foes().some(a=>a.mind.target===S); S.hurt={e:[.5],left:0,right:0,tail:0,body:0,puff:0}; S.rounds=0; relaunch(S); o.fixed=!S.hurt&&S.rounds>0&&!!S.shoe; o.end=DUEL.fly(14,t=>({thr:1,pitch:S.shoe||shipSide(S.pos)[1]>-40?0:clamp((8*DEG-attitude(S.q).pitch)*3-S.w[0]*1.2,-.3,.6),roll:clamp(-attitude(S.q).roll*2+S.w[2]*.4,-1,1)})); o.up=S.pos[1]; return o; });
  check(d.shoe&&!d.hurt&&!d.aim,'nobody shoots at a plane on the deck',d); check(d.fixed&&d.up>40,'back on the launcher it is mended and loaded, and it gets away',d);
  await finish(b);
}

// eight aircraft in the air for eight minutes each, more than an hour together, with both flight models: nobody hits the ground, and everybody fights
async function pilotsFly(){
  const b=await ready(), p=b.page;
  for(const [model,lv] of [['easy','normal'],['standard','hard']]){ const r=await p.evaluate(async([model,lv])=>{ const ids=['scout','enemy','interceptor','gunship','ace','fighter','bomber','drone']; for(const id of ids) await loadModel(look(PLANES[id])); await DUEL.begin('duel',lv); DUEL.seed(11); aircraft.length=1; fight.over=true;
      const crash0=crash, hit0=hit, model0=modelFor, out=[]; crash=(a,why,kind)=>{ out.push(a.plane+': '+why+' ('+a.mind.mode+')'); crash0(a,why,kind); }; hit=()=>{}; modelFor=a=>{ if(a.handling!==model){ a.handling=model; takeOver(a); } };
      const list=ids.map((id,i)=>spawn(id,i%2,[-6000+i*700,700+i*30,2000+i*300],i*1.3)); let shotsFired=0, n=0, slow=0; const t0=performance.now();
      for(let i=0;i<8*60*120;i++){ S.pos=[-20000,3000,0]; S.vel=[0,0,-80]; S.crashed=false; weather.t+=1/120; pilots(1/120); for(const a of aircraft) if(a!==S&&!a.crashed){ windAt(a,200); engines(a,1/120); fly(a,1/120); } if(i%4===0){ weapons(1/30); shotsFired+=list.some(a=>a.firing); shots.length=0; } if(i%60===0) for(const a of list){ n++; slow+=a.stall?1:0; } }
      crash=crash0; hit=hit0; modelFor=model0; const ms=(performance.now()-t0)/(8*60*120); aircraft.length=1; return {out,fired:shotsFired,slow:slow/n,ms:+ms.toFixed(3)}; },[model,lv]);
    check(!r.out.length&&r.fired>20&&r.slow<.05,`${model==='easy'?'the light model':'the real model'}: an hour of fighting and nobody flies into anything (${r.ms} ms a tick for eight)`,r); }
  await finish(b);
}

// a beginner with a keyboard beats a Scout on Relaxed, and is not shot down by the first enemy on Normal
async function beginner(){
  const b=await ready(), p=b.page;
  const r=await p.evaluate(async()=>{ const o=[]; for(const [lv,foe,n] of [['relaxed','scout',5],['relaxed','enemy',3],['normal','scout',2]]) for(let k=0;k<n;k++){ await DUEL.begin('duel',lv,{foe}); DUEL.seed(100+k*37); start('fightair'); paused=true; const t=DUEL.keys(240); o.push({lv,foe,t:Math.round(t),won:fight.over&&!S.crashed&&!S.downed,hurt:+worst(S).toFixed(2),end:S.crashed||S.downed?$('rText').textContent||'shot down':''}); } return o; });
  const of=(lv,foe)=>r.filter(x=>x.lv===lv&&x.foe===foe); check(of('relaxed','scout').filter(x=>x.won).length>=3,'Relaxed: a beginner beats the Scout within a few tries',of('relaxed','scout')); check(of('relaxed','enemy').some(x=>x.won),'Relaxed: and the Fighter',of('relaxed','enemy')); check(!of('normal','scout').some(x=>x.end),'Normal: the Scout does not shoot a beginner down in four minutes',of('normal','scout'));
  await finish(b);
}

// eight aircraft and the carrier in one picture
async function crowd(){
  const b=await ready({width:844,height:390}), p=b.page;
  const r=await p.evaluate(async()=>{ await DUEL.begin('duel','normal',{foe:'enemy',n:4,mates:3,from:'deck'}); let calls=0, tris=0; const d0=gl.drawElements, d1=gl.drawArrays, d2=gl.drawElementsInstanced; const list=aircraft.filter(a=>a!==S); list.forEach((a,i)=>{ a.pos=shipSpot(-120+i*40,-260-i*25,DECK.top+30+i*6); a.q=qEuler(ship.hdg+1,0,0); });
    gl.drawElements=function(m,n,...q){ calls++; tris+=n/3; return d0.call(gl,m,n,...q); }; gl.drawArrays=function(m,f,n){ calls++; tris+=n/3; return d1.call(gl,m,f,n); }; if(d2) gl.drawElementsInstanced=function(m,n,t,o,k){ calls++; tris+=n/3*k; return d2.call(gl,m,n,t,o,k); };
    frameOnce(); const all={calls,tris:Math.round(tris)}; calls=tris=0; aircraft.length=1; ship.on=false; frameOnce(); const none={calls,tris:Math.round(tris)}; return {all,none,gl:gl.getError(),n:list.length+1}; });
  check(r.n===8&&!r.gl&&r.all.tris-r.none.tris<420000&&r.all.calls-r.none.calls<420,`eight aircraft and the carrier add ${r.all.tris-r.none.tris} triangles and ${r.all.calls-r.none.calls} draw calls`,r);
  await finish(b);
}

// the combat menu and the buttons of a fight fit on every screen
async function screens(){
  for(const [w,h] of [[320,568],[375,667],[390,844],[430,932],[667,375],[844,390],[1180,820]]){
    const b=await ready({width:w,height:h,context:{hasTouch:true,isMobile:true}}), p=b.page; await p.addStyleTag({content:'*{animation:none!important}'});
    const r=await p.evaluate(async()=>{ const out=[], box=e=>e.getBoundingClientRect(), seen=e=>{ const q=box(e); return q.width>0&&q.height>0&&getComputedStyle(e).visibility!=='hidden'; };
      openMenu(); openCombat(); for(const k of Object.keys(KINDS)){ picks.kind=k; showCombat(); const card=document.querySelector('#combat .card'), c=box(card); if(c.top<0||c.bottom>innerHeight+1||c.left<0||c.right>innerWidth+1) out.push('menu '+k+' off the screen '+[c.top,c.bottom].map(Math.round)); for(const e of card.querySelectorAll('select,button,p')) if(seen(e)){ const q=box(e); if(q.left<c.left-1||q.right>c.right+1||e.scrollWidth>e.clientWidth+2) out.push('menu '+k+': '+(e.id||e.textContent)+' sticks out'); } if(box($('fGo')).bottom>innerHeight) out.push('menu '+k+': the start button is out of sight'); }
      for(const lv of ['relaxed','hard']){ await DUEL.begin('duel',lv,{foe:'enemy'}); $('combat').classList.add('hidden'); $('menu').classList.add('hidden'); document.body.classList.add('touching'); S.gearUp=false; S.time=99; toastUntil=0; for(let i=0;i<60;i++) step(1/120); frameOnce(); const list=[...document.querySelectorAll('#ui button, #hud button, #touch button, #pads button, button')].filter(e=>seen(e)&&!e.closest('.overlay')); 
        for(let i=0;i<list.length;i++){ const q=box(list[i]); if(q.left<0||q.right>innerWidth+1||q.top<0||q.bottom>innerHeight+1) out.push(lv+': '+(list[i].id||list[i].textContent)+' off the screen'); for(let k=i+1;k<list.length;k++){ const e=box(list[k]); const x=Math.min(q.right,e.right)-Math.max(q.left,e.left), y=Math.min(q.bottom,e.bottom)-Math.max(q.top,e.top); if(x>2&&y>2&&!list[i].contains(list[k])&&!list[k].contains(list[i])) out.push(lv+': '+list[i].id+' over '+list[k].id); } } for(const id of ['bFire','bNext']) if(!seen($(id))) out.push(lv+': no '+id); }
      return out; });
    check(!r.length,`${w}x${h}: the combat menu and the fight buttons fit`,r.join('; ')); if(b.errors.length) check(false,'no errors in the page',b.errors[0]); await b.close(); }
}

const GROUPS={shooting,kinds,home,pilots:pilotsFly,beginner,crowd,screens};
(async()=>{ const t0=Date.now(); for(const k of args.length?args:Object.keys(GROUPS)){ console.log(k[0].toUpperCase()+k.slice(1)); await GROUPS[k](); } console.log(bad?bad+' failed':'all passed in '+Math.round((Date.now()-t0)/1000)+' s'); process.exit(bad?1:0); })().catch(e=>{ console.error(e.stack||e); process.exit(1); });
