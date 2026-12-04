// Shared, bounded MCP elicitation contract. Remote labels are always plain text.
export function formFields(schema){
 if(schema?.type!=='object' || !schema.properties || Object.keys(schema.properties).length>32)throw Error('Unsupported approval form');
 return Object.entries(schema.properties).map(([key,s])=>{
  if(!['string','number','integer','boolean','array'].includes(s.type))throw Error('Unsupported approval field');
  const source=s.type==='array'?s.items:s,options=source?.enum?.map((value,i)=>({value:String(value),label:String(source.enumNames?.[i] || value)})) || source?.oneOf?.map(item=>({value:String(item.const),label:String(item.title || item.const)}));
  if(s.type==='array' && !options)throw Error('Unsupported list field');if(options?.length>100)throw Error('Too many approval choices');
  return {key,type:s.type,label:String(s.title || key).slice(0,160),required:schema.required?.includes(key) || false,options,min:s.minimum,max:s.maximum,minLength:Math.max(0,s.minLength || 0),maxLength:Math.min(4000,s.maxLength || 4000),minItems:s.minItems || 0,maxItems:Math.min(100,s.maxItems || 100),value:s.default};
 });
}
export function validateForm(schema,content){
 const result=Object.create(null);for(const f of formFields(schema)){
  const value=content?.[f.key];if(value===undefined || value===null || value===''){if(f.required)throw Error('Complete the required approval fields');continue}
  if(f.type==='boolean'){if(typeof value!=='boolean')throw Error('Invalid approval checkbox')}
  else if(f.type==='number'||f.type==='integer'){if(typeof value!=='number'||!Number.isFinite(value)||f.type==='integer'&&!Number.isInteger(value)||f.min!=null&&value<f.min||f.max!=null&&value>f.max)throw Error('Invalid approval number')}
  else if(f.type==='array'){if(!Array.isArray(value)||value.length<f.minItems||value.length>f.maxItems||value.some(v=>!f.options.some(o=>o.value===v)))throw Error('Invalid approval choices')}
  else if(typeof value!=='string'||value.length<f.minLength||value.length>f.maxLength||f.options&&!f.options.some(o=>o.value===value))throw Error('Invalid approval text');
  result[f.key]=value;
 }return result;
}
