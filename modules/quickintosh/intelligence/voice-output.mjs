// Voice-only gain with peak limiting. No analyser or idle polling.
export async function voiceOutput(element,level=150){
 element.volume=1;const context=new AudioContext(),source=context.createMediaElementSource(element),gain=context.createGain(),limiter=context.createDynamicsCompressor();
 limiter.threshold.value=-6;limiter.knee.value=6;limiter.ratio.value=12;limiter.attack.value=.003;limiter.release.value=.15;
 source.connect(gain).connect(limiter).connect(context.destination);
 const setLevel=value=>{gain.gain.value=Math.max(0,Math.min(2,Number(value)/100 || 0))};setLevel(level);await context.resume();
 return {setLevel,close(){source.disconnect();gain.disconnect();limiter.disconnect();void context.close()}};
}
