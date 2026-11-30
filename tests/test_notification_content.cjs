const fs=require('fs'),vm=require('vm'),assert=require('assert');
const code=fs.readFileSync('modules/quickintosh/island-shelf/NotificationContent.js','utf8').replace('.pragma library','');
const context={};vm.createContext(context);vm.runInContext(code,context);
const plain=context.plain,normalize=context.normalize;
assert.equal(plain(' \n <b>Hello</b><br>there &amp; you&#33; \n'),'Hello\nthere & you!');
assert.equal(plain('  \n\t '),'');assert.equal(plain(0),'0');assert.equal(plain('I <3 this'),'I <3 this');
assert.equal(plain('&#x1f44b;'),'👋');assert.equal(plain('a\n\n\n\nb'),'a\n\nb');
for(const app of ['WhatsApp','WhatsApp Web','Discord','Telegram','Signal','Slack']){
 const item=normalize({appName:app,title:'Alex Morgan',body:'oi',image:'file:///avatar.png'});
 assert.equal(item.avatar,'file:///avatar.png',app);assert.equal(item.image,'',app);
 const attachment=normalize({appName:app,title:'Alex Morgan',image:'file:///photo.png',imageRole:'attachment'});
 assert.equal(attachment.image,'file:///photo.png',app);assert.equal(attachment.avatar,'',app);
}
let item=normalize({appName:'Files',title:' ',body:' \n ',image:'file:///photo.png'});
assert.equal(item.title,'Files');assert.equal(item.subtitle,'');assert.equal(item.image,'file:///photo.png');
item=normalize({appName:'WhatsApp',avatar:'file:///avatar.png',attachment:'file:///photo.png',canReply:true});
assert.equal(item.avatar,'file:///avatar.png');assert.equal(item.image,'file:///photo.png');assert(item.canReply);
assert.equal(normalize({avatar:'file:///a.png',image:'file:///a.png',imageRole:'attachment'}).image,'file:///a.png');
assert.equal(normalize({}).title,'Notification');assert.equal(normalize({icon:'org.whatsapp.Desktop',image:'file:///a.png'}).avatar,'file:///a.png');

assert.equal(normalize({title:'Weekend 👋'}).initials,'W');assert.equal(normalize({title:'📣',appName:'WhatsApp'}).initials,'W');assert.equal(normalize({title:'فريق التصميم'}).initials,'فا');
console.log('PASS normalization: messaging avatars, explicit attachments, markup, whitespace, fallback, emoji');

for(const app of ['Caua','Firefox','WebApp']){const n=normalize({appName:app,image:'file:///portrait.jpg',count:8,messages:['a','b','c','d']});assert.equal(n.avatar,'file:///portrait.jpg');assert.equal(n.image,'');assert.equal(n.count,8);assert.deepEqual(Array.from(n.messages),['b','c','d']);}
