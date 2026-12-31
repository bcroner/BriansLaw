const test = require('node:test');
const assert = require('node:assert');
const R = require('../site/rules.js');

test('court holidays 2027 fall on the right days', () => {
  const h = R.courtHolidays(2027);
  for (const d of ['2027-01-01', '2027-01-18', '2027-02-12', '2027-02-15', '2027-03-31', '2027-05-31',
    '2027-06-18', '2027-07-05', '2027-09-06', '2027-09-24', '2027-11-11', '2027-11-25', '2027-11-26',
    '2027-12-24', '2027-12-31']) assert.ok(h.includes(d), d);
  assert.strictEqual(h.length, 15);
});
test('handed papers: ten court days, day one is the next day', () => {
  // Mon 2027-04-05 -> ten weekdays later is Mon 2027-04-19, no holidays between
  assert.deepStrictEqual(R.evictionAnswer('2027-04-05', 'handed'), { fileBy: '2027-04-19', withHolidays: '2027-04-19' });
});
test('holidays move only the outer date, never the file-by date', () => {
  // Thu 2026-12-31: Jan 1 and Jan 18 are holidays; ten weekdays end Thu Jan 14
  assert.deepStrictEqual(R.evictionAnswer('2026-12-31', 'handed'), { fileBy: '2027-01-14', withHolidays: '2027-01-15' });
});
test('mailed papers add ten calendar days first', () => {
  // Mailed Mon 2027-04-05 -> Thu Apr 15 -> ten court days -> Thu Apr 29
  assert.strictEqual(R.evictionAnswer('2027-04-05', 'mailed').fileBy, '2027-04-29');
});
test('file-by date is never after the holiday date, on any day for three years', () => {
  for (let t = Date.UTC(2026, 0, 1); t < Date.UTC(2029, 0, 1); t += 86400000) {
    const s = new Date(t).toISOString().slice(0, 10);
    for (const m of ['handed', 'mailed']) { const r = R.evictionAnswer(s, m); assert.ok(r.fileBy <= r.withHolidays, s); }
  }
});
test('deposit: whole deposit kept', () => {
  assert.deepStrictEqual(R.deposit('2027-01-31', 3000, 0, 0),
    { accountingDue: '2027-02-21', owed: 3000, penaltyMax: 6000, most: 9000, fitsSmallClaims: true });
});
test('deposit: nothing owed means no penalty, and large claims exceed small claims', () => {
  assert.strictEqual(R.deposit('2027-01-31', 3000, 2500, 500).most, 0);
  assert.strictEqual(R.deposit('2027-01-31', 3000, 2500, 900).owed, 0);
  assert.strictEqual(R.deposit('2027-01-31', 5000, 0, 0).fitsSmallClaims, false);
});
test('rent cap', () => {
  assert.deepStrictEqual(R.rentCap(3000, 3400, '2027-02-01'), { max: 3261, percent: 13.33, over: true, overBy: 139 });
  assert.strictEqual(R.rentCap(3000, 3261, '2027-02-01').over, false);
  assert.throws(() => R.rentCap(3000, 3100, '2027-08-01'));
});
test('bad input is refused', () => {
  assert.throws(() => R.evictionAnswer('2027-02-30', 'handed'));
  assert.throws(() => R.evictionAnswer('', 'handed'));
  assert.throws(() => R.evictionAnswer('2027-02-03', 'fax'));
  assert.throws(() => R.deposit('2027-01-31', NaN, 0, 0));
  assert.throws(() => R.deposit('2027-01-31', 100, 200, 0));
});
