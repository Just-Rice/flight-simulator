// node tests/more.js
// What the recorded flights cannot show: a second plane, several aircraft and wrecks at once, saved settings,
// the single-file download, and playing without a connection (including an update from an older version).
'use strict';
const fs=require('fs'), os=require('os'), path=require('path'), {open,serve,ROOT}=require('./browser.js');
let bad=0; const check=(ok,what,more='')=>{ console.log((ok?'  ok   ':'  FAIL ')+what+(ok?'':'  '+more)); if(!ok) bad++; };
const page=path.join(ROOT,'index.html'), single=path.join(ROOT,'flight-simulator-offline.html');

async function planes(){
  const b=await open(page,{query:'?plane=bush'}), r=await b.page.evaluate(()=>{
    const go=(mode,sec,fn)=>{ start(mode); paused=true; for(let i=0;i<sec*120&&!S.crashed&&!(S.landing&&S.landing.shown);i++){ fn&&fn(i/120); step(1/120); } return {y:S.pos[1],v:len(S.vel),crashed:S.crashed,why:$('rText').textContent,land:S.landing}; };
    const o={plane:S.plane, name:S.def.name, parts:S.model.names.length, lods:S.model.lods.length};
    o.take=go('takeoff',30,t=>{ S.thr=1; ctl.pitch=S.onGround&&len(S.vel)<22?0:.3; });
    o.free=go('free',20); frameOnce(); cam.mode=1; frameOnce(); cam.mode=0;
    o.near=lodFor(S.model,15,1)===S.model.lods[0]; o.far=lodFor(S.model,900,1)===S.model.lods[2];
    o.boom=go('crash',20); o.pieces=S.wreck.bodies.length; sim.advance(2); frameOnce();
    o.gl=gl.getError(); o.kept=saved.get('plane','none');
    return o; });
  const file=JSON.parse(fs.readFileSync(path.join(ROOT,'assets/aircraft/bush.json'))), parts=Object.keys(file.lods[0].ranges), loose=parts.filter(n=>!(file.parts[n]||{}).with).length;      // parts that are joined to another one stay with it in a crash
  check(r.plane==='bush'&&r.parts===parts.length&&r.lods===3,'a second plane loads from its data file alone',JSON.stringify(r));
  check(!r.take.crashed&&r.take.y>60,'it takes off and climbs',JSON.stringify(r.take)); check(!r.free.crashed&&r.free.v>25&&r.free.v<75,'it flies hands off',JSON.stringify(r.free));
  check(r.near&&r.far,'it is drawn simpler when far away'); check(r.boom.crashed&&r.pieces===loose&&loose<parts.length,'it breaks into its own parts',JSON.stringify([r.pieces,loose,r.boom]));
  check(!r.gl,'no graphics error',r.gl); check(r.kept==='none','trying a plane from the address is not remembered'); check(!b.errors.length,'no errors in the page',b.errors.join(' | ')); await b.close();
}

// the hangar: look at planes, pick one and its colours, and never lose a paused flight by just looking
async function hangarWorks(){
  const b=await open(page,{width:640,height:400}), p=b.page, got=[]; p.on('request',r=>got.push(r.url()));
  await p.evaluate(()=>{ start('free'); S.time=12; openMenu(); }); await p.click('#bHangar'); await p.waitForFunction(()=>hangar.plane);
  const shown=()=>p.waitForFunction(()=>hangar.plane&&hangar.plane.plane===hangar.id), key=async k=>{ await p.keyboard.press(k); await shown(); };
  const first=await p.evaluate(()=>[hangar.id,FLEET.length]); await key('ArrowRight'); const next=await p.evaluate(()=>{ frameOnce(); return {id:hangar.id,n:aircraft.length,name:$('hName').textContent,bars:document.querySelectorAll('#hStats .meter em').length,gl:gl.getError()}; });
  check(first[0]==='classic'&&next.id!=='classic'&&next.n===2&&next.bars===4&&!next.gl,'the arrow keys look at the next plane, compared with yours',JSON.stringify(next)); check(!got.some(u=>/cockpits/.test(u)),'looking at a plane does not fetch its cockpit',got.join(' '));
  const was=await p.evaluate(()=>hangar.turn); await p.mouse.move(120,200); await p.mouse.down(); await p.mouse.move(250,215,{steps:4}); await p.mouse.up(); check(Math.abs(await p.evaluate(()=>hangar.turn)-was)>.5,'dragging turns it around');
  await p.keyboard.press('Escape'); const back=await p.evaluate(()=>({menu:!$('menu').classList.contains('hidden'),resume:!$('bResume').classList.contains('hidden'),time:S.time,plane:S.plane,n:aircraft.length})); check(back.menu&&back.resume&&back.time===12&&back.plane==='classic'&&back.n===1,'looking around keeps the paused flight',JSON.stringify(back));
  const ids=await p.evaluate(()=>FLEET);
  for(const id of ids.slice(1)){ await p.click('#bHangar'); await p.click(`[data-plane=${id}]`); await shown(); await p.click('#hPaints button:nth-child(2)'); await p.click('#hGo'); await p.waitForFunction(id=>S.plane===id&&!hangar.on,id);
    const r=await p.evaluate(()=>{ frameOnce(); const o={resume:!$('bResume').classList.contains('hidden'),name:$('planeName').textContent,want:S.def.name,kept:saved.get('plane',''),paint:S.paint,own:S.def.special&&$('specialName').textContent,hid:$('bSpecial').hidden}; if(S.def.special){ $('bSpecial').click(); o.mode=game.mode; o.on=!paused; } cam.mode=1; frameOnce(); cam.mode=0; frameOnce(); o.gl=gl.getError(); openMenu(); return o; });
    check(!r.resume&&r.name===r.want&&r.kept===id&&r.paint===1&&(r.own?!r.hid&&r.on:r.hid)&&!r.gl,`${r.want}: chosen, painted, remembered${r.own?', and its own challenge starts':''}`,JSON.stringify(r)); }
  const last=ids[ids.length-1]; await p.reload(); await p.waitForFunction(()=>window.frameOnce); check(await p.evaluate(id=>S.plane===id&&S.paint===1,last),'plane and colours are still there after a reload');
  await p.evaluate(id=>{ const m=PLANES[id].model; delete MODELS[m]; delete coming[m]; },ids[1]); await b.stop(); await p.click('#bHangar'); await p.click(`[data-plane=${ids[1]}]`); await p.waitForFunction(()=>/could not be downloaded/.test($('hNote').textContent),null,{timeout:20000}); await p.click('#hGo'); await p.waitForFunction(()=>!$('hGo').disabled&&$('hGo').textContent==='Fly this plane',null,{timeout:20000});
  check(await p.evaluate(id=>S.plane===id&&hangar.on,last),'with no connection it says so, and you keep the plane you had'); check(!b.errors.filter(e=>!/ERR_|Failed to load/.test(e)).length,'no errors in the page',b.errors.join(' | ')); await b.close();
}
async function several(){
  const b=await open(page), r=await b.page.evaluate(async()=>{
    const o={}; await loadModel('bush');
    // the same flight alone and with two others in the air, which crash on the way
    const run=others=>{ let seed=5; Math.random=()=>{ seed=(Math.imul(seed,1103515245)+12345)&0x7fffffff; return seed/0x7fffffff; };
      start('free'); paused=true; assist=true; const more=[];
      if(others){ more.push(place(newAircraft('bush'),DATA.world.starts.crash),place(newAircraft('classic'),DATA.world.starts.crash)); more[1].pos[0]+=160; more[0].ctl.roll=.2; aircraft.push(...more); }
      S.thr=.8; ctl.roll=.3; for(let i=0;i<120*15;i++) step(1/120);
      return {me:[...S.pos,...S.q,...S.vel,S.time],more}; };
    const alone=run(false), busy=run(true); o.same=alone.me.every((v,i)=>v===busy.me[i]);
    o.both=busy.more.map(a=>a.crashed); o.wrecks=FX.wrecks.length; o.mine=!S.crashed&&!S.wreck&&!document.body.classList.contains('crashed');
    o.own=FX.wrecks[0]!==FX.wrecks[1]&&FX.wrecks[0].bodies.length!==FX.wrecks[1].bodies.length;
    for(let i=0;i<90;i++) FX.update(1/60,1/60); frameOnce(); o.marks=marks.n; o.lit=marks.scorch[2]>1&&marks.scorch[6]>1&&marks.flash[3]>0&&marks.flash[7]>0; o.fires=FX.wrecks.every(w=>w.fires.length>3);
    // more wrecks than can be shown: the oldest goes, the player's stays
    const at=x=>{ const a=place(newAircraft('classic'),DATA.world.starts.crash); a.pos=[x,13,500]; aircraft.push(a); crash(a,'test'); return a; };
    S.vel=[0,-99,0]; crash(S,'test'); for(const x of [-300,-400,-500,-600]) at(x); o.most=FX.wrecks.length; o.kept=FX.wrecks.includes(S.wreck); frameOnce();
    // once everything has come to rest, no wing stands on its tip
    for(let i=0;i<60*15;i++) FX.update(1/60,1/60); const pieces=FX.wrecks.flatMap(w=>w.bodies), long=b=>{ const k=b.e.indexOf(Math.max(...b.e)); return Math.max(...b.e)>3*Math.min(...b.e)?Math.abs(qRot(b.q,[0,1,2].map(i=>+(i===k)))[1]):0; };
    const ashore=pieces.filter(b=>landAt(b.p)>.5); o.still=ashore.filter(b=>b.asleep).length/ashore.length; o.awake=ashore.filter(b=>!b.asleep).map(b=>[b.name,...b.p.map(Math.round),+len(b.v).toFixed(2),+len(b.w).toFixed(2)]); o.upright=pieces.filter(b=>long(b)>.9).map(b=>b.name);
    const burnt=()=>treeChunks.reduce((n,c)=>{ for(let i=0;i<c.n;i++) if(c.data[i*8+6]) n++; return n; },0);
    start('takeoff'); paused=true; o.clean=FX.wrecks.length===0&&aircraft.length===1&&burnt()===0; frameOnce(); o.gl=gl.getError(); return o; });
  check(r.same,'other aircraft do not disturb the player\'s flight'); check(r.both.every(Boolean)&&r.wrecks===2&&r.own,'two different planes crash at once',JSON.stringify(r)); check(r.mine,'their crashes are not the player\'s');
  check(r.marks===2&&r.lit&&r.fires,'both wrecks burn, glow and scorch the ground',JSON.stringify(r)); check(r.most===4&&r.kept,'a fifth wreck replaces the oldest, never the player\'s own',JSON.stringify(r));
  check(r.still>.9&&!r.upright.length,'the pieces come to rest, and none stands on its end',JSON.stringify(r));
  check(r.clean,'a new flight clears everything away'); check(!r.gl,'no graphics error',r.gl); check(!b.errors.length,'no errors in the page',b.errors.join(' | ')); await b.close();
}

async function gates(){
  const b=await open(page), r=await b.page.evaluate(()=>{
    const read=()=>{ frameOnce(); const w=glc.width, h=glc.height, d=new Uint8Array(w*h*4); gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,d); return d; }, differ=(a,b,i)=>Math.abs(a[i]-b[i])+Math.abs(a[i+1]-b[i+1])+Math.abs(a[i+2]-b[i+2])>24;
    const o={}; start('landing'); paused=true; S.pos=[10,70,1900]; cam.dir=attitude(S.q).f; for(let i=0;i<4;i++) frameOnce();
    const look=()=>{ const on=read(), keep=game.mode; game.mode='none'; const off=read(), plane=S.model; aircraft.length=0; const empty=read(); aircraft.push(S); game.mode=keep; let seen=0, over=0, body=0;
      for(let i=0;i<on.length;i+=4){ const mine=differ(off,empty,i); if(mine) body++; if(differ(on,off,i)){ seen++; if(mine) over++; } } return {seen,over,body}; };
    o.chase=look(); o.gl=gl.getError(); return o; });
  check(r.chase.seen>150&&r.chase.body>300,'the green landing gates are drawn',JSON.stringify(r)); check(r.chase.over<r.chase.seen*.06,'the plane stands in front of them',JSON.stringify(r)); check(!r.gl&&!b.errors.length,'no errors',[r.gl,...b.errors].join(' | ')); await b.close();
}

// From the Home Screen an iPhone starts the page a status bar too short, and grows it when the page asks for the whole screen
async function homeScreen(){
  const b=await open(page,{width:430,height:873}), p=b.page, asks=()=>p.evaluate(()=>[...document.styleSheets[0].cssRules].some(r=>/standalone/.test(r.conditionText)&&matchMedia(r.conditionText).matches&&[...r.cssRules].some(q=>/html/.test(q.selectorText)&&q.style.height==='100vh')));
  const tab=await asks(); await p.evaluate(()=>document.documentElement.requestFullscreen()); const app=await asks(); await p.evaluate(()=>document.exitFullscreen());       // full screen counts the same, and a test browser can do that
  check(!tab&&app,'from the Home Screen the page asks for the whole screen, in a tab it does not',JSON.stringify([tab,app]));
  for(const [w,h] of [[430,932],[932,371],[932,430]]){ await p.setViewportSize({width:w,height:h}); await p.waitForFunction(h=>Hh===h,h,{timeout:20000,polling:50}); const r=await p.evaluate(()=>['gl','hud'].map(i=>{ const q=$(i).getBoundingClientRect(); return [q.left,q.top,q.right,q.bottom]; })); check(r.every(q=>q.join()===[0,0,w,h].join()),`when the page grows to ${w} x ${h} the game fills it`,JSON.stringify(r)); }
  check(!b.errors.length,'no errors in the page',b.errors.join(' | ')); await b.close();
}

async function memory(){
  const b=await open(page), p=b.page;
  await p.click('#bAssist'); await p.click('#bTime'); await p.evaluate(()=>{ saved.set('rings',{classic:95.4}); toggleMute(); nextCam(); });
  const again=async()=>{ await p.reload(); await p.waitForFunction(()=>window.frameOnce,null,{polling:100}); return p.evaluate(()=>({assist,gold:TIME===GOLD,muted:sound.muted,view:cam.mode,a:$('bAssist').textContent,best:$('bestRings').textContent,raw:localStorage.getItem('flight-simulator')})); };
  let r=await again(); check(!r.assist&&r.gold&&r.muted&&r.view===1&&/OFF/.test(r.a)&&/1:35\.4/.test(r.best)&&JSON.parse(r.raw).version===1,'settings and best time come back after a reload',JSON.stringify(r));
  await p.evaluate(()=>localStorage.setItem('flight-simulator',JSON.stringify({version:9,assist:false,later:'x'}))); r=await again(); await p.click('#bAssist');
  check(!r.assist&&await p.evaluate(()=>{ const d=JSON.parse(localStorage.getItem('flight-simulator')); return d.version===9&&d.later==='x'&&d.assist===false; }),'a save from a newer version is read but left alone');
  await p.evaluate(()=>localStorage.setItem('flight-simulator','not json {')); r=await again(); check(r.assist&&!r.gold,'a damaged save is ignored');
  check(!b.errors.length,'no errors in the page',b.errors.join(' | ')); await b.close();
  const c=await open(page,{init:()=>{ Object.defineProperty(window,'localStorage',{get(){ throw new Error('blocked'); }}); }}); await c.page.click('#bAssist'); check(!c.errors.length,'the game runs when storage is blocked',c.errors.join(' | ')); await c.close();
}

async function download(){
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'game-')), one=path.join(dir,'game.html'); fs.copyFileSync(single,one);
  const b=await open(one,{offline:true}), asked=[]; b.page.on('request',r=>{ if(!/^(data|blob):/.test(r.url())) asked.push(r.url()); });
  const r=await b.page.evaluate(()=>{ start('takeoff'); paused=true; S.thr=1; for(let i=0;i<1200;i++) step(1/120); frameOnce(); return {v:len(S.vel),planes:Object.keys(DATA.planes),gl:gl.getError()}; });
  check(r.v>20&&!r.gl&&!b.errors.length&&!asked.length,'the single file opens from disk, alone in a folder',JSON.stringify([r,b.errors,asked])); const ready=fs.readdirSync(path.join(ROOT,'planes')).filter(f=>f.endsWith('.json')&&!JSON.parse(fs.readFileSync(path.join(ROOT,'planes',f),'utf8')).draft).map(f=>f.slice(0,-5)).sort(); check([...r.planes].sort().join()===ready.join()&&ready.length>2,'it holds every finished plane, and only those',r.planes.join()); await b.close();
  const w=await open(page,{offline:true,wait:false}); await w.page.waitForSelector('#load a'); check(/flight-simulator-offline/.test(await w.page.textContent('#load')),'opening the website page from disk explains what to open instead'); await w.close();
}

// a copy of the website that can be swapped for another version, or switched off
async function offline(){
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'site-')), put=from=>{ for(const f of ['index.html','sw.js','manifest.webmanifest','icon-180.png','icon-192.png','icon-512.png','assets','data']) fs.cpSync(path.join(from,f),path.join(dir,f),{recursive:true}); };
  put(ROOT); const b=await open(path.join(dir,'index.html'),{context:{serviceWorkers:'allow'}}), p=b.page;
  const ready=()=>p.waitForFunction(()=>window.frameOnce||/Could not/.test(document.getElementById('load').textContent),null,{polling:100}), plays=()=>p.evaluate(()=>!!window.frameOnce&&(start('takeoff'),paused=true,S.thr=1,Array.from({length:600},()=>step(1/120)),len(S.vel)>8));
  await p.waitForSelector('#offline:not([hidden])',{timeout:60000,state:'attached'}); check(true,'the page says when it is saved for offline play');
  await b.stop(); await p.reload(); await ready(); check(await plays(),'it starts with no connection');
  await p.goto(b.url+'?plane=bush'); await ready(); check(/Bush plane could not be downloaded/.test(await p.textContent('#note'))&&await plays()&&await p.evaluate(()=>S.plane==='classic'),'a plane that was never fetched is replaced by the standard one, and it says so',await p.textContent('#load'));
  // a new version with a changed plane: the old page keeps working, the next visit is all new
  await b.restart(); await p.goto(b.url); await ready();
  const html=fs.readFileSync(path.join(dir,'index.html'),'utf8'), sw=fs.readFileSync(path.join(dir,'sw.js'),'utf8'), tag='/* next */';
  fs.writeFileSync(path.join(dir,'index.html'),html.replace("'use strict';","'use strict';"+tag+'window.NEXT=1;')); fs.writeFileSync(path.join(dir,'sw.js'),sw.replace(/flight-sim-page-\w+/,'flight-sim-page-next'));
  await p.goto(b.url); await ready(); check(await p.evaluate(()=>!window.NEXT),'an update does not change a visit half way');
  const pages=()=>p.evaluate(async()=>(await caches.keys()).filter(k=>/page/.test(k)).join()); for(let i=0;i<100&&await pages()!=='flight-sim-page-next';i++) await new Promise(r=>setTimeout(r,200));
  check(await pages()==='flight-sim-page-next','the new version is fetched and the old copy cleared away',await pages()); check(await p.evaluate(()=>!window.NEXT)&&await plays(),'a page that is already open carries on');
  await p.reload(); await ready(); check(await p.evaluate(()=>window.NEXT===1)&&await plays(),'a reload gets the update');
  check(!b.errors.filter(e=>!/ERR_|Failed to load|integrity/.test(e)).length,'no errors in the page',b.errors.join(' | ')); await b.close();
}

(async()=>{
  const t0=Date.now(), only=process.argv[2], all={'A second plane':planes,'The hangar':hangarWorks,'Several aircraft':several,'Landing gates':gates,'Home Screen':homeScreen,'Saved data':memory,'The download':download,'Without a connection':offline};
  for(const [name,fn] of Object.entries(all)){ if(only&&fn.name!==only) continue; console.log(name); await fn().catch(e=>check(false,name,e.message.split('\n').slice(0,3).join(' '))); }
  console.log(bad?`${bad} failed`:'all passed',`in ${((Date.now()-t0)/1000).toFixed(0)} s`); process.exit(bad?1:0);
})();
