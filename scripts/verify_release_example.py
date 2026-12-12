"""Verify the published wheel's offline example before release distribution."""
import argparse
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from send_release_email import REPOSITORY, build_payload, get_json

EVENTS = {"guard.budget_exceeded", "guard.loop_detected", "guard.retry_limit_exceeded"}
ROOT = Path(__file__).resolve().parents[1]
README_EXAMPLES = {
    "Stop before a third call": "Stopped before call 3",
    "Stop a reworded loop": "Stopped before search 3",
}


def run(command, cwd):
    environment = {key: value for key, value in os.environ.items()
                   if not any(word in key.upper() for word in ("KEY", "TOKEN", "SECRET", "PASSWORD"))
                   # Remove injected Git config as a group: retaining COUNT
                   # while dropping KEY_n makes any child git command fail.
                   and not key.upper().startswith(("AGENTGUARD_", "GIT_CONFIG_"))}
    return subprocess.run(command, cwd=cwd, env=environment, check=True, capture_output=True, text=True,
                          timeout=120, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)


def offline_code(code):
    """Refuse socket connections in the exact installed-package example process."""
    return (
        "import socket\n"
        "def offline(*args, **kwargs):\n    raise RuntimeError('Offline example attempted network access')\n"
        "socket.socket.connect = offline\nsocket.create_connection = offline\n"
        "socket.socket.connect_ex = offline\n"
        + code
    )


def readme_example(title, readme):
    section = re.search(r"^### " + re.escape(title) + r"\s*\n(.*?)(?=^### |^## |\Z)",
                        readme, re.MULTILINE | re.DOTALL)
    blocks = re.findall(r"^```python\s*\n(.*?)^```", section[1] if section else "",
                        re.MULTILINE | re.DOTALL)
    if len(blocks) != 1:
        raise ValueError(f"Expected one Python example under {title!r}")
    return blocks[0]


def verify_readme_examples(python, root):
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for title, expected in README_EXAMPLES.items():
        code = readme_example(title, readme)
        result = run([str(python), "-I", "-c", offline_code(code)], root)
        if expected not in result.stdout:
            raise ValueError(f"README example {title!r} did not demonstrate its stop")


def offline_cli(python, root, *args):
    code = ("import runpy, sys\n" + f"sys.argv = {['agentguard', *args]!r}\n"
            "runpy.run_module('agentguard.cli', run_name='__main__')\n")
    return run([str(python), "-I", "-c", offline_code(code)], root)


def validate_events(rows):
    names = {row.get("name") for row in rows}
    if not EVENTS.issubset(names):
        raise ValueError("Published demo did not produce all three guard stop events")


def verify_wheel(tag):
    if not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        raise ValueError("A stable release tag is required")
    with tempfile.TemporaryDirectory(prefix="agentguard-release-") as folder:
        root = Path(folder)
        run([sys.executable, "-m", "venv", str(root / "venv")], root)
        python = root / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        run([str(python), "-I", "-m", "pip", "--isolated", "install", "--disable-pip-version-check",
             "--index-url", "https://pypi.org/simple", "--only-binary=:all:", "--no-deps",
             "--report", str(root / "install-report.json"),
             f"agentguard47=={tag[1:]}"], root)
        offline_cli(python, root, "doctor")
        # Exercise the public CLI, not an editable checkout. Refuse Python socket
        # connections while the offline demo runs. No provider credentials needed.
        probe = (
            "import importlib.metadata, runpy, socket, sys\n"
            f"assert importlib.metadata.version('agentguard47') == {tag[1:]!r}\n"
            "# The base wheel must not pull any provider, framework, or MCP package.\n"
            "assert all('extra ==' in r for r in importlib.metadata.requires('agentguard47') or [])\n"
            "def offline(*args, **kwargs):\n    raise RuntimeError('Offline demo attempted network access')\n"
            "socket.socket.connect = offline\nsocket.create_connection = offline\n"
            "sys.argv = ['agentguard', 'demo', '--feedback']\n"
            "runpy.run_module('agentguard.cli', run_name='__main__')\n"
        )
        run([str(python), "-I", "-c", probe], root)
        rows = [json.loads(line) for line in (root / "agentguard_demo_traces.jsonl").read_text().splitlines() if line]
        validate_events(rows)
        offline_cli(python, root, "report", "agentguard_demo_traces.jsonl")
        offline_cli(python, root, "quickstart", "--framework", "raw", "--write")
        starter = root / "agentguard_raw_quickstart.py"
        run([str(python), "-I", "-c", offline_code(
            "import runpy\n" + f"runpy.run_path({str(starter)!r}, run_name='__main__')\n")], root)
        offline_cli(python, root, "report", ".agentguard/traces.jsonl")
        verify_readme_examples(python, root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--wheel-only", action="store_true",
                        help="Skip GitHub Release and email payload checks; only run the published wheel.")
    args = parser.parse_args()
    if not re.fullmatch(r"v\d+\.\d+\.\d+", args.tag):
        parser.error("A stable release tag is required")
    if not args.wheel_only:
        release = get_json(f"https://api.github.com/repos/{REPOSITORY}/releases/tags/{args.tag}", os.environ.get("GH_TOKEN"))
        package = get_json(f"https://pypi.org/pypi/agentguard47/{args.tag[1:]}/json")
        build_payload(args.tag, release, package)
    verify_wheel(args.tag)
    result = (
        f"## Published AgentGuard {args.tag}: offline example passed on "
        f"{platform.system()}, Python {platform.python_version()}\n\n"
        "Installed the exact PyPI wheel in a fresh environment. Doctor, demo, "
        "raw quickstart and reports completed. Budget, loop and retry stop events "
        "appeared, and the README budget and reworded-loop examples stopped as documented. "
        "This is a simulated example, not proof of customer adoption or savings.\n\n"
        "[Run the example](https://github.com/bmdhodl/agent47/blob/main/docs/guides/try-release.md)\n"
    )
    print(result)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as output:
            output.write(result)


if __name__ == "__main__":
    main()
