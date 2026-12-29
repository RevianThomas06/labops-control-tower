# <picture><source media="(prefers-color-scheme: dark)" srcset="docs/logo-on-dark.svg"><img src="docs/logo-on-light.svg" alt="" width="34" height="34" align="absmiddle"></picture> LabOps Control Tower

<!-- release -->
**Prioritize late sample reports.** Filter overdue reports and billing discrepancies by sample. The queue orders late work by age and respects the selected report date.

[Read the full project overview](docs/project-overview.md) · [Operations summary](docs/workspace.jpg) · [Overdue reports](docs/overdue-reports.jpg) · [Billing review](docs/billing-review.jpg)

[![Operations summary](docs/workspace.jpg)](docs/workspace.jpg)

The example starts with 180 accepted samples. Late work, billing flags and the net fee difference describe different aspects of the same workload.

| Overdue reports | Billing review |
| --- | --- |
| [![Overdue reports](docs/overdue-reports.jpg)](docs/overdue-reports.jpg) | [![Billing review](docs/billing-review.jpg)](docs/billing-review.jpg) |
| The queue shows samples still open beyond the service deadline. The longest delays appear first, with a sample ID for investigation. | The Chennai North filter narrows the review to one site. Comparing expected and invoiced fees reveals differences that a net total can hide. |

**Try it locally**  
Filter the exception queue to overdue open reports, then search for a sample ID. A report completed after the snapshot stays open at that date and its invoice is excluded until completion. Invoice dates are unavailable in the source.

A portfolio demo that turns lab operations data into a shortlist of samples that need attention. A lab manager can see late reports, compare expected fees with invoiced amounts, and review records that did not pass validation. The interface is deliberately simple: pick a site and date range, scan the metrics, then find the exact sample ID.

The project uses synthetic data only. It is an operations monitoring prototype, not a laboratory information management system (LIMS), an accounting ledger, or a production deployment.

## What does it do?

| Problem | What LabOps shows |
| --- | --- |
| Missed report deadlines are buried in a spreadsheet | Late completed reports and open samples that are already overdue |
| Expected fees and invoices are difficult to reconcile | Completed samples with different invoice totals or a missing invoice amount |
| Bad inputs distort the totals | A separate rejection queue for invalid records, with the CSV line number and reason |
| Summary numbers don't tell staff what to do | The exact sample IDs, flags, and amounts in a filterable exception queue |

**Use case:** A lab manager reviews the dashboard during the daily operations check. They filter to their branch, identify open samples that are already overdue, then route billing discrepancies to whoever reconciles invoices.

**Why use it instead of a spreadsheet?** A spreadsheet starts with every row. LabOps starts with the exceptions requiring investigation and applies the same rules every time. It also preserves the source line and rejection reason so someone can fix bad inputs rather than silently lose records.

## Workflow

```text
Synthetic generator or CSV export
          |
          v
Python validation and duplicate detection
          |
          +----> Rejected rows: source line + reason
          |
          v
SQLite warehouse: accepted sample records
          |
          v
SQL: filter cohorts, compute metrics, flag exceptions
          |
          v
Local JSON API --> Browser dashboard --> Sample IDs to investigate
```

1. **Ingest:** Read the CSV and validate its required columns, IDs, site names, dates, SLA and fees.
2. **Separate:** Store accepted sample rows and rejected source rows in different SQLite tables. A repeat import replaces the previous snapshot rather than accumulating duplicates.
3. **Calculate:** SQL calculates the summary, month-by-month delay totals and exception queue from the same date and site filters.
4. **Inspect:** The dashboard requests the filtered result from the local API. Users can trace a flag back to the exact sample, and rejected records back to their CSV line.

## Run locally

Requires Python 3.10 or later. No third-party packages or credentials are needed.

```bash
cd labops-control-tower
python app.py
```

Open http://127.0.0.1:8000. On Windows, use `py app.py` if `python` is not available. For your own compatible CSV, use `python app.py --csv path/to/input.csv`. This is a local-only demo; do not expose its server to a network.

```bash
python -m unittest -v
```

Tests cover accepted and rejected counts, repeated imports, site filtering, the snapshot date, empty results and invalid date ranges. A separate HTTP smoke check verified the dashboard page, site-filtered API output and invalid-site response.

## CSV fields and metric rules

`sample_id,site,received,reported,sla_days,expected_fee,invoiced`

- Use YYYY-MM-DD dates and whole-rupee amounts. A blank report date means open; a blank invoiced amount means no invoice amount is recorded.
- The reporting SLA uses calendar days. A sample is past SLA when elapsed days **exceed** the SLA. Open samples age to the selected snapshot date.
- A completed sample is flagged if the recorded invoice amount differs from the expected fee or is missing. Net gap is expected fees minus recorded invoiced fees on completed samples; overbilling offsets underbilling.
- Intake date filters are inclusive. The rejection queue covers the entire import, not just the current dashboard selection.
- The source has no invoice dates. Billing values are the amounts recorded in the file, not historical invoice snapshots.

## Future scope

1. **Prevent delays:** Add pre-deadline alerts and a queue sorted by how soon each open sample is due.
2. **Automate the inputs:** Read from approved LIMS and billing feeds; include invoice dates, load timestamps and reconciliation history.
3. **Make exceptions actionable:** Assign owners, add resolution notes, and keep an audit trail.
4. **Prepare for production:** Add role-based access, scheduled ingestion, API pagination, and monitoring. Test against approved data before relying on it operationally.

## Project files

- `app.py`: Synthetic data generator, validation, SQLite queries, and local HTTP API.
- `web/index.html`: Dashboard interface.
- `test_app.py`: Automated tests for the data pipeline.
- `docs/`: Demo images generated from synthetic outputs.

<details>
<summary>Archive · Previous interface and walkthrough</summary>

![Operations overview showing 180 samples, 94 past SLA and 47 billing flags](docs/overview.png)

The overview reports on all three synthetic Chennai sites. The demo contains 180 accepted samples, with 157 reported and 23 open. It shows 94 samples past their deadline and 47 with billing flags. Three source rows were excluded at import.

![Exception queue filtered to Chennai North](docs/exceptions.png)

Filter Chennai North to November 25–29, 2026 and five samples remain; four have at least one exception. For example, S-0178 was late and billed INR 1,950 against an expected INR 1,800. These rendered demo images show values calculated by the project.

</details>
