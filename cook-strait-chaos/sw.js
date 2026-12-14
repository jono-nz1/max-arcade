const version='strait-8',root=new URL('./',self.location).href;
self.addEventListener('install',e=>e.waitUntil((async()=>{
 const r=await fetch(root,{cache:'reload'});
 if(!r.ok||r.redirected||!(await r.clone().text()).includes('Cook Strait Chaos'))throw Error('Cache unavailable');
 await (await caches.open(version)).put(root,r);await self.skipWaiting()
})()));
self.addEventListener('activate',e=>e.waitUntil(Promise.all([self.clients.claim(),caches.delete('strait-7'),caches.delete('strait-2')])));
self.addEventListener('fetch',e=>{if(e.request.mode==='navigate'&&new URL(e.request.url).pathname===new URL(root).pathname)e.respondWith(fetch(e.request).catch(()=>caches.match(root)))})
