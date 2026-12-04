// Recovery is backend-only and single-flight; no credential reaches the UI.
import {unsign,decryptJson,encryptJson} from './vendor/server/src/crypto.ts';
import {ensureFreshTokens,resolveConfig} from './vendor/core/src/index.ts';
export function sessionRecovery({store,secret,getCookie,fetch,clientVersion}) {
 let pending;
 return ()=>{
  if(pending)return pending;
  pending=(async()=>{
   const signed=getCookie().split(';').map(s=>s.trim()).find(s=>s.startsWith('lwc_session='))?.slice(12);
   if(!signed)return false;
   const id=await unsign(decodeURIComponent(signed),secret);if(!id)return false;
   const data=await store.get(id);if(!data?.tokensCipher)return false;
   const tokens=await decryptJson(data.tokensCipher,secret);if(!tokens?.refreshToken)return false;
   try{
    const refreshed=await ensureFreshTokens(resolveConfig({fetch,clientVersion}),tokens,{force:true});
    data.tokensCipher=await encryptJson(refreshed,secret);data.updatedAt=Date.now();
    await store.set(id,data,{ttlMs:30*86400000});return true;
   }catch(error){
    // Network failures must not erase an account. The caller exposes a retryable
    // failure; only a definitive OAuth rejection requires signing in again.
    if(error?.code==='refresh_token_invalid' || error?.status===401 || error?.status===403)return false;
    throw error;
   }
  })().finally(()=>{pending=undefined});
  return pending;
 };
}
