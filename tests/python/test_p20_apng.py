"""Row U6 of phase 20: the animated PNG is a valid one, read back by the small parser below."""
import struct
import zlib

from libazahar._apng import ApngWriter

WIDTH, HEIGHT = 4, 3


def picture(value):
    return bytes([value, value + 1, value + 2, 255]) * (WIDTH * HEIGHT)


def read_apng(data):
    """(frame count of acTL, [(pixels, delay numerator, delay denominator)]); CRCs and sequence numbers are checked."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    at, count, frames, sequence, kinds = 8, None, [], [], []
    while at < len(data):
        (length,), kind = struct.unpack_from(">I", data, at), data[at + 4:at + 8]
        body = data[at + 8:at + 8 + length]
        assert struct.unpack_from(">I", data, at + 8 + length)[0] == zlib.crc32(kind + body), kind
        at += 12 + length
        kinds.append(kind)
        if kind == b"acTL":
            count = struct.unpack(">II", body)[0]
        elif kind == b"fcTL":
            number, width, height, x, y, delay, den, _, _ = struct.unpack(">IIIIIHHBB", body)
            assert (width, height, x, y) == (WIDTH, HEIGHT, 0, 0)
            sequence.append(number)
            frames.append([None, delay, den])
        elif kind in (b"IDAT", b"fdAT"):
            if kind == b"fdAT":
                sequence.append(struct.unpack_from(">I", body)[0])
                body = body[4:]
            raw = zlib.decompress(body)
            row = 1 + WIDTH * 4
            assert len(raw) == row * HEIGHT and not any(raw[::row])
            frames[-1][0] = b"".join(raw[y * row + 1:(y + 1) * row] for y in range(HEIGHT))
    assert kinds[0] == b"IHDR" and kinds[-1] == b"IEND"
    assert sequence == list(range(len(sequence)))
    return count, frames


def test_u6_pictures_delays_and_order(tmp_path):
    writer = ApngWriter(tmp_path / "a.png", WIDTH, HEIGHT)
    for value in (10, 20, 30):
        writer.add(picture(value), 1)
    for _ in range(700):
        writer.add(picture(40), 1)
    writer.close()
    writer.close()
    count, frames = read_apng((tmp_path / "a.png").read_bytes())
    assert count == len(frames) == 5
    assert [f[0] for f in frames] == [picture(v) for v in (10, 20, 30, 40, 40)]
    assert all(den == 5983 and delay <= 0xFFFF and delay % 100 == 0 for _, delay, den in frames)
    assert [delay // 100 for _, delay, _ in frames] == [1, 1, 1, 655, 45]       # 703 source frames
