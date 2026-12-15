"""Windowless local equivalents of the repository's required checks."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROOF = Path(__file__).resolve().parent / (sys.argv[1] if len(sys.argv) > 1 else "checks")


def main():
    PROOF.mkdir()
    (ROOT / ".pytest_cache").mkdir(exist_ok=True)
    python = ROOT / ".venv/dev/Scripts/python.exe"
    environment = {key: value for key, value in os.environ.items()
                   if not any(word in key.upper() for word in ("KEY", "TOKEN", "SECRET", "PASSWORD"))
                   and not key.upper().startswith(("AGENTGUARD_", "GIT_CONFIG_"))}
    environment.update(PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTHONPATH=str(ROOT / "sdk"),
                       PYTHONIOENCODING="utf-8", GH_TELEMETRY="false")
    commands = [
        [sys.executable, "-m", "venv", str(python.parent.parent)],
        [str(python), "-I", "-m", "pip", "--isolated", "install", "--disable-pip-version-check",
         "--index-url", "https://pypi.org/simple", "--require-hashes", "-r", ".github/requirements/ci-tools.txt"],
        [str(python), "-m", "pytest", "sdk/tests/test_release_example.py", "-q", "-p", "no:cacheprovider",
         "--basetemp=.pytest_cache/published-focused"],
        [str(python), "-m", "ruff", "check", "sdk/agentguard/", "scripts/generate_pypi_readme.py",
         "scripts/sdk_preflight.py", "scripts/sdk_release_guard.py", "scripts/ci_tools_requirements_guard.py",
         "scripts/review_readiness_guard.py", "scripts/live_cost_reconcile.py", "scripts/check_ci_results.py",
         "sdk/tests/test_ci_results.py", "scripts/verify_release_example.py", "sdk/tests/test_release_example.py"],
        [str(python), "scripts/ci_tools_requirements_guard.py"],
        [str(python), "scripts/review_readiness_guard.py"],
        [str(python), "scripts/generate_pypi_readme.py", "--check"],
        [str(python), "scripts/sdk_release_guard.py"],
        [str(python), "scripts/check_docs.py", "--repository", "agent47"],
        [str(python), "-m", "bandit", "-r", "sdk/agentguard/", "-s", "B101,B110,B112,B311", "-q"],
        [str(python), "-m", "pytest", "sdk/tests/", "-q", "-p", "pytest_cov", "-p", "no:cacheprovider",
         "--basetemp=.pytest_cache/published-full", "--cov=agentguard", "--cov-report=term-missing", "--cov-fail-under=80"],
        ["npm.cmd", "--prefix", "mcp-server", "ci", "--ignore-scripts"],
        ["npm.cmd", "--prefix", "mcp-server", "test"],
    ]
    records = []
    for number, command in enumerate(commands, 1):
        if len(sys.argv) > 2 and number < int(sys.argv[2]):
            continue
        print(f"{number:02d} running: {' '.join(command[:5])}", flush=True)
        result = subprocess.run(command, cwd=ROOT, env=environment, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=1800,
                                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        (PROOF / f"{number:02d}-stdout.txt").write_text(result.stdout, encoding="utf-8")
        (PROOF / f"{number:02d}-stderr.txt").write_text(result.stderr, encoding="utf-8")
        records.append({"argv": command, "exit_code": result.returncode})
        (PROOF / "commands.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
        print(f"{number:02d} exit: {result.returncode}", flush=True)
        if result.returncode:
            print(result.stdout[-4000:] + result.stderr[-1500:], flush=True)
            return result.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
