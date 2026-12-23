// Bounded reducer for the web voice protocol's message snapshots and patches.
export function captionDelta(previous={},event={}){
 const payload=event.payload || event;
 if(event.type!=='chat_message_delta' && payload.type!=='chat_message_delta')return previous;
 const delta=payload.delta || {},message=delta.v?.message;
 if(message){
  const parts=Array.isArray(message.content?.parts)?message.content.parts:[];
  let role=message.author?.role;
  if(!['user','assistant'].includes(role)){const part=parts.find(p=>p?.content_type==='audio_transcription');role=part?.direction==='in'?'user':part?.direction==='out'?'assistant':''}
  if(!role)return previous;
  return {role,id:String(message.id || ''),createdAt:message.create_time,text:parts.map(p=>typeof p==='string'?p:p?.text || p?.transcript || p?.content || '').filter(p=>typeof p==='string').join('\n').slice(0,32000)};
 }
 if(!Array.isArray(delta.v)||!previous.role)return previous;
 let text=previous.text || '';
 for(const patch of delta.v){if(/^\/message\/content\/parts\/\d+(?:\/text)?$/.test(patch.p || '')&&typeof patch.v==='string'){if(patch.o==='append')text+=patch.v;else if(patch.o==='replace')text=patch.v}}
 return {...previous,text:text.slice(0,32000)};
}
