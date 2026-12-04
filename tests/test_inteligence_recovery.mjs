import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createService} from '../modules/quickintosh/intelligence/server.mjs';
const expiry=Math.floor(Date.now()/1000)+3600;
const jwt=label=>'x.'+Buffer.from(JSON.stringify({exp:expiry,label,'https://api.openai.com/auth':{chatgpt_account_id:'fixture-account'}})).toString('base64url')+'.x';
for(const canRefresh of [true,false])test(canRefresh?'revoked access token refreshes once for concurrent model requests':'rejected refresh produces a persistent expired state, never an empty model success',async()=>{
 const root=await mkdtemp(join(tmpdir(),'qi-auth-recovery-'));let refreshes=0,modelCalls=0;
 const fetchImpl=async(url,init)=>{
  url=String(url);
  if(url.endsWith('/deviceauth/usercode'))return Response.json({device_auth_id:'d',user_code:'TEST',interval:5});
  if(url.endsWith('/deviceauth/token'))return Response.json({authorization_code:'x',code_verifier:'x',code_challenge:'x'});
  if(url.endsWith('/oauth/token')){
   const refresh=String(init.body).includes('refresh_token');
   if(refresh){refreshes++;await new Promise(r=>setTimeout(r,30));if(!canRefresh)return Response.json({error:'unauthorized'},{status:401})}
   return Response.json({access_token:jwt(refresh?'new':'old'),id_token:jwt('id'),refresh_token:'fixture-refresh',expires_in:3600});
  }
  if(url.includes('/models')){
   modelCalls++;const header=new Headers(init.headers).get('authorization');
   if(header!=='Bearer '+jwt('new'))return Response.json({error:{code:'token_revoked'}},{status:401});
   // supported_in_api=false refers to API keys, not subscription eligibility.
   return Response.json({models:[{slug:'subscription-model',visibility:'list',supported_in_api:false}]});
  }
  throw Error('Unexpected request');
 };
 let service=await createService({state:join(root,'state'),runtime:join(root,'runtime'),fetchImpl});
 const call=(path,body)=>fetch('http://127.0.0.1:'+service.descriptor.port+'/api/'+path,{method:body?'POST':'GET',headers:{authorization:'Bearer '+service.descriptor.access,'content-type':'application/json'},body:body?JSON.stringify(body):undefined});
 try{
  await call('login',{});assert.equal((await (await call('status')).json()).status,'authenticated');
  const replies=await Promise.all([call('models'),call('models')]);
  assert.equal(refreshes,1);
  for(const response of replies){
   if(canRefresh){assert.equal(response.status,200);assert.deepEqual((await response.json()).models,['subscription-model'])}
   else{assert.equal(response.status,401);assert.equal((await response.json()).error,'authentication_required')}
  }
  if(!canRefresh){
   assert.equal((await (await call('status')).json()).status,'expired');const before=modelCalls;
   assert.equal((await call('models')).status,401);assert.equal(modelCalls,before);
   await service.close();service=await createService({state:join(root,'state'),runtime:join(root,'runtime'),fetchImpl});
   assert.equal((await (await call('status')).json()).status,'expired');
  }
 }finally{await service.close();await rm(root,{recursive:true,force:true})}
});
