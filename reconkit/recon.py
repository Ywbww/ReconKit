import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from reconkit.utils import cprint
from reconkit.disclaimer import show_disclaimer
from reconkit.subdomain import enumerate_subdomains
from reconkit.portscan import scan
from reconkit.report import generate


def validate_input() -> tuple[str, bool]:
    if len(sys.argv) != 2:
        cprint("error", "No target specified.")
        cprint("info", "Usage: python3 reconkit/recon.py <target>")
        sys.exit(1)

    target = sys.argv[1].strip()

    is_ip = False
    if ":" in target:
        is_ip = True
    elif "." in target and all(c in "0123456789." for c in target):
        is_ip = True

    return (target, is_ip)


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
