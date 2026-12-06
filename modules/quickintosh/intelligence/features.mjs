import {randomUUID} from 'node:crypto';
import {mkdir,readFile,writeFile,rename} from 'node:fs/promises';import {join,resolve} from 'node:path';
export const featureDefaults={voiceVolume:150,shareVoice:false,listenComputer:false,microphoneDevice:'',responseDisplay:'both',agentEnabled:false,agentEffort:'',agentModel:'chatgpt-web/gpt-5.6-sol',backgroundDesktop:false,accessMode:'ask',workspace:'',approval:'on-request',screen:false,control:false,systemAudio:false,screenFps:1,screenWidth:1280,audioSeconds:8,replySpeech:true,speakApprovals:true,microphone:true,edgeGlow:true,edgeDuration:1600,edgeIntensity:0.7,history:true,contextBudget:90000,mcp:[]};
export function validateFeatures(input={}){
 const result={...featureDefaults};
 if(typeof input.microphoneDevice==='string' && input.microphoneDevice.length<=256 && !/[\x00-\x1f]/.test(input.microphoneDevice))result.microphoneDevice=input.microphoneDevice;
 if(['both','captions','text'].includes(input.responseDisplay))result.responseDisplay=input.responseDisplay;
 for(const key of ['listenComputer','shareVoice','agentEnabled','backgroundDesktop','screen','control','systemAudio','replySpeech','speakApprovals','microphone','edgeGlow','history'])if(typeof input[key]==='boolean')result[key]=input[key];
 for(const [key,min,max] of [['voiceVolume',0,200],['screenFps',0.2,5],['screenWidth',640,2560],['audioSeconds',1,30],['edgeDuration',400,6000],['edgeIntensity',0.1,1],['contextBudget',16000,120000]])if(Number.isFinite(input[key]))result[key]=Math.min(max,Math.max(min,input[key]));
 if(typeof input.workspace==='string'&&input.workspace.startsWith('/')&&!input.workspace.includes('\0'))result.workspace=resolve(input.workspace);
 if(typeof input.agentModel==='string' && /^chatgpt-web\/[a-z0-9.-]{1,80}$/.test(input.agentModel))result.agentModel=input.agentModel;
 if(['low','medium','high','xhigh','max','ultra'].includes(input.agentEffort))result.agentEffort=input.agentEffort;
 if(['ask','auto','full'].includes(input.accessMode))result.accessMode=input.accessMode;
 if(['on-request','untrusted'].includes(input.approval))result.approval=input.approval;
 for(const key of ['mcp'])if(Array.isArray(input[key]))result[key]=input[key].slice(0,32).map(item=>{
  if(!item||typeof item.id!=='string'||!/^[a-zA-Z0-9_-]{1,64}$/.test(item.id))throw Error('Invalid integration ID');
  const value={id:item.id,name:String(item.name||item.id).slice(0,120),enabled:item.enabled===true};
  if(key==='mcp'){
   if(typeof item.command==='string'&&item.command.startsWith('/')){value.command=item.command;value.args=Array.isArray(item.args)?item.args.map(String).slice(0,64):[]}
   else if(typeof item.url==='string'&&item.url.startsWith('https://'))value.url=new URL(item.url).href;
   else throw Error('MCP requires an absolute executable or HTTPS URL');
  }else if(typeof item.url==='string'&&item.url.startsWith('https://'))value.url=new URL(item.url).href;
  return value;
 });
 return result;
}
export async function readFeatures(state){try{return validateFeatures(JSON.parse(await readFile(join(state,'features.json'),'utf8')))}catch(e){if(e.code==='ENOENT')return {...featureDefaults};throw e}}
export async function saveFeatures(state,patch){const value=validateFeatures({...await readFeatures(state),...patch});await mkdir(state,{recursive:true,mode:0o700});const temp=join(state,'features.json.'+randomUUID()+'.tmp');await writeFile(temp,JSON.stringify(value),{mode:0o600});await rename(temp,join(state,'features.json'));return value}
