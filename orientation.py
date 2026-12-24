"""Generate asymmetric RGB16/RGBA16 PNGs and independent BGRA8 reference pixels."""
from pathlib import Path
import struct
import zlib


def chunk(tag, data):
    return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data))


def transform(x, y, w, h, tag):
    return {
        1: (x, y),
        2: (w - 1 - x, y),
        3: (w - 1 - x, h - 1 - y),
        4: (x, h - 1 - y),
        5: (y, x),
        6: (h - 1 - y, x),
        7: (h - 1 - y, w - 1 - x),
        8: (y, w - 1 - x),
    }[tag]


def sample(value):
    return (value * 255 + 32767) // 65535


w, h = 5, 3
for channels in [3, 4]:
    ihdr = struct.pack('>IIBBBBB', w, h, 16, 2 if channels == 3 else 6, 0, 0, 0)
    for tag in range(1, 9):
        exif = struct.pack('<2sHIHHHHHHHI', b'II', 42, 8, 1, 274, 3, 1, 0, tag, 0, 0)
        source = bytearray()
        expected = bytearray(4 * w * h)
        for y in range(h):
            source.append(0)
            for x in range(w):
                i = x + w * y
                r, g, b, a = i * 4369, 129 + 7 * i, 65535 - 1027 * i, 128 + i * 257
                source.extend(struct.pack('>HHHH', r, g, b, a)[:channels * 2])
                xx, yy = transform(x, y, w, h, tag)
                k = 4 * (xx + (h if tag > 4 else w) * yy)
                expected[k:k+4] = bytes([sample(b), sample(g), sample(r), sample(a) if channels == 4 else 255])
        data = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'eXIf', exif)
                + chunk(b'IDAT', zlib.compress(source)) + chunk(b'IEND', b''))
        name = f'orientation-{channels}-{tag}'
        Path(name + '.png').write_bytes(data)
        Path(name + '.bgra').write_bytes(expected)
