# ReconKit — Product Requirements

## Problem Statement
Cybersecurity students and CTF players routinely stitch together output from multiple reconnaissance tools (nmap, theHarvester, crt.sh web interface) to get a basic picture of a target's attack surface. This manual process is slow, error-prone, and produces inconsistent output that requires reformatting before it can go into a lab writeup or engagement report. They need a single command that runs the core recon pipeline and produces clean, copy-paste-ready output — without the complexity of full frameworks like Metasploit or Amass.

## User Stories

### Epic: Reconnaissance Pipeline

- **As a cybersecurity student, I want to run a single command against a domain and automatically get subdomain enumeration + port scan results, so that I don't have to run multiple tools separately.**
  - [ ] Running `python recon.py target.com` with no other arguments starts the tool — no config file needed, no flags required
  - [ ] After typing "yes" at the consent prompt, subdomain enumeration begins and at least one `[+] Found` line appears for a domain with known subdomains (e.g. github.com)
  - [ ] Port scan runs automatically after enumeration completes — no second command needed
  - [ ] Total runtime is under 60 seconds for a typical domain
  - [ ] The tool exits cleanly with no Python traceback visible to the user under normal operation
  - [ ] Exit code is 0 when scan completes successfully

- **As a cybersecurity student, I want to see port scan results appear in real-time with color-coded risk levels so that I can immediately identify which findings need attention.**
  - [ ] Port results appear as each thread completes (not batched), in roughly random order due to concurrent execution
  - [ ] Each result line shows: status (`[PORT OPEN]`/`[PORT CLOSED]`), port/protocol, service name, and risk label
  - [ ] High-risk ports (21/FTP, 22/SSH, 23/Telnet, 445/SMB, 1433/MSSQL, 3306/MySQL, 3389/RDP) display in red with `HIGH RISK` label
  - [ ] Medium-risk ports (80/HTTP, 8080/HTTP-alt, 25/SMTP, 110/POP3) display in yellow with `MEDIUM` label
  - [ ] Safe ports (443/HTTPS) display in green with `SAFE` label
  - [ ] Unexpected open ports (not in the predefined risk map) default to yellow/`MEDIUM`
  - [ ] Closed ports print dimmed/grey — visible but not cluttering the output
  - [ ] After all 20 threads complete, a summary line prints: `[*] Port scan complete. N open ports found (X HIGH, Y MEDIUM, Z SAFE)`

#### Terminal output conventions

All terminal output follows the standard CTF/pentest prefix convention:
- `[*]` = info/status (white) — scan phase headers, completion messages
- `[+]` = success/found (green) — discovered subdomains, open ports
- `[!]` = warning/empty result (yellow) — no subdomains found, all ports closed, crt.sh unreachable
- `[-]` = error (red) — DNS failure, missing arguments, fatal errors

#### Subdomain enumeration output

- Phase header: `[*] Starting ReconKit scan for: target.com` followed by `[*] Querying crt.sh for subdomains...`
- Each subdomain prints as discovered: `[+] Found: sub.target.com`
- Completion: `[*] Subdomain enumeration complete. Found N subdomains.`
- Zero results: `[!] No subdomains found via crt.sh. This may mean the domain has no certificate history, or crt.sh is temporarily unavailable. Continuing to port scan on main domain...`

### Epic: Ethical Safeguards

- **As a junior pentester, I want the tool to require explicit authorization confirmation before scanning, so that I have a clear record of consent before any recon activity.**
  - [ ] The disclaimer box is always the very first thing printed — nothing else appears before it, including no scan output
  - [ ] The disclaimer displays in a bordered box with the text: "ReconKit - Reconnaissance Tool / WARNING: For authorized testing only. / Only scan targets you own or have explicit permission to test. Unauthorized scanning may be illegal."
  - [ ] Typing "yes" (case-insensitive: "yes", "YES", "Yes" all accepted) proceeds to the scan
  - [ ] Typing "no" at the consent prompt exits the tool immediately with the message "Scan cancelled. Exiting ReconKit." and no network requests are made
  - [ ] Pressing Enter (empty input) behaves identically to typing "no" — exits, no scan
  - [ ] Typing "y", "sure", or anything other than "yes" triggers the cancellation message — no partial matches accepted
  - [ ] Exit code is 1 when scan is cancelled, 0 when scan completes successfully

### Epic: Report Generation

- **As a CTF player, I want a report file saved automatically after each scan, so that I can paste findings directly into my writeup without reformatting.**
  - [ ] A file named `report_[target]_[timestamp].txt` is created in the current directory automatically (e.g. `report_github.com_20260409_143205.txt`)
  - [ ] No manual save step required
  - [ ] The report contains exactly three sections in order: (1) Subdomains Found, (2) Port Scan Results, (3) Summary
  - [ ] Section 1 lists all discovered subdomains; if zero found, reads "No subdomains found via crt.sh"
  - [ ] Section 2 lists all 20 ports with status and risk level
  - [ ] The report is plain text — no ANSI color codes in the file (colors are terminal-only, the file must be clean for copy-paste)
  - [ ] The report is readable without ReconKit — opening it in any text editor shows properly formatted content

- **As a student, I want the summary section to show risk breakdown by count and name the high-risk findings, so that I can include it in a lab report without having to scroll through the full output.**
  - [ ] Section 3 (Summary) matches this format:
    ```
    RECONKIT SUMMARY — target.com — 2026-04-09 14:32
    Subdomains found: 8
    Open ports: 5 (2 high risk, 2 medium, 1 safe)
    High risk findings: port 22 (SSH), port 3306 (MySQL) — REVIEW REQUIRED
    Scan duration: 47s
    ```
  - [ ] Target name, timestamp, subdomain count, open port count with risk breakdown, named high-risk ports, and scan duration are all present
  - [ ] If zero open ports: summary reads `Open ports: 0 (no high-risk findings)` with a note: `All ports returned closed — possible firewall filtering.`

## Edge Cases & Error Handling

### Input validation
- **No argument** (`python recon.py`): Prints `[-] Error: No target specified.` with usage example. Exit code 1. No consent prompt shown — validate input before anything else.
- **IP address** (`python recon.py 192.168.1.1`): Accepted. Skips crt.sh enumeration (domain-only). Port scan runs normally. Report Section 1 reads: "Subdomain enumeration skipped — target is an IP address, not a domain."
- **Invalid string** (`python recon.py notadomain`): Falls through to DNS resolution, which fails. Caught by DNS error handler: `[-] Error: Could not resolve notadomain. Check the domain name and your connection.` No special pre-validation needed.

### Network failures
- **crt.sh unreachable**: Non-fatal. Prints `[!] Warning: Could not reach crt.sh (connection timeout). Subdomain enumeration skipped. Continuing with port scan on main domain only...` Report Section 1 reads: "Subdomain enumeration failed — crt.sh unreachable during scan."
- **DNS resolution failure**: Fatal. Prints `[-] Error: Could not resolve target.com. Check the domain name and your connection.` Tool exits — nothing useful to do without a valid target.

### Scan results
- **All 20 ports closed/filtered**: All results print dimmed/grey. Summary: `[*] Port scan complete. 0 open ports found.` followed by `[!] Note: All ports closed or filtered. This may indicate a firewall is blocking the scan, or the host is down.` This is NOT treated as an error — zero open ports is a valid result for a hardened server. Report includes the filtering note.
- **Worst-case timing**: 20 ports x 1s timeout = ~20 seconds concurrent. Well within the 60-second target.

## What We're Building
- Single-command CLI tool: `python recon.py <target>`
- Consent disclaimer with strict "yes"-only acceptance
- Subdomain enumeration via crt.sh certificate transparency API
- Port scan of top 20 common ports with threaded concurrent connections
- Real-time color-coded terminal output using pentest prefix conventions
- Predefined risk classification map (high/medium/safe) for known ports
- Automatic report file generation with three sections + summary block
- Graceful handling of crt.sh failures, DNS failures, IP address targets, missing arguments, and all-closed port results

## What We'd Add With More Time
- **Banner grabbing on open ports** — simple service identification to add detail to findings. This is the stretch goal from the scope doc; only attempted if the core is solid.
- **HTML report output** — a styled alternative to plain text, useful for more formal lab submissions.
- **WHOIS lookup** — domain registration info adds context to a recon report but isn't core to the pipeline.
- **Multiple target scanning** — accepting a file of targets or comma-separated list. Useful but multiplies complexity and testing surface.

## Non-Goals
- **Service fingerprinting** — too complex for the time budget; banner grabbing is the lightweight alternative if time allows.
- **Directory brute-forcing** — a different phase of pentesting entirely; ReconKit is recon only.
- **Web UI** — scope creep; the terminal is where pentesters live.
- **Scan history / persistence** — no database, no state between runs. Each scan is self-contained.
- **Config files or flags** — zero config is a feature, not a bug. The tool does one thing with one argument.
- **Port scanning subdomains** — subdomains are enumerated and listed only; port scan runs against the main target to keep scan time predictable.

## Open Questions
- **crt.sh rate limiting**: Does crt.sh throttle repeated requests? If so, does the tool need a retry or backoff? *Can wait until build — test empirically.*
- **Report file naming collisions**: If the user runs two scans of the same target in the same second, the filename collides. Edge case — likely ignorable, but worth noting. *Can wait until build.*
- **Terminal color support**: What if the user's terminal doesn't support ANSI colors (e.g. Windows cmd.exe without Windows Terminal)? Graceful fallback or just document the requirement? *Should answer before /spec.*
