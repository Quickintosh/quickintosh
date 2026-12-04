import {spawn} from 'node:child_process';import {readFile,writeFile,rename,unlink} from 'node:fs/promises';import {join} from 'node:path';import {createHash,randomUUID} from 'node:crypto';
export function sanitizeCatalog(value){
 if(!value || !Array.isArray(value.models) || !value.models.length || value.models.length>100)throw Error('Invalid model catalog');
 const capabilities={};for(const key of ['solAvailable','proAvailable','extraHighAvailable']){if(typeof value.capabilities?.[key]!=='boolean')throw Error('Unverified model capabilities');capabilities[key]=value.capabilities[key]}
 const models=value.models.map(model=>{
  if(!/^chatgpt-web\/[a-z0-9.-]{1,80}$/.test(model.id || '') || typeof model.name!=='string' || !Array.isArray(model.efforts))throw Error('Invalid web model');
  const efforts=model.efforts.filter(e=>['low','medium','high','xhigh','max','ultra'].includes(e));if(!efforts.length || !efforts.includes(model.defaultEffort))throw Error('Invalid reasoning effort');
  if(!Number.isSafeInteger(model.contextWindow)||model.contextWindow<8000||!Number.isSafeInteger(model.autoCompactTokenLimit))throw Error('Invalid context budget');
  return {id:model.id,name:model.name.slice(0,180),description:String(model.description || '').slice(0,500),efforts,defaultEffort:model.defaultEffort,contextWindow:model.contextWindow,autoCompactTokenLimit:model.autoCompactTokenLimit};
 });return {version:String(value.version || ''),capabilities,models};
}
export class ModelCatalog{
 constructor({state,getAccount,probe}){Object.assign(this,{state,getAccount,probe});this.task=null;this.attempt='';this.error='';this.child=null}
 async account(){const account=await this.getAccount();if(!account?.cookies?.length)return null;return {account,owner:createHash('sha256').update(account.deviceId || account.accessToken).digest('hex')}}
 async get(refresh=false){const identity=await this.account();if(!identity)return {state:'needs-login',models:[]};let cache;try{const value=JSON.parse(await readFile(join(this.state,'models-catalog.json'),'utf8'));if(value.owner===identity.owner)cache={...sanitizeCatalog(value),fetchedAt:value.fetchedAt}}catch{}
  const expired=!cache || Date.now()-cache.fetchedAt>86400000;if((refresh || expired && this.attempt!==identity.owner) && !this.task){this.attempt=identity.owner;this.error='';this.task=this.discover(identity).catch(error=>{this.error=error.message==='catalog_access_denied'?'ChatGPT blocked the model request (HTTP 403). Your account remains connected. Try again later.':'Unable to refresh models. Your account remains connected. Try again shortly.'}).finally(()=>{this.task=null})}
  return {...(cache || {models:[]}),state:this.task?'loading':this.error?'error':cache?'ready':'idle',error:this.error,stale:!!cache && expired};
 }
 async discover({account,owner}){const value=sanitizeCatalog(this.probe?await this.probe(account):await this.run(account));const temp=join(this.state,'models-catalog.'+randomUUID()+'.tmp');await writeFile(temp,JSON.stringify({...value,owner,fetchedAt:Date.now()}),{mode:0o600});await rename(temp,join(this.state,'models-catalog.json'))}
 run(account){return new Promise((resolve,reject)=>{const command=process.env.QUICKINTOSH_WEB_CATALOG;if(!command)return reject(Error('Model discovery runtime is unavailable'));const child=spawn(command,[],{env:{...process.env},stdio:['pipe','pipe','ignore'],detached:true});this.child=child;let output='',settled=false;const finish=(error,value)=>{if(settled)return;settled=true;clearTimeout(timer);if(this.child===child)this.child=null;error?reject(error):resolve(value)};const timer=setTimeout(()=>{try{process.kill(-child.pid,'SIGKILL')}catch{}finish(Error('Model discovery timed out'))},120000);child.stdout.on('data',part=>{output+=part;if(output.length>1024*1024){try{process.kill(-child.pid,'SIGKILL')}catch{}finish(Error('Catalog too large'))}});child.on('error',()=>finish(Error('Model discovery unavailable')));child.on('close',code=>{try{const value=JSON.parse(output);if(code!==0)throw Error(value.error==='catalog_access_denied'?'catalog_access_denied':'Model discovery failed');finish(null,value)}catch(error){finish(error)}});child.stdin.end(JSON.stringify({cookies:account.cookies}))})}
 async require(){await this.get();if(this.task)await this.task;const value=await this.get();if(value.state!=='ready' || value.stale)throw Error('Refresh the available ChatGPT Web models in Inteligence Settings');return value}
 async clear(){if(this.child){try{process.kill(-this.child.pid,'SIGKILL')}catch{}}if(this.task)await this.task;await unlink(join(this.state,'models-catalog.json')).catch(()=>{});this.attempt='';this.error=''}
 async close(){if(this.child){try{process.kill(-this.child.pid,'SIGKILL')}catch{}}if(this.task)await this.task}
}
