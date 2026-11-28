"""Run the configured experiment without overwriting previous results."""

import argparse
from pathlib import Path
import sys

from .experiment import run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try:
        decision = run(args.config, args.out)
    except (OSError, ValueError, KeyError, OverflowError) as exc:
        print(f'{parser.prog}: {exc}', file=sys.stderr)
        return 1
    print(decision)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
