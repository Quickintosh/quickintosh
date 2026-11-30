async page=>{
 const report=[];const errors=[];page.on('pageerror',e=>errors.push(String(e)));
 for(const lang of ['pt','en','es']){
  await page.emulateMedia({reducedMotion:'reduce'});await page.goto('http://127.0.0.1:8765/'+lang+'.html');
  await page.evaluate(()=>document.querySelectorAll('img').forEach(i=>i.loading='eager'));
  await page.evaluate(()=>Promise.all([...document.images].map(i=>i.decode().catch(()=>{throw Error('Image decode failed: '+i.src)}))));
  for(const width of [1440,390]){await page.setViewportSize({width,height:1000});const state=await page.evaluate(()=>({width:innerWidth,overflow:document.documentElement.scrollWidth>innerWidth,nativeControls:[...document.querySelectorAll('video')].some(v=>v.controls),playing:[...document.querySelectorAll('video')].filter(v=>!v.paused).length,images:[...document.images].every(i=>i.naturalWidth>0)}));if(state.overflow||state.nativeControls||state.playing||!state.images)throw Error(JSON.stringify(state));report.push({lang,...state});if(lang==='pt')await page.screenshot({path:'/tmp/quickintosh-showcase-'+width+'.png',fullPage:true})}
  await page.setViewportSize({width:1440,height:1000});
  for(const group of await page.locator('[data-tabs]').all()){
   const tabs=group.locator('[role=tab]');for(let i=0;i<await tabs.count();i++){await tabs.nth(i).click();if(await group.locator('[role=tabpanel]:visible').count()!==1)throw Error('Tab state mismatch')}
  }
  await page.locator('#feature-search').fill('xyz-no-result');if(await page.locator('.explore-item:visible').count())throw Error('Search filter failed');await page.locator('#feature-search').fill('');
  await page.emulateMedia({reducedMotion:'no-preference'});await page.waitForTimeout(250);if(await page.locator('#motion').getAttribute('aria-pressed')==='true')await page.locator('#motion').click();await page.locator('.hero [data-demo]').scrollIntoViewIfNeeded();await page.waitForFunction(()=>document.querySelector('#motion').getAttribute('aria-pressed')==='false');await page.waitForFunction(()=>[...document.querySelectorAll('.hero video')].some(v=>!v.paused&&v.readyState>=2));
  const playing=await page.evaluate(()=>[...document.querySelectorAll('video')].filter(v=>!v.paused).length);if(playing<1)throw Error('In-view automatic playback did not start');
  await page.locator('.hero [data-replay]').click();await page.waitForTimeout(100);if(await page.locator('.hero video').evaluate(v=>v.currentTime)>2)throw Error('Replay failed');await page.locator('.hero [data-play]').click();if(!await page.locator('.hero video').evaluate(v=>v.paused))throw Error('Player pause failed');await page.locator('.hero [data-play]').click();await page.locator('#motion').click();if(await page.evaluate(()=>[...document.querySelectorAll('video')].some(v=>!v.paused)))throw Error('Global pause failed');
  report.push({lang,selectors:true,search:true,autoplay:true,pause:true});
 }
 if(errors.length)throw Error(JSON.stringify(errors));return {passed:true,report,errors};
}
