# Sources and local adaptation

Reviewed and adapted on 2026-11-02 from
[Donchitos/Claude-Code-Game-Studios](https://github.com/Donchitos/Claude-Code-Game-Studios).
Pinned revision: `05ad7c8a5b8aa2aa86bbd3439ae7cf7295cac418`.

## Upstream material

- [.claude/skills/balance-check/SKILL.md](https://github.com/Donchitos/Claude-Code-Game-Studios/blob/05ad7c8a5b8aa2aa86bbd3439ae7cf7295cac418/.claude/skills/balance-check/SKILL.md).

## Local adaptation

Retains explicit evidence gaps, comparison against design intent, resource-flow analysis, and conditional dominance checks. Rewrites the workflow to accept any project-native tuning source, nonnumeric mechanics, partial evidence, and project-specific goals. Removes fixed directories, a required registry, model selection, config resolution, and mandatory follow-up prompts.

This is a rewritten workflow for the selected project's goals and existing tools.
It contains no game-specific values or frozen product context. No upstream hooks,
agent hierarchy, project configuration, installer, or runtime is included. The
skill can be used independently; other local skills are optional complements.

## License and maintenance

The upstream material is MIT licensed. The complete copyright and permission
notice is preserved in [LICENSE](LICENSE); keep this file and that notice with
redistributed copies or substantial portions of the adaptation.

Project facts come from the selected project's current sources, not this skill.
Review behavior and local requirements before incorporating upstream changes;
new upstream instructions do not automatically become local requirements.
