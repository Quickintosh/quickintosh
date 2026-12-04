import {spawn} from 'node:child_process';import {dirname,join} from 'node:path';import {fileURLToPath} from 'node:url';
const here=dirname(fileURLToPath(import.meta.url));
export function localWorker(script,input,{state,runtime,signal,timeout=15000}={}){
 return new Promise((resolve,reject)=>{
  const child=spawn(process.env.QUICKINTOSH_INTELLIGENCE_PYTHON || 'python3',[join(here,script)],{env:{...process.env,QUICKINTOSH_INTELLIGENCE_STATE:state,QUICKINTOSH_INTELLIGENCE_RUNTIME:runtime},stdio:['pipe','pipe','pipe']});let output='',errors='',done=false;
  const finish=(error,value)=>{if(done)return;done=true;clearTimeout(timer);signal?.removeEventListener('abort',cancel);error?reject(error):resolve(value)};
  const cancel=()=>{child.kill('SIGTERM');finish(Error('Cancelled'))};const timer=setTimeout(()=>{child.kill('SIGKILL');finish(Error('Local operation timed out'))},timeout);
  child.on('error',error=>finish(error));child.stdout.on('data',data=>{output+=data;if(output.length>8*1024*1024)cancel()});child.stderr.on('data',data=>{errors=(errors+data).slice(-1000)});
  child.on('close',code=>{if(code!==0)return finish(Error('Local operation failed'));try{finish(null,JSON.parse(output))}catch{finish(Error('Invalid local response'))}});
  signal?.addEventListener('abort',cancel,{once:true});if(signal?.aborted){cancel();return}child.stdin.end(JSON.stringify(input));
 });
}
