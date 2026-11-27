# Claude Code hooks

## dz-guard.py

A `PreToolUse` hook for the Bash tool. It **denies** two catastrophic shapes and **asks** before destructive ones; everything else passes through to the normal permission flow without output.

| Decision | Examples |
|---|---|
| Deny | Recursive delete of `/`, `~`, `$HOME`, `/home`, `/mnt`, `/opt`, `/srv`, `/var` and any folder listed in `DZ_GUARD_ROOTS` (colon-separated); force-push to `main` or `master` (including `+main` refspecs) |
| Ask | Other recursive deletes; force-push to other branches; `git reset --hard`, `checkout .`, `restore .`, `clean -f`, `branch -D`, `stash drop/clear`; SQL `DROP`/`TRUNCATE`; `docker compose down -v`, `docker volume rm/prune`, `docker * prune`; `prisma migrate reset`, `db push --accept-data-loss`; `alembic downgrade`; Django `flush` and `migrate <app> zero`; `dotnet ef database drop`; `railway up/down/delete/redeploy`; `wrangler deploy`; `find -delete`; `mkfs`, `wipefs`, `shred`, `dd of=/dev/…`; `chmod 777` |
| Allow silently | Recursive delete of build caches by relative path only (`node_modules`, `dist`, `build`, `.next`, `__pycache__`, `.venv`, …; `/tmp` or `~/build` still ask); `--force-with-lease`; ordinary commands |

It splits on `;`, `&&`, `||`, `|`, a background `&`, subshells and `bash -c '…'` bodies, ignores redirections, and looks past shell keywords (`do`, `then`, `{`, `!`), `VAR=value` prefixes, wrappers with their options (`sudo -u`, `env -i`, `timeout`, `nice`, `xargs`) and git global options (`git -C dir`, `-c k=v`, `--git-dir`).

It is still string matching, so a command assembled at runtime (variables, `eval`, scripts) can bypass it, and a commit message or `echo` that contains a phrase such as `drop table` will prompt. A force-push with no refspec (`git push --force` while on `main`) asks rather than denies, because the hook does not read the current branch. Treat it as a safety net, not a security boundary. Malformed hook input fails open.

Add personal "ask" rules (Python regular expressions, one per line, `#` comments) in `~/.config/dz-guard/patterns.txt`, for example `\bterraform destroy\b`. Local rules can only add prompts.

Installed in `~/.claude/settings.json`:

```json
{"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command",
  "command": "python3 -I /path/to/dz-skills/hooks/dz-guard.py", "timeout": 10}]}]}}
```

Review or disable it with `/hooks` in Claude Code. Codex and Antigravity do not load it. Tests: `python3 -m unittest discover -s tests/guard -v`.

The protected command families were informed by the `careful` skill in garrytan/gstack at `f0cd9f8c4b453c1eadd714e4149174ee01179eae` (MIT, Copyright (c) 2026 Garry Tan). The script, project-specific rules, deny tier for workspace roots and tests were written locally; no upstream code is included.
