"""Build the resident height field used by the height-flight PS2 prototype.

Run from any directory with Python, NumPy and Pillow. The input folder contains
Hesiod's teren.png and teren-skala.json. World X increases with image columns
and Z increases with image rows. The renderer maps (-1024,-1024) to sample
(0,0), uses 0.5 m per sample and clamps the positive boundary to sample 4095.

Each 16x16 block predicts from an unsigned 16-bit base sampled every fourth
point. An offset table addresses the block directly. Two signed 16-bit values
specify its minimum and maximum residual. The payload is the first acceptable
encoding from packed 4-bit, 8-bit and original 16-bit heights. The finest 4-bit
stream places even columns in the high nibble. A lookup needs one block.
"""

import argparse
import hashlib
import json
from pathlib import Path
import struct
from tempfile import NamedTemporaryFile

import numpy as np
from PIL import Image


SIDE = 4096
BLOCK = 16
STRIDE = 4
BLOCKS = SIDE // BLOCK
BASE_SIDE = SIDE // STRIDE + 1
MAX_ERROR = 7
HEADER = struct.Struct("<4sIIHHff")


def file_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_atomically(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as fp:
        fp.write(data)
        temp = Path(fp.name)
    temp.replace(path)


def tiles(rows):
    return rows.reshape(BLOCK, BLOCKS, BLOCK).transpose(1, 0, 2)


def predict_rows(base, first_row):
    x = np.arange(SIDE, dtype=np.int32)
    y = np.arange(first_row, first_row + BLOCK, dtype=np.int32)
    i = y[:, None] // STRIDE
    j = x // STRIDE
    wx = x % STRIDE
    wz = y[:, None] % STRIDE
    north = base[i, j] * (4 - wx) + base[i, j + 1] * wx
    south = base[i + 1, j] * (4 - wx) + base[i + 1, j + 1] * wx
    return tiles((north * (4 - wz) + south * wz + 8) // 16)


def quantize(delta, lo, span, top):
    return (((delta - lo) * top + span // 2) // np.maximum(span, 1)).astype(np.uint8)


def restore(code, lo, span, prediction, top):
    return np.clip(prediction + lo + (code.astype(np.int32) * span + top // 2) // top,
                   0, 65535)


def encode(image, minimum_m, metres_per_count):
    anchors = np.minimum(np.arange(0, SIDE + 1, STRIDE), SIDE - 1)
    base = image[np.ix_(anchors, anchors)].astype("<u2")
    directory = np.empty((BLOCKS, BLOCKS), dtype="<u4")
    payload = bytearray()
    for row in range(0, SIDE, BLOCK):
        src = tiles(image[row:row+BLOCK].astype(np.int32))
        expected = predict_rows(base, row)
        delta = src - expected
        lo = delta.min((1, 2), keepdims=True)
        hi = delta.max((1, 2), keepdims=True)
        if lo.min() < -32768 or hi.max() > 32767:
            raise ValueError("Block residual exceeds the supported signed range")
        span = hi - lo
        q4 = quantize(delta, lo, span, 15)
        q8 = quantize(delta, lo, span, 255)
        err4 = np.abs(restore(q4, lo, span, expected, 15) - src).max((1, 2))
        err8 = np.abs(restore(q8, lo, span, expected, 255) - src).max((1, 2))
        mode = np.where(err4 <= MAX_ERROR, 0, np.where(err8 <= MAX_ERROR, 1, 2))
        packed4 = (q4[:, :, ::2] << 4) | q4[:, :, 1::2]
        for col, encoding in enumerate(mode):
            directory[row // BLOCK, col] = len(payload) | (int(encoding) << 30)
            payload += struct.pack("<hh", lo[col, 0, 0], hi[col, 0, 0])
            if encoding == 0:
                payload += packed4[col].tobytes()
            elif encoding == 1:
                payload += q8[col].tobytes()
            else:
                payload += src[col].astype("<u2").tobytes()
    header = HEADER.pack(b"HMAP", SIDE, SIDE, BLOCK, STRIDE, minimum_m, metres_per_count)
    return header + base.tobytes() + bytes(-(len(header) + base.nbytes) % 4) + directory.tobytes() + payload


def decode(field):
    magic, width, height, block, stride, _, _ = HEADER.unpack_from(field)
    assert (magic, width, height, block, stride) == (b"HMAP", SIDE, SIDE, BLOCK, STRIDE)
    base = np.frombuffer(field, "<u2", BASE_SIDE**2, offset=HEADER.size).reshape(BASE_SIDE, -1)
    start = (HEADER.size + base.nbytes + 3) & ~3
    directory = np.frombuffer(field, "<u4", BLOCKS**2, offset=start).reshape(BLOCKS, -1)
    data = start + directory.nbytes
    output = np.empty((SIDE, SIDE), dtype=np.uint16)
    counts = [0, 0, 0]
    for row, entries in enumerate(directory):
        prediction = predict_rows(base, row * BLOCK)
        decoded = np.empty((BLOCKS, BLOCK, BLOCK), np.uint16)
        for col, entry in enumerate(entries):
            mode = int(entry) >> 30
            offset = data + (int(entry) & 0x3fffffff)
            counts[mode] += 1
            lo, hi = struct.unpack_from("<hh", field, offset)
            if mode == 2:
                decoded[col] = np.frombuffer(field, "<u2", 256, offset+4).reshape(BLOCK, BLOCK)
                continue
            if mode == 0:
                packed = np.frombuffer(field, np.uint8, 128, offset+4)
                code = np.empty(256, dtype=np.uint8)
                code[::2] = packed >> 4
                code[1::2] = packed & 15
                top = 15
            else:
                code = np.frombuffer(field, np.uint8, 256, offset+4)
                top = 255
            decoded[col] = restore(code.reshape(BLOCK, BLOCK), lo, hi-lo, prediction[col], top)
        output[row*BLOCK:(row+1)*BLOCK] = decoded.transpose(1, 0, 2).reshape(BLOCK, SIDE)
    return output, counts


def bounds_table(decoded):
    # Include the 17th column/row: adjacent rendering tiles share endpoints.
    # The east/south map edges duplicate the nearest decoded height.
    bounds = np.empty((BLOCKS, BLOCKS, 2), dtype="<u2")
    xs = np.minimum(np.arange(BLOCKS)[:, None] * BLOCK + np.arange(BLOCK+1), SIDE-1)
    for row in range(BLOCKS):
        ys = np.minimum(row * BLOCK + np.arange(BLOCK+1), SIDE-1)
        samples = decoded[ys[:, None, None], xs[None, :, :]]
        bounds[row, :, 0] = samples.min(axis=(0, 2))
        bounds[row, :, 1] = samples.max(axis=(0, 2))
    return bounds.tobytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="directory with the 16-bit PNG and teren-skala.json")
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    metadata = json.loads((args.source / "teren-skala.json").read_text(encoding="utf-8-sig"))
    info = metadata["height_png"]
    src = args.source / info["file"]
    digest = file_digest(src)
    if digest != info["sha256"]:
        raise ValueError("Hesiod PNG does not match the recorded metadata")
    with Image.open(src) as source:
        original = np.asarray(source).astype(np.uint16, copy=False)
    assert original.shape == (SIDE, SIDE)
    scale = info["metres_per_count"]
    field = encode(original, info["png_zero_m"], scale)
    decoded, counts = decode(field)
    histogram = np.zeros(65536, np.int64)
    for row in range(0, SIDE, BLOCK):
        diff = np.abs(decoded[row:row+BLOCK].astype(np.int32) - original[row:row+BLOCK])
        histogram += np.bincount(diff.ravel(), minlength=65536)
    distribution = histogram.cumsum()
    assert distribution[-1] == SIDE**2
    assert np.flatnonzero(histogram)[-1] <= MAX_ERROR
    bounds = bounds_table(decoded)
    output = args.project / "res/heightflight"
    write_atomically(output / "field.bin", field)
    write_atomically(output / "bounds.bin", bounds)
    report = {
        "source_sha256": digest, "field_sha256": hashlib.sha256(field).hexdigest(),
        "bounds_sha256": hashlib.sha256(bounds).hexdigest(),
        "world_xz": [-1024, 1024], "sample_spacing_m": 0.5,
        "world_x_axis": "PNG columns increasing", "world_z_axis": "PNG rows increasing",
        "field_bytes": len(field), "bounds_bytes": len(bounds), "blocks_4_8_16_bits": counts,
        "height_error_metres": {
            name: int(np.searchsorted(distribution, np.ceil(SIDE**2 * q))) * scale
            for name, q in [("p50", .5), ("p95", .95), ("p99", .99), ("max", 1.0)]
        }
    }
    text = json.dumps(report, indent=2)
    write_atomically(args.project / "authoring/height-bake-report.json", (text + "\n").encode())
    print(text)


if __name__ == "__main__":
    main()
