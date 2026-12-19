/* 页面立即读缓存。资料的版本清单和分块由页面校验，绝不使用旧的 HTTP 缓存兜底。 */
const prefix='ship-coating-report-shell-';
const name32=prefix+'3.2.1';
const root=new URL(self.registration.scope);
const url=p=>new URL(p,root).href;
const index=url('./index.html');
const files=['./index.html','./manifest.webmanifest','./icons/apple-touch-icon.png',
 './icons/icon-192.png','./icons/icon-512.png','./icons/icon-maskable-192.png','./icons/icon-maskable-512.png'].map(url);
self.addEventListener('install',e=>e.waitUntil((async()=>{
 const cache=await caches.open(name32);
 await cache.addAll(files.map(u=>new Request(u,{cache:'reload'})));
 await self.skipWaiting();
})()));
self.addEventListener('activate',e=>e.waitUntil((async()=>{
 for(const key of await caches.keys())if(key.startsWith(prefix)&&key!==name32)await caches.delete(key);
 await self.clients.claim();
})()));
self.addEventListener('fetch',e=>{
 const req=e.request;
 if(req.method!=='GET'||!req.url.startsWith(root.href)||req.url.startsWith(url('./data/')))return;
 const target=new URL(req.url);
 target.search='';target.hash='';
 const wanted=target.href===root.href?index:target.href;
 if(!files.includes(wanted))return;
 // 新页面在后台替换，弱网下首页不会等到返回才展示。
 const cache=caches.open(name32);
 const old=cache.then(c=>c.match(wanted));
 const fresh=(async()=>{
  if(wanted!==index&&await old)return;
  const resp=await fetch(wanted,{cache:'no-cache'});
  if(!resp.ok || (wanted===index&&!resp.headers.get('content-type')?.includes('text/html')))throw Error('页面未就绪');
  const original=resp.clone();
  await (await cache).put(wanted,original);
  return resp;
 })();
 e.waitUntil(fresh.then(()=>{}).catch(()=>{}));
 e.respondWith(old.then(hit=>hit||fresh).catch(()=>new Response('网络不可用，请稍后重新打开。',{status:503,headers:{'Content-Type':'text/plain;charset=utf-8'}})));
});
