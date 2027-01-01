'use strict';
const path=require('path'), http=require('http'), fs=require('fs'), {chromium}=require('playwright');
const ROOT=path.resolve(__dirname,'..');
const TYPES={html:'text/html',js:'text/javascript',json:'application/json',webp:'image/webp',png:'image/png',webmanifest:'application/manifest+json'};
// a small web server, so the page loads the way it does on the website
function serve(root,port=0){
  return new Promise(res=>{ const s=http.createServer((q,r)=>{ let f=decodeURIComponent(q.url.split('?')[0]); if(f.endsWith('/')) f+='index.html'; f=path.join(root,path.normalize(f));
    fs.readFile(f,(e,d)=>{ if(e||!f.startsWith(root)){ r.writeHead(404); return r.end(); } r.writeHead(200,{'content-type':TYPES[f.split('.').pop()]||'application/octet-stream','cache-control':'no-store'}); r.end(d); }); }).listen(port,'127.0.0.1',()=>res(s)); });
}
async function open(file,{width=480,height=300,offline=false,query='',wait=true,init,context:opts}={}){
  let server=offline?null:await serve(path.dirname(file)); const port=server&&server.address().port, url=(offline?'file://'+file:`http://127.0.0.1:${port}/${path.basename(file)}`)+query;
  const stop=()=>new Promise(r=>{ server.closeAllConnections(); server.close(r); server=null; }), restart=async()=>{ server=await serve(path.dirname(file),port); };
  const browser=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
  const context=await browser.newContext({viewport:{width,height},serviceWorkers:'block',...opts}), page=await context.newPage(), errors=[];
  page.on('pageerror',e=>errors.push(e.message)); page.on('console',m=>{ if(m.type()==='error') errors.push(m.text()); });
  if(init) await page.addInitScript(init);
  await page.goto(url); if(wait) await page.waitForFunction(()=>window.frameOnce||/Could not start/.test(document.getElementById('load').textContent),null,{timeout:120000,polling:100});
  const fail=wait&&await page.evaluate(()=>window.frameOnce?'':document.getElementById('load').textContent); if(fail) errors.push(fail);
  return {page,context,errors,url,stop,restart,close:async()=>{ await browser.close(); server&&server.close(); }};
}
module.exports={open,serve,ROOT};
