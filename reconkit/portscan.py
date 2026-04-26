import os
import socket
import sys
import threading

from reconkit.utils import COLORS, RISK_MAP, TOP_20_PORTS, cprint


def _scan_port(
    target: str,
    port: int,
    service: str,
    results: list,
    lock: threading.Lock,
) -> None:
    risk_level = RISK_MAP.get(port, "MEDIUM")
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(1.0)
    status = "closed"
    try:
        try:
            sock.connect((target, port))
            status = "open"
        except socket.gaierror:
            with lock:
                cprint(
                    "error",
                    f"Could not resolve {target}. Check the domain name "
                    f"and your connection.",
                )
                sys.stdout.flush()
                sys.stderr.flush()
            os._exit(1)
        except (socket.timeout, OSError):
            status = "closed"
    finally:
        try:
            sock.close()
        except OSError:
            pass

    result = {
        "port": port,
        "status": status,
        "service": service,
        "risk_level": risk_level,
    }

    with lock:
        results.append(result)
        if status == "open":
            line = (
                f"{COLORS[risk_level]}[PORT OPEN]  {port:5}/tcp  "
                f"{service:<12} {risk_level}{COLORS['RESET']}"
            )
        else:
            line = (
                f"{COLORS['CLOSED']}[PORT CLOSED] {port:5}/tcp  "
                f"{service:<12}{COLORS['RESET']}"
            )
        print(line)


def scan(target: str) -> list[dict]:
    results: list[dict] = []
    lock = threading.Lock()

    threads: list[threading.Thread] = []
    for port, service in TOP_20_PORTS:
        thread = threading.Thread(
            target=_scan_port,
            args=(target, port, service, results, lock),
        )
        threads.append(thread)
        thread.start()

    for thread in threads:
        thread.join()

    open_ports = [r for r in results if r["status"] == "open"]
    n_open = len(open_ports)
    high = sum(1 for r in open_ports if r["risk_level"] == "HIGH")
    medium = sum(1 for r in open_ports if r["risk_level"] == "MEDIUM")
    low = sum(1 for r in open_ports if r["risk_level"] == "LOW")
    safe = sum(1 for r in open_ports if r["risk_level"] == "SAFE")

    cprint(
        "info",
        f"Port scan complete. {n_open} open ports found "
        f"({high} HIGH, {medium} MEDIUM, {low} LOW, {safe} SAFE)",
    )

    if n_open == 0:
        cprint(
            "warning",
            "Note: All ports closed or filtered. This may indicate a "
            "firewall is blocking the scan, or the host is down.",
        )

    return results
