"""Regression tests for hooks/dz-guard.py. Run: python3 -m unittest discover -s tests/guard -v"""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HOOK = Path(__file__).resolve().parents[2] / "hooks" / "dz-guard.py"
spec = importlib.util.spec_from_file_location("dz_guard", HOOK)
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


def decision(command):
    result = guard.evaluate(command)
    return result[0] if result else None


class Deny(unittest.TestCase):
    def test_catastrophic_deletes(self):
        for cmd in ["rm -rf /", "rm -rf ~", "rm -fr $HOME", "sudo rm -rf /*", "rm -r -f ~/",
                    "rm -rf /mnt", "cd /tmp && rm -rf /"]:
            self.assertEqual(decision(cmd), "deny", cmd)

    def test_force_push_default_branch(self):
        for cmd in ["git push --force origin main", "git push -f origin master",
                    "git push origin +main", "git push -uf origin HEAD:main"]:
            self.assertEqual(decision(cmd), "deny", cmd)

    def test_nested_shell(self):
        self.assertEqual(decision("bash -c 'rm -rf ~'"), "deny")

    # Regression: bypasses found by the 2026-11-10 forward review of the diff.
    def test_shell_syntax_and_wrappers(self):
        for cmd in ["for d in a; do rm -rf ~; done", "if true; then rm -rf /; fi", "sleep 1 & rm -rf ~",
                    "sudo -u root rm -rf /", "env -i PATH=/bin rm -rf ~", "timeout 5 rm -rf ~",
                    "nice -n 10 rm -rf /", "{ rm -rf ~; }", "! rm -rf /"]:
            self.assertEqual(decision(cmd), "deny", cmd)

    def test_git_global_options(self):
        for cmd in ["git -C repo push --force origin main", "git -c user.name=x push -f origin master",
                    "git --git-dir=.git push origin +main"]:
            self.assertEqual(decision(cmd), "deny", cmd)


class Ask(unittest.TestCase):
    def test_destructive_commands(self):
        for cmd in [
            "rm -rf src", "rm -r data/ node_modules", "git push --force origin feature",
            "git reset --hard HEAD~2", "git checkout -- .", "git restore .", "git clean -fdx",
            "git branch -D old", "psql -c 'DROP TABLE users'", "echo 'truncate orders;' | psql",
            "docker compose down -v", "docker-compose -f prod.yml down --volumes",
            "docker volume rm app_pgdata", "docker system prune -a",
            "npx prisma migrate reset", "npx prisma db push --accept-data-loss",
            "uv run alembic downgrade -1", "python manage.py flush --noinput",
            "python manage.py migrate leads zero", "dotnet ef database drop -f",
            "railway up", "npx wrangler pages deploy dist", "find . -name '*.log' -delete",
        ]:
            self.assertEqual(decision(cmd), "ask", cmd)

    def test_git_global_options_and_absolute_cache_names(self):
        for cmd in ["git -C repo reset --hard", "git -C a/b clean -fd", "git -C repo push --force origin feat",
                    "rm -rf /tmp", "rm -rf ~/build", "rm -rf /srv/app/target", "rm -rf ../dist"]:
            self.assertEqual(decision(cmd), "ask", cmd)


class Allow(unittest.TestCase):
    def test_redirections_do_not_count_as_targets(self):
        for cmd in ["rm -rf node_modules >/dev/null 2>&1", "rm -rf dist 2>/dev/null", "npm run build &> build.log"]:
            self.assertIsNone(guard.evaluate(cmd), cmd)

    def test_ordinary_and_safe_commands(self):
        for cmd in [
            "ls -la", "git status", "git push origin main", "git push --force-with-lease origin feature",
            "rm file.txt", "rm -rf node_modules", "rm -rf dist build .next", "rm -rf ./__pycache__",
            "docker compose down", "docker compose up -d", "git checkout main", "git restore --staged a.py",
            "grep -r 'drop' src", "npx prisma migrate dev", "python manage.py migrate",
            "echo 'remember to reset --hard later'",
        ]:
            self.assertIsNone(guard.evaluate(cmd), cmd)


class HookProtocol(unittest.TestCase):
    def run_hook(self, payload, env=None):
        return subprocess.run([sys.executable, "-I", str(HOOK)], input=payload, text=True,
                              capture_output=True, env=env, check=False)

    def test_emits_nested_decision(self):
        out = self.run_hook(json.dumps({"tool_name": "Bash", "tool_input": {"command": "rm -rf ~"}}))
        self.assertEqual(out.returncode, 0)
        data = json.loads(out.stdout)["hookSpecificOutput"]
        self.assertEqual((data["hookEventName"], data["permissionDecision"]), ("PreToolUse", "deny"))

    def test_silent_when_safe_or_malformed(self):
        for payload in ['{"tool_name":"Bash","tool_input":{"command":"ls"}}', "not json",
                        '{"tool_name":"Edit","tool_input":{"file_path":"x"}}']:
            out = self.run_hook(payload)
            self.assertEqual((out.returncode, out.stdout), (0, ""), payload)

    def test_local_rules_only_add_prompts(self):
        with tempfile.TemporaryDirectory() as config:
            (Path(config) / "dz-guard").mkdir()
            (Path(config) / "dz-guard" / "patterns.txt").write_text("# comment\n[invalid\n\\bterraform destroy\\b\n")
            env = {"XDG_CONFIG_HOME": config, "PATH": "/usr/bin:/bin", "HOME": config}
            out = self.run_hook(json.dumps({"tool_name": "Bash", "tool_input": {"command": "terraform destroy"}}), env)
            self.assertEqual(json.loads(out.stdout)["hookSpecificOutput"]["permissionDecision"], "ask")


if __name__ == "__main__":
    unittest.main()
