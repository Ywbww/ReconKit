import json
import socket
import urllib.error
import urllib.request

from reconkit.utils import cprint


def enumerate_subdomains(domain: str) -> list[str]:
    url = f"https://crt.sh/?q=%.{domain}&output=json"
    suffix = f".{domain}"

    cprint("info", "Querying crt.sh for subdomains...")

    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            raw = response.read().decode("utf-8", errors="replace")
        records = json.loads(raw)
    except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError):
        cprint(
            "warning",
            "Could not reach crt.sh (connection timeout). Subdomain enumeration "
            "skipped. Continuing with port scan on main domain only...",
        )
        return []
    except (json.JSONDecodeError, ValueError):
        cprint(
            "warning",
            "Could not reach crt.sh (connection timeout). Subdomain enumeration "
            "skipped. Continuing with port scan on main domain only...",
        )
        return []

    found: set[str] = set()
    for record in records:
        name_value = record.get("name_value", "")
        for entry in name_value.split("\n"):
            sub = entry.strip()
            if sub.startswith("*."):
                sub = sub[2:]
            sub = sub.strip().lower()
            if not sub:
                continue
            if not sub.endswith(suffix):
                continue
            found.add(sub)

    sorted_subs = sorted(found)
    for sub in sorted_subs:
        cprint("success", f"Found: {sub}")

    if not sorted_subs:
        cprint(
            "warning",
            "No subdomains found via crt.sh. This may mean the domain has no "
            "certificate history, or crt.sh is temporarily unavailable. "
            "Continuing to port scan on main domain only...",
        )
    else:
        cprint(
            "info",
            f"Subdomain enumeration complete. Found {len(sorted_subs)} subdomains.",
        )

    return sorted_subs
