async page => {
 const errors=[];page.on('pageerror',e=>errors.push(String(e)));
 await page.emulateMedia({reducedMotion:'no-preference'});await page.setViewportSize({width:1440,height:1000});const base='http://127.0.0.1:4321/';await page.goto(base+'pt.html');await page.evaluate(()=>localStorage.removeItem('quickintosh-motion'));await page.reload();
 const media=[];
 async function decoded(root,label){await root.scrollIntoViewIfNeeded();const video=root.locator('video:visible').first();if(!await video.count())return;await page.waitForFunction(v=>!v.paused&&v.readyState>=2,await video.elementHandle(),{timeout:12000});media.push({label,...await video.evaluate(v=>({width:v.videoWidth,height:v.videoHeight,error:v.error?.message||null,controls:v.controls,muted:v.muted}))});}
 for(const deck of await page.locator('[data-deck]').all()){
  for(const tab of await deck.locator('[role=tab]').all()){await tab.click();await decoded(deck,await tab.innerText());}
 }
 for(const button of await page.locator('[data-activity]').all()){await button.click();await decoded(page.locator('.activity-stage'),await button.innerText());}
 await page.locator('#glass').scrollIntoViewIfNeeded();await page.waitForTimeout(800);
 const glass=await page.locator('.glass-views video').evaluateAll(vs=>vs.map(v=>({ready:v.readyState,playing:!v.paused,error:v.error?.message||null})));if(glass.some(v=>v.ready<2||v.error))throw Error('Glass media '+JSON.stringify(glass));
 const widths=[];for(const width of [390,1440,768,320,1440]){await page.setViewportSize({width,height:900});await page.waitForTimeout(350);const r=await page.evaluate(()=>({width:innerWidth,overflow:document.documentElement.scrollWidth>innerWidth,pins:document.querySelectorAll('.pin-spacer').length,playing:[...document.querySelectorAll('video')].filter(v=>!v.paused).length}));if(r.overflow||r.pins!==1||r.playing>2)throw Error(JSON.stringify(r));widths.push(r);}
 const first=page.locator('[data-feature="music-expanded"]');await first.click();await decoded(page.locator('dialog'),'dialog');await page.keyboard.press('Escape');await page.waitForFunction(()=>!document.querySelector('dialog video'));
 await page.evaluate(()=>scrollTo({top:450,behavior:'instant'}));await page.waitForTimeout(400);
 const playback=await page.evaluate(()=>({scrollY,viewport:[innerWidth,innerHeight],playing:[...document.querySelectorAll('video')].filter(v=>!v.paused).map(v=>({src:v.dataset.source,rect:{top:v.getBoundingClientRect().top,bottom:v.getBoundingClientRect().bottom}})),loaded:[...document.querySelectorAll('video[src]')].length}));
 const frames=await page.evaluate(()=>new Promise(resolve=>{let previous=performance.now();const gaps=[];function tick(t){gaps.push(t-previous);previous=t;if(gaps.length<120)requestAnimationFrame(tick);else resolve({samples:gaps.length,mean:gaps.reduce((a,b)=>a+b,0)/gaps.length,max:Math.max(...gaps),over50ms:gaps.filter(n=>n>50).length});}requestAnimationFrame(tick);}));
 if(media.some(m=>m.error||m.controls||!m.muted))throw Error('Invalid video');if(errors.length)throw Error(JSON.stringify(errors));return {passed:true,media,glass,widths,playback,frames,errors};
}
