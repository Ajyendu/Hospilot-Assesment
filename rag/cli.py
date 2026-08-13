"""CLI: python cli.py "How many ICU beds are available?" """

from __future__ import annotations

import json
import sys

from ask import ask


def main() -> None:
    if len(sys.argv) < 2:
        print('Usage: python cli.py "your question"')
        sys.exit(1)
    result = ask(" ".join(sys.argv[1:]))
    print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()
