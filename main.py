"""Loaf Achieved: A Flour-Dusted Robot's First Sourdough.

Entry program for the make.fun bounty
u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7.

The picture beside this file (entry.png) shows a tiny earnest kitchen
robot that has clearly lost a fight with a bag of flour: face and
checkered apron dusted white, a flour handprint on one cheek, one
glowing amber eye squinting with pride while the other stays wide and
hopeful, both arms hoisting a wooden board with a hilariously
lopsided sourdough loaf whose sagging end droops over the board's
edge. This program copies that picture to /output/entry.png after
checking it against every rule the gate enforces, so a bad asset
fails loudly here instead of silently at grading time.

Pure standard library, deterministic: no network, no randomness, no
clock. Every run writes exactly the same bytes.
"""

import hashlib
import os
import struct
import sys

MAX_BYTES = 1_048_576          # gate cap: 1 MiB
MAX_DIMENSION = 1024           # gate cap: 1024 x 1024 pixels
HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "entry.png")


def output_path():
    """Where the grader expects the picture: /output/entry.png.

    MAKEFUN_OUTPUT_DIR overrides the directory for local practice
    runs, mirroring the harness convention.
    """
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    return os.path.join(out_dir, "entry.png")


# --- gate checks -----------------------------------------------------------
# The sealed scorer accepts a whole PNG or JPEG, at most 1 MiB and
# 1024 by 1024 pixels. These helpers re-derive kind and dimensions
# from the bytes themselves, exactly as the gate must, so the entry
# never depends on a filename or an external tool telling the truth.

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPEG_MAGIC = b"\xff\xd8\xff"


def detect_kind(data):
    """Return 'png' or 'jpeg' from the magic bytes, else raise."""
    if data[:8] == PNG_MAGIC:
        return "png"
    if data[:3] == JPEG_MAGIC:
        return "jpeg"
    raise ValueError("entry.png is not a whole PNG or JPEG image")


def png_size(data):
    """Read (width, height) from a PNG IHDR chunk (offsets 16/20)."""
    if len(data) < 33:
        raise ValueError("PNG file is too short to contain an IHDR chunk")
    if data[12:16] != b"IHDR":
        raise ValueError("PNG first chunk is not IHDR")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def jpeg_size(data):
    """Read (width, height) from a JPEG by walking markers to SOF."""
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            raise ValueError("JPEG marker stream is malformed")
        marker = data[i + 1]
        # Standalone markers carry no length segment.
        if marker == 0xD8 or marker == 0x01 or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        (length,) = struct.unpack(">H", data[i + 2:i + 4])
        if length < 2 or i + 2 + length > len(data):
            raise ValueError("JPEG segment length is out of range")
        is_sof = 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC)
        if is_sof:
            height, width = struct.unpack(">HH", data[i + 5:i + 9])
            return width, height
        i += 2 + length
    raise ValueError("JPEG Start Of Frame marker not found")


def validate(data):
    """Check every gate rule; return a one-line summary for the log."""
    kind = detect_kind(data)
    if len(data) > MAX_BYTES:
        raise ValueError(
            f"entry.png is {len(data)} bytes, over the 1 MiB limit")
    width, height = png_size(data) if kind == "png" else jpeg_size(data)
    if width == 0 or height == 0:
        raise ValueError("image has a zero dimension")
    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        raise ValueError(
            f"image is {width}x{height}, larger than "
            f"{MAX_DIMENSION}x{MAX_DIMENSION}")
    return f"{kind.upper()} {width}x{height}, {len(data)} bytes"


# --- main ------------------------------------------------------------------

def sha256_hex(data):
    return hashlib.sha256(data).hexdigest()


def main():
    if not os.path.isfile(SOURCE):
        print(f"missing picture beside main.py: {SOURCE}", file=sys.stderr)
        return 1

    with open(SOURCE, "rb") as fh:
        source = fh.read()
    summary = validate(source)

    dest = output_path()
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    # Write the bytes directly (not a metadata-copying helper) so the
    # output is byte-identical and readable by the grader's user.
    with open(dest, "wb") as fh:
        fh.write(source)
    os.chmod(dest, 0o644)

    with open(dest, "rb") as fh:
        copied = fh.read()
    if len(copied) != len(source):
        print("entry.png copy is incomplete", file=sys.stderr)
        return 1
    if sha256_hex(copied) != sha256_hex(source):
        print("entry.png copy is not byte-identical to the source",
              file=sys.stderr)
        return 1
    # Re-validate what actually landed on disk, not just the source.
    validate(copied)
    print(f"entry.png OK: {summary}, byte-identical copy -> {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
