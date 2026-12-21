// Strategy 6 study: read NSE's per-deal preferential-issue XBRL files in your own browser.
//
// Run in a Chrome tab open on https://nsearchives.nseindia.in/ (any XBRL file from the PREF list).
// 1. Set IDS to the list of "<number>_<timestamp>" parts of PREF_ISSUE_IP_<id>_WEB.xml from the PREF list.
// 2. Paste this file into the console. It reads one file at a time, about one a second.
// 3. When window.__s6.finished is true, run s6Lines(0, 1000).join('\n') and save the text as xbrl_rows.txt
//    for s6_deal_details.py.
//
// Fields per line: id | symbol | isin | board date | allottee category (P, N or B) |
//   instrument (S shares, W warrants, B both, O other) | lowest issue price | amount Rs cr (sum of
//   number x price) | allottees | institution (1/0) | share of company allottees | marquee (1/0) |
//   share swap (1/0) | lowest upfront %
const IDS = window.IDS || [];
const WANT = ['NSESymbol', 'ISIN', 'DateOfBoardResolutionApprovingTheIssueOfSpecifiedSecurities',
  'CategoryOfAllottee', 'ConsiderationBy', 'SecurityType', 'NumberOfSecurities', 'MinimumIssuePricePerUnit',
  'TermsOfPaymentInPercentage', 'NameOfAllottees'];
const FUND = /\b(fund|funds|trust|trustee|trustees|insurance|assurance|bank|pcc|sicav|icav|vcc|mauritius|singapore|cayman|llc|lp|aif|mutual|pte|scheme)\b/i;
const CORP = /\b(ltd|limited|pvt|private|llp|huf)\b/i;
const MARQUEE = /kacholia|mukul.*agrawal|vijay.*kedia|kedia securities|madhusudan.*kela|singularity|abakkus|sunil singhania|ashish dhawan|dolly khanna|rajiv khanna|nemish.*shah|porinju|equity intelligence|ramesh damani|anil kumar goel|sanjay dangi|vikas khemani|carnelian|nalanda|plutus wealth|enam|radhakishan damani|nikhil kamath|motilal oswal|nippon|sbi mutual|sbi optimal|hdfc mutual|icici prudential|kotak mahindra|aditya birla sun life|goldman|morgan stanley|societe generale|bnp paribas|citigroup|nomura|tata mutual|quant mutual|bandhan|invesco|whiteoak|360 one|alchemy|government pension|abu dhabi|norges/i;

window.__s6 = window.__s6 || { done: 0, err: 0, rows: {} };
(async () => {
  for (const id of IDS) {
    if (window.__s6.rows[id]) continue;
    try {
      const t = await (await fetch('/corporate/xbrl/PREF_ISSUE_IP_' + id + '_WEB.xml')).text();
      const doc = new DOMParser().parseFromString(t, 'application/xml');
      const out = {};
      for (const el of doc.getElementsByTagName('*')) {
        if (WANT.includes(el.localName) && el.children.length === 0) {
          (out[el.localName] = out[el.localName] || []).push(el.textContent.trim());
        }
      }
      window.__s6.rows[id] = out;
      window.__s6.done++;
    } catch (e) {
      window.__s6.err++;
      window.__s6.rows[id] = { error: String(e).slice(0, 80) };
    }
    await new Promise(res => setTimeout(res, 350));
  }
  window.__s6.finished = true;
})();

window.s6Lines = (a, b) => Object.entries(window.__s6.rows).slice(a, b).map(([id, r]) => {
  const g = k => r[k] || [];
  const cat = (g('CategoryOfAllottee')[0] || '').toLowerCase().replace(/-/g, ' ');
  const hasNon = cat.includes('non promoter');
  const hasPro = cat.replace('non promoter', '').includes('promoter');
  const types = g('SecurityType').map(s => s.toLowerCase());
  const w = types.some(s => s.includes('warrant'));
  const s = types.some(s => s.includes('equity') || s.includes('share'));
  const prices = g('MinimumIssuePricePerUnit').map(Number).filter(x => x > 0);
  const nums = g('NumberOfSecurities').map(Number);
  const amount = nums.reduce((acc, n, i) => acc + (n > 0 && prices[i] ? n * prices[i] : 0), 0) / 1e7;
  const names = g('NameOfAllottees');
  const up = g('TermsOfPaymentInPercentage').map(Number).filter(x => !isNaN(x));
  return [id, g('NSESymbol')[0] || '', g('ISIN')[0] || '',
    g('DateOfBoardResolutionApprovingTheIssueOfSpecifiedSecurities')[0] || '',
    hasNon && hasPro ? 'B' : hasNon ? 'N' : hasPro ? 'P' : '',
    w && s ? 'B' : w ? 'W' : s ? 'S' : 'O',
    prices.length ? Math.min(...prices) : '', amount ? amount.toFixed(2) : '', names.length,
    names.some(n => FUND.test(n)) ? 1 : 0,
    names.length ? (names.filter(n => CORP.test(n) && !FUND.test(n)).length / names.length).toFixed(2) : '',
    names.some(n => MARQUEE.test(n)) ? 1 : 0,
    (g('ConsiderationBy')[0] || '').toLowerCase().includes('cash') ? 0 : 1,
    up.length ? Math.min(...up) : ''].join('|');
});
