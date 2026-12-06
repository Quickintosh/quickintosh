const fs=require('fs'),vm=require('vm'),assert=require('assert');
const context=vm.createContext({});vm.runInContext(fs.readFileSync('modules/quickintosh/island-shelf/ActivityPriority.js','utf8').replace('.pragma library',''),context);
const choose=context.choose,ticker={id:'stock-ticker'},sales={id:'sales-ticker'},job={id:'job-build'},alert={id:'stock-alert-123'},sale={id:'sale-event-123'};
assert.strictEqual(choose([]),null);assert.strictEqual(choose(null),null);
assert.strictEqual(choose([ticker]),ticker);assert.strictEqual(choose([ticker,job]),job);
assert.strictEqual(choose([ticker,job,alert]),alert);assert.strictEqual(choose([sales,job,sale]),sale);
assert.strictEqual(choose([ticker,sales]),ticker);assert.strictEqual(choose([job,{id:'another-job'}]),job);
console.log('Transient alerts, persistent summaries and existing activity order passed');
