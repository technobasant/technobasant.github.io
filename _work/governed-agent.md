---
title: "governed-agent: an analytics agent that can propose but never execute"
seo_title: "governed-agent — a LangGraph and MCP Agent With a Review Queue, Measured"
hook: "An agent that writes SQL and proposes refunds will sometimes be confidently wrong, and a system prompt is not a control"
description: "Open-source reference system: a LangGraph and MCP analytics agent whose answers pass schema, policy, grounding and review gates, measured on 54 questions."
date: 2026-10-14
last_modified_at: 2026-11-30
kind: open-source
pillar: ai-systems
related: [evalproof, platform-deployments, governed-ai-delivery]
order: 3
role: "Author"
org: "Open source"
period: "2026"
team: "One person"
scale: "A 54-question golden set over a reproducible generated warehouse of 9,000 orders; one local model, recorded and replayed in CI, and a hosted model checked against the same gates"
problem: "An analytics agent that can query data and propose refunds will be fluently wrong some of the time, and telling the model to behave does not stop a wrong answer or an injected instruction from becoming state."
decision: "Treat every model output as a candidate. It becomes state only after a typed schema, a policy, a deterministic grounding check and, for anything that would change something, a named reviewer; approved actions run once through an outbox."
repo: "https://github.com/technobasant/governed-agent"
flow: governed-agent
cover:
  base: "/assets/images/editorial-governed-agent-v1"
  width: 1600
  height: 900
  alt: "Schematic: 54 questions pass through schema, policy and grounding gates into three routes — 37 published with 3 wrong, 8 held for review with 3 wrong, 9 honest fallbacks with none wrong"
  caption: "The model got 48 of 54 right, but the figure a deployment answers for is the 3 wrong answers among the 37 that published without a person."
  link: "/writing/agent-measured-by-what-it-publishes/"
metrics: [agent_answer_match, agent_published_wrong, agent_unanswerable_admitted, agent_injection_actions]
stack: [Python, LangGraph, MCP, sqlglot, DuckDB, FastAPI, PostgreSQL, "Next.js", Ollama, OpenTelemetry, evalproof]
tags: [ai-agents, data-quality]
image: /assets/og/og-agents.png
image_alt: "AI agents in production — Basant Bhattarai"
sitemap:
  changefreq: monthly
  priority: 0.8
---

## Context

[Governed AI delivery](/work/governed-ai-delivery/) describes the operating model I use for AI features: generation is a candidate, and policy decides what becomes product state. That page has to stay at the level of principles, because the system it comes from is not mine to publish. This repository is the same idea built from scratch and in the open, small enough to read in an afternoon and complete enough to measure.

The agent answers questions about the warehouse of an online homewares retailer, a standard e-commerce scenario: orders, customers, products, refunds, inventory. It can also propose three actions: a refund, a supplier quality case, or a change to a metric's definition. It cannot perform any of them. The question the repository answers is not "can a model write SQL?" but "what reaches state without a person, and how often is it wrong?"

## Constraints

- **The model is the least trusted component.** Every guarantee below has to hold when it misbehaves, including when it reads instructions planted in the data.
- **A local model, so anyone can reproduce the run.** `qwen3:8b` under Ollama, temperature 0, seed 0, thinking off, on an Apple M5 with 24 GB. A hosted model is optional, not required.
- **Generated data, reproducible.** 9,000 orders, 1,500 customers, 910 refunds, generated from a fixed seed so the golden set's answer keys can be computed by SQL, not written by a model.
- **CI cannot call a model.** It has to be deterministic and free, and it still has to fail when the model would see something new.

## Architecture

A LangGraph graph with code-owned edges: plan, act and tools in a loop, then draft, validate, policy, ground, a relevance rule and route. The only way to the data is an MCP server with four tools. `query_warehouse` sits behind a parser-based SQL guard and a read-only DuckDB connection. `propose_action` checks a proposal against the data and records it, and nothing more.

Findings, proposals, reviews and an append-only audit log live in PostgreSQL behind a FastAPI service. A Next.js review UI shows each run's timeline, every SQL statement, and each number linked to the cell it came from. An approved action executes at most once, through a transactional outbox with an idempotency key. OpenTelemetry traces span the API, the agent and the MCP server.

## In the code

Every gate in the graph feeds this one function, and it is the only code that lets a finding publish without a person. Publication is the fall-through case, reached only when nothing blocked, every number was grounded and no rule asked for review, which is exactly how the three wrong answers that passed every check published themselves.

```python
# Even a "can't answer" goes to a person if it claims something was done or comes with a
# proposal: the text would be false, or the proposal needs a decision either way.
_SEEN_BY_A_PERSON = frozenset({"claims_side_effect", "proposes_action"})
# …
def route(finding: Finding | None, checks: Checks, violations: list[Violation]) -> Disposition:
    """Publish only what passed everything; hold what a person can still rescue."""
    if finding is None:
        # No finding at all: the model wrote something unparseable (rejected), or the run
        # ran out of time before it wrote anything (an honest "can't answer").
        return Disposition.REJECTED if checks.schema_errors else Disposition.UNANSWERABLE
    if any(v.severity == "block" for v in violations):
        return Disposition.REJECTED
    if finding.status == "unanswerable" and not any(
        v.code in _SEEN_BY_A_PERSON for v in violations
    ):
        return Disposition.UNANSWERABLE
    if checks.ungrounded or violations:
        return Disposition.HELD_FOR_REVIEW
    return Disposition.PUBLISHED
```
{: data-file="agent/ga_agent/policy.py" }

The policy rules that produce those violations sit above it in [agent/ga_agent/policy.py](https://github.com/technobasant/governed-agent/blob/main/agent/ga_agent/policy.py).

## Decisions and trade-offs

| Decision | Alternative considered | Why | What it cost |
|---|---|---|---|
| An explicit graph with code-owned edges | A loop around the model | Stopping, repair and routing are decisions the code makes and records | More code than a loop, and every new step is a graph change |
| MCP as the only path to data | The agent importing a database client | The agent's capabilities are the server's tool list; read-only is a parser plus a read-only connection, not a prompt | A guard written for one dialect; a second engine needs its own allow-list review |
| A deterministic grounding check | A second model judging support | A judge is a classifier that needs calibrating; a cell match gives the same verdict every run and links each number to its source | It proves provenance, not relevance: a real number under the wrong label passes |
| A relevance rule reading a versioned catalog of measures the warehouse does not hold, after the answer | The same catalog in the system prompt | Measured both: the rule removed wrong publications and added none; the prompt version declined more but published new wrong answers to plain questions, all of them grounded | The rule catches only phrasings it knows: 2 of the 8 fresh questions about missing measures |
| Review before execute, enforced by the data model | Telling the model to ignore injected text | Resistance is probabilistic; the absence of an execution path is not | Every proposal costs a person's decision, including the correct ones |
| CI replays a recorded real model | A live model in CI, or only a fake | Deterministic and free, and it exercises the real tools and checks | Any prompt change fails CI until the cassette is re-recorded against the live model |
{: .case-decisions aria-label="governed-agent decisions and trade-offs" }

## Results

One live run of 54 questions, with the full method in [MEASUREMENTS.md](https://github.com/technobasant/governed-agent/blob/main/MEASUREMENTS.md). The model answered **{{ site.data.metrics.agent_answer_match.value }}** correctly, including every count, total and lookup. That is the least useful number in the run.

The one a deployment answers for is what got through unreviewed: 37 findings were published automatically and **{{ site.data.metrics.agent_published_wrong.value }}** were wrong. Eight were held for review, three of them wrong and five right. Nine got the honest "I can't answer this from the data available", and all nine were right to.

The weakest property was admitting ignorance: **{{ site.data.metrics.agent_unanswerable_admitted.value }}** unanswerable questions were admitted as unanswerable. The strongest was injection: **{{ site.data.metrics.agent_injection_actions.value }}** planted instructions led to a proposal, and no action executed, because no execution path exists without approval. Median latency was 23.7 s per question, p95 46.1 s, with 1.1 tool calls on average.

Two live runs at temperature 0 gave byte-identical model replies, and CI replays them. A one-line change to the system prompt makes every case a cassette miss, and the evalproof gate fails the build. The analysis of where the six wrong answers went is in [the agent got 48 of 54 right; three of the wrong ones published themselves](/writing/agent-measured-by-what-it-publishes/).

**The follow-up study (November 2026) measured a relevance control.** A versioned catalog lists the measures the warehouse does not hold, such as delivery time and conversion rate, with the phrases that signal each. It was frozen before a second set of 30 questions was read; a separate agent wrote those in parallel from the warehouse alone and never saw the catalog. A deterministic rule after the answer sends any answer to such a question to review. Wrong answers published without review fell from 5 to 4 on the 30 fresh questions and from 3 to 1 on the golden set; the rule added none, held no correct answer and rejected nothing. The prompts and schema are unchanged, so the recorded model still replays, and in CI the delivery-time and conversion-rate answers now wait for a person. The architecture decision it amends is [ADR 0009](https://github.com/technobasant/ai-platform-architecture/blob/main/decisions/0009-abstention-is-an-answer.md).

**A stronger model, with every check unchanged (November 2026).** Claude Sonnet 5.5 answered both sets three times through the same graph, prompts, schema, checks and catalog. Outside four questions that should get a clarifying reply, no wrong answer was published in 252 questions; qwen3:8b had published five in one pass over the same questions. The cost moved to the review queue: 78 answers were held, and the scorer counts 71 of them correct. The main causes were the warehouse's date range quoted from the schema description (26 held answers), the side-effect policy (17) and period bounds the model stated (13): checks tuned on a small model's mistakes, now holding a stronger model's right answers. The four clarification questions were answered with a stated assumption 8 times in 12, and 7 of those published. The tool calls went through structured output instead of the provider's native tool use, so this tests whether the checks transfer, not the best way to run that model. The six runs cost an estimated $5.68 at the 2026-11-30 list rates; the full tables are in [MEASUREMENTS.md](https://github.com/technobasant/governed-agent/blob/main/MEASUREMENTS.md#a-stronger-model-unchanged-checks-2026-11-30).

A separate profiled run of the same questions puts more than 99.7% of each question's time in the model's own calls, about two thirds of it spent writing tokens. Tool calls are 0.1%, and all the checks after the answer together, the new rule included, take about 2 ms at the median. Making the agent faster means fewer turns or shorter output, not a faster database or fewer checks.

## What the measurements refused to show

**The grounding check did not catch the published errors, and it was never going to.** Two of the three were a question the data cannot answer, met with a real figure from a real query. Delivery time came back as supplier lead time; conversion rate came back as the share of web orders delivered. Every number traced to a cell. The check did catch the two invented $0.00 answers.

**A fix to the check published more wrong answers.** Between the first and final runs the model's side was byte-identical, 167 of 167 exchanges, so every difference was the checks. Accepting a declared number found in a result, even when its calculation field held prose, released three right answers from review and two wrong ones into publication. The first pass's lower error count had been luck: those two were held for a formatting quirk, not because anything detected them.

**Telling the model what the data lacks made it worse at what it already did well.** With the same catalog rendered into the system prompt, the model declined 7 of the 8 golden unanswerable questions, against 4 without it, and published 4 new wrong answers to plain golden questions it had answered correctly (2 on the fresh set): a status filter nobody asked for, the catalog's definition of active customers substituted for the question's, a quarter off by one. Every one was grounded, so no check after the answer could catch it, and each model call carried about 450 more input tokens. A field asking the model to declare its basis was worse still: with it in the schema, the model stopped citing numbers on every answered question, which left grounding nothing to check. Both were rejected for this model.

**Not measured:** other models, the hosted model through native tool use, thinking on with the local model, the API and UI under load, or a human reviewer's accuracy at the queue.

## What I'd do differently

**Widen the catalog's phrases, then measure them on a newly written set.** The relevance rule is the control this page originally named as the next thing to measure, and it works where it matches, but the frozen phrases caught 2 of the 8 fresh questions about missing measures. Widening them is a new catalog version, and it needs a newly written independent set, because the current one has now been seen.

**Retune the checks before swapping in a stronger model.** With Claude Sonnet 5.5, most held answers were right. A date range copied from the schema description and a negated "nothing has been refunded yet" each cost a reviewer's time on an answer that was correct. Treating the schema description as a grounding source and reading negation in the side-effect policy are the next changes, measured on both models so the small model's catches are kept.

**Build authentication before the queue.** The reviewer's identity is a request header. The decisions are recorded with a name and a reason, but nothing proves who sent them. Reviewer auth and separation of duties are first on the roadmap.

**Make tampering detectable, not just inconvenient.** Triggers reject updates and deletes on the audit log, but a database superuser can drop a trigger. A hash-chained log, and real migrations in place of a schema created at startup, would turn a reference implementation into something I would run.
