"""Restore the ten media payloads used by the archived five-seed experiment."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREPARED = HERE / 'prepared'


def digest(path: Path) -> str:
    result = hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda: source.read(1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', type=Path, default=os.environ.get('OCEAN_DATA_DIR', ROOT / 'data'),
                        help='Directory containing video_samples and images')
    parser.add_argument('--image-dir', type=Path, default=os.environ.get('OCEAN_IMAGE_DIR'),
                        help='Override the directory of the nine system PNGs')
    args = parser.parse_args()
    data = args.data_dir.expanduser()
    folders = {'V1': data / 'video_samples', 'I1': (args.image_dir or data / 'images').expanduser()}
    measurements = json.loads((PREPARED / 'codec-measurements.json').read_text())
    missing = []
    count = 0
    for row in measurements:
        stream = row['stream']
        if stream not in folders:
            continue
        checksum = row['source_sha256']
        target = PREPARED / 'assets' / f'{stream}-{checksum}.raw'
        source = folders[stream] / Path(row['source']).name
        if target.exists():
            if digest(target) != checksum:
                parser.error(f'Existing payload differs from archive: {target}')
        elif not source.is_file():
            missing.append(str(source))
            continue
        elif digest(source) != checksum:
            parser.error(f'Input SHA-256 differs from archive: {source}')
        else:
            with source.open('rb') as reader, target.open('xb') as writer:
                shutil.copyfileobj(reader, writer)
        count += 1
    if missing:
        parser.error('Supply original files and retry:\n' + '\n'.join(missing))
    print(f'Verified {count} archived media payloads in {PREPARED / "assets"}')


if __name__ == '__main__':
    main()
