---
title: "Databricks 93.4, Snowflake 91.8. The rule for a tie was written before the last figure came in."
seo_title: "Databricks or Snowflake: a platform decision by a fixed scoring rule"
description: "Databricks scored 93.4 and Snowflake 91.8, a tie within 5 points that the rule gave to Snowflake. One Databricks cost, still an estimate, could reverse it."
date: 2026-12-02 11:00:00 +0545
last_modified_at: 2026-12-02
type: essay
pillar: data-platforms
tags:
  - databricks
  - cost-finops
toc: true
featured: false
sitemap:
  changefreq: monthly
  priority: 0.8
about:
  - Databricks
  - Snowflake
  - architecture decision records
  - platform selection
mentions:
  - data-platform-architecture
  - Terraform
cover:
  base: "/assets/images/editorial-platform-tie-v1"
  widths: "840,1600"
  raster_widths: "840,1600"
  fallback_width: "1600"
  width: 1600
  height: 900
  alt: "Two score bars, Databricks at 93.4 and Snowflake at 91.8, 1.6 points apart, above a cost axis for the Databricks one-minute day: under $0.109 Databricks wins, from $0.109 to $0.231 is a tie that goes to Snowflake, over $0.231 Snowflake wins; the estimate of $0.13 sits inside the tie band"
  caption: "The scores were 1.6 points apart. The rule had said who wins a tie."
faq:
  - q: "How do you choose between Databricks and Snowflake for a small data team?"
    a: "Fix the criteria, their weights, the way a measurement becomes points and the tie-break before the last measurement is in, then run the same work on both. In this proof of concept, two weeks on the same data gave Databricks 93.4 and Snowflake 91.8. That is a tie within 5 points, and the rule gave it to the lower 36-month bill, Snowflake's at $3,858 a month against $4,001."
  - q: "What do you do when two platforms score within a few points of each other?"
    a: "Use a tie rule that was written down before the scores existed. Here a tie within 5 points went to the lower cost at 36 months. The tie-break figure was itself a model's output, with the two bills within 4% of each other, so the post states which other figures could reverse the result."
  - q: "Why was the Databricks cost an estimate?"
    a: "The Databricks half ran on Free Edition, which refuses to edit a warehouse, hold a second one or delete the first, so the one-minute auto-stop could not be set. The one-minute day was estimated from the measured day: about 131 seconds awake, 0.1456 DBU, $0.1325 at $0.91 a DBU."
  - q: "Which Databricks cost would change the decision?"
    a: "A one-minute day billed under $0.109 would give Databricks the win by more than 5 points. Between $0.109 and $0.231 the result stays a tie that goes to Snowflake, and over $0.231 Snowflake wins outright. The estimate is $0.13."
key_takeaways:
  - "Databricks scored 93.4 and Snowflake 91.8, a tie within 5 points; the tie rule, fixed on 19 October, gave it to the lower 36-month bill, Snowflake's at $3,858 a month against $4,001."
  - "The weights and the tie rule were fixed before the proof of concept ran; how a measurement becomes points was fixed on 1 December, after the other figures were in and before the one still open."
  - "Cost decided it: Databricks led by 6.1 points before the cost criterion and trailed by 4.5 on it, because its one-minute day is estimated at $0.13 against Snowflake's measured $0.103."
  - "A measured Databricks one-minute day under $0.109 reverses the decision, and over $0.231 confirms it outright; the estimate sits inside the tie band at $0.13."
  - "Read cost as the price of an hour awake on the smallest size and Databricks wins, 97.9 to 85.6, so the criterion's definition mattered as much as the figure."
---

I ran the same two weeks of work on Databricks and on Snowflake for the B2B SaaS scenario in [data-platform-architecture](/work/data-platform-architecture/), and scored both on criteria fixed beforehand. Databricks scored 93.4 out of 100 and Snowflake 91.8.

That is a tie within 5 points. The rule I had written on 19 October gives a tie to the lower bill at 36 months, and the lower bill is Snowflake's: $3,858 a month against $4,001. So the recommendation is Snowflake. It is defensible because of when each part of the rule was fixed, not because the margin is wide. The margin is 1.6 points, and one figure that is still an estimate could reverse it.

**Operating rule.** Write down the weights, the tie band and the way a measurement becomes points before the last measurement comes in. Then write down which unmeasured figure would change the answer, and at what value, so that the one open number is read against bands that were not drawn around it.

## What was fixed, and when

Decision [0005](https://github.com/technobasant/data-platform-architecture/blob/main/decisions/0005-databricks-or-snowflake.md) was written on 19 October. It lists six weighted criteria (ingestion 20, governance 20, erasure 15, cost 20, speed 10, operability 15), a gate on correct numbers, and one tie rule: "A tie within 5 points goes to the lower measured cost at 36 months." The record says the criteria and weights are fixed "before the proof of concept runs, so the result cannot be argued backwards."

What it did not fix was how a measurement becomes points. I wrote that on 1 December, after the other figures were in and before the one still open, the Databricks day at a one-minute auto-stop. The repository's history dates both: [8635db2](https://github.com/technobasant/data-platform-architecture/commit/8635db2) holds the weights and the tie rule, dated 19 October, and [22d5dd1](https://github.com/technobasant/data-platform-architecture/commit/22d5dd1) the scoring rule, committed at 08:35 on 1 December.

So two of the three parts of the rule were fixed before any measurement, and the third was fixed after most of them. It is a ratio, not a judgment, so every score below can be recomputed from the figures beside it.

## The scores

On each weighted criterion the better result takes the full weight, and the other takes the weight times the ratio of the better figure to its own. Equal results score equally. Both platforms passed the gate and every must-pass line, so the table is points only.

| Criterion (weight) | Figure scored | Databricks | Snowflake |
|---|---|---:|---:|
| Ingestion (20) | exact on both, with one loader and a `MERGE` | 20 | 20 |
| Governance (20) | 3 of 3 personal columns masked, no cross-account row | 20 | 20 |
| Erasure (15) | days to beyond recovery: 15 and 21 | 15 | 10.7 |
| Cost (20) | the day's bill: $0.1325 estimated, $0.103 measured | 15.5 | 20 |
| Speed (10) | slowest report, eight analysts: 2.82 s and 7.83 s | 10 | 6.1 |
| Operability (15) | governance objects Terraform owned: 6 of 7 and 8 of 8 | 12.9 | 15 |
{: .bars data-bars="Databricks,Snowflake" data-bars-scale="shared" aria-label="Points on each weighted criterion, Databricks and Snowflake, with the figure each was scored on" }

The speed figure is the slowest report's median on the smallest warehouse each platform sells, averaged over two concurrencies as a ratio: 1.52 s and 1.78 s with two analysts, 2.82 s and 7.83 s with eight. The data was the brief's own, 31.5 million events, with the result cache off. Operability is the share of governance objects Terraform owned, 6 of 7 on Databricks (the mask function needs SQL) and 8 of 8 on Snowflake, after two applies and one ignored drift.

Erasure counts the days until an erased row is beyond anyone's recovery: 15 on Databricks, and 21 on Snowflake, which is 14 days for the customer and then 7 of Fail-safe that only Snowflake can read. Both are inside the 30 days the data processing agreement asked for, so the criterion scores the difference, not the pass. What an erasure costs in rewritten rows is a different measurement, in [the erasure post](/writing/erasure-cost-is-a-modelling-decision/).

| Score | Databricks | Snowflake |
|---|---:|---:|
| Without cost | 77.9 | 71.8 |
| Cost | 15.5 | 20 |
| Total | 93.4 | 91.8 |
{: .bars data-bars="Databricks,Snowflake" data-bars-scale="shared" aria-label="Score without the cost criterion, the cost score and the total, Databricks and Snowflake" }

Cost decided it. Before the cost criterion Databricks leads 77.9 to 71.8, by 6.1 points. Cost takes back 4.5 of them, and the total gap is 1.6. Ingestion and governance scored 20 on both and cancel. Of the rest, Databricks leads on erasure and speed and trails on operability. Cost is also the one criterion whose figure is partly an estimate, and it is the one that turned a Databricks lead into a tie.

## The one figure that is an estimate

The cost criterion reads the bill for one day's build and reports, from each platform's billing tables, with each warehouse at its shortest idle setting. Snowflake ran with a 60-second auto-suspend, the least it bills for a resume: 10 s from the first statement to the last, 70 s awake, $0.103, measured.

Databricks ran its default 10-minute auto-stop: 0.743 DBU, $0.68. A serverless SQL warehouse can stop after one minute when set through the API, but Databricks Free Edition, where this half ran, refuses every way to get there. It will not edit a warehouse, hold a second one (one is the limit, stopped or not) or delete the one it has, through the API or the UI. [Why the wait to stop is billed](/writing/warehouse-billed-for-waiting-to-stop/) is the earlier measurement of that mechanism.

So the one-minute day is estimated from the measured one. The bill covered the warehouse from starting to fully stopped: 0.7431 DBU is 669 s at 4 DBU an hour, against 671 s from the STARTING to the STOPPED event, the 30-second shutdown included. The estimate keeps the measured work, the 3 s before auto-stop fired and the shutdown, and changes only the wait.

| Billed time | Measured day | Estimated day |
|---|---:|---:|
| Work | 38 s | 38 s |
| Before auto-stop fired | 3 s | 3 s |
| Wait for auto-stop | 600 s | 60 s |
| Shutdown | 30 s | 30 s |
| Awake, STARTING to STOPPED | 671 s | 131 s |
{: .bars data-bars="Measured day,Estimated day" data-bars-scale="shared" aria-label="Seconds of billed time in the measured Databricks day with a 10-minute auto-stop and in the estimated day with a one-minute auto-stop" }

131 s at 4 DBU an hour is 0.1456 DBU, and at $0.91 a DBU that is $0.1325, which scores 15.5 of 20. The same figure on each side shows where the days differ:

| | Awake for the day | Price of an hour awake | The day's bill |
|---|---:|---:|---:|
| Databricks, estimated | 131 s | $3.64 | $0.1325 |
| Snowflake, measured | 70 s | $5.27 | $0.103 |
{: aria-label="Seconds awake, price of an hour awake and the day's bill, Databricks estimated and Snowflake measured, at EU list price on the smallest size" }

Databricks' hour costs less, and its day costs more, because it is awake 131 s against 70 s. It ran 38 s of work against Snowflake's 10 s and is billed for a 30-second shutdown. The limit of the method is that it is one measured day scaled, not a second measurement: it assumes the one-minute day does the same work in the same time and bills the same shutdown. That assumption is the reason the figure is called an estimate here, and the reason the next section exists.

## What the estimate decides

For any Databricks day over $0.103, its cost score is 20 times $0.103 divided by the day's cost, and its total is 77.9 plus that. The two edges of the tie band follow from the 5 points.

| Databricks day at one minute | Databricks total at the edge | Result |
|---|---:|---|
| under $0.109 | 96.8, then higher | Databricks, by more than 5 points |
| $0.109 to $0.231 | 96.8 down to 86.8 | a tie, which goes to Snowflake: $3,858 a month against $4,001 |
| over $0.231 | 86.8, then lower | Snowflake, by more than 5 points |
{: aria-label="What the Databricks one-minute day would decide: the tie band, with Databricks' total at each edge against Snowflake's 91.8" }

At $0.109 Databricks' total is 96.8 and at $0.231 it is 86.8, 5 points either side of Snowflake's 91.8. The estimate of $0.13 is inside the band, not on its edge. The day would have to cost 18% less, 107 s awake or under, for Databricks to win outright. The fixed part of the day is 71 s (38 s of work, 3 s and the 30-second shutdown), which leaves 36 s for a wait that a one-minute setting makes 60. The day would have to cost 74% more than the estimate to leave the band at the other end. A paid workspace that allows a one-minute stop measures it: under $0.109 reverses the decision, over $0.231 confirms it outright.

{% include stepper.html id="platform-decision" %}

The stepper replays the sequence as it happened and then the two cases in which the open figure lands outside the band. Everything but the one number stays fixed, which is what the early rule was for.

## Where the result is weak

**The tie-break figure is a model's output.** The 36-month bill, $3,858 a month against $4,001, comes from the cost model's assumptions on growth and hours awake. The two are within 4% of each other, inside what the assumption on hours awake can move. With the model's operations time added, the bills are $4,958 against $5,651, in the same direction. Both sit far under the $15,000 a month budget, so the bill names the winner only because the rule chose it to break a tie.

**The criterion's definition carried as much weight as the figure.** The rule reads cost as the measured bill for the daily build and the reports. Read as the price of an hour awake on the smallest size of each, the result changes:

| Cost read as | Databricks | Snowflake | Result |
|---|---:|---:|---|
| The day's bill, as the criterion states | 93.4 | 91.8 | a tie, which goes to Snowflake |
| The price of an hour awake, smallest size: $3.64 and $5.27 | 97.9 | 85.6 | Databricks |
{: .bars data-bars="Databricks,Snowflake" data-bars-scale="shared" aria-label="Totals under two readings of the cost criterion: the day's bill, and the price of an hour awake on the smallest size" }

Under the second reading Databricks takes the full 20 on cost and wins by 12.3 points. At the Medium size the cost model prices, an hour is $21.84 on Databricks against $21.06 on Snowflake, so the reading flips with the size. Nothing in the numbers says which reading is right. The criterion did, in its wording on 19 October, and that is the argument for fixing it first.

**What the scores do not cover.** Speed was measured on the smallest size each platform sells, and Snowflake's is the dearer of the two; a larger Snowflake warehouse was not measured. CDC from the Postgres primary was measured on neither platform and does not score. What makes the tie-break safe to follow is that it agrees with the constraints that weigh most here: a team of two with no one on call, and CDC from Postgres on a connector that is generally available on Snowflake (Openflow gen 1; gen 2 is in Public Preview) and in Public Preview on Databricks. Both are documented, not measured.

## Choose differently if

- **A paid Databricks workspace bills the one-minute day under $0.109.** Databricks then wins by more than 5 points. The billed 30-second shutdown puts the figure near $0.13.
- **Eight analysts at once is the normal load, not the peak**, and 7.8 s for the slowest report is too slow. The smallest Databricks warehouse answered in 2.8 s. Snowflake would need a larger one.
- **Tables must stay in an open format in the company's own S3 by default.** Databricks keeps Delta there and serves it as Iceberg through UniForm. Snowflake gets there by configuring Iceberg tables.
- **The BI warehouse stays awake most of the day on the smallest size.** An hour is $3.64 on Databricks against $5.27 on Snowflake, so the bill follows hours awake and turns toward Databricks.

If one of these turns, moving costs the ingestion and the policies, not the models. The dbt project built on both, with revenue by plan matching to the cent, and Databricks needed contract types renamed, not model logic changed.

<div class="callout callout--note" markdown="1">
**Boundary.** One run per platform on one workload: 6,000 accounts, 350,000 events a day, a data team of two to four. The Databricks half ran on Free Edition, the Snowflake half on Enterprise in another AWS region, priced at EU rates, and no half ran in the company's own EU region. The scores are only as exact as the figures behind them, and the Databricks one-minute day is not measured. Not measured on either platform: CDC from the primary, the Fail-safe week running out, the Q13 audit query, and Snowflake-managed Iceberg tables. The full record is [decision 0005](https://github.com/technobasant/data-platform-architecture/blob/main/decisions/0005-databricks-or-snowflake.md), with the one-page version in [the platform decision](https://github.com/technobasant/data-platform-architecture/blob/main/docs/14-platform-decision.md).
</div>

## Frequently asked questions

### How do you choose between Databricks and Snowflake for a small data team?

Fix the criteria, their weights, the way a measurement becomes points and the tie-break before the last measurement is in, then run the same work on both. In this proof of concept, two weeks on the same data gave Databricks 93.4 and Snowflake 91.8. That is a tie within 5 points, and the rule gave it to the lower 36-month bill, Snowflake's at $3,858 a month against $4,001.

### What do you do when two platforms score within a few points of each other?

Use a tie rule that was written down before the scores existed. Here a tie within 5 points went to the lower cost at 36 months. The tie-break figure was itself a model's output, with the two bills within 4% of each other, so the post states which other figures could reverse the result.

### Why was the Databricks cost an estimate?

The Databricks half ran on Free Edition, which refuses to edit a warehouse, hold a second one or delete the first, so the one-minute auto-stop could not be set. The one-minute day was estimated from the measured day: about 131 seconds awake, 0.1456 DBU, $0.1325 at $0.91 a DBU.

### Which Databricks cost would change the decision?

A one-minute day billed under $0.109 would give Databricks the win by more than 5 points. Between $0.109 and $0.231 the result stays a tie that goes to Snowflake, and over $0.231 Snowflake wins outright. The estimate is $0.13.

The measurements are in [data-platform-architecture](https://github.com/technobasant/data-platform-architecture), and the case page is [the data platform](/work/data-platform-architecture/). More on [Databricks](/writing/tags/databricks/) and [cost and FinOps](/writing/tags/cost-finops/).
