.pragma library
// Continuity requires fresh samples; lock, sleep gaps and sensor loss break it.
function step(previous,readings,now,enabled) {
 const state={},events=[];
 if(!enabled || !Number.isFinite(now))return {state:state,events:events};
 const thresholds={cpu:90,memory:90,gpu:90,disk:95,temperature:90};
 for(const key of Object.keys(thresholds)){
  const value=readings[key],limit=thresholds[key],old=previous[key];
  if(!Number.isFinite(value))continue;
  let item=old && now>=old.last && now-old.last<=6000 ? Object.assign({},old):{since:now,last:now,notified:false};
  item.last=now;
  if(value<limit-5){item.since=now;item.notified=false;item.above=false}
  else if(value>=limit){
   if(!item.above){item.since=now;item.above=true}
   if(!item.notified && now-item.since>=120000){item.notified=true;events.push({key:key,value:value,threshold:limit})}
  }else if(!item.notified){item.since=now;item.above=false}
  state[key]=item;
 }
 return {state:state,events:events};
}
