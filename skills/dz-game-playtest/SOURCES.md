# Sources and local adaptation

Reviewed and adapted on 2026-11-02 from
[Donchitos/Claude-Code-Game-Studios](https://github.com/Donchitos/Claude-Code-Game-Studios).
Pinned revision: `05ad7c8a5b8aa2aa86bbd3439ae7cf7295cac418`.

## Upstream material

- [.claude/skills/playtest-report/SKILL.md](https://github.com/Donchitos/Claude-Code-Game-Studios/blob/05ad7c8a5b8aa2aa86bbd3439ae7cf7295cac418/.claude/skills/playtest-report/SKILL.md).
- [.claude/skills/story-done/SKILL.md](https://github.com/Donchitos/Claude-Code-Game-Studios/blob/05ad7c8a5b8aa2aa86bbd3439ae7cf7295cac418/.claude/skills/story-done/SKILL.md).

## Local adaptation

Retains structured observations, separation of defects from experience issues, and evidence for visible behavior. Rewrites the workflow around planning or analyzing the requested session, neutral observation, missing-log coverage, and limits of causal claims. Removes fixed report templates and paths, director review, automatic task closure, and mandatory screenshots or sign-offs unrelated to the claim.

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
