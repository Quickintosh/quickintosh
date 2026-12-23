// Human-only access to the owned ChatGPT page. No CAPTCHA solver or automatic
// clicks. Files remain inside this job's private runtime directory.
import {readFile,writeFile,rename,unlink} from 'node:fs/promises';
import {join} from 'node:path';
export async function hasChallenge(page){
 const title=await page.title().catch(()=>'');
 return /just a moment|verify you are human|verifique.*humano|security verification/i.test(title) || await page.locator('iframe[src*="challenges.cloudflare.com"]').count()>0;
}
export async function manualVerification(page,signal,{home=process.env.CODEX_CHATGPT_WEB_HOME,timeout=180000}={}){
 if(!home || !await hasChallenge(page))return false;
 const state=join(home,'verification.json'),command=join(home,'verification-input.json'),frame=join(home,'verification.png');
 const publish=async value=>writeFile(state,JSON.stringify(value),{mode:0o600});
 const viewport=page.viewportSize?.() || {width:1280,height:800};await publish({active:true,...viewport});const end=Date.now()+timeout;
 try{
  while(Date.now()<end){
   signal?.throwIfAborted();
   if(!await hasChallenge(page)){await page.context().storageState({path:join(home,'verified-browser-state.json')});await publish({active:false,resolved:true});return true}
   await page.screenshot({path:frame+'.next',type:'png',timeout:5000});await rename(frame+'.next',frame);
   let input;try{input=JSON.parse(await readFile(command,'utf8'));await unlink(command)}catch{}
   if(input?.type==='click' && Number.isFinite(input.x) && Number.isFinite(input.y) && input.x>=0 && input.y>=0 && input.x<=viewport.width && input.y<=viewport.height)await page.mouse.click(input.x,input.y);
   else if(input?.type==='key' && ['Tab','Enter','Space','ArrowUp','ArrowDown','ArrowLeft','ArrowRight'].includes(input.key))await page.keyboard.press(input.key);
   await new Promise(resolve=>setTimeout(resolve,400));
  }
  throw Error('ChatGPT verification timed out. Retry when you are ready to complete it.');
 }finally{await publish({active:false})}
}
// A rejected submission is never replayed. Let the human verify the same owned
// browser, then ask for an explicit retry of the task that failed.
export function watchSecurityChecks(page,signal){
 let pending=false;
 page.on('response',response=>{
  if(pending || response.status()!==403 || response.headers()['cf-mitigated']?.toLowerCase()!=='challenge')return;
  pending=true;void (async()=>{const home=process.env.CODEX_CHATGPT_WEB_HOME;if(!home)return;await writeFile(join(home,'verification.json'),JSON.stringify({active:true}),{mode:0o600});const view=await page.context().newPage();try{await view.goto('https://chatgpt.com/',{waitUntil:'domcontentloaded',timeout:20000}).catch(()=>{});await manualVerification(view,signal,{home});await view.context().storageState({path:join(home,'verified-browser-state.json')})}finally{await writeFile(join(home,'verification.json'),JSON.stringify({active:false}),{mode:0o600});await view.close().catch(()=>{})}})().catch(()=>{});
 });
}
