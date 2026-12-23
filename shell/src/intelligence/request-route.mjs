// Only plainly conversational requests bypass the tool-capable model.
// An unknown verb, missing keyword or conversational preface must never strand
// a user request in a voice session that has no application tools.
export function requestRoute(text,{enabled=false}={}){
 if(!enabled)return 'conversation';
 const value=String(text).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().trim().replace(/[?!.,]+$/,'');
 if(!value)return 'conversation';
 const social=/^(?:(?:oi|ola|hello|hi|hey|hola|eai|e ai|bom dia|boa tarde|boa noite|good morning|good evening|buenos dias)(?:[,! ]+(?:tudo bem|blz|beleza|que tal|how are you))?|how are you|tudo bem|obrigad[oa]|thanks|thank you|gracias)$/;
 if(social.test(value))return 'conversation';
 // Explanations are not consent to operate on the computer. Open requests,
 // follow-ups and all unrecognized intents go to the capable agent instead.
 if(/^(?:como (?:eu|posso|faco|se|funciona)|how (?:do|can|does|to)|como puedo|explique\b|explique-me\b|explain\b|me explica\b|nao\b|do not\b|don't\b)/.test(value))return 'conversation';
 if(/^(?:que dia e hoje|qual a capital d[ao] .+|conte uma piada)$/.test(value))return 'conversation';
 return 'task';
}
