"""Source record boundaries shared by input preparation and report generation."""
from hashlib import sha256
from itertools import cycle
from pathlib import Path


def split_header(stream, records):
    """Return the repeated batch header and the records played in a loop."""
    start = 0
    if stream in (0, 1):
        start = 1
    elif stream == 2:
        while start < len(records) and records[start].text.startswith(('StartTime', 'address')):
            start += 1
    return records[:start], records[start:]


def original_record_counts(definitions, text_sources):
    """Count source rows (or one media file) per object, before time cut-off."""
    if all('chunk_count' in item for item in definitions):
        return {item['id']: int(item['record_count']) for item in definitions}

    # Archived files.json used record_count for chunks. Replay the original
    # record boundaries, including D3's unterminated final row at each wrap.
    # The digest in the archived asset name checks the exact bytes and order.
    sources = {stream: (b''.join(r.raw for r in header), cycle(records))
               for stream, (header, records) in text_sources.items()}
    counts = {}
    for item in definitions:
        stream = item['stream']
        if stream >= 4:
            counts[item['id']] = 1
            continue
        header, rows = sources[stream]
        size, count = len(header), 0
        digest = sha256(header)
        while size < item['raw_bytes']:
            row = next(rows).raw
            digest.update(row)
            size += len(row)
            count += 1
        if size != item['raw_bytes'] or not Path(item['raw_path']).stem.endswith(digest.hexdigest()):
            raise ValueError(f"Source records do not match archived file {item['id']}")
        counts[item['id']] = count
    return counts
