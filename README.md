# dz-skills

The agent skills I work with every day in Claude Code, Codex and Antigravity:
32 skills, a safety hook and their tests.

Most of them are **adaptations**. I started from public skill collections
([mattpocock/skills](https://github.com/mattpocock/skills),
[garrytan/gstack](https://github.com/garrytan/gstack),
[coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills),
[Donchitos/Claude-Code-Game-Studios](https://github.com/Donchitos/Claude-Code-Game-Studios)
and others), kept the methods that held up in my own projects, and rewrote the
rest. I removed fixed folder layouts, mandatory registries and output quotas, and
added rules that real work kept asking for: verify before claiming, keep measured
checks apart from human review, and never publish, deploy or delete without the
user's go-ahead. A few, such as `dz-screen-parallax`, I wrote from scratch.

Where a skill adapts someone else's work, its folder has a `SOURCES.md` with the
pinned upstream revision and what changed, plus the upstream license under
`licenses/` or `LICENSE`. The full list is in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

I use these across a mix of projects: internal web tools, a Django education
platform, indie games in Unity and Godot, a podcast, and social content. That is
why the set spans code, games and marketing.

## Skills

**Plan and decide**

| Skill | What it does |
|---|---|
| `dz-grill-plan` | Stress-tests an idea or plan through focused decision questions, or drafts a questionnaire for someone else. |
| `dz-research` | Researches a technical, product or market question with current primary sources and explicit uncertainty. |
| `dz-prototype` | Builds the cheapest disposable prototype that answers one specific question. |
| `dz-spec` | Turns an agreed idea into an implementable spec with acceptance criteria, risks and validation. |
| `dz-tickets` | Breaks an approved spec into small vertical tickets with dependencies. |
| `dz-blast-radius` | Assesses the real downstream impact and rollback of a change before migrating, deleting or resetting. |

**Build, test and review**

| Skill | What it does |
|---|---|
| `dz-diagnose` | Diagnoses a reproducible failure before proposing a fix. |
| `dz-tdd-slice` | Implements a small change through red-green-refactor using the cheapest test seam. |
| `dz-review-change` | Reviews a diff for correctness, regression, security and data problems. |
| `dz-qa-pass` | Uses a running app like a user, reports defects with replayable evidence, and optionally fixes them. |
| `dz-test-audit` | Finds low-value, duplicate or implementation-bound tests and proposes what to retire or rewrite. |
| `dz-verify` | Proves or disproves a claim with a baseline, a treatment and an explicit verdict. |
| `dz-cli-design` | Designs or reviews command-line tools meant for people and coding agents. |
| `dz-cook` | Runs a long build-compare-fix loop until a website matches its reference screens, with live browser tests every round. |

**Operate and document**

| Skill | What it does |
|---|---|
| `dz-setup-wizard` | Runs a safe, resumable setup for local dev, hosted services, credentials, DNS or containers. |
| `dz-project-readiness` | Audits whether another agent or developer could pick up and safely run a repository. |
| `dz-technical-writing` | Writes runbooks, tutorials, decision records, status updates and handoffs. |
| `dz-weekly-review` | Reviews a workspace folder: what shipped, what could be lost, stale handoffs, next actions. |

**Games**

| Skill | What it does |
|---|---|
| `dz-game-balance` | Analyzes balance, economies, difficulty and dominant strategies against the intended experience. |
| `dz-game-design-change` | Traces a design change across mechanics, levels, narrative, art, audio, UX and code. |
| `dz-game-playtest` | Plans playtests or interprets observations and recordings to guide iteration. |
| `dz-game-marketing` | Plans or audits marketing for an indie game, especially a Steam release. |
| `dz-pixel-art` | Creates and reviews pixel-art sprites, tiles and icons with editable sources and Godot/Unity exports. |

**Content, video and marketing**

| Skill | What it does |
|---|---|
| `dz-social-content` | Plans or creates social posts, carousels and short-video scripts, often repurposed from recordings. |
| `dz-screen-parallax` | Turns screenshots of a game, site or app into a 2.5D parallax video rendered with Remotion. |
| `dz-technical-illustration` | Creates technical SVG figures and explanatory illustrations. |
| `dz-humanize` | Rewrites prose so it reads as written by a person, in English or Latin American Spanish. |
| `dz-conversion-copy` | Writes or reviews landing pages, offer copy, CTAs and email sequences from verified claims. |
| `dz-campaign-launch` | Plans a campaign or launch with audience, message, assets, channels and measurement. |
| `dz-marketing-context` | Builds a project's marketing context from its existing research and brand sources. |
| `dz-marketing-experiments` | Designs or interprets matched tests of messages, offers and channels. |
| `dz-creator-partnerships` | Researches and briefs influencers, streamers or sponsors for a partnership. |

A related skill for mastering podcast audio lives in its own repository:
[podcast-audio-skill](https://github.com/dzuritaa/podcast-audio-skill).

## The safety hook

[`hooks/dz-guard.py`](hooks/dz-guard.py) is a Claude Code `PreToolUse` hook for the
Bash tool. It denies recursive deletes of system and home roots and force-pushes
to `main`/`master`, and it asks before `git reset --hard`, SQL `DROP`, `docker
compose down -v`, `prisma migrate reset` and similar commands. Add your own
protected folders with `DZ_GUARD_ROOTS` and extra rules in
`~/.config/dz-guard/patterns.txt`. Details and limits: [hooks/README.md](hooks/README.md).

## Install

Link each skill into the folders your tools read:

```sh
git clone https://github.com/dzuritaa/dz-skills.git
cd dz-skills
for s in skills/*/; do
  name=$(basename "$s")
  ln -s "$PWD/$s" ~/.claude/skills/"$name"   # Claude Code
  ln -s "$PWD/$s" ~/.agents/skills/"$name"   # Codex
done
```

Start a new session afterwards. Invoke a skill by name (`/dz-diagnose the build
fails` in Claude Code, `$dz-diagnose ...` in Codex) or just describe the task.
None of them publish, deploy, commit or change external services without your
authorization.

## Tests

```sh
python3 -m unittest discover -s tests/guard
python3 -m unittest discover -s tests/weekly-review
python3 -m unittest discover -s tests/cook
python3 -m unittest discover -s tests/pixel-art -p "test_*.py"
python3 -m unittest tests.screen_parallax.test_scripts
```

Some tests skip when Godot, Unity or Node are not installed.

## License

My own code and text are MIT ([LICENSE](LICENSE)). Adapted material keeps its
upstream license (MIT, Apache-2.0 or as noted), and each skill's `SOURCES.md`
and license files must travel with it.
