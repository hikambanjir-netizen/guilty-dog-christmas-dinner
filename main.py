#!/usr/bin/env python3
"""Caught Red-Pawed: write the guilty-dog Christmas picture to /output/entry.png.

The entry image is a 1024x1024 JPEG embedded as base64 in image_data.py.
Pure standard library; deterministic output on every run.
"""

import base64
import os
import sys

from image_data import IMAGE_B64_PARTS

MAX_BYTES = 1_048_576  # 1 MiB gate limit
JPEG_SOI = b"\xff\xd8"  # start-of-image marker
JPEG_EOI = b"\xff\xd9"  # end-of-image marker


def load_image_bytes() -> bytes:
    """Decode the embedded base64 parts and sanity-check the JPEG framing."""
    data = base64.b64decode("".join(IMAGE_B64_PARTS), validate=True)
    if not data.startswith(JPEG_SOI):
        raise ValueError("embedded image is missing the JPEG SOI marker")
    if not data.endswith(JPEG_EOI):
        raise ValueError("embedded image is missing the JPEG EOI marker")
    if len(data) > MAX_BYTES:
        raise ValueError(f"embedded image is {len(data)} bytes, over the 1 MiB gate")
    return data


def jpeg_dimensions(data: bytes) -> tuple[int, int]:
    """Read (width, height) from the JPEG start-of-frame segment."""
    i = 2  # skip SOI
    while i + 4 <= len(data):
        if data[i] != 0xFF:
            raise ValueError("corrupt JPEG marker stream")
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):  # SOF0/SOF1/SOF2 carry dimensions
            height = int.from_bytes(data[i + 5 : i + 7], "big")
            width = int.from_bytes(data[i + 7 : i + 9], "big")
            return width, height
        seg_len = int.from_bytes(data[i + 2 : i + 4], "big")
        i += 2 + seg_len
    raise ValueError("no JPEG start-of-frame segment found")


def output_path() -> str:
    """Prefer /output/entry.png; fall back to ./entry.png when /output is absent."""
    if os.path.isdir("/output") and os.access("/output", os.W_OK):
        return "/output/entry.png"
    return os.path.join(os.getcwd(), "entry.png")


def main() -> int:
    data = load_image_bytes()
    width, height = jpeg_dimensions(data)
    if (width, height) != (1024, 1024):
        raise ValueError(f"embedded image is {width}x{height}, expected 1024x1024")
    path = output_path()
    tmp_path = path + ".tmp"
    with open(tmp_path, "wb") as fh:
        fh.write(data)
    os.replace(tmp_path, path)  # atomic: readers never see a partial image
    print(f"wrote {len(data)} bytes ({width}x{height} JPEG) to {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
