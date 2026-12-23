const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const shell = path.join(__dirname, '../shell/src');
const ctx = {};
vm.runInNewContext(fs.readFileSync(path.join(shell, 'ui/topbar/statusarea/battery/BatteryStatus.js'), 'utf8').replace('.pragma library', ''), ctx);
const device = {isLaptopBattery:true, isPresent:true};
for (const d of [null, {}, {...device, isPresent:false}]) {
    assert.equal(ctx.read(d, false, false).present, false);
    assert.equal(ctx.read(d, false, false).label, '—');
}
for (const value of [undefined, NaN, -1, 3, null]) {
    assert.equal(ctx.read({...device, percentage:value}, false, false).percent, null);
}
for (const state of [0,1,2,3,4,5,6]) {
    for (const onBattery of [true,false]) {
        for (const saver of [true,false]) {
            for (let i=0;i<=100;i++) {
                const result = ctx.read({...device, state, percentage:i/100}, onBattery, saver);
                assert.equal(result.percent, i);
                assert.equal(result.charging, state === 1 && !onBattery);
                assert.equal(result.icon.includes('charging'), result.charging);
                assert.equal(result.tint, result.charging ? '' : i<=10 ? '#ff453a' : saver || i<=20 ? '#ffcc00' : '');
                assert.ok(fs.existsSync(path.join(shell, 'assets/icons/battery', result.icon)));
            }
        }
    }
}
console.log('PASS battery state, AC, saver, level, missing hardware and PNG coverage');
