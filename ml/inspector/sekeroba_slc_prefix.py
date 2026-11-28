"""Validate and retain the leading complex-data strips of supported Sentinel-1 TIFFs."""
import struct


def prefix_layout(header):
    if header[:4] != b"II\x2a\0":
        raise ValueError("Expected a little-endian classic TIFF")
    (final_ifd,) = struct.unpack_from("<I", header, 4)
    (count,) = struct.unpack_from("<H", header, 8)
    tags = {}
    for i in range(count):
        tag, kind, length, value = struct.unpack_from("<HHII", header, 10 + i * 12)
        tags[tag] = (kind, length, value)

    def scalar(tag, expected_kind):
        kind, length, value = tags[tag]
        if kind != expected_kind or length != 1:
            raise ValueError(f"Unexpected Sentinel-1 TIFF tag {tag}")
        return value

    width, height = scalar(256, 3), scalar(257, 3)
    if any(scalar(tag, 3) != expected for tag, expected in ((258,32),(259,1),(277,1),(339,5))):
        raise ValueError("The Sentinel-1 TIFF is not uncompressed complex-int16")
    rows_per_strip = tags[278]
    if rows_per_strip not in ((3,1,1),(4,1,1)):
        raise ValueError("Expected one Sentinel-1 TIFF strip per row")
    arrays = []
    for tag in (273, 279):
        kind, length, offset = tags[tag]
        if kind != 4 or length != height:
            raise ValueError(f"Unexpected strip metadata in TIFF tag {tag}")
        arrays.append(offset)
    row_bytes = 4 * width
    start = final_ifd - row_bytes * height - 1
    if start != 315 + 8 * height or max(arrays) + 4*height > start or len(header) < start:
        raise ValueError("Unsupported Sentinel-1 TIFF strip layout")
    return start, row_bytes, height, arrays


def compact_header(header, rows):
    start, row_bytes, height, (offsets, counts) = prefix_layout(header)
    if not 1 <= rows <= height:
        raise ValueError("Unexpected burst dimensions")
    patched = bytearray(header[:start])
    struct.pack_into("<I", patched, 4, 8)
    struct.pack_into(f"<{height}I", patched, offsets, *(start + i*row_bytes for i in range(height)))
    struct.pack_into(f"<{height}I", patched, counts, *(row_bytes for _ in range(height)))
    return patched, start, start + rows*row_bytes
