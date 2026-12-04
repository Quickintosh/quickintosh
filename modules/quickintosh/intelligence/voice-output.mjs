// Never block startup on browser autoplay activation. Native audio is the safe
// fallback; amplification attaches only after an actual remote stream exists.
export async function voiceOutput(element,level=150){
 let context,source,gain,limiter,closed=false;let volume=level;
 const setLevel=value=>{volume=Math.max(0,Math.min(200,Number(value)||0));element.volume=context?.state==='running' && gain?0:Math.min(1,volume/100);if(gain)gain.gain.value=volume/100};
 async function attach(){if(closed || !element.srcObject || context)return;try{context=new AudioContext();source=context.createMediaStreamSource(element.srcObject);gain=context.createGain();limiter=context.createDynamicsCompressor();limiter.threshold.value=-6;limiter.knee.value=6;limiter.ratio.value=12;limiter.attack.value=.003;limiter.release.value=.15;source.connect(gain).connect(limiter).connect(context.destination);setLevel(volume);await context.resume();if(!closed && context.state==='running')element.volume=0}catch{element.volume=Math.min(1,volume/100)}}
 setLevel(level);element.addEventListener('loadedmetadata',attach);void attach();
 return {setLevel,close(){closed=true;element.removeEventListener('loadedmetadata',attach);source?.disconnect();gain?.disconnect();limiter?.disconnect();if(context)void context.close()}};
}
