---
title: Work with me
last_modified_at: 2026-12-01
seo_title: "Data & AI Architecture Consulting — Basant Bhattarai"
eyebrow: "Consulting, contract or full-time"
headline: "Data and AI architecture across the whole platform: reviewed, chosen and built."
hero_code: "SCOPE / DECIDE"
page_class: page-hire
permalink: /hire/
description: "Data & AI architecture, 9+ years in industry: reviews, platform selection, migrations, governance, SOC 2, AI built in. Consulting, contract or full-time."
lede: "Architecture reviews, platform selection, migrations, governance and SOC 2, and AI built into the platform: each engagement ends in documents you keep."
---

I bring 9+ years in industry; today I own the architecture of a data platform handling {{ site.data.metrics.professional_daily_processing.value }} and {{ site.data.metrics.professional_event_volume.value }} events a day, and lead a team of five engineers. I work with one team at a time and stay long enough to see its decisions through: reviewed, chosen, built, and handed over to the people who will run them.

<p class="page-actions"><a class="btn btn--primary" href="#hire-form">Send a briefing</a> <a class="btn btn--ghost" href="mailto:contact@basantbhattarai.com.np?subject=Consulting%20enquiry">Email instead</a> <span>{{ site.data.availability.headline }} · {{ site.data.availability.response }}</span></p>

## Engagements

Each one ends in written deliverables you keep, and in a full-time role it is the work I would lead. The samples are public, so you can read the kind of document you would get before you write to me.

<div class="engagement-grid is-wide">
{% for e in site.data.availability.engagements %}
<article class="engagement-card">
  <span aria-hidden="true">0{{ forloop.index }}</span>
  <h3>{{ e.title }}</h3>
  {%- if e.for %}<p class="engagement-card__for">{{ e.for }}</p>{% endif %}
  <p>{{ e.blurb }}</p>
  {%- if e.shape %}<p class="engagement-card__terms"><strong>How it runs.</strong> {{ e.shape }}</p>{% endif %}
  {%- if e.accepted %}<p class="engagement-card__terms"><strong>Done when.</strong> {{ e.accepted }}</p>{% endif %}
  {%- if e.samples %}
  <ul class="engagement-card__samples" aria-label="Public samples">
    {%- for s in e.samples %}
    <li><a href="{{ s.url | relative_url }}">{{ s.label }}</a></li>
    {%- endfor %}
  </ul>
  {%- endif %}
</article>
{% endfor %}
</div>

## Where most engagements start

A company that has not yet decided to build usually starts with a three-week assessment. It answers one question: should analytics move off the product database, onto what, in what order and at what monthly cost, and what would a proof of concept have to show before anyone signs a contract?

- **What you provide.** An hour each with the CTO, finance, the data lead, security and product engineering; read access to the database's statistics and slow-query log, the BI tool's query log and the cloud bill. No customer data.
- **What you keep.** Everything is written in your repository from day one: the current state measured from the logs, requirements with targets, the options and a cost model you can change, decision records, a risk register with owners, a roadmap, the proof-of-concept plan with its scoring rule, and a one-page recommendation.
- **How it ends.** Your owner presents the recommendation to the CTO, and I answer only what they cannot.
- **What it leaves out.** The proof of concept itself, building or migrating anything, and vendor negotiation.

[The full scope, with its risks](https://github.com/technobasant/data-platform-architecture/blob/main/docs/18-first-assessment.md) · [what it produces, worked end to end](/work/data-platform-architecture/)

## Availability

**{{ site.data.availability.headline }}.** {{ site.data.availability.coverage }}.

I work a shifted day by design. {{ site.data.availability.detail }} Real overlap with your team, not asynchronous-only.

*Availability updated {{ site.data.availability.updated | date: "%B %-d, %Y" }}. If this page says one thing and my reply says another, believe the reply — but I keep this line current.*

## How a consulting or contract engagement runs

1. **Briefing.** The form below, or a 30-minute call: what breaks or what has to be decided, and what cannot change.
2. **Written proposal.** The scope, the deliverables, and how we will both know it worked.
3. **Weekly readouts** to the person who will make the decision, so nothing arrives as a surprise at the end.
4. **Handover.** Documents, decision records, runbooks and named owners, so the work survives without me.

## How to start

Hiring for a full-time role? Email the role and the team, or use the form. The form emails me. GitHub Pages never sees what you type. Name, email, and what is breaking are required; the other two questions make the first reply useful. Repositories and diagrams are welcome, never required.

{% include hire-form.html %}

## What I don't do

Declining the wrong work early is cheaper for both of us than discovering the mismatch in week three.

{% for item in site.data.availability.not_doing %}
- {{ item }}
{%- endfor %}
{: .decline-list }

## What I commit to

{{ site.data.availability.response }} I will tell you when a problem does not need me, or needs a different specialist, and I will say what I think you should do instead.

Work I do ships with the things that make it survivable without me: runbooks, named dataset owners, freshness objectives, and a cost model your finance team can read.
