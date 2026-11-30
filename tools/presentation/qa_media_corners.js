async page=>{
 await page.emulateMedia({reducedMotion:'reduce'});await page.goto('http://127.0.0.1:4321/quickintosh/pt.html');
 const report=[];
 for(const width of [1440,390]){
  await page.setViewportSize({width,height:1000});
  for(const deck of await page.locator('[data-deck]').all())for(const tab of await deck.locator('[role=tab]').all()){
   await tab.click();const media=deck.locator('[role=tabpanel]:visible .film').locator('img,video');
   const state=await media.evaluate(m=>{const r=m.getBoundingClientRect(),p=m.parentElement.getBoundingClientRect(),s=getComputedStyle(m);return{radius:s.borderTopLeftRadius,clip:s.clipPath,width:r.width,height:r.height,parentWidth:p.width,parentHeight:p.height}});
   if(parseFloat(state.radius)<=0||state.width>state.parentWidth+1||state.height>state.parentHeight+1)throw Error(JSON.stringify(state));report.push(state);
  }
  if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('overflow');
 }
 await page.setViewportSize({width:1440,height:1000});await page.locator('#files [role=tab]').filter({hasText:'Transform'}).click();await page.locator('#files .deck-stage').screenshot({path:'/tmp/quickintosh-rounded-transform.png'});
 await page.locator('[data-feature=transform]').click();await page.locator('dialog video').screenshot({path:'/tmp/quickintosh-rounded-dialog.png'});
 return{passed:true,checked:report.length,report};
}
