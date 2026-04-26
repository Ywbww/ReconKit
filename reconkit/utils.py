TOP_20_PORTS: list[tuple[int, str]] = [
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

RISK_MAP: dict[int, str] = {
    21:   "HIGH",
    22:   "HIGH",
    23:   "HIGH",
    25:   "MEDIUM",
    53:   "MEDIUM",
    80:   "MEDIUM",
    110:  "MEDIUM",
    135:  "HIGH",
    139:  "HIGH",
    143:  "MEDIUM",
    443:  "SAFE",
    445:  "HIGH",
    993:  "LOW",
    995:  "LOW",
    1433: "HIGH",
    3306: "HIGH",
    3389: "HIGH",
    5900: "HIGH",
    8080: "MEDIUM",
    8443: "SAFE",
}

COLORS: dict[str, str] = {
    "HIGH":   "\033[91m",   # bright red
    "MEDIUM": "\033[93m",   # bright yellow
    "LOW":    "\033[96m",   # bright cyan
    "SAFE":   "\033[92m",   # bright green
    "CLOSED": "\033[90m",   # dark grey
    "RESET":  "\033[0m",
}


def cprint(level: str, msg: str) -> None:
    PREFIX_MAP: dict[str, tuple[str, str]] = {
        "info":    ("[*]", "\033[97m"),  # white
        "success": ("[+]", "\033[92m"),  # green
        "warning": ("[!]", "\033[93m"),  # yellow
        "error":   ("[-]", "\033[91m"),  # red
    }
    prefix, color = PREFIX_MAP[level]
    print(f"{color}{prefix} {msg}\033[0m")
