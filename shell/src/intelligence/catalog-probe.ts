// Account credentials enter only via stdin. No browser, profile or idle capture.
import {accountModels} from './catalog-account.mjs';
const root=process.env.QUICKINTOSH_WEB_SOURCE!;
const {availableChatGptWebModelRoutes,chatGptWebRouteEfforts,resolveChatGptWebContextLimits}=await import(root+'/src/chatgpt-web-models.ts');
try{
 const input=await Bun.stdin.text();if(input.length>200000)throw Error('Invalid account state');const account=JSON.parse(input);
 if(typeof account.accessToken!=='string')throw Error('Account unavailable');
 const response=await fetch('https://chatgpt.com/backend-api/models',{headers:{authorization:'Bearer '+account.accessToken},signal:AbortSignal.timeout(20000)});
 if(!response.ok)throw Error(response.status===403?'catalog_access_denied':response.status===401?'catalog_session_expired':'model_discovery_failed');
 const payload=await response.text();if(payload.length>2*1024*1024)throw Error('Invalid account catalog');
 const claims=JSON.parse(Buffer.from(account.accessToken.split('.')[1],'base64url').toString());
 const accountCatalog=accountModels(JSON.parse(payload),claims['https://api.openai.com/auth']?.chatgpt_plan_type);
 const capabilities=accountCatalog.capabilities,config={...capabilities,browserInteractionMode:'automatic',experimentalBiggerContext:false};
 const models=availableChatGptWebModelRoutes(config).filter(accountCatalog.allows).map(route=>({id:route.slug,name:route.displayName,description:route.description,efforts:chatGptWebRouteEfforts(route,config),defaultEffort:route.codexEffort,...resolveChatGptWebContextLimits(route.backendModel,route.adapterEffort,config,route.modelFamily)}));
 if(!models.length)throw Error('No supported account models');
 console.log(JSON.stringify({version:'6.2.1',capabilities,models}));
}catch(error){const code=['catalog_access_denied','catalog_session_expired'].includes(error?.message)?error.message:'model_discovery_failed';console.log(JSON.stringify({error:code}));process.exitCode=1}
