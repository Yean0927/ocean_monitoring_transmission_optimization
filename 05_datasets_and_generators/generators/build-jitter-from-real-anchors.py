#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Run the repository's sample generator from the path used in report §7.2."""

import argparse
import sys
from pathlib import Path
from runpy import run_path


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    generator = root / "01_adaptive_protocol_selection/dataset_generators/build-jitter-from-real-anchors.py"
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument("--anchor-input", type=Path)
    parser.add_argument("--output-dir", type=Path)
    paths, args = parser.parse_known_args()
    for option, path in vars(paths).items():
        if path is not None:
            args.extend((f"--{option.replace('_', '-')}", str(root / path)))
    sys.argv[1:] = args
    run_path(str(generator), run_name="__main__")
