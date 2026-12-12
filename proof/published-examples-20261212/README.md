# Published AgentGuard example acceptance, 2026-12-12

Base: `e34b9b47e5ea7d1929b512b51439e813f944887e` (`origin/main`).
Platform: Windows, Python 3.13.2. Installed package: `agentguard47==2.0.0`.
Wheel SHA-256: `7e4fb4b258399a9cdbe77f4b351ed715342442079a7a5855f7aed243590f2d3b`.

## Result

The original README reworded-loop example failed against the published wheel:
`TypeError: LoopGuard.__init__() got an unexpected keyword argument 'normalize'`.
The README now uses released `FuzzyLoopGuard`, describes its result-insensitive
frequency limit, and distinguishes source-only result-aware/hook options.
The generated PyPI README is synchronized; no package release is proposed.

- [Before](before/commands.json): first nine subprocesses passed, then the
  original loop example failed. [Actual error](before/10-stderr.txt).
- [Final installed-wheel acceptance](final-clean/commands.json): **11/11 passed**.
  Fresh venv and exact binary-only/no-dependency PyPI install, doctor, demo,
  demo report, raw quickstart generation/run/report, README call-budget and
  frequency-loop snippets, and the website's exact first-run code. Offline
  examples block socket connections and receive no provider credentials.
- [Website code](final-clean/website-first-run.py) was extracted from the
  public website source, without rewriting its body. [Output](final-clean/11-stdout.txt):
  three operations allowed, fourth refused. This is simulation, not provider
  spend prevention, external adoption, or customer savings.
- [Final checks](checks-clean/commands.json): **1614 passed, 114 skipped**,
  **91.56% coverage**; [20 focused tests](checks-clean/03-stdout.txt);
  [12 MCP tests](checks-clean/13-stdout.txt). Ruff, Bandit, CI-tool/readiness
  guards, generated README, release metadata and documentation links passed.
  Full SDK run includes structural tests. Provider/framework compatibility
  and Python 3.11/3.12 CI are separate from this base-environment Windows run.
- Independent read-only review passed, including another 20 focused tests.
  Reviewer: OpenAI | GPT-6 | auto. Review does not establish deployment.

## Reproduction and retained unsuccessful attempts

Run from this worktree with a fresh evidence label:

```powershell
python proof/published-examples-20261212/run_acceptance.py repeated-acceptance
python proof/published-examples-20261212/run_checks.py repeated-checks
```

The optional second acceptance argument is a local `src/lib/agentguard.ts`
path from the website checkout; it executes `AGENTGUARD_FIRST_RUN.code` and
compares the exact declared output. No browser or account access is involved.
Every child has its argv, exit code, stdout and stderr retained. A pip install
report retains the actual wheel URL/hash. Per-attempt manifests bind the README
and verifier SHA-256. `.venv/` and `.pytest_cache/` hold disposable environments
and fixtures; no real HOME or credential file is changed.

`checks/` retains the initial unsorted-import lint failure. `checks-final/`
retains the full-suite **1612 passed, 114 skipped, 2 failed** run: the proof
runner stripped `GIT_CONFIG_KEY_0` but left `GIT_CONFIG_COUNT`, so Git refused
two checks. Removing injected Git config as a group fixed the runner; the
final suite passed. Earlier `after/` and `final/` attempts are also retained.
No failed output was overwritten or counted as a pass.

`npm ci` reports two existing dependency advisories (one moderate, one critical).
The dependency lock is unchanged. This work neither fixes nor waives them.
No SDK runtime/API, dependency, security setting, workflow, release, merge,
deployment or outbound message was changed by this task.

OpenAI | GPT-6.1-sol | high did this.
