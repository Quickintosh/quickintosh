import {formFields,validateForm} from '/approval-form.mjs';
// Poll only while a requested task is active. No idle model/browser process.
export function taskUI({api,root,render,onComplete,onProgress,onState,onError,onApproval,openLink,openVerification,isCurrent=()=>true,labels={}}){
 let failures=0,timer,closed=false,current=null,seen='',finished='',formId=null,inputs=[],epoch=0,spokenApproval=null,spokenUpdates=new Set();
 const status=document.createElement('section');status.id='task';status.hidden=true;
 const text=document.createElement('p'),reason=document.createElement('p'),command=document.createElement('pre'),form=document.createElement('form'),link=document.createElement('button'),folder=document.createElement('p'),buttons=document.createElement('div');
 const allow=document.createElement('button'),deny=document.createElement('button'),stop=document.createElement('button');
 allow.textContent=labels.allow || 'Allow once';deny.textContent=labels.deny || 'Decline';stop.textContent=labels.stop || 'Stop';
 for(const b of [allow,deny,stop])b.type='button';buttons.append(allow,deny,stop);text.className='task-title';command.className='task-command';folder.className='task-folder';allow.className='task-allow';buttons.className='task-actions';form.className='task-form';form.noValidate=true;form.onsubmit=event=>{event.preventDefault();void decide(true)};link.type='button';link.textContent=labels.open || 'Open connection…';status.append(text,reason,command,folder,form,link,buttons);root.append(status);
 async function refresh(){if(closed)return;const cycle=epoch;try{const value=await api('harness/status');if(closed || cycle!==epoch)return;failures=0;current=value.job;status.hidden=!value.active;onState(value.active?(current?.state==='approval'?'approval':'thinking'):'idle');allow.hidden=deny.hidden=!current?.approval;reason.hidden=!current?.approval;reason.textContent=current?.approval?.reason || labels.reason || 'Allow this action for the current task?';command.hidden=!current?.approval?.command && !current?.approval?.permissions;command.textContent=current?.approval?.command || (current?.approval?.permissions?JSON.stringify(current.approval.permissions,null,2):'');folder.hidden=!current?.approval?.cwd;folder.textContent=current?.approval?.cwd || '';link.hidden=!current?.verification && !/^https:\/\//.test(current?.approval?.url || '');link.textContent=current?.verification?(labels.verify || 'Verify ChatGPT…'):(labels.open || 'Open connection…');link.onclick=()=>current?.verification?openVerification?.():openLink?.(current.approval.url);if(formId!==current?.approval?.id){formId=current?.approval?.id;form.replaceChildren();inputs=[];allow.disabled=false;if(current?.approval?.form){try{for(const field of formFields(current.approval.form)){const label=document.createElement('label');label.textContent=field.label;let input=document.createElement(field.options?'select':'input');if(field.options){input.multiple=field.type==='array';for(const option of field.options){const item=document.createElement('option');item.value=option.value;item.textContent=option.label;if(Array.isArray(field.value))item.selected=field.value.includes(option.value);input.append(item)}}else input.type=field.type==='boolean'?'checkbox':['number','integer'].includes(field.type)?'number':'text';input.required=field.required && field.type!=='boolean';input.oninput=()=>input.removeAttribute('aria-invalid');if(field.min!=null)input.min=field.min;if(field.max!=null)input.max=field.max;if(field.type==='integer')input.step='1';if(field.type==='string'){input.minLength=field.minLength;input.maxLength=field.maxLength}if(field.value!==undefined){if(field.type==='boolean')input.checked=field.value;else if(field.type!=='array')input.value=String(field.value)}label.append(input);form.append(label);inputs.push({field,input})}}catch{allow.disabled=true;reason.textContent=labels.unsupported || 'This connection requested an unsupported form. Decline and configure it in Settings.'}}}text.textContent=current?.state==='approval'?(labels.approval || 'Approval required'):((labels.phases || {})[current?.phase] || labels.working || 'Working on your request…');
 if(current?.approval && spokenApproval!==current.approval.id){spokenApproval=current.approval.id;onApproval?.(current.approval)}
 for(const update of current?.updates || [])if(!spokenUpdates.has(update.id)){spokenUpdates.add(update.id);onProgress?.(update,current)}
 if(current?.text && seen!==current.text){seen=current.text;render(seen)}
 if(value.active){onState(current?.state==='approval'?'approval':'thinking');timer=setTimeout(refresh,500)}else if(current?.id && finished!==current.id){finished=current.id;if(current.state==='completed')onComplete(current);else if(current.state==='failed')onError(Error(current.error || labels.failed || 'Project connection failed'));else onState('idle')}
 }catch(error){if(closed || cycle!==epoch)return;if(++failures<=3){timer=setTimeout(refresh,Math.min(2000,500*failures));return}status.hidden=true;onError(error)}}
 async function decide(accepted){if(!current?.approval)return;let content;if(accepted && current.approval.form){const invalid=inputs.find(({input})=>!input.validity.valid);if(invalid){invalid.input.setAttribute('aria-invalid','true');invalid.input.focus();reason.textContent=labels.complete || 'Complete the required fields before continuing.';return}const values=Object.fromEntries(inputs.map(({field,input})=>[field.key,field.type==='boolean'?input.checked:field.type==='array'?[...input.selectedOptions].map(o=>o.value):['number','integer'].includes(field.type)?(input.value===''?undefined:Number(input.value)):input.value]));try{content=validateForm(current.approval.form,values)}catch(error){onError(error);return}}allow.disabled=deny.disabled=true;try{await api('harness/approve',{id:current.approval.id,allow:accepted,content});clearTimeout(timer);await refresh()}catch(error){onError(error)}finally{allow.disabled=deny.disabled=false}}
 allow.onclick=()=>decide(true);deny.onclick=()=>decide(false);stop.onclick=()=>api('harness/cancel',{}).then(refresh).catch(onError);
function setLabels(next){
 const previous=labels;labels=next;
 for(const [node,key,fallback] of [[allow,'allow','Allow once'],[deny,'deny','Decline'],[stop,'stop','Stop'],[link,current?.verification?'verify':'open',current?.verification?'Verify ChatGPT…':'Open connection…']])node.textContent=labels[key] || fallback;
 for(const key of ['reason','complete','unsupported'])if(reason.textContent===previous[key] && previous[key])reason.textContent=labels[key];
 if(!current?.approval?.reason && reason.textContent=== 'Allow this action for the current task?')reason.textContent=labels.reason || reason.textContent;
 if(!status.hidden)text.textContent=current?.state==='approval'?(labels.approval || 'Approval required'):((labels.phases || {})[current?.phase] || labels.working || 'Working on your request…');
 }
 return {setLabels,get snapshot(){return current},get active(){return current && ['starting','running','approval'].includes(current.state)},get approval(){return current?.approval},decide,async stop(){await api('harness/cancel',{});clearTimeout(timer);await refresh()},async start(data){epoch++;closed=false;seen='';finished='';spokenUpdates.clear();await api('harness/start',data);clearTimeout(timer);await refresh()},async resume(){
 const cycle=++epoch;
 const pending=this.active?current.id:null;
 clearTimeout(timer);spokenApproval=null;closed=false;
 const value=await api('harness/status');
 if(closed || cycle!==epoch)return;
 for(const update of value.job?.updates || [])spokenUpdates.add(update.id);
 if(!value.active){
 current=value.job && isCurrent(value.job)?value.job:null;
 status.hidden=true;finished=current?.id || '';
 if(pending)onState('idle');
 // Only surface a new result from a task that was running when hidden.
 if(pending && current?.id===pending && current.state==='completed' && current.text){seen=current.text;render(seen)}
 return}
 await refresh()
 },close(){epoch++;closed=true;seen='';clearTimeout(timer);status.hidden=true;form.replaceChildren();inputs=[];formId=null}};
}
