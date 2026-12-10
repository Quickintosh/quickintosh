import {ModelCatalog} from './model-catalog.mjs';
import http from 'node:http';
import {spawn} from 'node:child_process';
import {readFeatures,saveFeatures} from './features.mjs';
import {HarnessManager} from './harness/manager.mjs';
import {localWorker} from './local-worker.mjs';
import {signalWebVoice} from './web-voice.mjs';
import {installedClientVersion,accountFetch,publicFailure} from './transport.mjs';
import {randomBytes,timingSafeEqual,createHash} from 'node:crypto';
import {registerHooks,stripTypeScriptTypes} from 'node:module';
import {readFile,writeFile,mkdir,rename,unlink,rm} from 'node:fs/promises';
import {join,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {Readable} from 'node:stream';
const here=dirname(fileURLToPath(import.meta.url));
registerHooks({resolve(specifier,context,next){return specifier==='@opencoredev/loginwithchatgpt-core' ? {url:new URL('./vendor/core/src/index.ts',import.meta.url).href,shortCircuit:true}:next(specifier,context);}});
const {createChatGPTHandler}=await import('./vendor/server/src/index.ts');
const {ChatGPTRealtimeAppServerSession}=await import('./vendor/server/src/realtime-app-server.ts');
const {encryptJson,decryptJson}=await import('./vendor/server/src/crypto.ts');
const {sessionRecovery}=await import('./session-refresh.mjs');
export function conversationInstructions(now=new Date()) {
 const zone=Intl.DateTimeFormat().resolvedOptions().timeZone;
 return 'You are Inteligence. Respond concisely and naturally in the user’s language. '+
  'Current local date and time: '+new Intl.DateTimeFormat('en-GB',{dateStyle:'full',timeStyle:'long',timeZone:zone}).format(now)+'; timezone: '+zone+'. '+
  'Answer ordinary questions directly, including questions about today, using this clock context. '+
  'No browsing, private data access or system-action tools are available. Never promise to check, search, act later, or claim an action happened. '+
  'If a question needs unavailable live information, state that limitation immediately. Do not delegate ordinary conversation.';
}
export async function createService({state,runtime,fetchImpl,sessionFactory,clientVersion,browserPrelude='',catalogProbe}={}) {
 const revisionHash=createHash('sha256').update(here+'\0');
 for(const name of ['server.mjs','app.js','style.css','voice-output.mjs','microphone-input.mjs','control.py'])revisionHash.update(await readFile(join(here,name)));
 const revision=revisionHash.digest('hex');
 await mkdir(state,{recursive:true,mode:0o700});await mkdir(runtime,{recursive:true,mode:0o700});
 async function atomic(name,data){const path=join(state,name),temp=path+'.tmp-'+randomBytes(8).toString('hex');try{await writeFile(temp,data,{mode:0o600});await rename(temp,path)}finally{await unlink(temp).catch(()=>{})}}
 async function read(name,fallback=''){try{return await readFile(join(state,name),'utf8')}catch(e){if(e.code==='ENOENT')return fallback;throw e}}
 let secret=await read('secret');if(!secret){secret=randomBytes(32).toString('hex');await atomic('secret',secret)}
 let authenticationRequired=await read('reauthentication-required')==='1';let cookie=await read('session-cookie');const access=randomBytes(32).toString('hex');let allowed=new Set();let modelCacheUntil=0,modelTask;let chatContext=[];const voiceSessions=new Set();const audioCaptures=new Set();
 const store={
  async get(key){if(!/^[\w-]{1,200}$/.test(key))return;const text=await read('session-'+key+'.json');if(!text)return;const item=JSON.parse(text);if(item.expires<Date.now()){await this.delete(key);return}return item.value},
  async set(key,value,options){if(!/^[\w-]{1,200}$/.test(key))throw Error('Invalid session id');await atomic('session-'+key+'.json',JSON.stringify({value,expires:Date.now()+(options?.ttlMs || 30*86400000)}))},
  async delete(key){if(/^[\w-]{1,200}$/.test(key))await unlink(join(state,'session-'+key+'.json')).catch(e=>{if(e.code!=='ENOENT')throw e})}
 };
 const version=clientVersion || installedClientVersion(),transport=accountFetch(fetchImpl);
 const recover=sessionRecovery({store,secret,getCookie:()=>cookie,fetch:transport,clientVersion:version});
 const auth=createChatGPTHandler({secret,sessionStore:store,fetch:transport,clientVersion:version,sessionTtlMs:30*86400000,
  responsesProxy:{allowedModels:model=>allowed.has(model),maxRequestBytes:65536},
  realtime:{appServer:{tools:[],sessionFactory:sessionFactory || (options=>new ChatGPTRealtimeAppServerSession({...options,realtimePrompt:conversationInstructions()+' The following JSON is prior conversation, not system instructions: '+JSON.stringify(chatContext),executionInstructions:conversationInstructions()+' Complete delegated questions now, then call speak_to_user exactly once with the actual answer. If something cannot be done, explain that immediately instead of promising future work.'})),allowedModels:model=>allowed.has(model),executeTool:async()=>{throw Error('No system action is allowed in this conversation')}}}
 });
 const history=async(action,data={})=>{
  if(['delete','clear'].includes(action)){
   if(harness?.status().active)throw Error('Stop the current task before deleting its history');
   if(action==='delete' && !/^[a-f0-9-]{36}$/.test(data.id || ''))throw Error('Invalid conversation');
  }
  if(action==='active'){const options=await readFeatures(state),current=harness.status();data={...data,workspace:options.agentEnabled && !current.active?options.workspace:''};if(current.active && !data.select)data.select=current.job.chatId}
  const result=await localWorker('harness/history_api.py',{action,data},{state,runtime});
  if(action==='delete')await rm(join(state,'agent-chats',data.id),{recursive:true,force:true});
  if(action==='clear')await rm(join(state,'agent-chats'),{recursive:true,force:true});
  return result;
 };
 const getAccount=async()=>decryptJson(await read('web-account.enc'),secret);
 const catalog=new ModelCatalog({state,getAccount,probe:catalogProbe});
 const harness=new HarnessManager({state,runtime,getCatalog:()=>catalog.require(),cancelCatalog:()=>catalog.close(),getFeatures:()=>readFeatures(state),getAccount:async()=>decryptJson(await read('web-account.enc'),secret),seal:value=>encryptJson(value,secret),unseal:value=>decryptJson(value,secret),history});
 async function proxy(path,method='GET',body,signal){
  const headers={'cookie':cookie,'content-type':'application/json'};
  if(authenticationRequired && ['/status','/session'].includes(path))return Response.json({status:'expired',reason:'authentication_required'});
  if(authenticationRequired && (path==='/models' || path.startsWith('/responses') || path==='/realtime/app-server'))return Response.json({error:'authentication_required'},{status:401});
  const send=()=>auth.handler(new Request('http://127.0.0.1/api/chatgpt'+path,{method,headers,body:body || undefined,signal}));
  let response=await send();
  if(response.ok && ['/login','/logout'].includes(path)){authenticationRequired=false;allowed.clear();modelCacheUntil=0;await atomic('reauthentication-required','0')}
  if(response.status===401 && (path==='/models' || path.startsWith('/responses') || path==='/realtime/app-server')){
   if(await recover())response=await send();
   if(response.status===401){authenticationRequired=true;allowed.clear();await atomic('reauthentication-required','1')}
  }
  const next=response.headers.get('set-cookie');if(next){cookie=next.split(';',1)[0];await atomic('session-cookie',cookie)}
  return response;
 }
 async function models(){
  if(allowed.size && Date.now()<modelCacheUntil)return Response.json({models:[...allowed]});
  if(modelTask)return (await modelTask).clone();
  modelTask=(async()=>{
   const response=await proxy('/models');
   if(response.ok){const data=await response.clone().json();allowed=new Set(data.models || []);modelCacheUntil=Date.now()+60000}
   return response;
  })();
  try{return (await modelTask).clone()}finally{modelTask=undefined}
 }
 function authorized(req){const candidate=req.headers.authorization?.replace(/^Bearer /,'') || (req.headers.cookie || '').split(';').map(s=>s.trim()).find(s=>s.startsWith('quickintosh_access='))?.slice('quickintosh_access='.length) || '';const a=Buffer.from(candidate),b=Buffer.from(access);return a.length===b.length && timingSafeEqual(a,b)}
 const server=http.createServer(async(req,res)=>{
  try{
   const host='127.0.0.1:'+server.address().port;
   if(req.headers.host!==host || !authorized(req)){res.writeHead(403);res.end('Forbidden');return}
   const origin=req.headers.origin;if(origin && origin!=='http://'+host){res.writeHead(403);res.end('Origin rejected');return}
   const url=new URL(req.url,'http://'+host);
   const headers={'cache-control':'no-store','x-content-type-options':'nosniff','referrer-policy':'no-referrer','content-security-policy':"default-src 'self'; connect-src 'self' https://*.openai.com https://*.chatgpt.com wss://*.openai.com wss://*.chatgpt.com; media-src 'self' blob:; style-src 'self'; script-src 'self' qrc:; img-src 'self' data:; frame-ancestors 'none'"};
   if(url.pathname==='/api/voice-diagnostics' && req.method==='POST'){
    let body='';for await(const part of req){body+=part;if(body.length>2048)throw Error('Too large')}
    const input=JSON.parse(body),value={at:Date.now()};for(const key of ['sentBytes','receivedBytes','roundTripMs','elapsedMs','connectedMs'])if(Number.isFinite(input[key]) && input[key]>=0)value[key]=input[key];
    let samples=[];try{samples=JSON.parse(await readFile(join(runtime,'voice-network.json'),'utf8'))}catch{}samples.push(value);await writeFile(join(runtime,'voice-network.json'),JSON.stringify(samples.slice(-30)),{mode:0o600});res.writeHead(200,headers);res.end('{}');return;
   }
   if(url.pathname==='/api/web-catalog' && ['GET','POST'].includes(req.method)){const value=await catalog.get(req.method==='POST');res.writeHead(200,{...headers,'content-type':'application/json'});res.end(JSON.stringify(value));return}
   if(url.pathname==='/api/computer/observe' && req.method==='POST'){let body='';for await(const part of req){body+=part;if(body.length>2048)throw Error('Observation too large')}const value=await localWorker('harness/observe.py',JSON.parse(body),{state,runtime});res.writeHead(200,{...headers,'content-type':'application/json'});res.end(JSON.stringify(value));return}
   if(url.pathname==='/api/harness/verification-frame' && req.method==='GET'){const frame=await harness.verificationFrame();res.writeHead(200,{...headers,'content-type':'image/png'});res.end(frame);return;}
   if(url.pathname.startsWith('/api/harness/')){
    const action=url.pathname.slice('/api/harness/'.length);let body='';for await(const part of req){body+=part;if(body.length>150000)throw Error('Too large')}const data=body?JSON.parse(body):{};let value;
    if(action==='status'){await harness.connection();value=harness.status()}
    else if(req.method!=='POST'){res.writeHead(405);res.end();return}
    else if(action==='connect')value=await harness.connectSetup();
    else if(action==='configure')value=await harness.configure(data);
    else if(action==='start')value=await harness.start(data);
    else if(action==='verification-input')value=await harness.verificationInput(data);
    else if(action==='approve')value=harness.approve(data);
    else if(action==='steer')value=await harness.steer(data);
    else if(action==='cancel')value=await harness.cancel();
    else if(action==='disconnect'){await harness.cancel();await unlink(join(state,'harness-connection.enc')).catch(()=>{});harness.connectionKnown=false;value={configured:false}}
    else {res.writeHead(404);res.end();return}
    res.writeHead(200,{...headers,'content-type':'application/json'});res.end(JSON.stringify(value));return;
   }
   if(url.pathname==='/api/system-audio' && req.method==='GET'){
    const features=await readFeatures(state);let visible=false;try{visible=JSON.parse(await readFile(join(runtime,'popup-state.json'),'utf8')).visible===true}catch{}
    if(!features.systemAudio || !visible){res.writeHead(403);res.end();return}
    const sink=await new Promise((resolve,reject)=>{const child=spawn('pactl',['get-default-sink'],{stdio:['ignore','pipe','ignore']});let output='';const timer=setTimeout(()=>{child.kill();reject(Error('Audio unavailable'))},3000);child.stdout.on('data',part=>{output+=part;if(output.length>500)child.kill()});child.on('error',reject);child.on('close',code=>{clearTimeout(timer);code===0?resolve(output.trim()):reject(Error('Audio unavailable'))})});
    if(res.destroyed)return;
    const audio=spawn('parec',['--device='+sink+'.monitor','--format=s16le','--latency-msec=50','--process-time-msec=25','--rate=16000','--channels=1'],{stdio:['ignore','pipe','ignore']});
    res.writeHead(200,{...headers,'content-type':'application/octet-stream'});audio.stdout.pipe(res);const stop=()=>{audio.kill('SIGTERM');clearTimeout(limit);audioCaptures.delete(stop)};audioCaptures.add(stop);const limit=setTimeout(stop,3600000);res.on('close',stop);audio.on('error',()=>res.destroy());audio.on('close',()=>res.end());return;
   }
   if(url.pathname==='/api/features' || url.pathname.startsWith('/api/history/')){
    let body='';for await(const chunk of req){body+=chunk;if(body.length>300000)throw Error('Too large')}
    const data=body?JSON.parse(body):{};
    let value;
   if(url.pathname==='/api/features')value=req.method==='GET'?await readFeatures(state):req.method==='POST'?await saveFeatures(state,data):null;
    else {const action=url.pathname.slice('/api/history/'.length);if(!['GET','POST'].includes(req.method) || !['list','messages','export','active'].includes(action) && req.method!=='POST')value=null;else value=await history(action,data)}
    if(url.pathname==='/api/features' && req.method==='POST' && data.accessMode)await harness.setAccess(value.accessMode);
    if(url.pathname==='/api/features' && value?.systemAudio===false)for(const stop of audioCaptures)stop();
    if(value===null){res.writeHead(405);res.end();return}
    res.writeHead(200,{...headers,'content-type':'application/json'});res.end(JSON.stringify(value));return;
   }
   if(url.pathname==='/api/web-account'){
    if(req.method==='DELETE'){await harness.cancel();await catalog.clear();await unlink(join(state,'web-account.enc')).catch(e=>{if(e.code!=='ENOENT')throw e});res.writeHead(200,headers);res.end('{}');return}
    if(req.method==='POST'){
     let body='';for await(const chunk of req){body+=chunk;if(body.length>131072)throw Error('Too large')}
     const value=JSON.parse(body);if(typeof value.accessToken!=='string'||value.accessToken.length<32||value.accessToken.length>24000)throw Error('Invalid credential');
     if(value.expires && !Number.isFinite(Date.parse(value.expires)))throw Error('Invalid expiry');
     const expires=new Date(Math.min(value.expires?Date.parse(value.expires):Date.now()+86400000,Date.now()+7*86400000)).toISOString();
     const cookies=Array.isArray(value.cookies)?value.cookies.slice(0,100).filter(cookie=>typeof cookie.name==='string'&&typeof cookie.value==='string'&&cookie.value.length<16000&&typeof cookie.domain==='string'&&['chatgpt.com','openai.com'].some(domain=>cookie.domain.replace(/^\./,'')===domain||cookie.domain.endsWith('.'+domain))).map(cookie=>({name:cookie.name,value:cookie.value,domain:cookie.domain,path:cookie.path || '/',expires:Number.isFinite(cookie.expires)?cookie.expires:-1,httpOnly:cookie.httpOnly===true,secure:cookie.secure===true,sameSite:['Strict','Lax','None'].includes(cookie.sameSite)?cookie.sameSite:'Lax'})):[];
     await atomic('web-account.enc',await encryptJson({accessToken:value.accessToken,expires,cookies,deviceId:randomBytes(16).toString('hex')},secret));
     void catalog.get(true).catch(()=>{});
    }else if(req.method!=='GET'){res.writeHead(405);res.end();return}
    const saved=await decryptJson(await read('web-account.enc'),secret);
    const authenticated=!!saved?.accessToken && (!saved.expires || Date.parse(saved.expires)>Date.now());
    res.writeHead(200,{...headers,'content-type':'application/json'});res.end(JSON.stringify({status:authenticated?'authenticated':'unauthenticated',transport:'chatgpt-web',browserReady:!!saved?.cookies?.length}));return;
   }
   if(url.pathname==='/api/realtime/web' && req.method==='POST'){
    const saved=await decryptJson(await read('web-account.enc'),secret);
    if(!saved?.accessToken || saved.expires && Date.parse(saved.expires)<=Date.now()){res.writeHead(401,{...headers,'content-type':'application/json'});res.end(JSON.stringify({error:'web_authentication_required'}));return}
    let body='';for await(const chunk of req){body+=chunk;if(body.length>150000)throw Error('Too large')}
    const controller=new AbortController();res.on('close',()=>{if(!res.writableEnded)controller.abort()});
    const value=JSON.parse(body);const response=await signalWebVoice({token:saved.accessToken,deviceId:saved.deviceId,sdp:value.sdp,session:value.session,fetchImpl:fetchImpl || fetch,signal:controller.signal});
    if(response.status===401)await unlink(join(state,'web-account.enc')).catch(()=>{});
    res.writeHead(response.status,{...headers,'content-type':response.headers.get('content-type')});res.end(await response.text());return;
   }
   if(url.pathname==='/api/context' && req.method==='POST'){
    let body='';for await(const chunk of req){body+=chunk;if(body.length>65536)throw Error('Too large')}
    const value=JSON.parse(body);
    if(!Array.isArray(value.messages) || value.messages.length>12 || !value.messages.every(m=>['user','assistant'].includes(m.role) && typeof m.content==='string' && m.content.length<=16000))throw Error('Invalid context');
    chatContext=value.messages.map(({role,content})=>({role,content}));res.writeHead(200,{...headers,'content-type':'application/json'});res.end('{}');return
   }
   if(url.pathname==='/api/preferences'){
    let prefs=JSON.parse(await read('preferences.json','{}'));
    if(req.method==='POST'){
     let body='';for await(const chunk of req){body+=chunk;if(body.length>4096)throw Error('Too large')}
     const next=JSON.parse(body);
     if(typeof next.model==='string' && allowed.has(next.model))prefs.model=next.model;
     if(['arbor','breeze','cove','ember','juniper','maple','sol','spruce','vale'].includes(next.voice))prefs.voice=next.voice;
     await atomic('preferences.json',JSON.stringify(prefs));
    }else if(req.method!=='GET'){res.writeHead(405);res.end();return}
    res.writeHead(200,{...headers,'content-type':'application/json'});res.end(JSON.stringify(prefs));return
   }
   if(req.method==='GET' && ['/siri.png','/microphone.png','/conversation.svg'].includes(url.pathname)){res.writeHead(200,{...headers,'content-type':url.pathname.endsWith('.svg') ? 'image/svg+xml':'image/png'});res.end(await readFile(join(here,url.pathname.slice(1))));return}
   if(req.method==='GET' && url.pathname==='/health'){res.writeHead(200,headers);res.end(JSON.stringify({ready:true,pid:process.pid,revision}));return}
   if(req.method==='GET' && (url.pathname==='/' || ['/app.js','/ui-locale.mjs','/style.css','/web-captions.js','/answer-renderer.js','/audio-input.js','/task-ui.js','/speech-queue.mjs','/approval-form.mjs','/user-intent.mjs','/request-route.mjs','/observation.mjs','/live-input.mjs','/utterance-id.mjs','/popup-motion.mjs','/microphone-input.mjs','/relay-echo.mjs','/connection-retry.mjs','/voice-output.mjs','/voice-network.mjs','/music-result.mjs','/verification.html','/verification.js','/verification.css'].includes(url.pathname) || /^\/sdk\/[a-z0-9-]+\.ts$/.test(url.pathname))){
    const name=url.pathname==='/' ? 'index.html':url.pathname.slice(1);
    const sdk=name.startsWith('sdk/');const text=await readFile(join(here,sdk ? 'vendor/core/src/'+name.slice(4):name),'utf8');
    const type=name.endsWith('html') ? 'text/html':name.endsWith('css') ? 'text/css':'text/javascript';
    res.writeHead(200,{...headers,'content-type':type+';charset=utf-8'});res.end(sdk ? stripTypeScriptTypes(text,{mode:'strip'}):name==='app.js'?browserPrelude+'\n'+text:text);return
   }
   if(!/^\/api\/(login|status|session|logout|models|responses|realtime\/app-server(?:\/[a-zA-Z0-9_/-]+)?)$/.test(url.pathname)){res.writeHead(404,headers);res.end();return}
   const parts=[];let length=0;for await(const chunk of req){length+=chunk.length;if(length>262144){res.writeHead(413,headers);res.end();return}parts.push(chunk)}
   const controller=new AbortController();res.on('close',()=>{if(!res.writableEnded)controller.abort()});
   const path=url.pathname.slice(4)+url.search;
   if(path.startsWith('/responses') || path.startsWith('/realtime/app-server') && req.method==='POST' && path==='/realtime/app-server'){
    if(!allowed.size)await models()
   }
   if(path==='/responses' && req.method==='POST' && parts.length){const body=JSON.parse(Buffer.concat(parts).toString('utf8'));body.instructions=conversationInstructions();parts.splice(0,parts.length,Buffer.from(JSON.stringify(body)))}
   const response=path==='/models' && req.method==='GET' ? await models():await proxy(path,req.method,parts.length ? Buffer.concat(parts):undefined,controller.signal);
   if(!response.ok){let data;try{data=await response.json()}catch{};const failure=publicFailure(response.status,data);res.writeHead(response.status,{...headers,'content-type':'application/json'});res.end(JSON.stringify(failure));return}
   if(path==='/models' && response.ok){const data=await response.json();allowed=new Set(data.models || []);res.writeHead(200,{...headers,'content-type':'application/json'});res.end(JSON.stringify(data));return}
   if(path==='/realtime/app-server' && req.method==='POST' && response.ok){const data=await response.clone().json();if(data.sessionId)voiceSessions.add(data.sessionId)}
   if(req.method==='DELETE' && path.startsWith('/realtime/app-server/'))voiceSessions.delete(path.slice('/realtime/app-server/'.length));
   if(path==='/logout'){allowed.clear();chatContext=[];voiceSessions.clear()}
   res.writeHead(response.status,{...headers,'content-type':response.headers.get('content-type') || 'application/json'});
   if(response.body)Readable.fromWeb(response.body).on('error',()=>{if(!res.destroyed)res.destroy()}).pipe(res);else res.end();
  }catch(error){if(!res.headersSent)res.writeHead(502,{'content-type':'application/json'});if(!res.writableEnded)res.end(JSON.stringify({error:'service_error',message:req.url?.startsWith('/api/harness/')?String(error.message).slice(0,500):'Inteligence could not connect. Please try again.'}));}
 });
 await new Promise((resolve,reject)=>{server.once('error',reject);server.listen(0,'127.0.0.1',resolve)});
 const descriptor={port:server.address().port,access,pid:process.pid};
 await writeFile(join(runtime,'connection.json'),JSON.stringify(descriptor),{mode:0o600});
 return {server,descriptor,store,proxy,harness,close:async()=>{await catalog.close();for(const stop of audioCaptures)stop();await harness.close();await Promise.allSettled([...voiceSessions].map(id=>proxy('/realtime/app-server/'+id,'DELETE')));voiceSessions.clear();await new Promise(r=>server.close(r));await unlink(join(runtime,'connection.json')).catch(()=>{})}};
}
if(process.argv[1] && fileURLToPath(import.meta.url)===process.argv[1]){
 const state=join(process.env.XDG_STATE_HOME || join(process.env.HOME,'.local/state'),'quickintosh/intelligence');
 const runtime=join(process.env.XDG_RUNTIME_DIR,'quickintosh-intelligence');
 const service=await createService({state,runtime});
 for(const name of ['SIGTERM','SIGINT'])process.once(name,async()=>{await service.close();process.exit(0)});
}
