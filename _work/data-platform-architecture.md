---
title: "Leaving Postgres for a managed platform: a reference architecture, measured"
seo_title: "Data platform architecture: Postgres to Databricks or Snowflake"
hook: "A common industry scenario, measured: a B2B SaaS company whose reporting has outgrown its product's Postgres, and a staged architecture with every decision tied to evidence"
description: "A reference architecture for a B2B SaaS company: current state measured, a rehearsed CDC migration, data model, governance, SOC 2 and 18 decisions."
date: 2026-10-18
last_modified_at: 2026-12-01
kind: open-source
kind_label: "Reference architecture"
pillar: data-platforms
related: [data-stack-lab, ai-platform-architecture, dataset-registry]
order: 0
role: "Author, in the architect's role"
org: "Reference architecture · open source"
period: "2026"
team: "One person"
scale: "A company with 6,000 accounts and 350,000 events a day; a lab copy of its Postgres with 31.5 million events; 13 documents and a risk register, 18 decision records, 3 data contracts, a cost model at three points of the company's growth, a proof of concept on Databricks and Snowflake, and a change-data-capture migration rehearsed through cutover and rollback"
problem: "A B2B SaaS company runs every report on its product's Postgres. The product slows down at month end, reports on the replica fail, revenue by plan disagrees with billing, history stops at 90 days, and two enterprise prospects want SOC 2 and provable erasure."
decision: "Measure the current state on a copy of the company's database before recommending anything; move analytics to a managed platform in stages; and choose between Databricks and Snowflake by a proof of concept on criteria and weights fixed in advance. The proof of concept chose Snowflake, on a tie."
repo: "https://github.com/technobasant/data-platform-architecture"
flow: data-platform-architecture
cover:
  base: "/assets/images/editorial-replica-reports-v1"
  width: 1600
  height: 900
  alt: "Where the company's reports ran and what happened: on the primary the product's p95 latency went from 40 to 525 ms; on the read replica 3 of 35 long report runs finished; with hot_standby_feedback on, 11 of 11, with the primary's cleanup held back; on a replica for reports alone with a 15-minute delay, 7 of 7, up to 4.7 minutes behind"
  caption: "Measured on a lab copy of the company's database before anything was recommended."
  link: "/writing/read-replica-cancelled-the-reports/"
metrics: [dpa_bi_on_primary, dpa_replica_reports, dpa_cutover, dpa_erasure_time_travel, dpa_decisions_backed]
stack: ["Architecture decision records", "Open Data Contract Standard", "C4 model", Mermaid, "PostgreSQL 17", "Logical replication", pgbench, Docker, Databricks, "Unity Catalog", Snowflake, OpenTofu, dbt, Python, "GitHub Actions"]
tags: [postgres, data-modeling, kafka-streaming, cost-finops]
image: /assets/og/og-lakehouse.png
image_alt: "Data platform architecture — Basant Bhattarai"
sitemap:
  changefreq: monthly
  priority: 0.8
---

## Context

Architecture work is judged on deliverables: a current state someone measured, a target someone can reach, decisions with the options that lost, a data model, governance an auditor can check, and a migration that does not stop the business. Most public "reference architectures" are a diagram and a list of tools. I had published one of those, and it read as an index of my labs rather than as architecture for anyone in particular.

[data-platform-architecture](https://github.com/technobasant/data-platform-architecture) is now a reference architecture for a common industry scenario: a B2B SaaS company with 6,000 accounts, 350,000 product events a day growing about threefold in the first year, and a data team of two. Everything the business knows about itself is read from the product's Postgres on RDS and its one read replica. The CTO and CFO want a target architecture, a choice between Databricks and Snowflake (both have pitched), a migration that does not touch the product, and a twelve-month roadmap.

## Constraints

Data: generated to the scenario's shape from a fixed seed, the same business [data-stack-lab](/work/data-stack-lab/) builds, so every figure can be re-run. The company's current state is measured on a lab copy of its database in Docker on one host, so comparisons between scenarios are the result and absolute latencies are not. The managed platforms are compared from documentation and list prices in the company's EU region, and the choice between them is made by a proof of concept with criteria fixed in advance; both halves have run, on the smallest warehouse each offers. The migration is rehearsed on the same lab copy, with a capture process reading the same change stream a managed CDC service reads; which service is used follows from the platform choice.

The brief sets the constraints every decision answers to: two data people growing to four, no one on call for a data platform, under $15,000 a month to run, the product's database not to be changed, a SOC 2 Type II window in month three, and erasure within 30 days everywhere a person's data is held.

## Architecture

- **Brief and current state.** Stakeholders, constraints, scale today and in the growth plan. A Postgres 17 primary and streaming replica at the company's scale (31.5 million events), the product's own requests at a fixed rate, and two analysts running the BI tool's queries, in five controlled scenarios at the product's peak write rate.
- **Requirements.** Fifteen quality targets written as testable scenarios, each with today's value where it could be measured, and a ranking for when they conflict.
- **Options.** Scaling Postgres, AWS-native, Databricks, Snowflake and a self-run lakehouse, scored against the requirements, with the vendor bill and the bill plus the people to run each.
- **Target, in stages.** Stage 0 moves every report off the primary now; stage 1 is a managed platform fed by change data capture, with a Type 2 star schema and governance; stage 2 serves customers' usage from a stream-fed store; stage 3 is the assistant. C4 context and container views, zones, deployment, and how each part fails.
- **Data model and contracts.** Four domains with owners and data products; a conceptual and logical model with a glossary shared with the assistant's semantic layer; layers from raw to serving; the marts, bus matrix and a history policy per attribute; physical design per engine (lakehouse marts, a ClickHouse serving store, Citus as the product database's growth path); modelling standards; three contracts in the Open Data Contract Standard, with CI failing on an unclassified column or a personal column in a published table.
- **Governance and compliance.** An operating model with a responsibility matrix, handling rules per classification, an access lifecycle with time-boxed grants, a retention schedule, data-quality management, policy as code, and the access audit; SOC 2 readiness with a 21-control matrix and the evidence each control produces; every quality attribute with its measured figure, and disaster-recovery targets by component.
- **Security, migration, operations, roadmap.** Roles and row filters, erasure; an inventory of every reader with a disposition, migration waves with a parallel run and rollback, the first reader's cutover rehearsed; runbooks; the first 90 days and the year; a risk register.
- **Eighteen decision records**, each with drivers, an options table, consequences, how reversible it is, when to revisit it, and evidence generated from measured results.

{% include topology.html id="data-platform-architecture" %}

## In the code

A contract check only means something if it is seen to fail. CI lints every contract, then runs the producer-side check against a copy of the product contract with one column renamed, and requires it to report the change as breaking:

```yaml
- name: A renamed column is reported as breaking; an unchanged contract is not
  run: |
    original=models/contracts/product-database.odcs.yaml
    renamed=tests/fixtures/product-database-renamed-column.odcs.yaml
    if uvx --from "$DATACONTRACT" datacontract breaking "$original" "$renamed"; then
      echo "::error::removing users.email was not reported as breaking"
      exit 1
    fi
    uvx --from "$DATACONTRACT" datacontract breaking "$original" "$original"
```
{: data-file=".github/workflows/ci.yml" }

A unit test keeps the fixture honest: it may differ from the real contract by the rename and the version line, and nothing else.

## Decisions and trade-offs

| Decision | Alternative considered | Why | What it cost |
|---|---|---|---|
| Measure the current state before recommending | Take the company's description of it | The replica's failure was worse than, and different from, how it was described | A lab harness and a day of measurement |
| Now: a replica for reports alone, with a 15-minute replay delay | Default settings, or `hot_standby_feedback` | Every report finished in the lab and the primary's cleanup was not held back; reports need yesterday, not this minute | The replica runs minutes behind while a long report is open; nothing the product serves reads it |
| A managed platform, chosen by a proof of concept | Recommend one from experience | At this scale the bill does not separate them; ingestion, governance and erasure do, and those can be measured | Two weeks before the choice |
| Criteria and weights fixed before the proof of concept | Score after seeing results | A result cannot be argued backwards | Some criteria will turn out to matter less than weighted |
| The AWS-native option kept as the control | Compare only the two vendors that pitched | The cheapest credible option keeps the comparison honest | More to price |
| Usage page stays on the primary until stage 2 | Move it in stage 1 | No customer-facing path depends on the migration | The primary keeps one analytical load for months |

## Results

**Reports on the primary slowed the product.** The product's 95th-percentile request latency, without and with two analysts' reports running on the primary: {{ site.data.metrics.dpa_bi_on_primary.value }}, at the product's peak rate of 12 requests a second. Requests over 100 ms went from 2.2% to 24.0%.

**Reports on the replica were cancelled.** On the read replica with default settings, {{ site.data.metrics.dpa_replica_reports.value }} runs of the three long reports finished in five minutes; even the sub-second revenue report was cancelled 4 times in 12. With `hot_standby_feedback` on, all 11 finished, at the cost of holding back cleanup on the primary. On a replica for reports alone with the replay delay raised to 15 minutes, all 7 finished and the replica fell up to 4.7 minutes behind, which no report minds: that is the stopgap. The full account is in [the write-up](/writing/read-replica-cancelled-the-reports/).

**The rest of the case rests on measurements made elsewhere.** {{ site.data.metrics.dpa_decisions_backed.value }} decisions cite measured results, among them the {{ site.data.metrics.dsl_type1_misattributed.value }} of revenue a Type 1 dimension misplaces, the 1,638 events Databricks' `COPY INTO` never loaded from a corrected file, and a Delta table restored after an overwrite left 1 day of 365. The four waiting on measurement say so in their status.

**The Databricks half of the proof of concept is in.** The company's dbt project built on Databricks with {{ site.data.metrics.dsl_dbt_databricks.value }} models, data tests and unit tests passing after one change (contract types `varchar` to `string`), and gave the published revenue figures exactly. One policy on a governed classification tag masked every personal column, including one on a table created after the policy. And an erased user's rows were still returned by time travel, {{ site.data.metrics.dpa_erasure_time_travel.value }}, after `DELETE`, after a purge and after `VACUUM`, until the table's retention had passed: the subject of [the erasure write-up](/writing/delta-delete-is-not-erasure/). On UniForm, the format the design chose, deletion vectors are refused, so the delete rewrote all 8 files holding the user's rows, with the same timeline. The BI reports that take a minute or more on the product's database ran in {{ site.data.metrics.dpa_bi_speed.value }} at the slowest on the smallest warehouse with eight analysts at once, and nothing queued. Terraform owned {{ site.data.metrics.dpa_terraform_coverage.value }} kinds of governance object and planned clean after applying; the mask function the policy calls has no resource and needs a SQL step between two applies. And a day's build and reports took 38 seconds, while the billing table charged {{ site.data.metrics.dpa_day_bill.value }} for 11 minutes awake, 95% of it waiting for auto-stop: the hours awake set the bill, not the work ([the cost write-up](/writing/warehouse-billed-for-waiting-to-stop/)).

**The Snowflake half is in too.** The same dbt project built on Snowflake with {{ site.data.metrics.dsl_dbt_snowflake.value }} models, data tests and unit tests passing and no change at all, and gave the published revenue figures to the cent. Loading the corrected file split Snowflake's two loaders: `COPY INTO` loaded it again in full, so nothing was missing but 3,995 rows were duplicates; Snowpipe skipped it, and the 1,638 events were lost as on Databricks. Only `COPY INTO` followed by a `MERGE` on the event key was exact. One policy on the classification tag masked {{ site.data.metrics.sf_tag_masking.value }} personal string columns, but a tag holds one policy per data type, so dates and numbers need their own. A row filter keyed to a session variable worked, and a restricted role could set the variable itself and read any account: the per-request scope has to come from something the caller cannot write. Time Travel returned an erased user's rows, {{ site.data.metrics.sf_erasure_time_travel.value }}, until the retention ran out, and a permanent table then keeps 7 days of Fail-safe that only Snowflake can read. The slowest report took {{ site.data.metrics.sf_bi_speed.value }} with eight analysts, against 2.8 s on Databricks. Terraform owned {{ site.data.metrics.sf_terraform_coverage.value }} governance objects, the policy's body included. And the same day's build and reports kept the warehouse awake 70 seconds for {{ site.data.metrics.sf_day_credits.value }}, 10 cents: a 60-second auto-suspend against Databricks' 10-minute auto-stop. Every criterion has now run on both platforms; scoring them against the weights fixed in advance is decision 0005's next step.

**The proof of concept chose Snowflake, narrowly.** Under the scoring rule fixed before the last figure was in, Databricks scored 93.4 of 100 and Snowflake 91.8: within the 5 points the rule calls a tie, which goes to the lower bill at 36 months, Snowflake's ($3,858 a month against $4,001). Databricks was faster (2.8 s against 7.8 s for the slowest report with eight analysts) and put an erased row beyond recovery sooner (15 days against 21); Snowflake cost less for the day's work and let Terraform own every governance object. The deciding figure, Databricks' day at a one-minute auto-stop, is estimated at about $0.13 from the measured day, because the free edition will not set that auto-stop; a measured day under $0.109 would reverse the result. [The decision on one page](https://github.com/technobasant/data-platform-architecture/blob/main/docs/14-platform-decision.md) states it with the conditions that would change it.

**Where the model keeps personal data decides what erasure costs.** On the chosen table format a row-level change rewrites every file it touches, so the model keeps e-mail and name in one identity table per source and gives facts keys. Measured: erasing one person rewrote {{ site.data.metrics.dpa_erasure_model.value }} when the e-mail was copied into every event row, and 59,999 when it lived in one table ([the write-up](/writing/erasure-cost-is-a-modelling-decision/)). The auditor's question, who read personal data, is one query over the catalog's tags and the platform's lineage: {{ site.data.metrics.dpa_audit_query.value }} personal columns found with every read, in 4.7 s.

**The migration path is rehearsed.** On the lab copy of the company's database, change data capture delivered each change to the platform's raw layer in {{ site.data.metrics.dpa_cdc_lag.value }} at the 95th percentile at the product's peak, against a 15-minute contract, and lost none of 10,579 changes when capture was killed mid-batch. The product's nightly purge reached the platform as 350,000 deletes and was ignored, so history outlives the product's 90 days. A renamed column stopped that one table in quarantine 0.63 s after the first change under the new name, and the other tables kept loading. Moving one reader from the replica to the platform took {{ site.data.metrics.dpa_cutover.value }} from the decision to its first report, after rows per table, events per day and invoice totals to the cent had reconciled; rolling it back took 5.8 s, with the same answers as before. The reconciliation caught both errors put into it on purpose, one cent on one invoice and one missing event.

**Two findings the design now accounts for.** Leaving `users.last_seen_at` out of the change stream kept the column out, not the change: 3,060 of 3,060 updates that touched only that column still carried the user's e-mail and name into raw. So erasure reaches raw by key, and the lasting fix, moving the column to its own table, is the product team's to make. And losing the replication slot costs history, not data: recreated, it brought every row's current state back in {{ site.data.metrics.dpa_slot_loss.value }}, but none of the 20 versions made and replaced during a 3-minute gap. That is why the log a stopped slot holds back is alerted on long before it is at risk.

**One field, followed end to end.** [A user's e-mail address](https://github.com/technobasant/data-platform-architecture/blob/main/docs/15-one-field-end-to-end.md) is traced from the product database through raw, the identity table and the marts to the assistant's answer and its traces: for every copy, who reads it, how it is erased, whether that was measured, and who owns the risk left. The erasure drill on the lab copy left 0 rows holding three erased users' e-mail or name. It also showed two things a row-level proof misses. The raw file kept the deleted rows' bytes through delete, checkpoint and vacuum, so the erasure job now ends by rewriting it (4.1 GB in 10 s). And every erased address was still in the product database's write-ahead log, on the primary and the replica, which no platform job reaches; that copy is the product team's to cover.

**The CTO review.** [A one-page investment recommendation](https://github.com/technobasant/data-platform-architecture/blob/main/docs/16-investment-recommendation.md) asks for Snowflake Enterprise in the EU region, modelled at $962 a month today, $1,924 at 12 months and $3,858 at 36 at list price, against the $15,000 budget, with no capacity commitment until a month has been billed. It says what the money buys by month, what is already proven, how to back out at each stage, and what changes if the cost, the staffing or the residency does. The choice rests on a 3.7% difference in the 36-month bill, so it is scored again on the vendors' quotes before anyone signs. [The first 90 days](https://github.com/technobasant/data-platform-architecture/blob/main/docs/17-first-90-days.md) after the decision have a go-or-stop point every 30 days, each with its rollback, and [the first assessment](https://github.com/technobasant/data-platform-architecture/blob/main/docs/18-first-assessment.md) scopes the consulting version: three weeks, with everything written in the client's repository and handed over to a named owner. Writing the review turned up a gap between the two architectures: the assistant was priced and decided on Databricks, so three of its decisions are made again on Snowflake before stage 3.

**The bill does not decide the platform.** In the company's EU region, at the editions its requirements need, the managed options cost about $710 to $1,000 a month today and $2,900 to $4,000 at 36 months at list price, against a $15,000 budget; a self-run lakehouse is cheap on the bill and the most expensive once the engineer it needs is counted. Per scan or per hour turns on how much an engine-hour scans: 3.1–4.4 TB against Athena at these prices ([the cost write-up](/writing/warehouse-bill-per-scan-or-per-hour/) worked it out on the first version's US prices).

## What went wrong

**The first version had no scenario.** It was thirteen decisions about a generic platform, each citing a lab. Reviewed against what architecture roles and practitioners actually publish, it read as a list of things I had built. The rework starts from one company's brief and keeps only the evidence that company's decisions need; the first version stays in the repository's v0.1.0 tag.

**My first lab copy of the database was unrealistic.** I generated events in random time order, so the last week's rows were spread across all 5 GB and never in memory, and the product looked slow with nothing else running. A real table is appended in time order. Regenerated that way, the product's median request took 5 ms.

**I ran the baseline at 25 times the company's rate.** The first runs drove the product at 100 requests a second, each recording an event: 8.6 million events a day against the brief's 350,000. A review caught it. At 12 a second, the brief's peak, the findings held, and the rerun measured the stopgap the first version only described: a replica for reports alone, with a longer delay.

**I priced an EU company in a US region.** The cost model used AWS US East list prices, and Snowflake Standard, for a company that must stay in one EU region and needs Enterprise features. Re-priced for Ireland at the editions the requirements need, every managed option rose by about a third; the conclusion did not change.

**I counted queueing twice.** pgbench's per-request time at a fixed rate already includes the wait to start; I had added the schedule lag on top. The first numbers were double the real ones.

**The first runs were noisy for reasons that had nothing to do with reports.** A replica restart, a checkpoint inside a scenario and Docker's virtual disk all moved the slowest requests. Every scenario now starts after a forced checkpoint, with the replica caught up and no checkpoint due; the remaining host effects are written down, and the replica scenarios' product latency, inflated by a shared disk that RDS does not have, is not used as evidence.

## What I'd do differently

**Run both halves on the deployment the company would buy.** Databricks ran on its free edition and Snowflake on a trial outside the EU, so the speeds compare the two smallest warehouses, and the bills are measured usage priced at EU list, not invoices from the company's region. The free edition also would not set the one-minute auto-stop the cost criterion needed, so the figure that decided the tie is estimated.

**Rehearse on the managed capture service.** The cutover and the reconciliation ran against a capture process reading the same change stream; with Snowflake chosen, Openflow or AWS DMS should be held to the same pass criteria, and the revenue-by-plan check, which needs the marts, added to the suite.

**Measure the feedback setting's cost properly.** Five minutes with one-to-two-minute reports did not show the bloat `hot_standby_feedback` causes; an hour with hour-long reports would.

The brief, the measurements, the decisions and the checks are in [data-platform-architecture](https://github.com/technobasant/data-platform-architecture).
