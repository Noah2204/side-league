/* Side League reminders. Only shows messages, stores nothing. */
self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('push',e=>{let d={};try{d=e.data.json()}catch{}e.waitUntil(self.registration.showNotification(d.title||'Side League',{body:d.body||'',tag:d.tag,icon:'icon-192.png?v=9',badge:'badge.png',data:{url:d.url||'./'}}))});
self.addEventListener('notificationclick',e=>{e.notification.close();const u=new URL(e.notification.data.url,self.registration.scope);if(!u.href.startsWith(self.registration.scope))return;
  e.waitUntil((async()=>{const w=(await self.clients.matchAll({type:'window',includeUncontrolled:true})).find(c=>c.url.startsWith(self.registration.scope));if(w){await w.focus();try{await w.navigate(u.href)}catch{}return}await self.clients.openWindow(u.href)})())});
