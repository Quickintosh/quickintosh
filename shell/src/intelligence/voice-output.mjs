// Keep WebRTC on its native media output. A running AudioContext does not prove
// that its remote MediaStream is audible; muting the native path can silence it.
export async function voiceOutput(element,level=100){
 let closed=false;
 const setLevel=value=>{if(closed)return;const number=Number(value);element.volume=Number.isFinite(number)?Math.max(0,Math.min(1,number/100)):1};
 setLevel(level);
 return {setLevel,close(){closed=true}};
}
