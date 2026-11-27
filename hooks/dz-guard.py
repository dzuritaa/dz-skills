#!/usr/bin/env python3
"""Claude Code PreToolUse hook: deny catastrophic shell commands, ask before destructive ones.

Reads the hook JSON on stdin. Prints a permission decision only when a rule matches;
otherwise prints nothing and the normal permission flow continues. Best effort:
string matching cannot see commands assembled at runtime, so this is a safety net,
not a security boundary. Malformed input fails open (exit 0, no decision).

Extra "ask" rules: one Python regular expression per line in
~/.config/dz-guard/patterns.txt (lines starting with # are comments).
Rules there can only add prompts; they cannot remove built-in ones.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shlex
import sys

PROTECTED_ROOTS = {"/", "/*", "~", "~/", "~/*", "$HOME", "${HOME}", "$HOME/", "$HOME/*",
                   "/home", "/mnt", "/opt", "/srv", "/var"}
# Extra roots to deny, separated by ":" (for example your projects folder).
PROTECTED_ROOTS |= {p.rstrip("/") for p in os.environ.get("DZ_GUARD_ROOTS", "").split(":") if p}
SAFE_DELETE = {"node_modules", ".next", "dist", "build", "out", "__pycache__", ".cache",
               ".turbo", "coverage", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".venv",
               "venv", "target", ".parcel-cache", "tmp", ".tmp"}
DEFAULT_BRANCHES = {"main", "master"}

# (regex, reason) pairs checked against each simple command; all produce "ask".
ASK_RULES = [
    (r"\bgit\s+reset\s+(?:\S+\s+)*--hard\b", "git reset --hard discards uncommitted work"),
    (r"\bgit\s+(?:checkout|restore)\s+(?:--\s+)?\.(?:\s|$)", "discards all unstaged changes"),
    (r"\bgit\s+clean\s+(?:\S+\s+)*-\w*f", "git clean -f deletes untracked files"),
    (r"\bgit\s+branch\s+(?:\S+\s+)*-D\b", "force-deletes a branch"),
    (r"\bgit\s+stash\s+(?:clear|drop)\b", "drops stashed work"),
    (r"(?i)\bdrop\s+(?:table|database|schema)\b", "SQL DROP loses data"),
    (r"(?i)\btruncate\s+(?:table\s+)?\w", "SQL TRUNCATE loses data"),
    (r"\bdocker(?:-compose|\s+compose)\s+(?:\S+\s+)*down\s+(?:\S+\s+)*(?:-v|--volumes)\b",
     "compose down -v deletes named volumes (database data)"),
    (r"\bdocker\s+volume\s+(?:rm|remove|prune)\b", "deletes Docker volumes"),
    (r"\bdocker\s+(?:system|image|container|builder|network)\s+prune\b", "prunes Docker resources"),
    (r"\bprisma\s+migrate\s+reset\b", "prisma migrate reset drops the database"),
    (r"\bprisma\s+db\s+push\s+(?:\S+\s+)*--(?:force-reset|accept-data-loss)\b", "prisma db push may drop data"),
    (r"\balembic\s+downgrade\b", "alembic downgrade can drop tables or columns"),
    (r"\bmanage\.py\s+flush\b", "Django flush deletes all rows"),
    (r"\bmanage\.py\s+migrate\s+\w+\s+zero\b", "migrating to zero drops an app's tables"),
    (r"\bdotnet\s+ef\s+database\s+drop\b", "drops the EF Core database"),
    (r"\brailway\s+(?:up|down|delete|redeploy|volume\s+delete)\b", "changes a Railway deployment"),
    (r"\bwrangler\s+(?:pages\s+)?deploy\b", "publishes to Cloudflare"),
    (r"\bfind\b.*\s-delete\b", "find -delete removes matching files"),
    (r"\b(?:mkfs(?:\.\w+)?|wipefs|shred)\b", "destroys disk or file contents"),
    (r"\bdd\b.*\bof=/dev/", "dd writes to a raw device"),
    (r"\bchmod\s+(?:-\w*R\w*\s+)?0?777\b", "makes files world-writable"),
]
COMPILED = [(re.compile(p), why) for p, why in ASK_RULES]
# Command separators, including a lone background `&` but not `2>&1` or `&>file`.
SPLIT = re.compile(r"\|\||&&|;|\||\n|\$\(|`|\(|\)|(?<![<>&])&(?!>)")
KEYWORDS = {"do", "then", "else", "elif", "if", "while", "until", "{", "}", "!"}
# Wrapper -> options that consume the next token.
WRAPPERS = {
    "sudo": {"-u", "-g", "-h", "-p", "-C", "-D", "-r", "-t", "-U", "-T"},
    "doas": {"-u", "-C"},
    "env": {"-u", "-S", "-C", "--unset", "--chdir", "--split-string"},
    "nice": {"-n", "--adjustment"},
    "ionice": {"-c", "-n", "-p", "--class", "--classdata"},
    "timeout": {"-s", "-k", "--signal", "--kill-after"},
    "xargs": {"-n", "-I", "-L", "-P", "-d", "-a", "-s", "-E", "--max-args", "--replace", "--delimiter"},
    "stdbuf": {"-i", "-o", "-e"},
    "nohup": set(), "time": set(), "command": set(), "exec": set(), "builtin": set(),
}
GIT_GLOBAL_WITH_ARG = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--super-prefix"}
REDIRECT = re.compile(r"^(?:\d*|&)(?:>>?|<<?<?|>&|<&)")


def segments(command: str) -> list[str]:
    """Split a shell line into simple commands, also unwrapping `bash -c '...'` bodies."""
    parts = [p.strip() for p in SPLIT.split(command) if p.strip()]
    nested = []
    for part in parts:
        match = re.search(r"\b(?:ba|z|da)?sh\s+-\w*c\s+(['\"])(.*)\1", part)
        if match:
            nested.extend(segments(match.group(2)))
    return parts + nested


def strip_prefixes(tokens: list[str]) -> list[str]:
    """Drop shell keywords, VAR=value assignments and wrapper commands with their options."""
    i = 0
    while i < len(tokens):
        word = tokens[i]
        if word in KEYWORDS or re.fullmatch(r"[A-Za-z_]\w*=.*", word):
            i += 1
            continue
        name = os.path.basename(word)
        if name not in WRAPPERS:
            break
        i += 1
        while i < len(tokens) and (tokens[i].startswith("-") or re.fullmatch(r"[A-Za-z_]\w*=.*", tokens[i])):
            takes_arg = tokens[i] in WRAPPERS[name]
            i += 2 if takes_arg else 1
        if name == "timeout" and i < len(tokens):
            i += 1  # the duration
    return tokens[i:]


def strip_git_globals(tokens: list[str]) -> list[str]:
    """Rewrite `git -C dir -c k=v --git-dir=x push ...` as `git push ...`."""
    if not tokens or os.path.basename(tokens[0]) != "git":
        return tokens
    i = 1
    while i < len(tokens) and tokens[i].startswith("-"):
        i += 2 if tokens[i] in GIT_GLOBAL_WITH_ARG else 1
    return ["git", *tokens[i:]]


def drop_redirections(tokens: list[str]) -> list[str]:
    kept, skip = [], False
    for token in tokens:
        if skip:
            skip = False
            continue
        match = REDIRECT.match(token)
        if match:
            skip = match.end() == len(token)  # operator alone: the next token is its file
            continue
        kept.append(token)
    return kept


def words(segment: str) -> list[str]:
    try:
        tokens = shlex.split(segment, posix=True)
    except ValueError:
        tokens = segment.split()
    return strip_git_globals(strip_prefixes(drop_redirections(tokens)))


def check_rm(tokens: list[str]) -> tuple[str, str] | None:
    if not tokens or tokens[0] not in {"rm", "/bin/rm", "/usr/bin/rm"}:
        return None
    flags = [t for t in tokens[1:] if t.startswith("-") and t != "--"]
    targets = [t for t in tokens[1:] if not t.startswith("-") or t == "-"]
    recursive = any(t in {"--recursive"} or (not t.startswith("--") and re.search(r"[rR]", t)) for t in flags)
    if not recursive:
        return None
    for target in targets:
        if target.rstrip("/") in {t.rstrip("/") for t in PROTECTED_ROOTS} or target in PROTECTED_ROOTS:
            return "deny", f"recursive delete of a protected root ({target})"
        home = os.path.expanduser("~")
        if os.path.normpath(os.path.expanduser(target)) in {home, "/"}:
            return "deny", f"recursive delete of a protected root ({target})"
    def is_local_cache(target: str) -> bool:
        path = Path(target.rstrip("/"))
        relative = not target.startswith(("/", "~", "$")) and ".." not in path.parts
        return relative and path.name in SAFE_DELETE

    if targets and all(is_local_cache(t) for t in targets):
        return None
    return "ask", "recursive delete: " + " ".join(targets or ["(no target)"])


def check_push(tokens: list[str]) -> tuple[str, str] | None:
    if len(tokens) < 2 or tokens[0] != "git" or "push" not in tokens[1:3]:
        return None
    args = tokens[tokens.index("push") + 1:]
    forced = any(a in {"--force", "-f"} or re.fullmatch(r"-[a-zA-Z]*f[a-zA-Z]*", a) for a in args)
    plus_refspec = any(a.startswith("+") for a in args)
    if not (forced or plus_refspec):
        return None
    refs = [a.lstrip("+").split(":")[-1] for a in args if not a.startswith("-")]
    if any(r.removeprefix("refs/heads/") in DEFAULT_BRANCHES for r in refs[1:] or refs):
        return "deny", "force-push to a default branch rewrites shared history"
    return "ask", "force-push rewrites remote history"


def extra_rules() -> list[tuple[re.Pattern, str]]:
    path = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "dz-guard" / "patterns.txt"
    rules = []
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                try:
                    rules.append((re.compile(line), f"matches local rule {line!r}"))
                except re.error:
                    continue
    except OSError:
        pass
    return rules


def evaluate(command: str) -> tuple[str, str] | None:
    """Return ("deny"|"ask", reason) for the most severe match, or None."""
    found = []
    rules = COMPILED + extra_rules()
    for segment in segments(command):
        tokens = words(segment)
        for check in (check_rm, check_push):
            result = check(tokens)
            if result:
                found.append(result)
        normalized = " ".join(tokens) if tokens else segment
        for pattern, why in rules:
            if pattern.search(normalized) or pattern.search(segment):
                found.append(("ask", why))
    if not found:
        return None
    denies = [f for f in found if f[0] == "deny"]
    return denies[0] if denies else found[0]


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        command = payload.get("tool_input", {}).get("command", "")
    except (ValueError, AttributeError):
        return 0
    if payload.get("tool_name") != "Bash" or not isinstance(command, str) or not command.strip():
        return 0
    result = evaluate(command)
    if result:
        decision, reason = result
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision,
            "permissionDecisionReason": f"dz-guard: {reason}",
        }}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
