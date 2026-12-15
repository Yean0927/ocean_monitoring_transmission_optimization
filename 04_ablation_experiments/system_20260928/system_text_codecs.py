# SPDX-License-Identifier: GPL-2.0-only
"""Typed D1/D3 payloads and ADCP observations for the Chapter 6 simulator."""

import json
import math

import pyarrow as pa

from text_codecs import NumericPacket, clean_cell, parse_datetime_ms, parse_float, split_delimited


def add_column(arrays, fields, name, values, pa_type):
    arrays.append(pa.array(values, type=pa_type))
    fields.append(pa.field(name, pa_type))


def build_columnar_table(dataset):
    """Build a typed Arrow table column-by-column from the raw records."""
    arrays = []
    fields = []

    if dataset.kind == "big_weather_csv":
        names = [
            "air_temperature",
            "atmosphere",
            "wind_speed",
            "wind_direction",
            "maximum_instantaneous_air_speed",
            "wind_direction_at_maximum_instantaneous_wind_speed",
            "relative_humidity",
            "rainfall",
            "heading",
            "pitch",
            "roll",
        ]
        time_ms = []
        values = {name: [] for name in names}
        for record in dataset.records:
            cells = split_delimited(record.text, ",")
            if not cells or clean_cell(cells[0]).lower() == "time":
                continue
            timestamp = parse_datetime_ms(cells[0])
            if timestamp is None:
                continue
            time_ms.append(timestamp)
            for index, name in enumerate(names, start=1):
                values[name].append(None if index >= len(cells) or clean_cell(cells[index]) == "" else parse_float(cells[index]))
        add_column(arrays, fields, "time_ms", time_ms, pa.int64())
        for name in names:
            add_column(arrays, fields, name, values[name], pa.float64())

    elif dataset.kind == "wave_sensor_tsv":
        names = ["ax", "ay", "az", "wx", "wy", "wz", "angle_x", "angle_y", "angle_z", "temperature", "hx", "hy", "hz"]
        address = []
        time_s = []
        chip_time_ms = []
        values = {name: [] for name in names}
        for record in dataset.records:
            text = clean_cell(record.text)
            if not text or text.startswith("StartTime") or text.startswith("address"):
                continue
            cells = split_delimited(record.text, "\t")
            if len(cells) < 3:
                continue
            timestamp = parse_datetime_ms(cells[2])
            if timestamp is None:
                continue
            address.append(cells[0])
            time_s.append(None if clean_cell(cells[1]) == "" else parse_float(cells[1]))
            chip_time_ms.append(timestamp)
            for index, name in enumerate(names, start=3):
                values[name].append(None if index >= len(cells) or clean_cell(cells[index]) == "" else parse_float(cells[index]))
        add_column(arrays, fields, "address", address, pa.dictionary(pa.int32(), pa.string()))
        add_column(arrays, fields, "time_s", time_s, pa.float64())
        add_column(arrays, fields, "chip_time_ms", chip_time_ms, pa.int64())
        for name in names:
            add_column(arrays, fields, name, values[name], pa.float64())

    else:
        raise ValueError(f"Unsupported dataset kind: {dataset.kind}")

    return pa.Table.from_arrays(arrays, schema=pa.schema(fields))



def scalar_equal(left, right):
    if left is None or right is None:
        return left is None and right is None
    if isinstance(left, float) and isinstance(right, float) and math.isnan(left) and math.isnan(right):
        return True
    return left == right


def tables_equal(left, right):
    if left.num_rows != right.num_rows or left.column_names != right.column_names:
        return False
    for name in left.column_names:
        left_values = left[name].to_pylist()
        right_values = right[name].to_pylist()
        if len(left_values) != len(right_values):
            return False
        for a, b in zip(left_values, right_values):
            if not scalar_equal(a, b):
                return False
    return True


def split_numeric_packet(packet, segment_rows):
    if segment_rows <= 0 or len(packet.timestamps) <= segment_rows:
        return [packet]
    packets = []
    for start in range(0, len(packet.timestamps), segment_rows):
        end = min(start + segment_rows, len(packet.timestamps))
        values = {column: packet.values[column][start:end] for column in packet.columns}
        packets.append(NumericPacket(timestamps=packet.timestamps[start:end], columns=packet.columns, values=values))
    return packets


def parse_d4_semantic_numeric(dataset):
    rows = []
    keys = set()
    timestamps = []
    for record in dataset.records:
        text = record.text
        if "adcp_preprocessing_data" not in text:
            continue
        log_timestamp = parse_datetime_ms(text[:19]) if len(text) >= 19 else None
        payload = text.split("adcp_preprocessing_data", 1)[-1]
        payload = payload.split(":", 1)[-1].strip()
        try:
            item = json.loads(payload)
        except json.JSONDecodeError:
            continue
        timestamp = parse_datetime_ms(str(item.get("time", ""))) or log_timestamp
        if timestamp is None:
            continue
        row = {}
        for name in ["beam_Angle", "distance_1st_Cell", "ed", "heading", "pitch", "roll", "wN", "wS"]:
            if name in item:
                row[name] = parse_float(str(item[name]))
        beams = item.get("beams", [])
        for cell_index, cell in enumerate(beams):
            if not isinstance(cell, list):
                continue
            for beam_index, beam in enumerate(cell):
                if not isinstance(beam, dict):
                    continue
                for metric in ["corrleation_Magnitude", "echo_Intensity", "good_Percent", "velocity"]:
                    key = f"cell_{cell_index:03d}_beam_{beam_index}_{metric}"
                    row[key] = parse_float(str(beam.get(metric, "")))
        keys.update(row.keys())
        rows.append(row)
        timestamps.append(timestamp)
    columns = sorted(keys)
    values = {column: [] for column in columns}
    for row in rows:
        for column in columns:
            values[column].append(row.get(column, math.nan))
    return NumericPacket(timestamps=timestamps, columns=columns, values=values)
