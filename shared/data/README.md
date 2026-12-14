# Shared Synthetic Data & Golden Sets

All records in `shared/data/` are **100% synthetic** and contain no real customer PII or PHI.

## Directories
- `synthetic/claims/` — Synthetic Northwind Mutual auto & property claim packets (FNOL, repair estimates, police reports, edge cases).
- `synthetic/policies/` — Policy documents for downstream retrieval projects.
- `synthetic/returns/` — Retail/returns datasets for downstream projects.
- `synthetic/freight-operations/` — Logistics/freight datasets for downstream projects.
- `golden-sets/` — Labeled ground-truth datasets (`northwind-claims-golden.json`) used by `eval/evaluate.py` to verify field-level accuracy and uncertain-case routing recall.
