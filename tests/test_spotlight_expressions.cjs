// Compare the public calculator responses with the snapshot captured at 8192bdc4.
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const shell = process.env.QUICKINTOSH_TEST_SOURCE || path.join(__dirname, '../shell/src');
const file = path.join(shell, 'ui/topbar/statusarea/spotlight/SpotlightCalc.js');
const source = fs.readFileSync(file, 'utf8').replace(/^\.pragma library/m, '');
const calculate = vm.runInNewContext(source + '\nevaluate');

const queries = [
    '', ' ', '.', '..', '0.1.2', '3e', '2e+', '3e-2', '4.2E+3', '2pi', 'PI', '2(3+4)',
    '3!!', '171!', '(-1)!', '1.5!', '-2^2', '2^-3^2', '1/2(3+4)', '3÷0', '2×4', '0/0',
    '1+', '1)', '()', '((2)', '1,5', '@', 'a@', 'x', 'constructor', 'constructor(0)',
    '__proto__', 'sqrt', 'sin()', 'ln(0)', '1e999', 'sqrt(-1)', '(-1)^0.5', 'tau', 'phi',
    'log2(0)', '2\n', '1.25%', '1e-12', '1e17', '5e-11', 'abc(5)', '2!3', '2^3^2'
];
const names = 'sqrt cbrt abs sin cos tan asin acos atan sinh cosh tanh ln log log2 exp floor ceil round sign min max pow atan2 hypot';
for (const name of names.split(' ')) {
    for (const args of ['0', '1,3,4', '-0.8', '2pi', '2^3,4', '5,', '('])
        queries.push(name + '(' + args + ')');
}
const inputs = ['0', '1', '-3', '+.2', '5!', '2%', '(-3)', '2^3', 'pi', 'sin(.4)', '1e3', '(6+7)'];
for (const a of inputs) {
    for (const b of inputs) {
        for (const op of ['+', '-', '/', '*', '^', '', '×', '÷']) {
            for (const suffix of ['', '!', '^2', ' + .5']) queries.push(a + op + b + suffix);
        }
    }
}

const rows = queries.map(query => [query, calculate(query)]);
const hash = crypto.createHash('sha256').update(JSON.stringify(rows) + '\n').digest('hex');
assert.equal(hash, 'e5be61f603624260cd7c5c4c88f8d7c8a419b4ee5d8ae09457d087724d0e2e12');
console.log(rows.length, 'Spotlight expressions matched');
