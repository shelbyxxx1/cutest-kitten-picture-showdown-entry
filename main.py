"""Write a kitten PNG using only the Python standard library."""

import math
import os
import struct
import sys
import zlib
from pathlib import Path


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1_048_576
MAX_DIMENSION = 1024


def png_chunk(kind, payload):
    checksum = zlib.crc32(kind + payload) & 0xFFFFFFFF
    return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", checksum)


def encode_png(width, height, pixel):
    rows = bytearray()
    for y in range(height):
        rows.append(0)
        for x in range(width):
            rows.extend(pixel(x, y))
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (PNG_SIGNATURE + png_chunk(b"IHDR", header)
            + png_chunk(b"IDAT", zlib.compress(bytes(rows), 9))
            + png_chunk(b"IEND", b""))


def in_ellipse(x, y, cx, cy, rx, ry):
    return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1


def in_triangle(point, a, b, c):
    x, y = point
    area = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
    first = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / area
    second = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / area
    third = 1 - first - second
    return min(first, second, third) >= 0


def segment_distance(x, y, start, end):
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = dx * dx + dy * dy
    if not length:
        return math.hypot(x - start[0], y - start[1])
    amount = max(0, min(1, ((x-start[0])*dx + (y-start[1])*dy) / length))
    return math.hypot(x-start[0]-amount*dx, y-start[1]-amount*dy)


def fallback_png():
    width = height = 384

    def pixel(x, y):
        t = y / (height - 1)
        color = [round(a * (1-t) + b * t) for a,b in zip((255,247,230),(235,212,181))]
        point = (x,y)

        if in_ellipse(x,y,192,279,112,91):
            color = [248,231,201]
        left_ear = in_triangle(point,(111,164),(118,76),(183,137))
        right_ear = in_triangle(point,(201,137),(267,76),(273,166))
        if left_ear or right_ear:
            color = [225,158,91]
        if in_triangle(point,(127,144),(124,98),(164,137)) or in_triangle(point,(218,137),(260,98),(258,146)):
            color = [226,154,146]
        if in_ellipse(x,y,192,181,88,87):
            color = [255,243,216]

        if in_ellipse(x,y,154,107,28,15) or in_ellipse(x,y,221,104,24,13):
            color = [234,169,99]
        if in_ellipse(x,y,162,181,29,34) or in_ellipse(x,y,222,181,29,34):
            color = [112,73,48]
        if in_ellipse(x,y,162,181,24,29) or in_ellipse(x,y,222,181,24,29):
            color = [199,126,51]
        if in_ellipse(x,y,162,183,11,24) or in_ellipse(x,y,222,183,11,24):
            color = [47,35,30]
        if in_ellipse(x,y,155,169,6,7) or in_ellipse(x,y,215,169,6,7):
            color = [255,255,247]
        if in_ellipse(x,y,192,216,10,7):
            color = [211,122,122]
        if (segment_distance(x,y,(192,221),(192,230)) < 1.5
                or segment_distance(x,y,(192,230),(183,236)) < 1.5
                or segment_distance(x,y,(192,230),(201,236)) < 1.5):
            color = [121,79,67]

        if 80 <= x <= 304 and 291 <= y <= 347:
            color = [201,143,84] if ((x//17+y//9)%2) else [176,116,66]
        if in_ellipse(x,y,294,282,26,25):
            color = [202,128,133]
        if segment_distance(x,y,(291,303),(235,330)) < 1.5:
            color = [158,98,101]
        return tuple(color)

    return encode_png(width,height,pixel)


def validate_png(path):
    size = path.stat().st_size
    if size > MAX_BYTES:
        raise ValueError(f"PNG is {size} bytes; limit is {MAX_BYTES}")
    data = path.read_bytes()
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("output does not have PNG magic bytes")

    offset = len(PNG_SIGNATURE)
    width = height = None
    image_data = bytearray()
    found_end = False
    while offset + 12 <= len(data):
        length = struct.unpack_from(">I", data, offset)[0]
        end = offset + 12 + length
        if end > len(data):
            raise ValueError("truncated PNG chunk")
        kind = data[offset+4:offset+8]
        payload = data[offset+8:offset+8+length]
        recorded_crc = struct.unpack_from(">I", data, offset+8+length)[0]
        if zlib.crc32(kind + payload) & 0xFFFFFFFF != recorded_crc:
            raise ValueError("PNG chunk checksum mismatch")
        if kind == b"IHDR":
            if width is not None or length != 13:
                raise ValueError("invalid PNG IHDR")
            width, height = struct.unpack_from(">II", payload)
        elif kind == b"IDAT":
            image_data.extend(payload)
        elif kind == b"IEND":
            if length or end != len(data):
                raise ValueError("invalid PNG end chunk")
            found_end = True
            break
        offset = end

    if width is None or not found_end:
        raise ValueError("incomplete PNG")
    if not width or not height or width > MAX_DIMENSION or height > MAX_DIMENSION:
        raise ValueError(f"PNG dimensions {width}x{height} exceed the gate")
    try:
        zlib.decompress(bytes(image_data))
    except zlib.error as error:
        raise ValueError(f"invalid PNG image data: {error}") from error
    return width, height, size


def main():
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "entry.png"
    asset = Path(__file__).resolve().parent / "assets" / "kitten.png"

    try:
        data = asset.read_bytes()
        if not data.startswith(PNG_SIGNATURE):
            raise ValueError("asset is not a PNG")
        output_path.write_bytes(data)
        validate_png(output_path)
    except (OSError, ValueError, struct.error) as error:
        try:
            output_path.write_bytes(fallback_png())
            validate_png(output_path)
        except (OSError, ValueError, struct.error) as fallback_error:
            print(f"could not write a valid kitten PNG: {fallback_error}", file=sys.stderr)
            return 1

    width,height,size = validate_png(output_path)
    print(f"Wrote {output_path} ({width}x{height}, {size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
