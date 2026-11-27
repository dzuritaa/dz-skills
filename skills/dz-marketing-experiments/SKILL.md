---
name: dz-marketing-experiments
description: Design or interpret marketing tests of messages, content, offers, channels, and conversion paths. Use for matched content tests, marketing A/B tests, small-audience pilots, or deciding what to repeat from campaign results. For general data cleaning or analytics implementation use the relevant data or engineering workflow.
---

# Marketing experiments

Choose the cheapest credible evidence for the decision. A small audience often
needs interviews, usability checks, or repeated matched content before an A/B test.

## Define the decision

Read the project's context, existing test plan, source data, and known measurement
limitations. State the observation, proposed change, audience, expected mechanism,
primary outcome, and action the result will change. Keep local thresholds labeled
as project decisions; they are not external benchmarks.

Read [measurement.md](references/measurement.md) before interpreting conversions,
engagement, ROI, or joins across platforms. Use available data-quality and analysis
skills when they help, but accept supplied exports and preserve inspectable
calculations when those tools are unavailable.

## Select the method

- **Qualitative test:** test comprehension, objections, trust, or usability with
  actual participants. Separate what people say from what they do and from payment.
- **Matched content:** compare a meaningful angle or format while holding quality,
  channel, timing, and distribution as similar as practical. Repeat across cycles;
  organic exposure is not randomized, and platform delivery remains a confounder.
- **Controlled A/B test:** define the assignment unit, consistent exposure, primary
  metric, baseline, minimum meaningful effect, analysis method, planned sample,
  duration, and stopping rules. Calculate feasibility rather than copying universal
  sample-size tables. Avoid multiple simultaneous changes unless testing a whole
  treatment or a deliberate factorial design whose interpretation is explicit.
- **Operational verification:** if tracking, link loading, or checkout is uncertain,
  verify that path before attributing a weak result to creative or audience choice.

Do not retrofit a significance claim onto a few posts or stop a fixed-horizon test
because an interim result looks favorable. Sequential analysis is valid only when
its method and stopping rule are designed accordingly. Technical or trust harms
can justify stopping early; disclose the effect on interpretation.

## Specify and execute within scope

Record the hypothesis, variants/source versions, audience, distribution conditions,
primary metric with denominator/window, guardrails, sample/duration rationale,
data source, responsible owner, review point, and decision rule. Separate planning
from actual execution; creating a test plan doesn't launch ads or send campaigns.
Implement or run the authorized parts using the user's existing tools.

For a virtual creator, preserve explicit virtual identity in both variants and follow
the project's matched-test plan. For education offers, distinguish learner attention from
verified acquisition and purchase outcomes. For games, distinguish Steam visits,
wishlists, demo engagement, and sales instead of assuming one universal funnel.

## Report what the evidence supports

Show counts, denominators, windows, treatment differences, and uncertainty. Preserve
lost observations, tracking failures, and distribution differences. Report absolute
and relative changes where meaningful; don't manufacture precision from small samples.
Distinguish an observation, an attributed outcome, and a causal finding.

Return a decision: repeat, revise, stop, scale within stated limits, or inconclusive.
Explain the evidence and what could change it. A commercial scale recommendation
needs economics and delivery capacity, not only engagement improvement. Save a
tested lesson to existing context when that maintenance is requested; keep
exploratory observations provisional and avoid duplicating raw datasets.

Provenance and adaptation notes: [SOURCES.md](SOURCES.md).
