// Private fixture: hold tool requests locally, never execute them or use an account.
window.qaSteers=[];window.qaSystemAudioRequests=0;window.qaStarts=[];window.qaStops=0;let routingJob=null;const routingFetch=window.fetch.bind(window);
window.fetch=async(input,init={})=>{
 const path=String(input);
 if(path==='/api/system-audio')window.qaSystemAudioRequests++;
 if(path==='/api/harness/steer'){window.qaSteers.push(JSON.parse(init.body).text);return Response.json({active:true,job:routingJob})}
 if(path==='/api/computer/observe'){const response=await routingFetch(input,init);window.qaObservation=await response.clone().json();return response}
 if(path==='/api/features' && !init.body){const value=await(await routingFetch(input,init)).json();return Response.json({...value,agentEnabled:true,systemAudio:true})}
 if(path==='/api/harness/start'){const value=JSON.parse(init.body);window.qaStarts.push(value.prompt);routingJob={id:'requested-action',chatId:value.chatId,state:'running',text:''};return Response.json({active:true,job:routingJob})}
 if(path==='/api/harness/cancel'){window.qaStops++;routingJob=null;return Response.json({active:false,job:null})}
 if(path==='/api/harness/status'){if(routingJob && window.qaProgress)routingJob={...routingJob,phase:'answering',updates:[{id:'progress-result',text:'Confirmed tool result available while the task is running.'}]};return Response.json({active:!!routingJob,configured:true,job:routingJob || {id:'old-capacity-error',state:'failed',text:'',error:'Selected model is at capacity'}})};
 return routingFetch(input,init);
};
