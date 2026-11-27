# Sources and local adaptation

Reviewed and adapted on 2026-10-29. The entrypoint and workflow references are
rewritten local adaptations, not a copy of an upstream plugin. No upstream hooks,
connectors, registry runtime, or automated publishing machinery is installed.

## Adaptation

Adds low-volume and nonrandomized alternatives, source/cohort reconciliation, explicit denominators and financial definitions. Omits hard-coded sample-size tables, made-up engagement valuations, and arbitrary ROI-based scale recommendations.

## Pinned sources

### coreyhaines31/marketingskills

- Revision: `0cd9b3a0ef4c411a1d690419ce843f2a1da32cce`.
- License: MIT; full upstream text: [corey.txt](licenses/corey.txt).
- [skills/ab-testing/SKILL.md](https://github.com/coreyhaines31/marketingskills/blob/0cd9b3a0ef4c411a1d690419ce843f2a1da32cce/skills/ab-testing/SKILL.md).

### aaron-he-zhu/aaron-marketing-skills

- Revision: `452f6dc1dacf295e466496336910db1c9a0ef980`.
- License: Apache-2.0; full upstream text: [aaron.txt](licenses/aaron.txt).
- [references/skill-contract.md](https://github.com/aaron-he-zhu/aaron-marketing-skills/blob/452f6dc1dacf295e466496336910db1c9a0ef980/references/skill-contract.md).

Project documents supply brand and product facts at runtime and remain authoritative
in their own repositories. Review changing platform rules at the time of use.
Keep these source and license notices with redistributed adaptations. Validate
behavior before updating upstream methods; a new release is not automatically better.
