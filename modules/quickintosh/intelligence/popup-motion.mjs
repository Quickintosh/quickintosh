// Retarget the actual layer height without restarting a timer for each token.
// No idle frame loop; the compositor's glass and input bounds follow each frame.
export function popupHeightMotion({apply,requestFrame=requestAnimationFrame,cancelFrame=cancelAnimationFrame,reduced=()=>false,initial=52}){
 let height=initial,target=initial,frame=0,last=0;
 function step(time){frame=0;const dt=last?Math.min(32,Math.max(1,time-last)):16;last=time;height+=(target-height)*(1-Math.exp(-dt/42));if(Math.abs(target-height)<.5)height=target;apply(Math.round(height));if(height!==target)frame=requestFrame(step);else last=0}
 return {set(value){target=Math.max(52,Math.min(600,value));if(reduced()){if(frame)cancelFrame(frame);frame=0;last=0;height=target;apply(height)}else if(!frame && height!==target)frame=requestFrame(step)},cancel(){if(frame)cancelFrame(frame);frame=0;last=0}};
}
