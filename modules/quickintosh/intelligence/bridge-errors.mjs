// Inspect structured bridge errors only; assistant/tool text is never authority.
export function bridgeFailure(error){
 const text=String(error?.message || '');
 if(/waiting for plugin permission/i.test(text))return 'ChatGPT is waiting for your plugin permission. Open the Quickintosh plugin in ChatGPT and review its Permissions before retrying.';
 if(/composer is unavailable|model controls are unavailable/i.test(text))return 'The ChatGPT browser could not load its conversation editor. Voice remains available; try the action again.';
 if(/could not be selected and verified/i.test(text))return 'The ChatGPT browser could not verify the selected model. No command was executed.';
 if(/browser security check/i.test(text))return 'ChatGPT requires verification in the project browser. Voice remains available.';
 if(/connector.*(?:not found|unavailable|missing)|(?:not found|missing).*connector/i.test(text))return 'The ChatGPT project connector is unavailable. Check the connector in Settings.';
 return null;
}
export function bridgeErrorObserver(report){
 let buffer='';const decoder=new TextDecoder();
 function line(value){try{const event=JSON.parse(value.replace(/^data:\s*/,''));const error=event.type==='error'?event.error || event:event.type?.startsWith('response.')?event.response?.error:event.error;if(error?.message){const message=bridgeFailure(error);if(message)report(message)}}catch{}}
 return {push(chunk){buffer+=decoder.decode(chunk,{stream:true});let end;while((end=buffer.indexOf('\n'))>=0){line(buffer.slice(0,end));buffer=buffer.slice(end+1)}if(buffer.length>131072)buffer=''},finish(){buffer+=decoder.decode();if(buffer)line(buffer);buffer=''}};
}
