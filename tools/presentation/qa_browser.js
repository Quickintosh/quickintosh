async (page) => {
 const report=[];const failures=[];page.on('pageerror',e=>failures.push(String(e)));page.on('requestfailed',r=>{const reason=r.failure()?.errorText;if(!(reason==='net::ERR_ABORTED'&&r.url().endsWith('.mp4')))failures.push(r.url()+': '+reason)});
 for(const lang of ['en','pt','es']){
  await page.goto('http://127.0.0.1:8765/'+lang+'.html');
  await page.evaluate(()=>{document.querySelectorAll('details').forEach(d=>d.open=true);document.querySelectorAll('img').forEach(i=>i.loading='eager')});
  await page.evaluate(async()=>{await Promise.all([...document.images].map(i=>i.decode()))});
  for(const width of [1440,390]){
   await page.setViewportSize({width,height:1000});
   const state=await page.evaluate(()=>({lang:document.documentElement.lang,width:innerWidth,overflow:document.documentElement.scrollWidth>innerWidth,images:[...document.images].every(i=>i.complete&&i.naturalWidth>0),autoplay:[...document.querySelectorAll('video')].some(v=>v.autoplay)}));
   if(state.overflow||!state.images||state.autoplay||state.lang!==lang)throw Error(JSON.stringify(state));report.push(state);
   if(lang==='pt')await page.screenshot({path:'/tmp/quickintosh-site-'+width+'.png',fullPage:true});
  }
  const videos=await page.evaluate(async()=>{const result=[];for(const v of document.querySelectorAll('video')){v.muted=true;v.load();await v.play();await new Promise(r=>setTimeout(r,350));v.pause();result.push({src:v.querySelector('source').getAttribute('src'),width:v.videoWidth,height:v.videoHeight,frames:v.getVideoPlaybackQuality().totalVideoFrames,error:v.error?.message||null})}return result});
  if(videos.some(v=>v.error||v.width!==1920||v.frames<1))throw Error(JSON.stringify(videos));report.push({lang,videos});
 }
 await page.emulateMedia({reducedMotion:'reduce'});const reduced=await page.evaluate(()=>getComputedStyle(document.documentElement).scrollBehavior);if(reduced!=='auto')throw Error('Reduced motion not respected');
 if(failures.length)throw Error(JSON.stringify(failures));return {passed:true,report,reducedMotionScroll:reduced,failures};
}
