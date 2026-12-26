// Local weather service times must be displayed without converting time zones.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const file = path.join(__dirname, '../shell/src/ui/widgets/types/Forecast.js');
const forecast = vm.runInNewContext(fs.readFileSync(file, 'utf8').replace('.pragma library', '') +
    '\n;({hourLabel, days})');
for (let hour = 0; hour < 24; hour++) {
    const time = '2026-12-26T' + String(hour).padStart(2, '0') + ':00';
    assert.equal(forecast.hourLabel(time, 'en'), (hour % 12 || 12) + (hour < 12 ? 'AM' : 'PM'));
    for (const language of ['es', 'pt_BR']) assert.equal(forecast.hourLabel(time, language), hour + 'h');
}
const raw = Array.from({length: 7}, (_, index) => ({
    date: '2026-12-' + (25 + index), code: index, tempMin: index - 4, tempMax: index + 6
}));
raw[5].tempMin = -90;
raw[6].tempMax = 85;
const rows = data => forecast.days(data, 'Hoje', day => day, (code, daylight) => {
    assert.equal(daylight, true);
    return code;
});
assert.equal(rows([]).length, 0);
const days = rows(raw);
assert.deepEqual(Array.from(days, day => day.label), ['Hoje', 6, 0, 1, 2]);
for (const [i, day] of days.entries()) {
    assert.equal(day.kind, i);
    assert.equal(day.start, i / 14);
    assert.equal(day.extent, 10 / 14);
}
const [flat] = rows([{tempMin: 5, tempMax: 5, code: 3}]);
assert.equal(flat.start, 0);
assert.equal(flat.extent, 0);
console.log('Forecast hours, weekdays and temperature ranges passed');
