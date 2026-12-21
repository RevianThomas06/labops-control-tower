# LabOps Control Tower

[Repository guide](../README.md) · [All projects](https://github.com/RevianThomas06/data-analytics-portfolio)

**Which laboratory reports need a manager’s attention?**

I built a dashboard on synthetic lab records. A manager can filter outstanding reports and billing differences by site, date or sample ID. The queue sorts the longest delays first. Reports completed after the selected date remain open for that snapshot.

Data validation · Dashboard design · Python · SQLite · Data analytics

## Which samples need a manager’s attention today?

Tracing overdue reports and billing differences to a sample.

## Project tour

Application screenshots.

### Operations summary

The example starts with 180 accepted samples. Late work, billing flags and the net fee difference describe different aspects of the same workload.

[![Operations summary](workspace.jpg)](workspace.jpg)

### Overdue reports

The queue shows samples still open beyond the service deadline. The longest delays appear first, with a sample ID for investigation.

[![Overdue reports](overdue-reports.jpg)](overdue-reports.jpg)

### Billing review

The Chennai North filter narrows the review to one site. Comparing expected and invoiced fees reveals differences that a net total can hide.

[![Billing review](billing-review.jpg)](billing-review.jpg)

## Building a trustworthy denominator

I separated input problems from performance problems. The importer validates identifiers, sites, dates, fees and service targets before loading accepted rows into SQLite. Rejected records remain available for correction, so a duplicate sample cannot inflate the backlog.

## Reconstructing a reporting date

An open sample ages from intake to the selected reporting date. A completed one ages only until its report date. If a report was completed later than the selected snapshot, the dashboard treats it as open at that time and excludes its later billing value. Work is late only when elapsed days exceed the agreed allowance.

## Reading the fee gap

A completed sample with a missing invoice or a different amount enters billing review. Overcharges can cancel undercharges in the total, so the manager can switch between billing issues, late reports and records with both flags. Searching an ID brings the conversation back to a specific sample.

## Limits of the data

The source includes amounts but no invoice dates. A historical report snapshot cannot reconstruct the full billing ledger. I used synthetic records for this independent dashboard, including deliberate validation errors and differences in invoiced fees.
