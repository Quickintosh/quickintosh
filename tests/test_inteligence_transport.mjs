import {test} from 'node:test';import assert from 'node:assert/strict';
import {installedClientVersion,publicModels,publicFailure,accountFetch} from '../modules/quickintosh/intelligence/transport.mjs';
test('uses installed CLI version and excludes internal-only models',()=>{
 assert.match(installedClientVersion(),/^\d+\.\d+\.\d+$/);
 const raw={models:[{slug:'internal-reserve',visibility:'hide'},{slug:'codex-auto-review',visibility:'hide'},{slug:'public-model',visibility:'list',supported_in_api:true},{slug:'not-supported',visibility:'list',supported_in_api:false}]};
 assert.deepEqual(publicModels(raw).models,[raw.models[2],raw.models[3]]);assert.equal(raw.models.length,4);
 assert.deepEqual(publicModels({models:['normal-model','codex-auto-review']}),{models:['normal-model']});
 assert.deepEqual(publicModels({models:[{slug:'codex-auto-review',visibility:'hide'}]}),{models:[]});
});
test('model transport preserves status and filters metadata before SDK extraction',async()=>{
 let incoming;const fetch=accountFetch(async(input,init)=>{incoming=String(input);return Response.json({models:[{slug:'answer',visibility:'list'},{slug:'review',visibility:'hide'}]})});
 const response=await fetch('https://chatgpt.com/backend-api/codex/models?client_version=0.149.0');assert.equal(response.status,200);assert.match(incoming,/client_version=0.149.0/);assert.deepEqual((await response.json()).models.map(m=>m.slug),['answer']);
});
test('usage limit is distinguished from transient rate limiting without leaking upstream text',()=>{
 assert.equal(publicFailure(429,{error:{type:'usage_limit_reached'}}).error,'usage_limit_reached');
 assert.equal(publicFailure(429,{error:'usage_limit_reached'}).error,'usage_limit_reached');
 assert.equal(publicFailure(502,{error:{message:'The usage limit has been reached'}}).error,'usage_limit_reached');
 assert.equal(publicFailure(429,{}).error,'rate_limit');
 assert.equal(publicFailure(401,{}).error,'authentication_required');
 const result=publicFailure(500,{error:{message:'secret credential should never appear'}});assert.equal(JSON.stringify(result).includes('secret credential'),false);
});
