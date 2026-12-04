import {execFileSync} from 'node:child_process';

export function installedClientVersion(command=process.env.QUICKINTOSH_CODEX || 'codex') {
 try {
  const version=execFileSync(command,['--version'],{encoding:'utf8',timeout:3000,stdio:['ignore','pipe','ignore']}).match(/codex(?:-cli)?\s+(\d+\.\d+\.\d+)/)?.[1];
  if(version)return version;
 }catch{}
 return '0.149.0'; // Bundled baseline, not the SDK's stale 0.142.5 default.
}
export function publicModels(payload) {
 const lists=Array.isArray(payload) ? [payload]:['models','data','items','available_models'].map(k=>payload?.[k]).filter(Array.isArray);
 const result={...payload};
 for(let i=0;i<lists.length;i++){
  const filtered=lists[i].filter(model=>{
   if(typeof model==='string')return !/(?:auto[-_]?review|reserve)/i.test(model);
   if(!model || typeof model!=='object')return false;
   if('visibility' in model && model.visibility!=='list')return false;
   return model.supported_in_api!==false && !/(?:auto[-_]?review|reserve)/i.test(String(model.slug || model.id || ''));
  });
  if(Array.isArray(payload))return filtered;
  const key=['models','data','items','available_models'].filter(k=>Array.isArray(payload?.[k]))[i];result[key]=filtered;
 }
 return result;
}
export function publicFailure(status,payload) {
 const error=payload?.error || payload || {};
 const code=String(error.type || error.code || '');
 if(code==='usage_limit_reached' || code==='insufficient_quota' || /usage limit|quota.*reached/i.test(String(error.message || '')))return {error:'usage_limit_reached',message:'Your ChatGPT usage limit has been reached. Try again after your limit resets.'};
 if(status===429)return {error:'rate_limit',message:'ChatGPT is busy. Please wait a moment and try again.'};
 if(status===401 || status===403 && /auth|token|session/.test(code))return {error:'authentication_required',message:'Sign in to ChatGPT again in Settings.'};
 if(status===403)return {error:'model_unavailable',message:'This model is not available for your account. Choose another in Settings.'};
 if(status===400 && /model|unsupported/.test(code))return {error:'model_unavailable',message:'This model is not available for your account. Choose another in Settings.'};
 return {error:'service_unavailable',message:'Inteligence could not connect. Please try again.'};
}
export function accountFetch(fetchImpl=globalThis.fetch.bind(globalThis)) {
 return async(input,init)=>{
  const response=await fetchImpl(input,init);
  const url=typeof input==='string' ? input:input instanceof URL ? input.href:input.url;
  if(!/\/models(?:\?|$)/.test(url) || !response.ok)return response;
  const headers=new Headers(response.headers);headers.delete('content-length');headers.delete('content-encoding');
  return new Response(JSON.stringify(publicModels(await response.json())),{status:response.status,headers});
 };
}
