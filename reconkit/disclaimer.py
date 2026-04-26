def show_disclaimer() -> bool:
    print("┌──────────────────────────────────────────────────────────────┐")
    print("│  ReconKit - Reconnaissance Tool                             │")
    print("│  WARNING: For authorized testing only.                      │")
    print("│  Only scan targets you own or have explicit permission       │")
    print("│  to test. Unauthorized scanning may be illegal.             │")
    print("└──────────────────────────────────────────────────────────────┘")
    answer = input("Do you have authorization to scan this target? (yes/no): ").strip().lower()
    return answer == "yes"
