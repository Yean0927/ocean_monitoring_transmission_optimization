#!/usr/bin/env python3
"""Use the video benchmark with the latency definition from Table 4-8."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from video_compression.code.run_video_compression_experiment import main


if __name__ == "__main__":
    raise SystemExit(main(include_decode=False))
