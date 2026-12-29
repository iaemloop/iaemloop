# batch007 / magic/ pipeline — 2026-11-13

## Completed batch 007 — primary MSFT/HD/CVX
Finished `magic/run_batch007.py` and `magic/finalize_batch007.py`:
- collected 6 primary SEC iXBRL filings (reused cached SEC IO; annual+quarter for MSFT, HD, CVX);
- reconciled real reported operating EBIT TTM: MSFT US$ 163.191B at 2026-09-30 (365-day fiscal), HD US$ 21.022B at 2026-08-02 (364-day fiscal);
- reviewed MSFT lease note Table 34 exactly: typed location + msft:FinanceLeaseMember dimensional facts, finance ROU already inside reported PPE, finance lease debt inside other liabilities; all replay residuals zero;
- tested HD company NOPAT/average debt-and-equity ROIC explicitly NOT Greenblatt; depreciation not added back to EBIT;
- CVX: no consolidated OperatingIncomeLoss, pretax-plus-interest fallbacks rejected; Hess acquisition and restricted-cash perimeter pending;
- ran 158 tests total, all OK; zero certified ROC/EY; complete EV zero; ranking release not authorized;
- source cutoff 2026-11-12; execution `run_batch007.py` required exit 0; legacy magic formula gate exit 2 (correctly blocked);
- complete universe retained at 529 rows; 529 exact token primary histories available.

## Status
- magic/STATUS.json: `IN_PROGRESS_BLOCKED_FOR_RANKING`, `release_authorized: false`.
- `magic/batch007_result.json`, `magic/verification_batch007.json`, `magic/batch007_reconciliation.csv`, `magic/manifest_batch007_sha256.json`, `magic/execution_batch007.json`, `magic/tests_batch007.log`, `magic/gate_batch007.log`.
- Everything under `magic/` only; no site, commit, push, SQL, orders or secret writes.

## Next safe action
Prioritize completing operating capital + complete EV for a small complete cohort (starting AAPL/COST/MSFT) using primary cash/accrual/lease/nested-liability evidence; only then broaden issuer by issuer. Do not release rankings from time elapsed or file count alone.
