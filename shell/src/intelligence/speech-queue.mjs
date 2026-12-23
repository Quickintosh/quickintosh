// Serialize complete utterances, not merely the requests that start them.
// No idle timer: a bounded watchdog exists only for a pending utterance.
export function speechQueue({send,timeout=90000,onTimeout=()=>{}}){
 let tail=Promise.resolve(),current=null,generation=0;
 function finish(){if(!current)return;clearTimeout(current.timer);const done=current.resolve;current=null;done()}
 return {enqueue(text,approval=false){const version=generation;const pending=tail.catch(()=>{}).then(async()=>{if(version!==generation)return;await new Promise((resolve,reject)=>{const utterance=current={resolve,started:false};current.timer=setTimeout(()=>{finish();onTimeout()},timeout);Promise.resolve().then(()=>send(text,approval)).then(sent=>{if(sent===false && current===utterance)finish()},error=>{if(current===utterance)finish();reject(error)})})});tail=pending;return pending},state(value){if(!current)return;if(value==='speaking')current.started=true;else if(current.started && ['idle','listening','listening_intently'].includes(value)){finish();return true}},cancel(){generation++;finish();tail=Promise.resolve()}};
}
