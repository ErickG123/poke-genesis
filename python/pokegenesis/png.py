"""Small stdlib-only decoder for non-interlaced 8-bit RGB/RGBA PNG frames."""

from __future__ import annotations

import struct
import zlib

MAX_IMAGE_PIXELS = 16_777_216


def decode_rgb8_png(data: bytes) -> tuple[int, int, bytes]:
    signature = b"\x89PNG\r\n\x1a\n"
    if not data.startswith(signature):
        raise ValueError("frame capture is not a PNG image")
    cursor = len(signature)
    width = height = bit_depth = color_type = interlace = None
    compressed = bytearray()
    saw_end = False
    while cursor + 12 <= len(data):
        length = struct.unpack_from(">I", data, cursor)[0]
        kind = data[cursor + 4 : cursor + 8]
        end = cursor + 12 + length
        if end > len(data):
            raise ValueError("truncated PNG chunk")
        payload = data[cursor + 8 : cursor + 8 + length]
        expected_crc = struct.unpack_from(">I", data, cursor + 8 + length)[0]
        actual_crc = zlib.crc32(kind + payload) & 0xFFFFFFFF
        if actual_crc != expected_crc:
            raise ValueError("PNG chunk checksum mismatch")
        if kind == b"IHDR":
            if width is not None or length != 13:
                raise ValueError("invalid PNG header")
            width, height, bit_depth, color_type, compression, filtering, interlace = struct.unpack(">IIBBBBB", payload)
            if compression != 0 or filtering != 0:
                raise ValueError("unsupported PNG compression or filter method")
        elif kind == b"IDAT":
            compressed.extend(payload)
        elif kind == b"IEND":
            saw_end = True
            break
        cursor = end
    if not saw_end or width is None or height is None:
        raise ValueError("incomplete PNG image")
    if bit_depth != 8 or color_type not in (2, 6) or interlace != 0:
        raise ValueError("PNG must be non-interlaced 8-bit RGB or RGBA")
    if width <= 0 or height <= 0 or width * height > MAX_IMAGE_PIXELS:
        raise ValueError("PNG dimensions are empty or exceed the 16-megapixel safety limit")
    channels = 3 if color_type == 2 else 4
    stride = width * channels
    expected_raw_size = height * (stride + 1)
    decompressor = zlib.decompressobj()
    raw = decompressor.decompress(bytes(compressed), expected_raw_size + 1)
    if (len(raw) != expected_raw_size or not decompressor.eof
            or decompressor.unconsumed_tail or decompressor.unused_data):
        raise ValueError("PNG decompressed byte count does not match dimensions")

    decoded = bytearray(height * stride)
    source_offset = 0
    for y in range(height):
        filter_type = raw[source_offset]
        source_offset += 1
        encoded = raw[source_offset : source_offset + stride]
        source_offset += stride
        row_start = y * stride
        previous_start = row_start - stride
        for x, value in enumerate(encoded):
            left = decoded[row_start + x - channels] if x >= channels else 0
            above = decoded[previous_start + x] if y else 0
            upper_left = decoded[previous_start + x - channels] if y and x >= channels else 0
            if filter_type == 0:
                predictor = 0
            elif filter_type == 1:
                predictor = left
            elif filter_type == 2:
                predictor = above
            elif filter_type == 3:
                predictor = (left + above) // 2
            elif filter_type == 4:
                p = left + above - upper_left
                distances = (abs(p - left), abs(p - above), abs(p - upper_left))
                predictor = (left, above, upper_left)[distances.index(min(distances))]
            else:
                raise ValueError(f"unsupported PNG filter type {filter_type}")
            decoded[row_start + x] = (value + predictor) & 0xFF

    if channels == 3:
        return width, height, bytes(decoded)
    rgb = bytearray(width * height * 3)
    for pixel in range(width * height):
        rgb[pixel * 3 : pixel * 3 + 3] = decoded[pixel * 4 : pixel * 4 + 3]
    return width, height, bytes(rgb)


def encode_rgb8_png(width: int, height: int, pixels: bytes) -> bytes:
    """Encode a non-interlaced RGB8 PNG using filter type 0 and zlib stdlib."""
    if (isinstance(width, bool) or not isinstance(width, int) or width <= 0
            or isinstance(height, bool) or not isinstance(height, int) or height <= 0):
        raise ValueError("PNG width and height must be positive integers")
    if width * height > MAX_IMAGE_PIXELS:
        raise ValueError("PNG dimensions exceed the 16-megapixel safety limit")
    if not isinstance(pixels, bytes) or len(pixels) != width * height * 3:
        raise ValueError("RGB8 byte length does not match PNG dimensions")

    def chunk(kind: bytes, payload: bytes) -> bytes:
        return (struct.pack(">I", len(payload)) + kind + payload
                + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF))

    rows = bytearray()
    stride = width * 3
    for row in range(height):
        rows.append(0)
        start = row * stride
        rows.extend(pixels[start:start + stride])
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(bytes(rows), level=6)) + chunk(b"IEND", b""))
