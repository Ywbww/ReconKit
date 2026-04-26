import re
from datetime import datetime


def _strip_ansi(text: str) -> str:
    return re.sub(r'\033\[[0-9;]*m', '', text)


def generate(target: str, subdomains: list[str], ports: list[dict], duration: float) -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"report_{target}_{timestamp}.txt"

    divider = "-" * 40
    lines: list[str] = []

    lines.append("Section 1 — Subdomains Found")
    lines.append(divider)
    if subdomains:
        for sub in subdomains:
            lines.append(sub)
    else:
        lines.append("No subdomains found via crt.sh")
    lines.append("")

    lines.append("Section 2 — Port Scan Results")
    lines.append(divider)
    for p in ports:
        port = p.get("port", 0)
        status = p.get("status", "closed")
        service = p.get("service", "")
        risk_level = p.get("risk_level", "")
        status_label = "OPEN" if status == "open" else "CLOSED"
        if status_label == "OPEN":
            lines.append(f"[{status_label:6}] {port:5}/tcp  {service:<12}  {risk_level}")
        else:
            lines.append(f"[{status_label:6}] {port:5}/tcp  {service:<12}")
    lines.append("")

    lines.append("Section 3 — Summary")
    lines.append(divider)

    open_ports = [p for p in ports if p.get("status") == "open"]
    open_count = len(open_ports)
    high = sum(1 for p in open_ports if p.get("risk_level") == "HIGH")
    medium = sum(1 for p in open_ports if p.get("risk_level") == "MEDIUM")
    low = sum(1 for p in open_ports if p.get("risk_level") == "LOW")
    safe = sum(1 for p in open_ports if p.get("risk_level") == "SAFE")

    summary_ts = datetime.now().strftime("%Y-%m-%d %H:%M")
    duration_int = int(round(duration))

    lines.append(f"RECONKIT SUMMARY — {target} — {summary_ts}")
    lines.append(f"Subdomains found: {len(subdomains)}")

    if open_count == 0:
        lines.append("Open ports: 0 (no high-risk findings)")
        lines.append("All ports returned closed — possible firewall filtering.")
    else:
        lines.append(f"Open ports: {open_count} ({high} high risk, {medium} medium, {low} low, {safe} safe)")
        if high > 0:
            high_findings = [
                f"port {p.get('port')} ({p.get('service')})"
                for p in open_ports
                if p.get("risk_level") == "HIGH"
            ]
            lines.append(f"High risk findings: {', '.join(high_findings)} — REVIEW REQUIRED")

    lines.append(f"Scan duration: {duration_int}s")

    content = _strip_ansi("\n".join(lines) + "\n")
    with open(filename, "w", encoding="utf-8") as f:
        f.write(content)

    return filename
