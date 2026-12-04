// Filter the authenticated website catalog before resolving pinned upstream routes.
export function accountModels(value,plan){
 if(!Array.isArray(value?.models)||!Array.isArray(value.categories))throw Error('Invalid account catalog');
 const paid=['plus','pro','team','business','enterprise','edu'].includes(plan),pro=plan==='pro';
 const allowed=new Set(value.categories.filter(c=>!c.disabled&&!c.locked&&(c.subscription_level==='free'||paid&&c.subscription_level==='plus'||pro&&c.subscription_level==='pro')).flatMap(c=>c.supported_models || [c.default_model]));
 const models=value.models.filter(m=>allowed.has(m.slug));if(!models.length)throw Error('No supported account models');
 const reasoning=models.filter(m=>/-thinking$/.test(m.slug));
 const capabilities={solAvailable:paid&&reasoning.length>0,proAvailable:pro&&models.some(m=>/-pro$/.test(m.slug)),extraHighAvailable:paid&&reasoning.length>0&&reasoning.every(m=>(m.thinking_efforts || []).some(e=>['heavy','xhigh','extra_high'].includes(e.thinking_effort)))};
 return {capabilities,allows(route){if(!route.modelFamily)return !capabilities.solAvailable;const family=route.modelFamily.replaceAll('.','-'),kind=route.requiresPro?'pro':route.adapterEffort==='low'?'instant':'thinking';return allowed.has('gpt-'+family+'-'+kind)}};
}
