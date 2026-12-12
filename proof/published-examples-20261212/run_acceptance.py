"""Retain exact published-wheel example commands and outputs; no provider calls."""
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROOF = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location("release_example", ROOT / "scripts/verify_release_example.py")
example = importlib.util.module_from_spec(spec)
spec.loader.exec_module(example)


def main():
    label = sys.argv[1]
    destination = PROOF / label
    destination.mkdir()
    (ROOT / ".venv").mkdir(exist_ok=True)
    original_run = example.run
    commands = []

    def capture(command, cwd):
        index = len(commands) + 1
        try:
            result = original_run(command, cwd)
        except subprocess.CalledProcessError as error:
            result = error
        commands.append({"argv": command, "cwd": str(cwd), "exit_code": result.returncode})
        (destination / f"{index:02d}-stdout.txt").write_text(result.stdout or "", encoding="utf-8")
        (destination / f"{index:02d}-stderr.txt").write_text(result.stderr or "", encoding="utf-8")
        if "--report" in command and (Path(cwd) / "install-report.json").is_file():
            report = json.loads((Path(cwd) / "install-report.json").read_text(encoding="utf-8"))
            packages = [{"name": item["metadata"]["name"], "version": item["metadata"]["version"],
                         "download_info": item["download_info"]} for item in report["install"]]
            (destination / "installed-wheel.json").write_text(json.dumps(packages, indent=2) + "\n", encoding="utf-8")
        print(f"{index:02d}: exit {result.returncode}", flush=True)
        if result.returncode:
            raise subprocess.CalledProcessError(result.returncode, command)
        return result

    example.run = capture
    if len(sys.argv) > 2:
        website_source = Path(sys.argv[2]).read_text(encoding="utf-8")
        first_run = website_source.split("export const AGENTGUARD_FIRST_RUN = {", 1)[1].split("} as const;", 1)[0]
        website_code = re.search(r"code: `(.*?)`", first_run, re.DOTALL)[1]
        website_expected = json.loads(re.search(r'expectedOutput: ("(?:[^"\\]|\\.)*")', first_run)[1])
        (destination / "website-first-run.py").write_text(website_code, encoding="utf-8")
        original_examples = example.verify_readme_examples

        def verify_with_website(python, root):
            original_examples(python, root)
            result = capture([str(python), "-I", "-c", example.offline_code(website_code)], root)
            if result.stdout.strip() != website_expected:
                raise ValueError("Website first-run output differs from its published expectation")

        example.verify_readme_examples = verify_with_website
    original_temp = tempfile.TemporaryDirectory
    example.tempfile.TemporaryDirectory = lambda **kw: original_temp(dir=ROOT / ".venv", **kw)
    status = "passed"
    try:
        example.verify_wheel("v2.0.0")
    except Exception as error:
        status = f"failed: {type(error).__name__}: {error}"
    finally:
        manifest = {"status": status, "package": "agentguard47==2.0.0", "commands": commands,
                    "sha256": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                               for p in (ROOT / "README.md", ROOT / "scripts/verify_release_example.py")}}
        (destination / "commands.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(status)
    return 0 if status == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
