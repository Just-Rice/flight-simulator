// Keeps a copy of the game on the device so it starts without a connection. Written by build.py: each build is its own
// version, saved whole before it is used, so a page is never mixed with files from another build.
const PAGE='flight-sim-page-/*VERSION*/', KEEP='flight-sim-files';
const SHELL=['./','manifest.webmanifest','icon-180.png','icon-192.png','icon-512.png'];
const START=/*START*/[];
const ALL=/*ALL*/[];      // every file this build can ask for; planes beyond the first are saved when they are first flown
const BASE=new URL('./',self.location), full=f=>new URL(f,BASE).href;
async function save(cache,f){ const r=await fetch(full(f)); if(!r.ok) throw new Error(f+' '+r.status); await cache.put(full(f),r); }
self.addEventListener('install',e=>e.waitUntil((async()=>{
  const page=await caches.open(PAGE), files=await caches.open(KEEP);
  await page.addAll(SHELL.map(f=>new Request(f,{cache:'reload'})));
  await Promise.all(START.map(async f=>{ if(!await files.match(full(f))) await save(files,f); }));
  await self.skipWaiting();       // complete, so the next visit or reload gets this build; a page already open carries on as it is
})()));
self.addEventListener('activate',e=>e.waitUntil((async()=>{
  const names=await caches.keys(), files=await caches.open(KEEP), now=new Set(ALL.map(full));
  // other projects share this site, so only ever remove this game's old copies
  await Promise.all(names.filter(k=>k.startsWith('flight-sim-')&&k!==PAGE&&k!==KEEP).map(k=>caches.delete(k)));
  await Promise.all((await files.keys()).filter(r=>!now.has(r.url)).map(r=>files.delete(r)));
  await self.clients.claim();
})()));
self.addEventListener('fetch',e=>{
  const url=new URL(e.request.url);
  if(e.request.method!=='GET' || url.origin!==BASE.origin || !url.pathname.startsWith(BASE.pathname)) return;
  if(url.searchParams.has('v')) return e.respondWith((async()=>{
    const files=await caches.open(KEEP), hit=e.request.cache!=='reload'&&await files.match(url.href); if(hit) return hit;
    const r=await fetch(e.request); if(r.ok) e.waitUntil(files.put(url.href,r.clone())); return r;
  })());
  const rel=url.pathname.slice(BASE.pathname.length), key=rel===''||rel==='index.html'?'./':SHELL.includes(rel)?rel:null;
  if(key) e.respondWith(caches.open(PAGE).then(async c=>await c.match(key)||fetch(e.request)));
});
