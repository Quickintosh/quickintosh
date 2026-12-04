import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,rm,readFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createService} from '../modules/quickintosh/intelligence/server.mjs';
test('a running service identifies its loaded revision and serves every frontend module',async()=>{
 const root=await mkdtemp(join(tmpdir(),'qi-runtime-'));let service;
 try{
  service=await createService({state:join(root,'state'),runtime:join(root,'runtime'),fetchImpl:async()=>{throw Error('Network forbidden')}});
  const get=path=>fetch(`http://127.0.0.1:${service.descriptor.port}${path}`,{headers:{authorization:`Bearer ${service.descriptor.access}`}});
  const health=await(await get('/health')).json();assert.equal(health.ready,true);assert.match(health.revision,/^[a-f0-9]{64}$/);
  const app=await readFile(new URL('../modules/quickintosh/intelligence/app.js',import.meta.url),'utf8');
  for(const match of app.matchAll(/from ['"]([^'"]+)['"]/g)){
   const response=await get(match[1]);assert.equal(response.status,200,match[1]);assert.ok((await response.text()).length>0,match[1]);
  }
 }finally{await service?.close();await rm(root,{recursive:true,force:true})}
});
