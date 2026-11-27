# Measurement contract

Before calculating, identify the unit, event definition, time window, timezone,
source, segment, organic/paid distribution, currency if relevant, and deduplication
key. Missing is not zero. Confirm denominators before comparing rates.

## Avoid misleading joins

- Ad link clicks are not landing-page loads or unique website visitors.
- Profile visits and website visits are different outcomes.
- Events are not necessarily distinct people; repeat submissions may not be new leads.
- Audience/channel totals over different date windows do not form a conversion funnel.
- A missing analytics event is not proof that no registration or sale occurred.
- Prefer reconciled order/payment records for purchases; exclude test records,
  cancellations and refunds as required by the chosen revenue definition.
- Do not sum unique reach across posts and call it campaign unique reach. The same
  person may see several posts. Label a sum as summed per-post reach.
- Aggregate a rate as a ratio of appropriate totals only when those totals represent
  the intended unit. A mean post engagement rate answers a different question from
  a user-level engagement rate.
- Codes and UTMs support attribution with limitations; overlapping sources must not
  claim the same purchase independently when producing a combined total.

## Financial and engagement measures

| Measure | Definition and required inputs |
|---|---|
| Engagements per reach | Specified interactions / reach; define which interactions count. |
| CTR | Specified clicks / corresponding impressions; don't substitute profile visits. |
| Conversion rate | Defined conversions / eligible opportunities in the same cohort/window. |
| CPC | Relevant spend / corresponding clicks; zero clicks makes the ratio undefined. |
| CPA | Relevant acquisition cost / corresponding acquired customers; define attribution. |
| ROAS | Attributed revenue / ad spend, with matching currency/window and revenue basis. |
| Marketing ROI | (Incremental contribution before marketing cost − marketing cost) / marketing cost, with the cost and incrementality basis stated. |

Multiple interactions by one person can make engagements/reach exceed 100%; it is
not automatically an impossible value. A zero denominator makes a rate undefined,
not zero. Separate platform-reported engagement definitions before comparing them.

Do not assign an invented dollar value to a like, save, or share and report it as
actual revenue, ROAS, profit, or ROI. A hypothetical valuation model must remain
explicitly hypothetical and cannot by itself justify scaling spend. ROAS is not
profit: fulfillment, platform fees, returns, and other variable costs may matter.
If incrementality is unknown, report attributed contribution or revenue with that
limitation instead of presenting causal ROI.

## Benchmarks and low volume

Prefer the project's own comparable history. External benchmarks need a dated
source, matching platform/format, audience, market, and denominator. A hard-coded
industry average in a skill is not fresh evidence.

With little traffic, choose directional tests and learning goals. Preserve sample
sizes and distribution conditions. A few buyers may reveal questions to investigate,
but cannot establish lifetime value, the best country, or the cause of non-conversion.
Predefine what would count as enough evidence for a practical next step; do not
confuse that operating rule with statistical confidence.

Only add an uncertainty interval when the sampling unit and statistical model are
defensible. Counts of actions may include repeated actions by a person; they are
not automatically independent binary conversions suitable for a binomial interval.
State the method and assumptions, or report counts and limitations without a
decorative confidence range.
