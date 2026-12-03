---
title: Selected work
last_modified_at: 2026-12-03
seo_title: "Data & AI Architecture Case Studies — Basant Bhattarai"
eyebrow: Case studies
headline: "Data platforms, AI systems, and the architecture that keeps them running."
layout: work-index
permalink: /work/
description: "Data and AI architecture case studies: reference architectures, delivered projects, production platform work, open source and measured labs."
# `detail` used to be a row of tool names per capability — four boxes of logos,
# which is the pattern a concrete result statement beats every time. Each line
# now says what the capability actually covers. The tools are on the résumé and
# on each case study, where a reader has asked for that level of detail.
#
# Each signal is also a group on the page: `id` matches the `pillar` of the
# case studies under it, and the hero entry links to that group with a count.
hero_signals:
  - id: data-platforms
    title: "Data platforms"
    detail: "Ingestion, processing and serving at terabyte scale"
  - id: ai-systems
    title: "AI systems"
    detail: "Agents, evaluation, retrieval and applied ML"
  - id: database-lifecycle
    title: "Database lifecycle"
    detail: "Replication, failover, backup and version upgrades"
  - id: system-architecture
    title: "System architecture"
    detail: "Boundaries, contracts and recovery paths"
# The four cases shown large above the catalogue, in two labelled routes: what I
# led in production first (the experience claim a hiring reader checks), then how
# I design a platform. Slugs; an unknown slug renders nothing. They are left out
# of the grouped catalogue below, so no case appears twice in full.
selected:
  - label: "What I led in production"
    cases:
      - data-platform-practice
      - governed-ai-delivery
  - label: "How I design a platform"
    cases:
      - data-platform-architecture
      - ai-platform-architecture
redirect_from:
  - /projects/
---

Two ways in. What I led in production: [rebuilding a data platform for scale and recovery](/work/data-platform-practice/) and [governing AI output before it becomes product state](/work/governed-ai-delivery/). How I design a platform: [a reference architecture](/work/data-platform-architecture/) for a SaaS company leaving Postgres, with Databricks and Snowflake scored on the same workload, the migration rehearsed through cutover and rollback, and the recommendation written for the CTO; and [its AI stage](/work/ai-platform-architecture/). Both are published in full. Then the delivered projects and the rest of the production work. Open source and measured labs follow in each group.
