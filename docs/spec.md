# ReconKit — Technical Spec

## Stack

- **Language:** Python 3.11+ (standard library only — zero external dependencies)
- **HTTP:** `urllib.request` (stdlib) for the crt.sh API call
- **Concurrency:** `threading` (stdlib) for parallel port scanning
- **Terminal output:** Raw ANSI escape codes — no third-party color library
- **Argument parsing:** `sys.argv` (no argparse needed for a single positional argument)

**Rationale:** The learner chose zero dependencies as a deliberate design constraint — "clone and run" with no `pip install`. Python stdlib handles every requirement: HTTP requests, threading, socket connections, JSON parsing, file I/O, and terminal colors.

**Docs:**
- [Python 3.11 stdlib — urllib.request](https://docs.python.org/3/library/urllib.request.html)
- [Python 3.11 stdlib — threading](https://docs.python.org/3/library/threading.html)
- [Python 3.11 stdlib — socket](https://docs.python.org/3/library/socket.html)
- [Python 3.11 stdlib — json](https://docs.python.org/3/library/json.html)

## Runtime & Deployment

- **Runtime:** Local CLI — runs on the user's machine, no server or cloud hosting
- **Target OS:** macOS (primary), Linux (should work). Windows not guaranteed (ANSI support varies)
- **Python version:** 3.11+
- **API keys:** None required
- **Deployment:** None. GitHub repo is the submission artifact. Judges review the README, sample output, and optionally clone and run
- **Demo plan:** Terminal screenshots + short screen recording of a real scan against a domain the learner owns or a CTF practice domain

## Architecture Overview

ReconKit is a linear pipeline — each stage feeds the next, no branching or async coordination needed.

```
┌─────────────────────────────────────────────────────────────────┐
│                        recon.py (main)                          │
│                                                                 │
│  1. validate_input()                                            │
│       │                                                         │
│  2. disclaimer.show_disclaimer() ──→ False? exit(1)             │
│       │                                                         │
│  3. subdomain.enumerate_subdomains(domain) ──→ List[str]        │
│       │         (skipped if target is IP)                       │
│       │         GET crt.sh ──→ parse JSON ──→ dedupe ──→ print  │
│       │                                                         │
│  4. portscan.scan(target) ──→ List[dict]                        │
│       │         20 threads, 1 per port                          │
│       │         each thread: connect ──→ append ──→ print       │
│       │         threading.Lock() guards shared state + print    │
│       │                                                         │
│  5. report.generate(target, subdomains, ports, duration) ──→ str│
│       │         builds 3 sections, strips ANSI, writes file     │
│       │         returns filename                                │
│       │                                                         │
│  6. print summary, exit(0)                                      │
└─────────────────────────────────────────────────────────────────┘
```

## Entry Point — `recon.py`

Implements `prd.md > Reconnaissance Pipeline` (orchestration) and `prd.md > Edge Cases & Error Handling > Input validation`.

### `validate_input() -> tuple[str, bool]`

Parses `sys.argv`. Returns `(target, is_ip_address)`.

- **No argument:** Prints `[-] Error: No target specified.` with usage example. Calls `sys.exit(1)`. No consent prompt shown.
- **IP address detection:** Uses a simple check (e.g., all characters are digits and dots, or contains `:`). Sets `is_ip = True` so `main()` skips subdomain enumeration.
- **Domain input:** Passes through as-is. Invalid domains are caught later by DNS resolution failure in `portscan.py`.

### `main() -> None`

The full scan sequence:

```python
def main() -> None:
    target, is_ip = validate_input()

    if not show_disclaimer():
        cprint("info", "Scan cancelled. Exiting ReconKit.")
        sys.exit(1)

    cprint("info", f"Starting ReconKit scan for: {target}")
    start_time = time.time()

    subdomains = [] if is_ip else enumerate_subdomains(target)
    ports = scan(target)

    duration = round(time.time() - start_time, 1)

    filename = generate(target, subdomains, ports, duration)
    cprint("info", f"Report saved to {filename}")
    cprint("info", f"Scan completed in {duration}s")

    sys.exit(0)

if __name__ == "__main__":
    main()
```

**Timing boundary:** `start_time` is set after the consent prompt returns — timing measures network operations only, not how long the user spent reading the disclaimer.

## Consent Prompt — `disclaimer.py`

Implements `prd.md > Ethical Safeguards`.

### `show_disclaimer() -> bool`

1. Prints a bordered warning box:
   ```
   ┌──────────────────────────────────────────────────────────────┐
   │  ReconKit - Reconnaissance Tool                             │
   │  WARNING: For authorized testing only.                      │
   │  Only scan targets you own or have explicit permission       │
   │  to test. Unauthorized scanning may be illegal.             │
   └──────────────────────────────────────────────────────────────┘
   ```
2. Prompts: `Do you have authorization to scan this target? (yes/no): `
3. Reads input, strips whitespace, lowercases.
4. Returns `True` only if input is exactly `"yes"`. Everything else — `"y"`, `"sure"`, `""` (Enter), `"no"` — returns `False`.

No side effects beyond printing. Clean and testable.

## Subdomain Enumeration — `subdomain.py`

Implements `prd.md > Reconnaissance Pipeline` (subdomain enumeration stories) and `prd.md > Edge Cases & Error Handling > Network failures > crt.sh unreachable`.

### `enumerate_subdomains(domain: str) -> list[str]`

Queries the crt.sh certificate transparency API and returns a deduplicated, sorted list of subdomains.

**API endpoint:** `https://crt.sh/?q=%.{domain}&output=json`

**Response format:** JSON array of certificate records. Each record has a `name_value` field that may contain multiple domain names separated by newlines.

**Parsing logic:**

1. `GET https://crt.sh/?q=%.{domain}&output=json` via `urllib.request.urlopen()` with a timeout (e.g., 10 seconds)
2. Parse JSON response with `json.loads()`
3. Extract `name_value` field from each record
4. Split each `name_value` on `\n` (handles multi-domain certificates)
5. For each entry:
   - Strip leading `*.` if present (wildcards aren't resolvable)
   - Strip whitespace
   - Skip if empty string
   - Skip if doesn't end with `.{domain}` (filters unrelated domains sharing a cert)
   - Lowercase the result
6. Deduplicate with `set()`
7. Sort alphabetically
8. Return as `list[str]`

**Terminal output during enumeration:**
- `[*] Querying crt.sh for subdomains...`
- `[+] Found: sub.target.com` (one line per subdomain as they're added)
- `[*] Subdomain enumeration complete. Found N subdomains.`
- Zero results: `[!] No subdomains found via crt.sh. This may mean the domain has no certificate history, or crt.sh is temporarily unavailable. Continuing to port scan on main domain...`

**Error handling (non-fatal):**
- Timeout or connection error: `[!] Warning: Could not reach crt.sh (connection timeout). Subdomain enumeration skipped. Continuing with port scan on main domain only...`
- Returns `[]` on any failure — the scan continues.

**Docs:**
- [crt.sh](https://crt.sh/) — Certificate transparency search (no auth required, no documented rate limit)

## Port Scanner — `portscan.py`

Implements `prd.md > Reconnaissance Pipeline` (port scan stories, real-time color-coded output) and `prd.md > Edge Cases & Error Handling > Scan results`.

### `scan(target: str) -> list[dict]`

Scans all 20 ports from `utils.TOP_20_PORTS` concurrently using threads.

1. Creates a shared `results: list[dict]` and a `threading.Lock()`
2. Spawns 20 threads, one per port, each calling `_scan_port()`
3. Waits for all threads with `thread.join()`
4. Prints summary line: `[*] Port scan complete. N open ports found (X HIGH, Y MEDIUM, Z LOW, W SAFE)`
5. If zero open ports: `[!] Note: All ports closed or filtered. This may indicate a firewall is blocking the scan, or the host is down.`
6. Returns the complete `results` list

### `_scan_port(target: str, port: int, service: str, results: list, lock: threading.Lock) -> None`

Per-port thread function:

1. Attempts `socket.connect((target, port))` with `settimeout(1.0)`
2. Determines `risk_level` from `utils.RISK_MAP` (defaults to `"MEDIUM"` if port not in map)
3. Under the lock:
   - Appends result dict to shared `results` list
   - Prints the result line immediately

**Result dict structure:**
```python
{
    "port": 22,
    "status": "open" | "closed",
    "service": "SSH",
    "risk_level": "HIGH"  # from RISK_MAP
}
```

**Terminal output format (column-aligned):**
```
{color}[PORT OPEN]  {port:5}/tcp  {service:<12} {risk}{reset}
{grey}[PORT CLOSED] {port:5}/tcp  {service:<12}{reset}
```

The `:5` and `:<12` format specifiers keep columns aligned across varying port numbers and service name lengths.

**DNS resolution failure:** If `socket.connect()` fails with a DNS error on the first port, this is effectively fatal — the target doesn't resolve. Handled by: `[-] Error: Could not resolve {target}. Check the domain name and your connection.` Tool exits. (This is the "garbage input validator" — invalid domain names naturally fail at DNS resolution, no special pre-validation needed.)

## Report Generation — `report.py`

Implements `prd.md > Report Generation`.

### `generate(target: str, subdomains: list[str], ports: list[dict], duration: float) -> str`

Builds and writes the report file. Returns the filename.

1. Generates filename: `f"report_{target}_{timestamp}.txt"` where timestamp is `YYYYMMDD_HHMMSS`
2. Builds three sections in order:
   - **Section 1 — Subdomains Found:** Lists all subdomains, one per line. If empty: `"No subdomains found via crt.sh"`. If target was IP: `"Subdomain enumeration skipped — target is an IP address, not a domain."`. If crt.sh failed: `"Subdomain enumeration failed — crt.sh unreachable during scan."`
   - **Section 2 — Port Scan Results:** Lists all 20 ports with status and risk level. Plain text, no colors.
   - **Section 3 — Summary:** Matches the format from the PRD:
     ```
     RECONKIT SUMMARY — target.com — 2026-04-09 14:32
     Subdomains found: 8
     Open ports: 5 (2 high risk, 2 medium, 1 low, 0 safe)
     High risk findings: port 22 (SSH), port 3306 (MySQL) — REVIEW REQUIRED
     Scan duration: 47s
     ```
     If zero open ports: `Open ports: 0 (no high-risk findings)` with note: `All ports returned closed — possible firewall filtering.`
3. Strips all ANSI escape codes from text before writing (via `_strip_ansi()`)
4. Writes to current working directory
5. Returns the filename string

### `_strip_ansi(text: str) -> str`

Removes ANSI escape codes using a regex like `re.sub(r'\033\[[0-9;]*m', '', text)`. Ensures the report file is clean plain text — readable in any text editor, copy-paste ready for lab writeups.

## Shared Utilities — `utils.py`

Imported by `subdomain.py`, `portscan.py`, `report.py`, and `recon.py`. Never run directly.

### `TOP_20_PORTS`

```python
TOP_20_PORTS = [
    (21,   "FTP"),
    (22,   "SSH"),
    (23,   "Telnet"),
    (25,   "SMTP"),
    (53,   "DNS"),
    (80,   "HTTP"),
    (110,  "POP3"),
    (135,  "RPC"),
    (139,  "NetBIOS"),
    (143,  "IMAP"),
    (443,  "HTTPS"),
    (445,  "SMB"),
    (993,  "IMAPS"),
    (995,  "POP3S"),
    (1433, "MSSQL"),
    (3306, "MySQL"),
    (3389, "RDP"),
    (5900, "VNC"),
    (8080, "HTTP-ALT"),
    (8443, "HTTPS-ALT"),
]
```

### `RISK_MAP`

```python
RISK_MAP = {
    21:   "HIGH",      # FTP — cleartext, often misconfigured
    22:   "HIGH",      # SSH — brute-force target
    23:   "HIGH",      # Telnet — cleartext, should never be open
    135:  "HIGH",      # RPC — Windows exploitation vector
    139:  "HIGH",      # NetBIOS — lateral movement
    445:  "HIGH",      # SMB — EternalBlue, WannaCry
    1433: "HIGH",      # MSSQL — database exposure
    3306: "HIGH",      # MySQL — database exposure
    3389: "HIGH",      # RDP — brute-force, BlueKeep
    5900: "HIGH",      # VNC — often unencrypted remote access
    25:   "MEDIUM",    # SMTP — spam relay if misconfigured
    53:   "MEDIUM",    # DNS — zone transfer if misconfigured
    80:   "MEDIUM",    # HTTP — unencrypted web
    110:  "MEDIUM",    # POP3 — cleartext mail
    143:  "MEDIUM",    # IMAP — cleartext mail
    8080: "MEDIUM",    # HTTP-ALT — often dev/proxy servers
    993:  "LOW",       # IMAPS — encrypted mail, lower risk
    995:  "LOW",       # POP3S — encrypted mail, lower risk
    443:  "SAFE",      # HTTPS — encrypted, expected
    8443: "SAFE",      # HTTPS-ALT — encrypted, expected
}
```

Default for any port not in `RISK_MAP`: `"MEDIUM"` — unexpected open port always worth flagging.

### `COLORS`

```python
COLORS = {
    "HIGH":   "\033[91m",   # bright red
    "MEDIUM": "\033[93m",   # bright yellow
    "LOW":    "\033[96m",   # bright cyan
    "SAFE":   "\033[92m",   # bright green
    "CLOSED": "\033[90m",   # dark grey
    "RESET":  "\033[0m",
}
```

### `cprint(level: str, msg: str) -> None`

Unified prefix/color printing for all terminal output.

```python
def cprint(level: str, msg: str) -> None:
    """Print a prefixed, colored message to terminal.

    Levels: "info", "success", "warning", "error"
    """
    PREFIX_MAP = {
        "info":    ("[*]", "\033[97m"),   # white
        "success": ("[+]", "\033[92m"),   # green
        "warning": ("[!]", "\033[93m"),   # yellow
        "error":   ("[-]", "\033[91m"),   # red
    }
    prefix, color = PREFIX_MAP[level]
    print(f"{color}{prefix} {msg}\033[0m")
```

## File Structure

```
hackathon-project/
├── docs/                        # hackathon artifacts
│   ├── learner-profile.md       # background, experience, goals
│   ├── scope.md                 # idea, boundaries, references
│   ├── prd.md                   # epics, user stories, acceptance criteria
│   └── spec.md                  # this file — architecture and build blueprint
├── reconkit/                    # source code
│   ├── recon.py                 # entry point: arg parsing, main flow orchestration
│   ├── disclaimer.py            # consent prompt: display box, validate "yes" input
│   ├── subdomain.py             # crt.sh query: HTTP GET, JSON parse, deduplicate
│   ├── portscan.py              # threaded scanner: 20 ports, 1s timeout, risk classify
│   ├── report.py                # file writer: 3 sections + summary, ANSI-stripped
│   └── utils.py                 # shared: colors, prefixes, risk map, port list, cprint
├── sample/                      # pre-generated example output for judges
│   └── report_example.com_20260409_143205.txt
├── process-notes.md             # learning journal
└── README.md                    # install, usage, sample output, legal disclaimer
```

## Key Technical Decisions

**1. Zero external dependencies (urllib over requests)**
Chose `urllib.request` instead of `requests` for the single crt.sh GET call. Eliminates the only pip dependency. Tradeoff: slightly more verbose HTTP code, but "clone and run" with no install step is a stronger story for both the README and the Devpost submission.

**2. Four-tier risk classification (added LOW tier)**
The PRD specified three tiers (HIGH/MEDIUM/SAFE). During spec design, added a `LOW` tier for encrypted mail protocols (IMAPS, POP3S) — they're lower risk than cleartext equivalents but not "safe" like HTTPS. Tradeoff: slightly more complexity in the color scheme, but more accurate risk communication.

**3. Thread-per-port with shared lock**
Each of the 20 ports gets its own thread. A `threading.Lock()` protects both the shared results list and `print()` calls, preventing garbled terminal output. Tradeoff: 20 threads is fine for this scale, but wouldn't scale to hundreds of ports without a thread pool. Not a concern here — the port list is fixed at 20.

**4. DNS resolution as input validation**
Invalid domain names are not pre-validated with regex. They pass through to `socket.connect()`, which fails at DNS resolution with a clear error message. Tradeoff: the error message is slightly less specific than a regex check ("Could not resolve" vs "Invalid domain format"), but it eliminates unnecessary validation code and handles edge cases (like valid-looking domains that don't resolve) correctly.

## Dependencies & External Services

| Dependency | Type | Purpose | Docs |
|---|---|---|---|
| Python 3.11+ | Runtime | Language runtime | [python.org](https://docs.python.org/3/) |
| `urllib.request` | Stdlib | HTTP GET to crt.sh | [urllib.request docs](https://docs.python.org/3/library/urllib.request.html) |
| `threading` | Stdlib | Concurrent port scanning | [threading docs](https://docs.python.org/3/library/threading.html) |
| `socket` | Stdlib | TCP connection attempts | [socket docs](https://docs.python.org/3/library/socket.html) |
| `json` | Stdlib | Parse crt.sh API response | [json docs](https://docs.python.org/3/library/json.html) |
| `re` | Stdlib | Strip ANSI codes in report | [re docs](https://docs.python.org/3/library/re.html) |
| crt.sh | External API | Subdomain enumeration | [crt.sh](https://crt.sh/) |

**crt.sh notes:**
- No authentication required
- No documented rate limit (but can be slow — 10s timeout recommended)
- Returns duplicate entries across certificate issuances — deduplication required
- May be temporarily unavailable — handled as non-fatal error

## Open Issues

**1. crt.sh response size for large domains.**
Domains like `google.com` may return thousands of certificate records. The JSON response could be several MB. Should `enumerate_subdomains()` cap the number of results displayed (e.g., first 50 with a "[+] ... and N more" message), or print all of them? *Recommendation: print all, but worth testing empirically during build.*

**2. Report filename collisions.**
If the user runs two scans of the same target in the same second, the filename collides. Extremely unlikely in practice. Could add a random suffix, but that adds complexity for a near-zero-probability edge case. *Recommendation: document it, don't fix it.*

**3. Terminal color support on Windows.**
Raw ANSI escape codes work on macOS Terminal, iTerm2, and most Linux terminals. Windows `cmd.exe` without Windows Terminal won't render them. *Recommendation: note macOS/Linux in README. Not worth adding a Windows compatibility layer for this project's scope.*
