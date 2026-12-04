// Prevent our own typed messages and speech instructions from being routed as
// fresh microphone input when the website echoes them in conversation events.
export function relayEchoes({now=Date.now,limit=24,ttl=120000}={}){
 let items=[];
 return {add(text){items=items.filter(item=>now()-item.at<ttl);items.push({text:String(text).trim(),at:now()});items=items.slice(-limit)},has(text,origin){if(origin==='quickintosh')return true;const value=String(text).trim();items=items.filter(item=>now()-item.at<ttl);return items.some(item=>item.text===value)}};
}
