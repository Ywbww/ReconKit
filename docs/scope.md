# ReconKit

## Idea
A zero-dependency Python CLI tool that combines subdomain enumeration, port scanning, and structured report generation into a single command — built for cybersecurity students who are tired of manually stitching together output from nmap, theHarvester, and other tools.

## Who It's For
Cybersecurity students doing lab work (FIT3031, FIT3173 and similar courses), CTF players, and junior pentesters who want a lightweight, self-contained recon tool without the complexity of full frameworks like Metasploit or Amass. The core user is someone who needs quick, clean reconnaissance output they can paste into a lab writeup or use to orient a pentest engagement.

## Inspiration & References
- **[ReconScan](https://github.com/RoliSoft/ReconScan)** — Real-time aggregated output from multiple tools, color-coded by severity. This is the core UX inspiration: watching results populate line by line in the terminal with visual risk indicators.
- **[recon--tool](https://github.com/Ubaidullahquresh/recon--tool)** — Clean report generation at the end of a scan. Lightweight, modular Python CLI with TXT/HTML export. Inspiration for the report output structure.
- **[FinalRecon](https://github.com/thewhiteh4t/FinalRecon)** — Mature all-in-one web recon tool with readable terminal output. Reference for how to structure and present scan results cleanly.

**Design energy:** Dark terminal, hacker-tool aesthetic. Color-coded output by risk severity — red for high-risk ports, yellow for medium, green for safe/expected. The tool should feel like something a real pentester would have in their toolkit.

## Goals
- Build a tool the learner would actually use in their own coursework — not just a demo project.
- Nail the terminal UX: real-time colored output that feels professional and satisfying to watch.
- Produce a report summary that's copy-paste ready for lab writeups.
- Demonstrate security-conscious design with ethical guardrails (consent check, responsible-use disclaimer).
- Ship something polished and self-contained within a single session.

## What "Done" Looks Like
Run `python recon.py target.com`. The tool prints a consent disclaimer; user confirms with "yes". Within 60 seconds:
1. Subdomains are enumerated via crt.sh and listed in the terminal.
2. Top 20 common ports are scanned on the main domain with color-coded results (red/yellow/green by risk).
3. A report file is saved automatically containing: target + timestamp header, subdomains found, open ports with severity ratings, and a summary block.

The summary block looks like this:
```
RECONKIT SUMMARY — target.com — 2026-04-09 14:32
Subdomains found: 8
Open ports: 5 (2 high risk, 2 medium, 1 safe)
High risk findings: port 22 (SSH), port 3306 (MySQL) — REVIEW REQUIRED
Scan duration: 47s
```

## What's Explicitly Cut
- **Service fingerprinting** — too complex, would eat the time budget
- **WHOIS lookups** — nice-to-have, not core to the recon pipeline
- **Directory brute-forcing** — different phase of pentesting entirely
- **Progress bars** — colored line-by-line output is the UX, not a loading indicator
- **Scan history / saved state** — no database, no persistence between runs
- **Config files** — zero config is a feature, not a bug
- **Multiple output formats** — one clean report (text, possibly HTML if time allows)
- **Web UI** — scope creep for a 4-6 hour build; the terminal is where pentesters live
- **Port scanning subdomains** — subdomains are enumerated and listed only; port scan runs against the main target domain to keep scan time predictable

**Stretch goal (only if core is solid):** Simple banner grab on open ports to identify running services.

## Loose Implementation Notes
- **Subdomain enumeration:** Query the crt.sh certificate transparency API — no external tool dependency, just an HTTP request to a public endpoint.
- **Port scanning:** Python `socket` library with `settimeout(1.0)` per connection. Top 20 common ports only. Threaded (`threading` or `asyncio`) for concurrent connections — brings worst-case scan time to ~1-2 seconds regardless of closed ports.
- **Risk classification:** Predefined risk map. High (red): 21/FTP, 22/SSH, 23/Telnet, 445/SMB, 1433/MSSQL, 3306/MySQL, 3389/RDP. Medium (yellow): 80/HTTP, 8080/HTTP-alt, 25/SMTP, 110/POP3. Safe (green): 443/HTTPS. Unexpected open ports default to yellow.
- **Ethical guardrails:** Startup consent check ("yes" to continue, no skip flag), passive-only techniques by design, README legal section citing CFAA and Australian cybercrime law.
- **Dependencies:** Python standard library + `requests` (or `urllib3`). No external security tools required. Clone and run.
