# SPDX-License-Identifier: GPL-2.0-only
# Extracted unchanged from run_edge_compression_experiment.py; see provenance/README.md.
import struct


class BitWriter:
    def __init__(self):
        self.data = bytearray()
        self.current = 0
        self.used = 0

    def write_bit(self, bit):
        if bit:
            self.current |= 1 << (7 - self.used)
        self.used += 1
        if self.used == 8:
            self.data.append(self.current)
            self.current = 0
            self.used = 0

    def write_bits(self, value, width):
        if width <= 0:
            return
        for shift in range(width - 1, -1, -1):
            self.write_bit((value >> shift) & 1)

    def write_signed(self, value, width):
        if value < 0:
            value += 1 << width
        self.write_bits(value, width)

    def finish(self):
        if self.used:
            self.data.append(self.current)
            self.current = 0
            self.used = 0
        return bytes(self.data)


class BitReader:
    def __init__(self, data):
        self.data = data
        self.index = 0
        self.used = 0

    def read_bit(self):
        if self.index >= len(self.data):
            raise EOFError("bitstream ended unexpectedly")
        bit = (self.data[self.index] >> (7 - self.used)) & 1
        self.used += 1
        if self.used == 8:
            self.index += 1
            self.used = 0
        return bit

    def read_bits(self, width):
        value = 0
        for _ in range(width):
            value = (value << 1) | self.read_bit()
        return value

    def read_signed(self, width):
        value = self.read_bits(width)
        sign_bit = 1 << (width - 1)
        if value & sign_bit:
            value -= 1 << width
        return value


def float_to_bits(value):
    return struct.unpack(">Q", struct.pack(">d", float(value)))[0]


def bits_to_float(value):
    return struct.unpack(">d", struct.pack(">Q", value))[0]


def leading_zeros(value):
    return 64 - value.bit_length() if value else 64


def trailing_zeros(value):
    if value == 0:
        return 64
    return (value & -value).bit_length() - 1


def encode_values_gorilla(values):
    writer = BitWriter()
    if not values:
        return writer.finish()
    bits = [float_to_bits(value) for value in values]
    writer.write_bits(bits[0], 64)
    previous = bits[0]
    stored_leading = 64
    stored_trailing = 0
    for current in bits[1:]:
        xor = current ^ previous
        if xor == 0:
            writer.write_bit(0)
        else:
            writer.write_bit(1)
            leading = min(leading_zeros(xor), 31)
            trailing = trailing_zeros(xor)
            if stored_leading != 64 and leading >= stored_leading and trailing >= stored_trailing:
                writer.write_bit(0)
                significant = 64 - stored_leading - stored_trailing
                writer.write_bits(xor >> stored_trailing, significant)
            else:
                writer.write_bit(1)
                significant = 64 - leading - trailing
                writer.write_bits(leading, 5)
                writer.write_bits(0 if significant == 64 else significant, 6)
                writer.write_bits(xor >> trailing, significant)
                stored_leading = leading
                stored_trailing = trailing
        previous = current
    return writer.finish()


def decode_values_gorilla(data, count):
    if count == 0:
        return []
    reader = BitReader(data)
    previous = reader.read_bits(64)
    values = [bits_to_float(previous)]
    stored_leading = 64
    stored_trailing = 0
    while len(values) < count:
        control = reader.read_bit()
        if control == 0:
            current = previous
        else:
            reuse_window = reader.read_bit() == 0
            if reuse_window:
                leading = stored_leading
                trailing = stored_trailing
                significant = 64 - leading - trailing
            else:
                leading = reader.read_bits(5)
                significant = reader.read_bits(6)
                if significant == 0:
                    significant = 64
                trailing = 64 - leading - significant
                stored_leading = leading
                stored_trailing = trailing
            meaningful = reader.read_bits(significant)
            current = previous ^ (meaningful << trailing)
        values.append(bits_to_float(current))
        previous = current
    return values


def encode_values_chimp(values):
    writer = BitWriter()
    if not values:
        return writer.finish()
    bits = [float_to_bits(value) for value in values]
    writer.write_bits(bits[0], 64)
    window = [bits[0]]
    for current in bits[1:]:
        best_offset = 0
        best_xor = current ^ window[-1]
        best_score = best_xor.bit_length()
        max_offset = min(len(window), 128)
        for offset in range(max_offset):
            reference = window[-1 - offset]
            xor = current ^ reference
            score = xor.bit_length()
            if score < best_score:
                best_offset = offset
                best_xor = xor
                best_score = score
                if score == 0:
                    break
        writer.write_bits(best_offset, 7)
        if best_xor == 0:
            writer.write_bit(0)
        else:
            writer.write_bit(1)
            leading = leading_zeros(best_xor)
            trailing = trailing_zeros(best_xor)
            significant = 64 - leading - trailing
            writer.write_bits(leading, 6)
            writer.write_bits(0 if significant == 64 else significant, 6)
            writer.write_bits(best_xor >> trailing, significant)
        window.append(current)
        if len(window) > 128:
            window.pop(0)
    return writer.finish()


def decode_values_chimp(data, count):
    if count == 0:
        return []
    reader = BitReader(data)
    first = reader.read_bits(64)
    values = [bits_to_float(first)]
    window = [first]
    while len(values) < count:
        offset = reader.read_bits(7)
        has_xor = reader.read_bit()
        reference = window[-1 - offset]
        if has_xor:
            leading = reader.read_bits(6)
            significant = reader.read_bits(6)
            if significant == 0:
                significant = 64
            trailing = 64 - leading - significant
            meaningful = reader.read_bits(significant)
            current = reference ^ (meaningful << trailing)
        else:
            current = reference
        values.append(bits_to_float(current))
        window.append(current)
        if len(window) > 128:
            window.pop(0)
    return values
