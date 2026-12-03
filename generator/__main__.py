"""Command line: python -m generator --out data --seed 20261202"""

import argparse
from pathlib import Path

from .output import write_all
from .world import build


def main():
    parser = argparse.ArgumentParser(description="Generate the synthetic snapshots and ground truth.")
    parser.add_argument("--out", type=Path, required=True, help="output folder, e.g. data")
    parser.add_argument("--seed", type=int, required=True, help="random seed")
    args = parser.parse_args()
    write_all(build(args.seed), args.out)
    print(f"Synthetic data written to {args.out}/ (seed {args.seed})")


if __name__ == "__main__":
    main()
