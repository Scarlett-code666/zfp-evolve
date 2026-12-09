#!/usr/bin/env python3
"""Encode error-checked 3D fields as native zfp or adaptive zfp tiles."""

import argparse
import ctypes as ct
from itertools import product
import math
from pathlib import Path
import struct

import numpy as np

from benchmark import Encoder, Zfp

MAGIC = b"ZFA1"
HEADER = struct.Struct("<4sB3I3Hd")
# A tag stores the layout in bits 0–2, step in bits 3–5 and predictor in bits 6–7.
# The all-ones tag is a constant tile with no zfp payload.
TILE = struct.Struct("<BI")
OFFSET = struct.Struct("<d")
AFFINE = struct.Struct("<4d")
DTYPES = {3: np.dtype("float32"), 4: np.dtype("float64")}
LEVELS = (-1, 0, 1, 2, 3, 4)
QUANT_STEPS = (2.0, 1.75, 1.5, 1.0)
LAYOUTS = ("3d", "reverse", "xy", "xz", "yz", "1d")
PLANES = {"xy": (0, 1, 2), "xz": (1, 0, 2), "yz": (2, 0, 1)}
# Policy selected by evolve_size.py. Tile dimensions are in z, y, x order.
DEFAULT_TILE = (4, 24, 24)
DEFAULT_LAYOUTS = LAYOUTS
DEFAULT_CENTER = True
DEFAULT_MAX_LEVEL = 4
DEFAULT_QUANT = False
DEFAULT_AFFINE = True


def max_error(data, decoded):
    with np.errstate(over="ignore", invalid="ignore"):
        error = float(np.max(np.abs(data.astype(np.float64) - decoded)))
    return error if math.isfinite(error) else math.inf


def tolerance_at(cap, index):
    try:
        return math.ldexp(cap, LEVELS[index])
    except OverflowError:
        return math.inf


def native_at(zfp, data, tolerance):
    data = np.ascontiguousarray(data)
    mode = "reversible" if tolerance is None else "accuracy"
    with Encoder(zfp, data, mode, tolerance) as encoder:
        size, _ = encoder.compress(header=True)
        return encoder.buffer[:size]


def decode_native(zfp, payload):
    lib = zfp.lib
    word_bytes = ct.c_size_t.in_dll(lib, "stream_word_bits").value // 8
    if len(payload) < 12 or len(payload) % word_bytes:
        raise ValueError("invalid native zfp stream length")
    buffer = ct.create_string_buffer(payload, len(payload))
    bits = lib.stream_open(buffer, len(buffer))
    stream = lib.zfp_stream_open(bits)
    field = lib.zfp_field_alloc()
    try:
        if not lib.zfp_read_header(stream, field, 7):
            raise ValueError("invalid native zfp header")
        scalar = lib.zfp_field_type(field)
        if scalar not in DTYPES or lib.zfp_field_dimensionality(field) != 3:
            raise ValueError("expected a 3D floating-point zfp field")
        shape = (ct.c_size_t * 3)()
        lib.zfp_field_size(field, shape)
        restored = np.empty(tuple(reversed(shape)), dtype=DTYPES[scalar])
        lib.zfp_field_set_pointer(field, restored.ctypes.data)
        if lib.zfp_decompress(stream, field) != len(payload):
            raise ValueError("invalid native zfp payload length")
        return restored
    finally:
        lib.zfp_field_free(field)
        lib.zfp_stream_close(stream)
        lib.stream_close(bits)


def best_native(zfp, data, cap):
    # Both the native and adaptive paths get the same configured tolerance ladder.
    # Keep the shortest checked file, including its standard zfp header.
    best = None
    for index in reversed(range(len(LEVELS))):
        tolerance = tolerance_at(cap, index)
        if not 0 < tolerance < math.inf:
            continue
        payload = native_at(zfp, data, tolerance)
        if best is not None and len(payload) >= len(best[0]):
            continue
        error = max_error(data, decode_native(zfp, payload))
        if error <= cap:
            best = payload, error, tolerance
    if best is not None:
        return best
    payload = native_at(zfp, data, None)
    error = max_error(data, decode_native(zfp, payload))
    if error > cap:
        raise ValueError("no native zfp stream passes the error check")
    return payload, error, None


def tile_slices(shape, tile_shape):
    for origin in product(*(range(0, n, t) for n, t in zip(shape, tile_shape))):
        yield tuple(slice(o, min(o + t, n)) for o, t, n in zip(origin, tile_shape, shape))


def layout_shape(shape, layout):
    if layout == "3d":
        return shape
    if layout == "reverse":
        return shape[::-1]
    if layout == "1d":
        return (math.prod(shape),)
    layers, height, width = (shape[i] for i in PLANES[layout])
    return (layers * ((height + 3) // 4 * 4), width)


def to_layout(data, layout):
    if layout == "reverse":
        return np.ascontiguousarray(data.transpose(2, 1, 0))
    shape = layout_shape(data.shape, layout)
    if layout in PLANES:
        planes = data.transpose(PLANES[layout])
        height = shape[0] // planes.shape[0]
        if planes.shape[1] != height:
            planes = np.pad(planes, ((0, 0), (0, height - planes.shape[1]), (0, 0)), mode="edge")
        return np.ascontiguousarray(planes).reshape(shape)
    return np.ascontiguousarray(data).reshape(shape)


def from_layout(data, shape, layout):
    if layout == "reverse":
        return data.transpose(2, 1, 0)
    if layout in PLANES:
        axes = PLANES[layout]
        layers, height, width = (shape[i] for i in axes)
        planes = data.reshape(layers, data.shape[0] // layers, width)[:, :height, :]
        return planes.transpose(tuple(axes.index(i) for i in range(3)))
    return data.reshape(shape)


def pack_quantized(zfp, data, cap, anchor, layouts, best):
    centered = data.astype(np.float64) - float(anchor)
    for level, factor in enumerate(QUANT_STEPS):
        step = cap * factor
        if not 0 < step < math.inf:
            continue
        with np.errstate(over="ignore", invalid="ignore"):
            values = np.rint(centered / step)
        # Leave headroom for the reversible 3D Lorenzo transform.
        if not np.isfinite(values).all() or np.max(np.abs(values)) > 2**21:
            continue
        restored = (values * step + float(anchor)).astype(data.dtype)
        if max_error(data, restored) > cap:
            continue
        indices = values.astype(np.int32)
        for layout in layouts:
            packed = to_layout(indices, layout)
            with Encoder(zfp, packed, "reversible", None) as encoder:
                size, _ = encoder.compress()
                if best is None or TILE.size + OFFSET.size + size < len(best):
                    tag = 0x80 | LAYOUTS.index(layout) | (level << 3)
                    best = (TILE.pack(tag, size + OFFSET.size) + OFFSET.pack(anchor)
                            + encoder.buffer[:size])
    return best


def plane_parameters(data):
    mean = float(data.mean(dtype=np.float64))
    slopes = []
    for axis, n in enumerate(data.shape):
        faces = np.moveaxis(data, axis, 0)
        slopes.append((float(faces[-1].mean(dtype=np.float64))
                       - float(faces[0].mean(dtype=np.float64))) / (n - 1) if n > 1 else 0.0)
    return mean, *slopes


def affine_field(coefficients, shape, dtype):
    z, y, x = (np.arange(n, dtype=np.float64) - 0.5 * (n - 1) for n in shape)
    mean, dz, dy, dx = coefficients
    return (mean + dz * z[:, None, None] + dy * y[None, :, None]
            + dx * x[None, None, :]).astype(dtype)


def pack_tile(zfp, data, cap, layouts, center, max_level, quant, affine):
    lo, hi = float(data.min()), float(data.max())
    anchor = data.dtype.type(lo * 0.5 + hi * 0.5)
    if max(abs(float(anchor) - lo), abs(hi - float(anchor))) <= cap:
        return TILE.pack(0xff, OFFSET.size) + OFFSET.pack(anchor)
    best = None
    predictors = [(0, b"", None)]
    if center and anchor != 0:
        predictors.append((0x40, OFFSET.pack(anchor), anchor))
    if affine:
        with np.errstate(over="ignore", invalid="ignore"):
            coefficients = plane_parameters(data)
            if all(map(math.isfinite, coefficients)):
                predictors.append((0xc0, AFFINE.pack(*coefficients),
                                   affine_field(coefficients, data.shape, data.dtype)))
    for flag, metadata, predictor in predictors:
        with np.errstate(over="ignore", invalid="ignore"):
            residual = data if predictor is None else data - predictor
        if not np.isfinite(residual).all():
            continue
        for layout in layouts:
            packed = to_layout(residual, layout)
            # zfp emits more bit planes as its fixed-accuracy tolerance tightens.
            # Once a stream is already too long, finer levels cannot improve it.
            for index in reversed(range(max_level + 2)):
                tolerance = tolerance_at(cap, index)
                if not 0 < tolerance < math.inf:
                    continue
                with Encoder(zfp, packed, "accuracy", tolerance) as encoder:
                    size, _ = encoder.compress()
                    if best is not None and TILE.size + len(metadata) + size >= len(best):
                        break
                    payload = encoder.buffer[:size]
                    restored = from_layout(encoder.decode(payload), data.shape, layout)
                if predictor is not None:
                    with np.errstate(over="ignore", invalid="ignore"):
                        restored = restored + predictor
                if max_error(data, restored) <= cap:
                    tag = LAYOUTS.index(layout) | (index << 3) | flag
                    best = TILE.pack(tag, size + len(metadata)) + metadata + payload
                    break
    return pack_quantized(zfp, data, cap, anchor, layouts, best) if quant else best


def compress(zfp, data, cap, tile_shape=DEFAULT_TILE, layouts=DEFAULT_LAYOUTS,
             center=DEFAULT_CENTER, max_level=DEFAULT_MAX_LEVEL, quant=DEFAULT_QUANT,
             affine=DEFAULT_AFFINE, reference=None):
    if data.ndim != 3 or not all(data.shape) or data.dtype not in DTYPES.values():
        raise ValueError("expected a nonempty native-endian float32 or float64 3D array")
    if not math.isfinite(cap) or cap < 0 or not np.isfinite(data).all():
        raise ValueError("expected finite input and a nonnegative finite error bound")
    if reference is None:
        reference = best_native(zfp, data, cap)[0]
    elif max_error(data, decode_native(zfp, reference)) > cap:
        raise ValueError("reference exceeds the requested error bound")
    if not cap:
        return reference
    scalar = next(code for code, dtype in DTYPES.items() if dtype == data.dtype)
    result = bytearray(HEADER.pack(MAGIC, scalar, *data.shape, *tile_shape, cap))
    for tile in tile_slices(data.shape, tile_shape):
        record = pack_tile(zfp, data[tile], cap, layouts, center, max_level, quant, affine)
        if record is None or len(result) + len(record) >= len(reference):
            return reference
        result.extend(record)
    return bytes(result)


def decompress(zfp, payload):
    if not payload.startswith(MAGIC):
        return decode_native(zfp, payload)
    if len(payload) < HEADER.size:
        raise ValueError("truncated adaptive header")
    _, scalar, *fields = HEADER.unpack_from(payload)
    shape, tile_shape, cap = tuple(fields[:3]), tuple(fields[3:6]), fields[6]
    if scalar not in DTYPES or not all(shape) or not all(tile_shape) or not 0 < cap < math.inf:
        raise ValueError("invalid adaptive header")
    restored = np.empty(shape, dtype=DTYPES[scalar])
    cursor = HEADER.size
    for tile in tile_slices(shape, tile_shape):
        if cursor + TILE.size > len(payload):
            raise ValueError("truncated tile header")
        tag, size = TILE.unpack_from(payload, cursor)
        cursor += TILE.size
        if not size or cursor + size > len(payload):
            raise ValueError("invalid tile length")
        record = payload[cursor:cursor + size]
        cursor += size
        if tag == 0xff and size == OFFSET.size:
            restored[tile] = OFFSET.unpack(record)[0]
            continue
        layout_id, level = tag & 7, (tag >> 3) & 7
        predictor_type = tag & 0xc0
        quant = predictor_type == 0x80
        if layout_id >= len(LAYOUTS) or level >= len(QUANT_STEPS if quant else LEVELS):
            raise ValueError("invalid tile tag")
        dims = tuple(s.stop - s.start for s in tile)
        predictor = None
        if predictor_type == 0xc0:
            if size <= AFFINE.size:
                raise ValueError("invalid affine tile length")
            predictor = affine_field(AFFINE.unpack_from(record), dims, restored.dtype)
            record = record[AFFINE.size:]
        elif predictor_type:
            if size <= OFFSET.size:
                raise ValueError("invalid centered tile length")
            predictor = restored.dtype.type(OFFSET.unpack_from(record)[0])
            record = record[OFFSET.size:]
        layout = LAYOUTS[layout_id]
        if quant:
            packed = np.empty(layout_shape(dims, layout), dtype=np.int32)
            with Encoder(zfp, packed, "reversible", None) as encoder:
                indices = from_layout(encoder.decode(record), dims, layout)
            restored[tile] = indices * (cap * QUANT_STEPS[level]) + float(predictor)
            continue
        packed = np.empty(layout_shape(dims, layout), dtype=restored.dtype)
        with Encoder(zfp, packed, "accuracy", tolerance_at(cap, level)) as encoder:
            decoded = from_layout(encoder.decode(record), dims, layout)
        restored[tile] = decoded if predictor is None else decoded + predictor
    if cursor != len(payload):
        raise ValueError("trailing bytes in adaptive stream")
    return restored


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", required=True, type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("compress", "decompress"):
        command = commands.add_parser(name)
        command.add_argument("input", type=Path)
        command.add_argument("output", type=Path)
        if name == "compress":
            command.add_argument("--abs-error", required=True, type=float)
    args = parser.parse_args()
    zfp = Zfp(args.library)
    if args.command == "compress":
        data = np.load(args.input, allow_pickle=False)
        args.output.write_bytes(compress(zfp, data, args.abs_error))
    else:
        with args.output.open("wb") as output:
            np.save(output, decompress(zfp, args.input.read_bytes()), allow_pickle=False)


if __name__ == "__main__":
    main()
