---
title: "Rebuilding a production data platform for scale and recovery"
seo_title: "Data platform case study: rebuilding production processing for scale and recovery"
hook: "A six-year platform story: faster processing, lower cost, safer change, and recovery designed before the incident."
description: "How I moved analytics from OLTP to a big data lakehouse, rebuilt Spark, led an EKS migration and a five-engineer team, and built governance and SOC 2 in."
date: 2020-02-01
last_modified_at: 2026-12-02
kind: practice
pillar: data-platforms
related: [data-platform-architecture, governed-ai-delivery, multi-engine-ha-lab]
order: 1
featured: true
role: "Data Engineer → Senior Data Engineer (platform architecture & team lead)"
org: "UXCam"
period: "2020 – present"
team: "Leads a team of 5 engineers; global team across US and EU hours"
scale: "50 TB and 100M+ events processed daily across ingestion, lakehouse storage, databases and analytical serving"
problem: "Processing and serving had to outgrow OLTP and scale to 100M+ events a day without making schema change, replay, SOC 2 audits, cost, or on-call work progressively less safe."
decision: "Move analytics from OLTP to a big data lakehouse, rebuild core Spark processing, migrate data and database infrastructure to Kubernetes on EKS, and make contracts, SOC 2 controls, ownership and replay part of the platform interface."
flow: platform
cover:
  base: "/assets/images/editorial-data-platform-ai-v1"
  width: 1600
  height: 900
  alt: "Schematic: source records, decision records and rebuildable projections as three layers, the proposed, validated, applied, needs_review and rejected states of a model's output, and five fitness signals from freshness to repair time"
  caption: "A reliable product boundary carries contracts, provenance, and recovery paths across every layer."
  link: "/writing/building-data-platforms-and-ai-products/"
metrics: [professional_processing_improvement, professional_cost_reduction, professional_uptime, professional_query_latency]
stack: [Python, SQL, "Apache Spark", "Apache Kafka", "Apache Airflow", dbt, "Apache Iceberg", "Apache Hive", PostgreSQL, ClickHouse, Trino, Kubernetes, Prometheus, Grafana]
tags: [data-quality, observability-slo, iceberg-lakehouse]
image: /assets/og/og-default-v4.png
image_alt: "Basant Bhattarai — Reliable data. Accountable AI."
---

## Context

The platform sits downstream of producers it cannot control. Payloads drift, old clients keep sending, late data arrives after a partition looks complete, and a successful job can still publish an empty or misleading dataset. At this scale, the technical problem is not merely moving bytes. It is keeping every boundary understandable while volume, schemas, consumers, and cost all change.

## My role

I grew from pipeline delivery into owning the architecture of the platform end to end and leading a team of {{ site.data.metrics.professional_team_led.value }} engineers: ingestion, Spark processing, orchestration, lakehouse and database layout, observability, recovery, SOC 2 controls for the data platform and its infrastructure, and the architecture and schema review every new store, pipeline and agent workflow passes before production. I led the move from OLTP to a big data lakehouse, the core ETL rebuild, and the migration to Kubernetes on EKS, while mentoring engineers through pairing, code review and written design feedback so the operating model did not depend on one person.

## Constraints

- **Uncontrolled producers.** The platform must accept old and new payload shapes without silently changing meaning.
- **Correct and on time.** Fresh wrong data and correct late data are both product failures.
- **Replay under pressure.** Backfills and late arrivals must be routine paths, not bespoke incident work.
- **Cost follows data design.** Partitioning, compaction, and retention decisions move the bill before instance tuning does.
- **A small team owns a broad surface.** Every added engine creates another upgrade, backup, SOC 2 control, and on-call obligation.

## Architecture and operating model

The path is intentionally legible: ingest {{ site.data.metrics.professional_event_volume.value }} events a day, validate and govern them at a clear storage boundary, serve models designed around real read paths, and preserve a recovery route that can replay without duplicating state.

Analytics first moved off OLTP onto a big data lakehouse — tables in Iceberg, Hive and other formats with explicit partition and schema-evolution rules instead of letting each job invent them, backed by a producer and consumer that queue and run Spark compaction jobs on small files. The processing layer was rebuilt in Spark/PySpark with Airflow orchestration, and data and database infrastructure — Spark clusters included — moved onto Kubernetes on EKS with autoscaling that held under peak load. PostgreSQL, Trino, ClickHouse, Citus, and TimescaleDB were operated as part of the same system: query shape, data layout, replication, access control, and recovery—not infrastructure knobs treated in isolation.

Reliability and governance were defined at the dataset boundary. Every published table has a named owner, reviewable contract, and freshness objective measured from event time to queryable—not whether a DAG turned green—and the platform and its infrastructure meet their SOC 2 criteria through every audit.

## Decisions and rejected alternatives

| Decision | Alternative rejected | Why | Cost accepted |
|---|---|---|---|
| Move analytics from OLTP to a big data lakehouse (Iceberg, Hive and other formats) with queued compaction | Keep scaling OLTP replicas and ad-hoc extracts | Lower cost, faster analytical scans, and room to evolve schemas without contended locks | Compaction, metadata and retention jobs to operate |
| Validate at the governed write boundary | Scatter checks through every job | One enforceable contract and one place to quarantine failures | Quarantine queues require ownership |
| Make loads idempotent with explicit watermarks | Treat replay as an incident procedure | Backfills converge on the same state | More write amplification and stricter keys |
| Evolve schemas additively with dated deprecation | Coordinate breaking renames | Consumers can migrate without a synchronized release | Temporary duplicate fields |
| Design tables around read paths | Scale infrastructure first | Layout removes more work than larger clusters hide | More up-front modeling |
| Standardize data and Spark workloads on Kubernetes on EKS | Keep workload-specific deployment paths | One capacity, autoscaling and operating model across the platform | Migration and platform learning cost |
{: .case-decisions aria-label="Data platform decisions and rejected alternatives" }

## Outcomes

- Core processing for {{ site.data.metrics.professional_daily_processing.value }} per day ({{ site.data.metrics.professional_event_volume.value }} events/day) became **{{ site.data.metrics.professional_processing_improvement.value }} faster** on the rebuilt Spark and Airflow path.
- The Kubernetes on EKS migration and capacity work reduced infrastructure run-rate by **{{ site.data.metrics.professional_cost_reduction.value }}**, while serving endpoints sustained **{{ site.data.metrics.professional_uptime.value }} uptime** across the broader platform ownership window.
- Serving-path redesign across Trino, ClickHouse, Citus and TimescaleDB reduced p95 latency by **{{ site.data.metrics.professional_query_latency.value }}** across {{ site.data.metrics.professional_query_volume.value }} analytical queries per day.
- Leading a team of {{ site.data.metrics.professional_team_led.value }} engineers with architecture reviews, contracts, SOC 2 evidence and runbooks improved team delivery time by **{{ site.data.metrics.professional_team_delivery.value }}** and made recovery transferable rather than dependent on memory.

## Recovery model

Replay is a first-class interface: stable keys, explicit watermarks, partitions that can be replaced without touching neighbours, and a record of rejected input with the reason attached. Runbooks state the decision points and validation queries, not only commands. A person returning months later should be able to tell what is safe to rerun and what result proves recovery.

## Reflection

I would instrument consumers earlier. I have often known a dataset's freshness better than whether anyone still depended on it. Consumer evidence makes retention and deprecation decisions much easier.

I would also write the runbook before the first incident and remove tools sooner. Every engine is a permanent operational obligation. Some of the strongest architecture decisions are deletions.

Four concrete engineering episodes from this platform are written up in public: [a Spark 4 upgrade whose S3A committer wrote nothing](/writing/spark-4-s3a-committer-wrote-nothing/), [a Hive Metastore 4 upgrade whose validator passed a broken clone](/writing/hive-metastore-4-upgrade-validate-said-success/), [moving Spark and Trino off static AWS keys onto IRSA](/writing/removing-static-aws-keys-spark-trino-irsa/), and [porting the Spark 4 Kinesis connector to AWS SDK v2](/writing/spark-4-kinesis-connector-idle-floor/). The [multi-engine failover lab](/work/multi-engine-ha-lab/) is where I keep testing the recovery half on hardware I control, and [the data platform reference architecture](/work/data-platform-architecture/) works through platform selection, contracts, SOC 2 controls and CDC cutover end to end on a reproducible SaaS workload.
