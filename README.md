# ReconKit

A zero-dependency Python CLI that combines subdomain enumeration, port scanning, and report generation into a single command.

## Why

Lab writeups always devolve into stitching `theHarvester` output into a doc, running `nmap` in another tab, then chasing DNS lookups by hand. As a cybersecurity undergrad I got tired of it. ReconKit is the tool I actually wanted: one command, no install, no virtualenv, no API keys. It runs the recon pipeline against a target and writes a copy-paste-ready report I can drop straight into a hackathon submission or a CTF writeup.

## Install

```
git clone https://github.com/<your-username>/ReconKit.git
cd ReconKit
```

No `pip install`. No requirements file. Python 3.11+ standard library only.

## Usage

```bash
python3 reconkit/recon.py <target>
```

You will be prompted for authorization. Type `yes` to proceed; anything else aborts.

Examples:

```bash
python3 reconkit/recon.py example.com
python3 reconkit/recon.py 45.33.32.156
python3 reconkit/recon.py scanme.nmap.org
```

## Sample output

```
┌──────────────────────────────────────────────────────────────┐
│  ReconKit - Reconnaissance Tool                             │
│  WARNING: For authorized testing only.                      │
│  Only scan targets you own or have explicit permission       │
│  to test. Unauthorized scanning may be illegal.             │
└──────────────────────────────────────────────────────────────┘
Do you have authorization to scan this target? (yes/no): yes
[*] Starting ReconKit scan for: scanme.nmap.org
[*] Querying crt.sh for subdomains...
[!] Could not reach crt.sh (connection timeout). Subdomain enumeration skipped. Continuing with port scan on main domain only...
[PORT OPEN]     22/tcp  SSH          HIGH
[PORT CLOSED]    21/tcp  FTP
[PORT CLOSED]    23/tcp  Telnet
[PORT CLOSED]   143/tcp  IMAP
[PORT CLOSED]  3389/tcp  RDP
[PORT OPEN]     80/tcp  HTTP         MEDIUM
[PORT CLOSED]   135/tcp  RPC
[PORT CLOSED]   993/tcp  IMAPS
[PORT CLOSED]   445/tcp  SMB
[PORT CLOSED]  1433/tcp  MSSQL
[PORT CLOSED]  3306/tcp  MySQL
[PORT CLOSED]   995/tcp  POP3S
[PORT CLOSED]  8443/tcp  HTTPS-ALT
[PORT CLOSED]  5900/tcp  VNC
[PORT CLOSED]    53/tcp  DNS
[PORT CLOSED]    25/tcp  SMTP
[PORT CLOSED]   110/tcp  POP3
[PORT CLOSED]   443/tcp  HTTPS
[PORT CLOSED]   139/tcp  NetBIOS
[PORT CLOSED]  8080/tcp  HTTP-ALT
[*] Port scan complete. 2 open ports found (1 HIGH, 1 MEDIUM, 0 LOW, 0 SAFE)
[*] Report saved to report_scanme.nmap.org_20260426_225203.txt
[*] Scan completed in 1.6s
```

In a real terminal the `[PORT OPEN]` and risk labels are color-coded by severity.

## What it does

- Subdomain enumeration via crt.sh certificate transparency logs
- Threaded TCP port scan of the top 20 common ports
- Real-time, color-coded output by risk severity (HIGH / MEDIUM / LOW / SAFE)
- Auto-generated `report_<target>_<timestamp>.txt` with target, findings, and a copy-paste summary block
- Strict consent prompt before any network activity

## Risk classification

| Tier | Example ports |
|------|---------------|
| HIGH   | 22 (SSH), 3389 (RDP), 445 (SMB) |
| MEDIUM | 80 (HTTP), 25 (SMTP) |
| LOW    | 993 (IMAPS), 995 (POP3S) |
| SAFE   | 443 (HTTPS) |

## Sample report

A real report generated against `scanme.nmap.org` lives at [`sample/report_scanme.nmap.org_20260426_225203.txt`](sample/report_scanme.nmap.org_20260426_225203.txt). Open it to see the exact output format without running the tool.

## Project structure

```
reconkit/        # source code
  recon.py       # entry point
  disclaimer.py  # consent prompt
  subdomain.py   # crt.sh enumeration
  portscan.py    # threaded port scanner
  report.py      # report writer
  utils.py       # shared constants and cprint
docs/            # planning artifacts (scope, PRD, spec, checklist)
sample/          # example report
```

## Built with

Python 3.11+ standard library only. Specifically: `urllib.request`, `socket`, `threading`, `json`, `re`, `datetime`.

Built with Claude Code using a spec-driven workflow. The full planning trail (scope, PRD, spec, checklist) is in [`docs/`](docs/).

## Compatibility

- macOS and Linux: works out of the box.
- Windows: ANSI color codes require Windows Terminal or another VT100-compatible host. Legacy `cmd.exe` will render the escape codes as raw text.

## Legal disclaimer

> **For authorized use only.**
> ReconKit is intended for educational use, CTF practice, and authorized penetration testing. Only run it against targets you own or have explicit written permission to test.
>
> Unauthorized scanning of computer systems may violate the law, including:
> - **United States:** Computer Fraud and Abuse Act (CFAA), 18 U.S.C. § 1030
> - **Australia:** Cybercrime Act 2001 (Cth), Part 10.7 of the Criminal Code
> - **United Kingdom:** Computer Misuse Act 1990
>
> The author assumes no liability for misuse. By using this tool, you accept full responsibility for compliance with all applicable laws.

## License

MIT
