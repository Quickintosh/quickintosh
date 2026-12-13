async page => {
 const report=[];const errors=[];page.on('pageerror',e=>errors.push(String(e)));
 const base='http://127.0.0.1:4321/';
 for(const lang of ['pt','en','es']){
  await page.emulateMedia({reducedMotion:'reduce'});await page.goto(base+lang+'.html');
  await page.evaluate(()=>{localStorage.removeItem('quickintosh-motion');document.querySelectorAll('img').forEach(i=>i.loading='eager')});await page.reload();
  await page.evaluate(()=>{document.querySelectorAll('img').forEach(i=>i.loading='eager');return Promise.all([...document.images].map(i=>i.decode()))});
  for(const width of [1440,768,390,320]){
   await page.setViewportSize({width,height:1000});await page.waitForTimeout(250);
   const state=await page.evaluate(()=>({collision:document.querySelector('.brand').getBoundingClientRect().right>document.querySelector('.language-trigger').getBoundingClientRect().left,width:innerWidth,overflow:document.documentElement.scrollWidth>innerWidth,controls:[...document.querySelectorAll('video')].some(v=>v.controls),playing:[...document.querySelectorAll('video')].filter(v=>!v.paused).length,images:[...document.images].every(i=>i.naturalWidth>0),pins:document.querySelectorAll('.pin-spacer').length}));
   if(state.collision||state.overflow||state.controls||state.playing||!state.images||state.pins)throw Error(JSON.stringify({lang,...state}));report.push({lang,...state});
  }
  await page.setViewportSize({width:1440,height:1000});
  for(const deck of await page.locator('[data-deck]').all()){
   const tabs=deck.locator('[role=tab]');for(let i=0;i<await tabs.count();i++){await tabs.nth(i).click();if(await deck.locator('[role=tabpanel]:visible').count()!==1)throw Error('Deck visibility');}
   await tabs.first().focus();await page.keyboard.press('End');if(await tabs.last().getAttribute('aria-selected')!=='true')throw Error('Keyboard End');await page.keyboard.press('Home');
  }
  for(const button of await page.locator('[data-activity]').all()){await button.click();if(await page.locator('[data-activity-scene]:visible').count()!==1)throw Error('Activity scene');}
  await page.locator('#library-search').fill('___no_match___');if(await page.locator('[data-feature]:visible').count())throw Error('Search');await page.locator('#library-search').fill('');
  for(const filter of await page.locator('[data-category-filter]').all()){await filter.click();if(!await page.locator('[data-feature]:visible').count())throw Error('Category empty');}await page.locator('[data-category-filter="all"]').click();
  const tiles=page.locator('[data-feature]');
  await tiles.first().click();
  await page.keyboard.press('ArrowLeft');
  if(await page.locator('#preview-title').textContent()!==await tiles.last().getAttribute('data-label'))throw Error('Gallery wrap');
  await page.locator('[data-step="1"]').click();
  if(await page.locator('#preview-title').textContent()!==await tiles.first().getAttribute('data-label'))throw Error('Gallery next');
  await page.keyboard.press('Escape');
  for(const entry of await tiles.all()){
   await entry.click();if(!await page.locator('dialog').evaluate(d=>d.open))throw Error('Dialog');await page.keyboard.press('Escape');await page.waitForFunction(()=>!document.querySelector('dialog').open && !document.querySelector('dialog video'));if(await page.locator('dialog video').count())throw Error('Media retained');
  }
  await page.locator('[data-compare] input').fill('75');if(!(await page.locator('[data-compare]').getAttribute('style')).includes('75%'))throw Error('Comparison');
  await page.emulateMedia({reducedMotion:'no-preference'});await page.waitForTimeout(350);
  await page.evaluate(()=>window.scrollTo({top:450,behavior:'instant'}));
  await page.waitForFunction(()=>[...document.querySelectorAll('.desktop-arrival video')].some(v=>!v.paused&&v.readyState>=2));
  const motion=await page.evaluate(()=>({mode:document.documentElement.dataset.motion,pins:document.querySelectorAll('.pin-spacer').length,playing:[...document.querySelectorAll('video')].filter(v=>!v.paused).length}));
  if(motion.mode!=='full'||motion.pins!==1||motion.playing>2)throw Error('Motion: '+JSON.stringify(motion));
  const positions=await page.evaluate(()=>{const scene=document.querySelector('.story-scene');const spacer=scene.parentElement;return {top:spacer.getBoundingClientRect().top+scrollY-76,range:spacer.offsetHeight-scene.offsetHeight}});
  const chapters=[];for(const p of [.05,.48,.95,.05]){await page.evaluate(y=>scrollTo({top:y,behavior:'instant'}),positions.top+positions.range*p);await page.waitForTimeout(450);chapters.push(await page.locator('[data-story]').getAttribute('data-active'));}
  if(chapters.join(',')!=='0,1,2,0')throw Error('Chapter sequence '+chapters);
  await page.locator('#motion-preference').click();if(await page.locator('.pin-spacer').count())throw Error('Pin cleanup');if(await page.evaluate(()=>[...document.querySelectorAll('video')].some(v=>!v.paused)))throw Error('Reduced playback');
  report.push({lang,tabs:true,keyboard:true,activities:10,dialogs:await page.locator('[data-feature]').count(),search:true,comparison:true,motion,chapters});
 }
 if(errors.length)throw Error(JSON.stringify(errors));return {passed:true,report,errors};
}
