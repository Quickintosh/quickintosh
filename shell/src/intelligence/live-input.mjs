// Website message snapshots also carry live speech. Never dispatch old history.
export function liveUserMessage(event,connectedAt,current){
 const payload=event?.payload || event,message=payload?.delta?.v?.message;
 if((message?.author?.role || current?.role)!=='user')return false;
 const created=Number(message?.create_time ?? current?.createdAt);if(!Number.isFinite(created))return false;
 const milliseconds=created>1e12?created:created*1000;
 return milliseconds>=connectedAt && milliseconds<=Date.now()+30000;
}
