import {pathToFileURL} from 'node:url';
const {createService}=await import(process.env.QUICKINTOSH_REVIEW_SOURCE ? pathToFileURL(process.env.QUICKINTOSH_REVIEW_SOURCE+'/server.mjs').href:new URL('../../../modules/quickintosh/intelligence/server.mjs',import.meta.url).href);
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {join} from 'node:path';
const jwt='x.'+Buffer.from(JSON.stringify({exp:Math.floor(Date.now()/1000)+3600,email:'demo@example.invalid','https://api.openai.com/auth':{chatgpt_account_id:'demo',chatgpt_plan_type:'plus'}})).toString('base64url')+'.x';
const fetchImpl=async url=>{
 if(String(url).endsWith('/deviceauth/usercode'))return Response.json({device_auth_id:'demo',user_code:'TEST-CODE',interval:5});
 if(String(url).endsWith('/deviceauth/token'))return Response.json({authorization_code:'test',code_verifier:'test',code_challenge:'test'});
 if(String(url).endsWith('/oauth/token'))return Response.json({access_token:jwt,id_token:jwt,expires_in:3600});
 if(String(url).includes('/models'))return process.env.QUICKINTOSH_REVIEW_AUTH_REVOKED==='1' ? Response.json({error:{code:'token_revoked'}},{status:401}):Response.json({models:[{slug:'demo-model',visibility:'list',supported_in_api:false}]});
 if(String(url).includes('/responses'))return new Response('data: {"type":"response.output_text.delta","delta":"Your workspace is ready. You can continue by voice or type your next question."}\n\ndata: {"type":"response.completed"}\n\n',{headers:{'content-type':'text/event-stream'}});
 throw Error('Blocked network');
};
const service=await createService({state:join(process.env.HOME,'state'),runtime:join(process.env.XDG_RUNTIME_DIR,'quickintosh-intelligence'),fetchImpl,catalogProbe:async()=>({version:'6.2.1',capabilities:{solAvailable:true,extraHighAvailable:false,proAvailable:false},models:[{id:'chatgpt-web/review-model',name:'Account model (Web)',description:'Private fixture',efforts:['medium','high'],defaultEffort:'medium',contextWindow:90000,autoCompactTokenLimit:80000}]}),browserPrelude:await readFile(new URL('./local-peer.js',import.meta.url),'utf8')+(process.env.QUICKINTOSH_REVIEW_ROUTING==='1'?await readFile(new URL('./routing-peer.js',import.meta.url),'utf8'):'')+(process.env.QUICKINTOSH_REVIEW_APPROVAL==='1'?await readFile(new URL('./approval-peer.js',import.meta.url),'utf8'):''),sessionFactory:()=>{throw Error('Voice transport intentionally unavailable in offline UI test')}});
if(!process.env.QUICKINTOSH_REVIEW_SIGNED_OUT && process.env.QUICKINTOSH_REVIEW_AUTH_REVOKED!=='1'){
 // Retain the synthetic legacy login for before/after benchmark baselines only.
 await service.proxy('/login','POST','{}');await service.proxy('/status');
 await fetch('http://127.0.0.1:'+service.descriptor.port+'/api/web-account',{method:'POST',headers:{authorization:'Bearer '+service.descriptor.access,'content-type':'application/json'},body:JSON.stringify({accessToken:'TEST-WEB-ACCOUNT-TOKEN-NOT-REAL-0123456789',expires:new Date(Date.now()+3600000).toISOString(),cookies:[{name:'review-cookie',value:'not-a-real-session',domain:'.chatgpt.com',path:'/',expires:-1,httpOnly:true,secure:true,sameSite:'Lax'}]})});
}
if(process.env.QUICKINTOSH_REVIEW_ROUTING==='1')await fetch('http://127.0.0.1:'+service.descriptor.port+'/api/features',{method:'POST',headers:{authorization:'Bearer '+service.descriptor.access,'content-type':'application/json'},body:JSON.stringify({agentEnabled:true})});
process.once('SIGTERM',async()=>{await service.close();process.exit(0)});

if(process.env.QUICKINTOSH_REVIEW_VERIFICATION==='1'){const home=join(process.env.QUICKINTOSH_REVIEW_DIR,'verification-runtime');await mkdir(home,{recursive:true});await writeFile(join(home,'verification.json'),JSON.stringify({active:true}));service.harness.workHome=home;service.harness.job={id:'verification-fixture',state:'running',phase:'waiting',text:'',updates:[]};}
