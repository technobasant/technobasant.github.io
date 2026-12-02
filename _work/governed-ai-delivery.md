---
title: "Turning model output into product state you can audit"
seo_title: "Governed AI Delivery — LangGraph, Google ADK, MCP Case Study"
hook: "A governed analytics workflow with typed state, provenance, evaluation, review, and an honest fallback path."
description: "Case study: a production agentic analytics workflow on LangGraph, Google ADK and MCP, with typed state, provenance, evaluation and an honest fallback path."
date: 2024-02-01
last_modified_at: 2026-12-02
kind: practice
pillar: ai-systems
related: [ai-platform-architecture, governed-agent, evalproof]
order: 2
featured: true
role: "Senior Data Engineer · AI platform architecture"
org: "UXCam"
period: "2024 – present"
team: "Leads a team of 5 engineers; global team across US and EU hours"
scale: "Agentic analytics and LLM video-analysis platforms built into a 100M+ events/day analytics product"
problem: "Useful model responses were not enough: product workflows needed platform-enforced access control and typed records that could be validated, traced, reviewed, corrected, and safely withheld."
decision: "Enforce security, compliance and data access in the platform outside the model; treat generation as candidate state; and require schema validation, provenance, evaluation, and a review or fallback decision before publication."
flow: ai
cover:
  base: "/assets/images/editorial-governed-ai-delivery-v1"
  width: 1600
  height: 900
  alt: "Schematic: five stages from retrieve to persist, with model output generated as a candidate, validated against schema and policy, reviewed by a person, and written to PostgreSQL as the only write"
  caption: "Generation never writes state. A candidate has to survive validation and review before the one step that does."
metrics: [professional_analytics_delivery, professional_manual_effort]
stack: [Python, Pydantic, LangGraph, LangChain, "Google ADK", CrewAI, MCP, Milvus, MLflow, PostgreSQL]
tags: [ai-agents, data-quality, rag]
image: /assets/og/og-agents.png
image_alt: "AI agents in production — Basant Bhattarai"
sitemap:
  changefreq: monthly
  priority: 0.8
---

## Context

This is a governed AI delivery case study. The product goal was not a chat demo. It was a faster analytics workflow that people could use without losing the evidence and reviewability they expected from the underlying data platform.

A model can return fluent prose, but a product workflow needs durable records: typed, queryable, attributable, and correctable. The central design question became **what is allowed to become state**, under which policy, and what happens when the system cannot justify an answer.

## My role

I designed and built the agentic AI platform inside the existing data platform, and the security and state boundary around it: RAG pipelines, MCP tool servers, production agent workflows on LangGraph, LangChain and Google ADK (with CrewAI evaluated on narrower multi-agent prototypes), structured outputs, provenance, evaluation, publication rules, and the path from automated candidate to human-reviewed result. I also designed and built the LLM-based video-analysis platform that watches session recordings and writes a structured description of each as governed product intelligence, and I run the architecture review every new agent workflow passes before production. Most of the architectural work sits at the boundary — security, compliance, and what the platform lets an agent read or write — rather than in the orchestration framework.

## Constraints

- **Security and access cannot live in a prompt.** Agents reach customer data and internal systems only through scoped access the platform enforces.
- **Non-determinism is permanent.** The same input can produce a different candidate after a model or prompt change.
- **Confident wrongness is the dangerous failure.** A fluent answer can pass superficial review while contradicting source data.
- **Analytical claims need evidence.** Every result must retain enough source context to explain and re-evaluate it.
- **Latency and cost are user-visible.** Tool loops and retrieval choices are product decisions, not invisible infrastructure.
- **Automation needs a stopping rule.** Some cases should go to review or return underlying data rather than generate another guess.

## Architecture and state boundary

The workflow separates four states: source context, generated candidate, validated record, and published result. Generation never writes directly into a human-authored field. A schema and policy version travel with the record, along with source references, timestamps, and the path that produced it.

Validation failure is an expected outcome. The system can retry a bounded transformation, present the underlying data, mark the result unavailable, or queue it for review. Each path is explicit; none silently converts uncertainty into success.

Retrieval follows the same data-engineering discipline: versioned documents, metadata filters, known retention, and evaluation against held-out questions. Prompt changes cannot compensate for missing provenance or a polluted index.

### Multimodal session-recording intelligence

The session-recording video-analysis pipeline applies the same boundary to unstructured media. Session recordings vary widely in length and interaction density, so running a multimodal model across unbounded inputs or storing free-form narrative summaries is neither economical nor queryable. Recordings pass deterministic eligibility and input bounds first, and the model emits a versioned structured description contract rather than chat prose.

Downstream product and analytics surfaces read only validated records carrying the schema version, model and prompt provenance, and tenant scope enforced outside the model. Recordings with too little signal or failed validation land in an explicit fallback state rather than fabricating an explanation, and derived descriptions follow the same retention and compliance lifecycle as the underlying session data.

## Decisions and rejected alternatives

| Decision | Alternative rejected | Why | Cost accepted |
|---|---|---|---|
| Parse every candidate into a versioned schema | Store free-form model prose as the result | Downstream code gets a stable contract | Schema changes become migrations |
| Keep generated and human-authored state separate | Merge into one canonical field | Origin and correction history remain recoverable | Consumers handle explicit state |
| Bound multimodal recording inputs and persist structured descriptions | Run unbounded video prompts and store narrative text | Predictable unit economics, queryable product intelligence, and enforceable retention | Eligibility rules and fallback states to maintain |
| Attach source references and pipeline versions | Keep only the final answer | Claims can be inspected and cohorts re-evaluated | More storage and metadata |
| Evaluate before rollout and after surprises | Rely on prompt review and spot checks | Regressions become measurable and attributable | Evaluation sets need maintenance |
| Design review and fallback before automation | Add human review after failures appear | The product stays useful when confidence is low | Some cases complete more slowly |
{: .case-decisions aria-label="Governed AI decisions and rejected alternatives" }

## Outcomes

The workflow improved analytics delivery time by **{{ site.data.metrics.professional_analytics_delivery.value }}** and reduced analyst manual effort by **{{ site.data.metrics.professional_manual_effort.value }}**. Those gains matter because the controls remained part of the path: typed output, source evidence, evaluation, review, and fallback were not removed to make the number look better.

The system also established a reusable operating pattern for AI features: generated content is candidate state; policy decides whether it becomes product state.

## Failure and recovery

If parsing fails, the raw candidate and validation reason remain inspectable. If evidence is missing or the policy threshold is not met, the workflow does not publish. If a model, prompt, or source changes, the versioned provenance supports cohort re-evaluation instead of manual guesswork.

Recovery therefore means more than retrying an API call. It means restoring a defensible record or declining to create one.

## Reflection

I would build the evaluation set before the first release. Early feature churn makes a stable test set feel premature; in practice, that is when its baseline is most valuable.

I would also decide the human-review path during product design, not after implementation. Retrofitting review into a workflow that assumed full automation is much harder than designing the decision point and using it selectively.

The most important judgment is still when not to use a model. A deterministic rule that is right every time is cheaper, faster, and easier to operate.

The same control boundary is built end to end and measured in the open so every control can be inspected and re-run: [ai-platform-architecture](/work/ai-platform-architecture/) measures [tenant isolation](/writing/prompt-is-not-tenant-isolation/), [semantic layers](/writing/semantic-layer-mattered-more-than-the-model/) and cost across three models and Genie, [governed-agent](/work/governed-agent/) puts [the candidate-to-review publication boundary](/writing/agent-measured-by-what-it-publishes/) under a 54-question golden set, and [evalproof](/work/evalproof/) gates changes on [paired statistical evidence](/writing/eval-score-drop-twelve-answers/). The broader operating model is written up in [the data platform is part of the product](/writing/building-data-platforms-and-ai-products/) and [owned, dated knowledge for agents](/writing/knowledge-for-agents-needs-owners-and-dates/).
