from __future__ import annotations

import struct
import sys
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.png import decode_rgb8_png  # noqa: E402


def _chunk(kind: bytes, payload: bytes) -> bytes:
    return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)


def _png(width: int, height: int, color_type: int, pixels: bytes, bit_depth: int = 8) -> bytes:
    header = struct.pack(">IIBBBBB", width, height, bit_depth, color_type, 0, 0, 0)
    channels = 3 if color_type == 2 else 4
    rows = b"".join(b"\0" + pixels[y * width * channels : (y + 1) * width * channels] for y in range(height))
    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", header) + _chunk(b"IDAT", zlib.compress(rows)) + _chunk(b"IEND", b"")


class PNGFrameTests(unittest.TestCase):
    def test_rgb_png_decodes_to_row_major_rgb8(self):
        source = bytes((255, 0, 0, 0, 255, 0))
        width, height, pixels = decode_rgb8_png(_png(2, 1, 2, source))
        self.assertEqual((width, height), (2, 1))
        self.assertEqual(pixels, source)

    def test_rgba_png_drops_alpha_without_swapping_rgb_channels(self):
        width, height, pixels = decode_rgb8_png(_png(1, 2, 6, bytes((1, 20, 240, 0, 250, 3, 9, 128))))
        self.assertEqual((width, height), (1, 2))
        self.assertEqual(pixels, bytes((1, 20, 240, 250, 3, 9)))

    def test_corrupt_chunk_checksum_is_rejected(self):
        corrupt = bytearray(_png(1, 1, 2, bytes((1, 2, 3))))
        corrupt[29] ^= 1
        with self.assertRaisesRegex(ValueError, "checksum"):
            decode_rgb8_png(bytes(corrupt))

    def test_non_png_and_unsupported_color_depth_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "not a PNG"):
            decode_rgb8_png(b"not png")
        with self.assertRaisesRegex(ValueError, "8-bit RGB or RGBA"):
            decode_rgb8_png(_png(1, 1, 6, bytes((1, 2, 3, 4)), bit_depth=4))


if __name__ == "__main__":
    unittest.main()
