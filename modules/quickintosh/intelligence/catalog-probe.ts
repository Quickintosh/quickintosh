// Same capability detector and model routes as the pinned upstream runtime.
// Account cookies enter only through stdin, never argv or diagnostic output.
const root=process.env.QUICKINTOSH_WEB_SOURCE!;
const {chromium}=await import(root+'/node_modules/playwright-core/index.mjs');
const {assertAuthenticatedChatGptPage,detectChatGptAccountCapabilities}=await import(root+'/src/chatgpt-session.ts');
const {CHATGPT_COMPOSER_SELECTOR}=await import(root+'/src/chatgpt-ui/composer.ts');
const {availableChatGptWebModelRoutes,chatGptWebRouteEfforts,resolveChatGptWebContextLimits}=await import(root+'/src/chatgpt-web-models.ts');
const input=await Bun.stdin.text();if(input.length>200000)throw Error('Invalid account state');const account=JSON.parse(input);
let browser;try{
 browser=await chromium.launch({executablePath:process.env.QUICKINTOSH_AGENT_CHROMIUM,headless:true,args:['--no-first-run','--no-default-browser-check']});
 const context=await browser.newContext({storageState:{cookies:account.cookies,origins:[]}}),page=await context.newPage();
 const response=await page.goto('https://chatgpt.com/',{waitUntil:'domcontentloaded',timeout:45000});
 if(response?.status()===403)throw Error('catalog_access_denied');
 if(response && response.status()>=500)throw Error('catalog_service_unavailable');
 await page.locator(CHATGPT_COMPOSER_SELECTOR).filter({visible:true}).first().waitFor({state:'visible',timeout:30000});await assertAuthenticatedChatGptPage(page);
 const capabilities=await detectChatGptAccountCapabilities(page,{selectorTimeoutMs:30000,signal:AbortSignal.timeout(60000)});
 const config={...capabilities,browserInteractionMode:'automatic',experimentalBiggerContext:false};
 const models=availableChatGptWebModelRoutes(config).map(route=>({id:route.slug,name:route.displayName,description:route.description,efforts:chatGptWebRouteEfforts(route,config),defaultEffort:route.codexEffort,...resolveChatGptWebContextLimits(route.backendModel,route.adapterEffort,config,route.modelFamily)}));
 console.log(JSON.stringify({version:'6.2.1',capabilities,models}));
}catch(error){const code=['catalog_access_denied','catalog_service_unavailable'].includes(error?.message)?error.message:'model_discovery_failed';console.log(JSON.stringify({error:code}));process.exitCode=1}finally{await browser?.close()}
