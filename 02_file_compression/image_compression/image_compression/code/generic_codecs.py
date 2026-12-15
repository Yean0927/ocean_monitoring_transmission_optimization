# SPDX-License-Identifier: GPL-2.0-only
# Encode PNG file bytes with the general-purpose codecs from Section 4.4.
import gzip
import io
import pyarrow as pa
import pyarrow.parquet as pq
from numeric_codecs import encode_values_gorilla, decode_values_gorilla, encode_values_chimp, decode_values_chimp


def gzip_compress(data: bytes) -> bytes:
    try:
        return gzip.compress(data, compresslevel=6, mtime=0)
    except TypeError:
        return gzip.compress(data, compresslevel=6)


def bytes_to_u32_values(data: bytes) -> tuple[list[float], int]:
    padding = (-len(data)) % 4
    padded = data + (b"\x00" * padding)
    values = [float(int.from_bytes(padded[index : index + 4], "big")) for index in range(0, len(padded), 4)]
    return values, padding


def u32_values_to_bytes(values: list[float], padding: int) -> bytes:
    restored = bytearray()
    for value in values:
        restored.extend(int(value).to_bytes(4, "big"))
    if padding:
        del restored[-padding:]
    return bytes(restored)


def encode_numeric_png_bytes(data: bytes, method: str) -> bytes:
    values, padding = bytes_to_u32_values(data)
    if method == "gorilla":
        encoded_values = encode_values_gorilla(values)
    elif method == "chimp":
        encoded_values = encode_values_chimp(values)
    else:
        raise ValueError(method)
    header = f"PNG_NUM1,{method},{len(values)},{padding}\n".encode("ascii")
    return header + encoded_values


def decode_numeric_png_bytes(compressed: bytes) -> bytes:
    meta, payload = compressed.split(b"\n", 1)
    _, codec, count, pad = meta.decode("ascii").split(",")
    count_i = int(count)
    pad_i = int(pad)
    if codec == "gorilla":
        restored_values = decode_values_gorilla(payload, count_i)
    elif codec == "chimp":
        restored_values = decode_values_chimp(payload, count_i)
    else:
        raise ValueError(codec)
    return u32_values_to_bytes(restored_values, pad_i)


def encode_parquet_png_bytes(data: bytes, compression: str) -> bytes:
    chunk_size = 4096
    rows = [
        {"chunk_id": index // chunk_size, "payload": data[index : index + chunk_size]}
        for index in range(0, len(data), chunk_size)
    ]
    table = pa.Table.from_pylist(rows if rows else [{"chunk_id": 0, "payload": b""}])
    buffer = io.BytesIO()
    pq.write_table(table, buffer, compression=compression)
    return buffer.getvalue()


def decode_parquet_png_bytes(compressed: bytes) -> bytes:
    restored_rows = pq.read_table(io.BytesIO(compressed)).to_pylist()
    return b"".join(row["payload"] for row in restored_rows)
