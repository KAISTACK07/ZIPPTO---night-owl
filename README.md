# Zippto Night Owl — analytical foundation

This repository develops a reproducible analytical foundation for Zippto's 00:00–04:00 IST quick-commerce operation and randomized free-delivery experiment. The source dataset guide and original business questions are preserved at `data/README.md` and `data/questions.md`; original input files remain unchanged and are excluded from Git.

## Run

Install dependencies with `python -m pip install -r requirements.txt`, then run `python run_pipeline.py`. Run validation with `python -m pytest -q`. Inputs are expected under `data/`. Generated artifacts are written to `outputs/`; the mandatory answer report is `reports/business_answers.md`.

## Definitions

Night is 00:00 inclusive through 04:00 exclusive in Asia/Kolkata. Launch is 2026-09-28 00:00 IST. Revenue is `0.22 * (GMV - discount) + delivery_fee`. Contribution is revenue minus hour-specific rider cost, packaging, and fixed night-store cost. Refund events remain separately keyed and are used in refund-adjusted GMV and refund rates; the supplied contribution formula is kept separate from refund-adjusted GMV.

Cleaning normalizes source timestamps and city aliases before event deduplication. Duplicate event IDs must agree on canonical transaction attributes or the pipeline raises. Experiment inference uses assigned customers as the unit and includes zero-order customers.

## Structure

`src/` contains cleaning, finance, experiment, retention, metrics, database, and validation modules. `sql/` contains reproducible SQLite views and question queries. `tests/` contains unit and dataset regression checks. `docs/` records definitions, quality decisions, AI use, and handoff. `outputs/` contains generated, ignored local artifacts.

## Status and limitations

Cleaning reconciliation and integration regression tests are implemented. The pipeline also creates SQLite tables, experiment summaries, and financial aggregates. This foundation is still under active development; inspect `docs/handoff.md` for completed validation and remaining analysis. No dashboard, trained model, SHAP layer, or GenAI assistant is included.
