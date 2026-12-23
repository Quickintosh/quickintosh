// Website-only citation controls must not become visible glyphs or broken links.
export function cleanAnswer(value){
 return String(value || '').slice(0,32000)
  .replace(/\uE200(?:cite|navlist|entity|image_group|video|finance|weather|sports|calculator)[\s\S]*?(?:\uE201|$)/g,'')
  .replace(/\uE200url\uE202([^\uE201]*)(?:\uE201|$)/g,(_,url)=>' '+url+' ')
  .replace(/\uE200[^\uE201\n]*(?:\uE201|$)/g,'')
  .replace(/[\uE200-\uE20F]/g,'').replace(/[ \t]+\n/g,'\n');
}
export function answerRuns(value){
 const text=cleanAnswer(value),runs=[];
 const pattern=/\*\*([^*]+)\*\*|`([^`]+)`|\[([^\]\n]+)\]\((https?:\/\/[^\s)]+)\)|(https?:\/\/[^\s<>]+)/g;
 let cursor=0;
 for(const match of text.matchAll(pattern)){
  if(match.index>cursor)runs.push({kind:'text',text:text.slice(cursor,match.index)});
  if(match[1])runs.push({kind:'strong',text:match[1]});
  else if(match[2])runs.push({kind:'code',text:match[2]});
  else{let url=match[4] || match[5],suffix='';if(!match[4]){const tail=url.match(/[.,;!?]+$/)?.[0] || '';suffix=tail;url=url.slice(0,url.length-tail.length)}runs.push({kind:'link',text:match[3] || url,url});if(suffix)runs.push({kind:'text',text:suffix})}
  cursor=match.index+match[0].length;
 }
 if(cursor<text.length)runs.push({kind:'text',text:text.slice(cursor)});
 return runs;
}
export function renderAnswerInto(node,value,openLink){
 const fragment=node.ownerDocument.createDocumentFragment();
 for(const run of answerRuns(value)){
  if(run.kind==='text'){fragment.append(node.ownerDocument.createTextNode(run.text));continue}
  const item=node.ownerDocument.createElement(run.kind==='link'?'a':run.kind);
  item.textContent=run.text;
  if(run.kind==='link'){item.href=run.url;item.rel='noopener noreferrer';item.onclick=event=>{event.preventDefault();openLink?.(run.url)}}
  fragment.append(item);
 }
 node.replaceChildren(fragment);
}
