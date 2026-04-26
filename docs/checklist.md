# Build Checklist

## Build Preferences

- **Build mode:** Autonomous
- **Comprehension checks:** N/A (autonomous mode)
- **Git:** Commit after each module is complete. Convention: `feat: add <module> (<summary>)`. Final commit: `docs: add README, sample report, and legal disclaimer`. 7 total commits.
- **Verification:** Yes. Checkpoints after item 4 (utils proven + portscan verified) and after item 7 (full pipeline + docs). Learner requested explicit verification after utils.py and portscan.py as the foundation and most complex piece respectively.
- **Check-in cadence:** N/A (autonomous mode)

## Checklist

- [ ] **1. Project scaffolding and utils.py — shared constants, risk map, and cprint**
  Spec ref: `spec.md > File Structure` and `spec.md > Shared Utilities — utils.py`
  What to build: Create `reconkit/` directory with `__init__.py`. Create `utils.py` containing: `TOP_20_PORTS` (list of 20 tuples), `RISK_MAP` (dict mapping all 20 ports to HIGH/MEDIUM/LOW/SAFE), `COLORS` (dict with HIGH/MEDIUM/LOW/SAFE/CLOSED/RESET ANSI codes), and `cprint(level, msg)` function with PREFIX_MAP for info/success/warning/error levels.
  Acceptance: `from reconkit.utils import TOP_20_PORTS, RISK_MAP, COLORS, cprint` works. `cprint("info", "test")` prints `[*] test` in white. `cprint("error", "fail")` prints `[-] fail` in red. `len(TOP_20_PORTS)` is 20. All 20 ports have entries in `RISK_MAP`.
  Verify: Run `python -c "from reconkit.utils import *; cprint('info', 'hello'); cprint('success', 'found'); cprint('warning', 'warn'); cprint('error', 'fail'); print(len(TOP_20_PORTS)); print(len(RISK_MAP))"` and confirm four colored prefixed lines plus `20` and `20`.

- [ ] **2. Consent prompt — disclaimer.py**
  Spec ref: `spec.md > Consent Prompt — disclaimer.py`
  What to build: Create `disclaimer.py` with `show_disclaimer() -> bool`. Prints the bordered warning box (exact text from spec). Prompts `Do you have authorization to scan this target? (yes/no): `. Returns `True` only for exact `"yes"` (case-insensitive, stripped). Everything else returns `False`.
  Acceptance: Typing "yes", "YES", "Yes" returns True. Typing "no", "y", "sure", empty Enter all return False. The bordered box displays correctly with the exact warning text from the spec.
  Verify: Run `python -c "from reconkit.disclaimer import show_disclaimer; print(show_disclaimer())"` and test with "yes" (expect True) and "no" (expect False).

- [ ] **3. Subdomain enumeration — subdomain.py**
  Spec ref: `spec.md > Subdomain Enumeration — subdomain.py`
  What to build: Create `subdomain.py` with `enumerate_subdomains(domain: str) -> list[str]`. GET `https://crt.sh/?q=%.{domain}&output=json` via `urllib.request.urlopen()` with 10s timeout. Parse JSON, extract `name_value` fields, split on `\n`, strip leading `*.`, skip empty strings, skip entries not ending with `.{domain}`, lowercase, deduplicate with `set()`, sort alphabetically. Print `[*] Querying crt.sh...`, `[+] Found: <subdomain>` per result, `[*] Subdomain enumeration complete. Found N subdomains.` Handle zero results and connection failures as non-fatal with warning messages. Return `[]` on any failure.
  Acceptance: Running against a known domain (e.g. `github.com`) returns a non-empty sorted list of subdomains. No wildcard entries (`*.domain`) in results. No duplicates. Connection timeout prints warning and returns empty list without crashing.
  Verify: Run `python -c "from reconkit.subdomain import enumerate_subdomains; results = enumerate_subdomains('github.com'); print(len(results))"` and confirm colored output lines appear with found subdomains and a count > 0.

- [ ] **4. Threaded port scanner — portscan.py**
  Spec ref: `spec.md > Port Scanner — portscan.py`
  What to build: Create `portscan.py` with `scan(target: str) -> list[dict]` and `_scan_port(target, port, service, results, lock)`. `scan()` creates shared results list and `threading.Lock()`, spawns 20 threads (one per port from `utils.TOP_20_PORTS`), joins all, prints summary line with risk breakdown. `_scan_port()` attempts `socket.connect()` with 1.0s timeout, determines risk from `utils.RISK_MAP` (default MEDIUM), appends result dict `{port, status, service, risk_level}` under lock, prints column-aligned result line with color. DNS failure on first port prints error and exits. Zero open ports prints filtering note.
  Acceptance: Running against a live target produces 20 result lines (mix of OPEN/CLOSED) with correct color coding. Columns are aligned. Summary line shows correct risk breakdown counts. Results appear in real-time (not batched). No garbled output from threading.
  Verify: Run `python -c "from reconkit.portscan import scan; results = scan('github.com'); print(len(results))"` and confirm 20 colored result lines appear with aligned columns, followed by a summary line, and `20` printed at the end.

---

**>>> CHECKPOINT 1:** Pause here. Verify: all four modules exist in `reconkit/`, imports work, `cprint` outputs colored text, disclaimer prompts correctly, subdomain enumeration returns real results, port scanner produces 20 aligned color-coded lines with correct threading behavior. These four modules are the foundation — everything after builds on them.

---

- [ ] **5. Report generation — report.py**
  Spec ref: `spec.md > Report Generation — report.py`
  What to build: Create `report.py` with `generate(target, subdomains, ports, duration) -> str` and `_strip_ansi(text) -> str`. `generate()` builds filename `report_{target}_{YYYYMMDD_HHMMSS}.txt`, writes three sections: (1) Subdomains Found (handles empty list, IP target, crt.sh failure cases), (2) Port Scan Results (all 20 ports, plain text, no colors), (3) Summary matching PRD format (target, timestamp, subdomain count, open port count with risk breakdown, named high-risk ports with "REVIEW REQUIRED", scan duration). Zero open ports case handled. `_strip_ansi()` removes ANSI codes via regex. File written to current working directory.
  Acceptance: Generated report file contains all three sections. No ANSI codes in the file. Summary format matches PRD exactly. High-risk ports are named. File opens cleanly in any text editor.
  Verify: Run report.py with mock data: `python -c "from reconkit.report import generate; fn = generate('test.com', ['a.test.com','b.test.com'], [{'port':22,'status':'open','service':'SSH','risk_level':'HIGH'},{'port':443,'status':'open','service':'HTTPS','risk_level':'SAFE'},{'port':80,'status':'closed','service':'HTTP','risk_level':'MEDIUM'}], 12.3); print(fn)"` then open the generated file and confirm three sections with correct formatting.

- [ ] **6. Main orchestrator — recon.py (full integration)**
  Spec ref: `spec.md > Entry Point — recon.py`
  What to build: Create `recon.py` with `validate_input() -> tuple[str, bool]` and `main() -> None`. `validate_input()` parses `sys.argv`, returns `(target, is_ip)`. No argument prints error with usage and exits. IP detection via simple digit/dot/colon check. `main()` runs the full pipeline: validate input, show disclaimer (exit on False), start timer (after consent), enumerate subdomains (skip if IP), scan ports, generate report, print filename and duration, exit 0. Timing boundary: `start_time` set after consent returns.
  Acceptance: `python reconkit/recon.py target.com` runs the full pipeline end-to-end. No argument prints usage error. IP address skips subdomain enumeration. "no" at consent exits with code 1. Report file is generated. Duration is printed. No Python tracebacks under normal operation.
  Verify: Run `python reconkit/recon.py github.com`, type "yes" at prompt, and confirm: disclaimer box appears, subdomains are enumerated, 20 port results appear color-coded, report file is created, duration is printed. Then run with no args and confirm error message.

- [ ] **7. README, sample report, and .gitignore**
  Spec ref: `spec.md > File Structure` and `prd.md > What We're Building`
  What to build: Create `README.md` with: project name and one-line description, install instructions (clone and run — no pip install), usage example (`python reconkit/recon.py <target>`), sample terminal output (the colored output rendered as a code block), feature list, legal disclaimer citing CFAA and Australian cybercrime law, and license. Create `sample/` directory with one real `report_*.txt` file from an actual scan. Create `.gitignore` with standard Python entries (\_\_pycache\_\_, *.pyc, .env, etc.) and `report_*.txt` (so user-generated reports aren't committed — only the sample one).
  Acceptance: README explains what ReconKit does, how to run it, and includes legal disclaimer. Sample report exists and is properly formatted. .gitignore covers Python artifacts.
  Verify: Read through README — would someone with no context understand what this tool does and how to use it? Open the sample report and confirm it matches the spec format.

---

**>>> CHECKPOINT 2:** Pause here. Verify: run `python reconkit/recon.py` against a real domain end-to-end. Confirm the full pipeline works: disclaimer, subdomain enumeration, port scan, report generation. Check the report file. Read the README. This is the complete app — everything after is submission.

---

- [ ] **8. Create GitHub repo and submit to Devpost**
  Spec ref: `prd.md > What We're Building` (submission story)
  What to build: Initialize git repo (if not already), create GitHub repo named `ReconKit` (public), push all code with the 7-commit history. On Devpost: write project name ("ReconKit") and tagline. Draft project description leading with the "tool I'd actually use" angle — frustrated cybersecurity student tired of stitching together nmap/theHarvester/DNS lookups, built a single-command alternative. Supporting angles: zero dependencies, spec-driven process, ethical guardrails. Add "built with" tags (Python, Claude Code). Take screenshots: full scan terminal output, report file in text editor, disclaimer box. Record 30-60 second screen recording of a real scan. Upload screenshots and video. Upload docs/ artifacts (scope, PRD, spec, checklist). Link GitHub repo. Review and submit.
  Acceptance: GitHub repo is public with clean 7-commit history. Devpost submission is live with: project name, tagline, description, built-with tags, screenshots (full scan, report file, disclaimer), screen recording, docs artifacts, and repo link. Green "Submitted" badge visible.
  Verify: Open the GitHub repo — can someone clone it and run `python reconkit/recon.py target.com` with no setup? Open the Devpost page — would someone who knows nothing about the project understand what it does and why it matters?
