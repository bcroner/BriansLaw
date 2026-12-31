// BriansLaw rules engine. California rules, each tied to docs/SOURCES.md.
// Runs in the browser (window.Rules) and in Node (require). No network, no storage.
(function (root) {
  'use strict';
  const DAY = 86400000;

  // Dates are handled as UTC midnights so daylight saving can never shift a deadline.
  function parse(s) {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s || '');
    if (!m) throw new Error('Enter a date.');
    const d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3]));
    if (d.getUTCMonth() !== +m[2] - 1 || d.getUTCDate() !== +m[3]) throw new Error('That date does not exist.');
    return d;
  }
  const iso = d => d.toISOString().slice(0, 10);
  const addDays = (d, n) => new Date(d.getTime() + n * DAY);
  const isWeekend = d => d.getUTCDay() === 0 || d.getUTCDay() === 6;

  function nth(y, month, weekday, n) { // n-th weekday of a month; n = -1 means last
    if (n > 0) {
      const first = new Date(Date.UTC(y, month, 1));
      return addDays(first, (weekday - first.getUTCDay() + 7) % 7 + 7 * (n - 1));
    }
    const last = new Date(Date.UTC(y, month + 1, 0));
    return addDays(last, -((last.getUTCDay() - weekday + 7) % 7));
  }
  function observed(y, month, day) { // Saturday -> Friday before, Sunday -> Monday after
    const d = new Date(Date.UTC(y, month, day));
    return d.getUTCDay() === 6 ? addDays(d, -1) : d.getUTCDay() === 0 ? addDays(d, 1) : d;
  }
  function courtHolidays(y) {
    const thanksgiving = nth(y, 10, 4, 4);
    return [
      observed(y, 0, 1), nth(y, 0, 1, 3), observed(y, 1, 12), nth(y, 1, 1, 3), observed(y, 2, 31),
      nth(y, 4, 1, -1), observed(y, 5, 19), observed(y, 6, 4), nth(y, 8, 1, 1), nth(y, 8, 5, 4),
      observed(y, 10, 11), thanksgiving, addDays(thanksgiving, 1), observed(y, 11, 25),
      observed(y + 1, 0, 1) // New Year's Day can be observed on December 31
    ].map(iso);
  }
  function isHoliday(d) { return courtHolidays(d.getUTCFullYear()).includes(iso(d)); }

  function addCourtDays(start, n, skipHolidays) {
    let d = start;
    while (n > 0) { d = addDays(d, 1); if (!isWeekend(d) && !(skipHolidays && isHoliday(d))) n--; }
    return d;
  }

  // Eviction Answer: 10 court days if handed over; 10 calendar days first if left or posted and mailed.
  // fileBy ignores holidays on purpose: a mistake in a holiday list then makes the date early, never late.
  function evictionAnswer(dateServedOrMailed, method) {
    if (method !== 'handed' && method !== 'mailed') throw new Error('Choose how you got the papers.');
    let start = parse(dateServedOrMailed);
    if (method === 'mailed') start = addDays(start, 10);
    return { fileBy: iso(addCourtDays(start, 10, false)), withHolidays: iso(addCourtDays(start, 10, true)) };
  }

  const SMALL_CLAIMS_LIMIT = 12500;
  function money(x, label) {
    if (typeof x !== 'number' || !isFinite(x) || x < 0) throw new Error('Enter ' + label + ' as a number, zero or more.');
    return Math.round(x * 100) / 100;
  }
  function deposit(moveOut, depositPaid, returned, fairDeductions) {
    const paid = money(depositPaid, 'the deposit'), back = money(returned, 'the amount returned');
    const fair = money(fairDeductions, 'fair deductions');
    if (back > paid) throw new Error('The amount returned is more than the deposit.');
    const owed = Math.max(0, Math.round((paid - back - fair) * 100) / 100);
    const penaltyMax = owed > 0 ? paid * 2 : 0;
    return {
      accountingDue: iso(addDays(parse(moveOut), 21)),
      owed, penaltyMax, most: owed + penaltyMax,
      fitsSmallClaims: owed + penaltyMax <= SMALL_CLAIMS_LIMIT
    };
  }

  // Attorney General table, increases taking effect 2026-08-01 to 2027-07-31.
  const CAP = { from: '2026-08-01', to: '2027-07-31', orangeCounty: 8.7 };
  function rentCap(oldRent, newRent, effective) {
    const a = money(oldRent, 'the old rent'), b = money(newRent, 'the new rent');
    if (a === 0) throw new Error('The old rent must be more than zero.');
    const e = iso(parse(effective));
    if (e < CAP.from || e > CAP.to) throw new Error('This tool only knows the cap for increases taking effect August 1, 2026 to July 31, 2027. Look up others at oag.ca.gov/rentcaps.');
    const max = Math.floor(a * (100 + CAP.orangeCounty) + 1e-6) / 100;
    return { max, percent: Math.round((b / a - 1) * 10000) / 100, over: b > max, overBy: Math.max(0, Math.round((b - max) * 100) / 100) };
  }

  const api = { evictionAnswer, deposit, rentCap, courtHolidays, SMALL_CLAIMS_LIMIT, CAP };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.Rules = api;
})(typeof self !== 'undefined' ? self : this);
