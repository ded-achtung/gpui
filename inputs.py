"""Write deterministic non-interlaced PNG inputs. Uses the PNG Sub filter."""
import struct
import zlib
from pathlib import Path


def chunk(tag, data):
    return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data))


def ramp(channels, depth):
    pattern = bytearray()
    for i in range(65536):
        samples = (i, (37 * i + 13) & 65535, 65535 - i, (3 * i + 129) & 65535)
        if channels == 2:
            samples = (samples[0], samples[3])
        if depth == 16:
            pattern.extend(struct.pack('>' + 'H' * channels, *samples[:channels]))
        else:
            pattern.extend(bytes(v >> 8 for v in samples[:channels]))
    return pattern


for mode, channels, depth in [('rgb16', 3, 16), ('rgba16', 4, 16), ('rgb8', 3, 8), ('la16', 2, 16)]:
    pattern = ramp(channels, depth)
    stride = channels * depth // 8
    for side in ([256, 1024, 4096] if mode in ('rgb16', 'rgba16') else [1024, 4096]):
        size = side * stride
        lines = []
        for start in range(0, len(pattern), size):
            row = pattern[start:start + size]
            delta = bytes((x - y) & 255 for x, y in zip(row[stride:], row))
            lines.append(b'\1' + row[:stride] + delta)
        compressor = zlib.compressobj(5)
        data = b''.join(compressor.compress(lines[y % len(lines)]) for y in range(side))
        color_type = {2: 4, 3: 2, 4: 6}[channels]
        header = struct.pack('>IIBBBBB', side, side, depth, color_type, 0, 0, 0)
        png = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header)
               + chunk(b'IDAT', data + compressor.flush()) + chunk(b'IEND', b''))
        name = Path(f'{mode}-{side}.png')
        name.write_bytes(png)
        print(name, len(png))
