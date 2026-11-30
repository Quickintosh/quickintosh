async page => {
 const base='http://127.0.0.1:4321/quickintosh/';
 await page.setViewportSize({width:1440,height:1000});await page.emulateMedia({reducedMotion:'no-preference'});await page.goto(base+'pt.html');await page.evaluate(()=>localStorage.removeItem('quickintosh-motion'));await page.reload();await page.waitForTimeout(500);
 const paths=[];
 async function shot(name){const path='/tmp/quickintosh-site-review/'+name+'.png';await page.screenshot({path});paths.push(path);}
 await shot('hero');
 const pos=await page.evaluate(()=>{const el=document.querySelector('.story-scene');return el.parentElement.getBoundingClientRect().top+scrollY-76;});await page.evaluate(y=>scrollTo({top:y+100,behavior:'instant'}),pos);await page.waitForTimeout(2200);await shot('island');
 for(const id of ['widgets','activities','glass','lock','personal','explore']){await page.locator('#'+id).scrollIntoViewIfNeeded();await page.waitForTimeout(500);await shot(id);}
 await page.setViewportSize({width:390,height:844});await page.evaluate(()=>scrollTo({top:0,behavior:'instant'}));await page.waitForTimeout(400);await shot('mobile');
 return {paths};
}
