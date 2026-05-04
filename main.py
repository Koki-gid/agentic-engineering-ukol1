"""Entry point for the Web Research Pipeline."""

import sys
from dotenv import load_dotenv

load_dotenv()

from pipeline import budget
from pipeline.supervisor import run_pipeline

DEFAULT_TOKEN_LIMIT = 10_000


def main() -> None:
    args = sys.argv[1:]

    # Parse optional --limit flag: python main.py --limit 5000 "topic"
    token_limit = DEFAULT_TOKEN_LIMIT
    if "--limit" in args:
        idx = args.index("--limit")
        try:
            token_limit = int(args[idx + 1])
            args = args[:idx] + args[idx + 2:]
        except (IndexError, ValueError):
            print("Chyba: --limit vyžaduje číselnou hodnotu.")
            sys.exit(1)

    topic = " ".join(args).strip() if args else input("Zadejte téma výzkumu: ").strip()

    if not topic:
        print("Chyba: Zadejte téma výzkumu.")
        sys.exit(1)

    budget.configure(token_limit)
    print(f"Token limit: {token_limit:,} tokenů")

    report = run_pipeline(topic)

    print(f"\n{'='*60}")
    print(f"FINÁLNÍ REPORT  |  Spotřebováno: {budget.status()}")
    print(f"{'='*60}\n")
    print(report)


if __name__ == "__main__":
    main()
