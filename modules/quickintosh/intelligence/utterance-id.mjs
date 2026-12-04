// Transcription fragments share an identity; the next utterance never inherits
// the previous conversation parent ID merely because the speaker is unchanged.
export function utteranceIdentity({id,text,now=Date.now()},previous,createId){
 const continuation=previous && now-previous.at<5000 && String(text).startsWith(previous.text);
 return {id:id || (continuation?previous.id:createId()),text:String(text),at:now};
}
