"""Make the QR code for the web app address as an SVG for the print map.

Pure Python (no qrcode library is installed with QGIS): byte mode, error
correction level M, version and mask chosen automatically, after the
QR Code Model 2 standard (ISO/IEC 18004), following the structure of
Project Nayuki's reference implementation (MIT).

Run: python scripts/11_qr_code.py  ->  assets/qr_web_app.svg
"""
from pathlib import Path

URL = "https://bijesnivranac.github.io/gastro-map-montenegro/"
OUT = Path(__file__).resolve().parents[1] / "assets" / "qr_web_app.svg"

# Level M tables for versions 1..10: (ec codewords per block, number of blocks)
EC_M = {1: (10, 1), 2: (16, 1), 3: (26, 1), 4: (18, 2), 5: (24, 2),
        6: (16, 4), 7: (18, 4), 8: (22, 4), 9: (22, 5), 10: (26, 5)}
FORMAT_BITS_M = 0b00  # level M indicator


def raw_modules(ver):
    r = (16 * ver + 128) * ver + 64
    if ver >= 2:
        n = ver // 7 + 2
        r -= (25 * n - 10) * n - 55
        if ver >= 7:
            r -= 36
    return r


def data_codewords(ver):
    ec, blocks = EC_M[ver]
    return raw_modules(ver) // 8 - ec * blocks


def align_positions(ver):
    if ver == 1:
        return []
    n = ver // 7 + 2
    step = 26 if ver == 32 else (ver * 4 + n * 2 + 1) // (n * 2 - 2) * 2
    res = [ver * 4 + 10 - i * step for i in range(n - 1)] + [6]
    return sorted(res)


# Reed-Solomon over GF(256), polynomial 0x11D
def gf_mul(x, y):
    z = 0
    for i in range(7, -1, -1):
        z = (z << 1) ^ ((z >> 7) * 0x11D)
        z ^= ((y >> i) & 1) * x
    return z & 0xFF


def rs_divisor(degree):
    res = [0] * (degree - 1) + [1]
    root = 1
    for _ in range(degree):
        for j in range(degree):
            res[j] = gf_mul(res[j], root)
            if j + 1 < degree:
                res[j] ^= res[j + 1]
        root = gf_mul(root, 0x02)
    return res


def rs_remainder(data, divisor):
    res = [0] * len(divisor)
    for b in data:
        factor = b ^ res.pop(0)
        res.append(0)
        for i, coef in enumerate(divisor):
            res[i] ^= gf_mul(coef, factor)
    return res


def encode(text):
    data = text.encode("utf-8")
    for ver in range(1, 11):
        cc_bits = 8 if ver <= 9 else 16
        need = 4 + cc_bits + 8 * len(data)
        if need <= data_codewords(ver) * 8:
            break
    else:
        raise ValueError("text too long")
    bits = []
    def put(val, n):
        bits.extend((val >> i) & 1 for i in range(n - 1, -1, -1))
    put(0b0100, 4)
    put(len(data), cc_bits)
    for b in data:
        put(b, 8)
    cap = data_codewords(ver) * 8
    put(0, min(4, cap - len(bits)))
    put(0, (-len(bits)) % 8)
    pad = 0xEC
    while len(bits) < cap:
        put(pad, 8)
        pad ^= 0xEC ^ 0x11
    cw = [int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]

    # split into blocks, add EC, interleave
    ec_len, nblocks = EC_M[ver]
    raw = raw_modules(ver) // 8
    n_short = nblocks - raw % nblocks
    short_len = raw // nblocks
    div = rs_divisor(ec_len)
    blocks, k = [], 0
    for i in range(nblocks):
        dlen = short_len - ec_len + (0 if i < n_short else 1)
        d = cw[k:k + dlen]
        k += dlen
        e = rs_remainder(d, div)
        if i < n_short:
            d = d + [None]
        blocks.append(d + e)
    final = []
    for i in range(len(blocks[0])):
        for j, b in enumerate(blocks):
            if b[i] is not None:
                final.append(b[i])
    return ver, final


def build(ver, codewords, mask):
    size = ver * 4 + 17
    m = [[False] * size for _ in range(size)]
    fn = [[False] * size for _ in range(size)]

    def setf(x, y, v):
        m[y][x] = v
        fn[y][x] = True

    for i in range(size):  # timing
        setf(6, i, i % 2 == 0)
        setf(i, 6, i % 2 == 0)
    for cx, cy in ((3, 3), (size - 4, 3), (3, size - 4)):  # finders
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                x, y = cx + dx, cy + dy
                if 0 <= x < size and 0 <= y < size:
                    d = max(abs(dx), abs(dy))
                    setf(x, y, d not in (2, 4))
    al = align_positions(ver)
    for i, a in enumerate(al):
        for j, b in enumerate(al):
            if (i == 0 and j == 0) or (i == 0 and j == len(al) - 1) or (i == len(al) - 1 and j == 0):
                continue
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    setf(a + dx, b + dy, max(abs(dx), abs(dy)) != 1)

    def draw_format(msk):
        data = FORMAT_BITS_M << 3 | msk
        rem = data
        for _ in range(10):
            rem = (rem << 1) ^ ((rem >> 9) * 0x537)
        bits = (data << 10 | rem) ^ 0x5412
        g = lambda i: (bits >> i) & 1 == 1
        for i in range(6):
            setf(8, i, g(i))
        setf(8, 7, g(6)); setf(8, 8, g(7)); setf(7, 8, g(8))
        for i in range(9, 15):
            setf(14 - i, 8, g(i))
        for i in range(8):
            setf(size - 1 - i, 8, g(i))
        for i in range(8, 15):
            setf(8, size - 15 + i, g(i))
        setf(8, size - 8, True)

    draw_format(0)  # reserve
    if ver >= 7:
        rem = ver
        for _ in range(12):
            rem = (rem << 1) ^ ((rem >> 11) * 0x1F25)
        bits = ver << 12 | rem
        for i in range(18):
            v = (bits >> i) & 1 == 1
            a, b = size - 11 + i % 3, i // 3
            setf(a, b, v); setf(b, a, v)

    # place data
    i = 0
    allbits = [(c >> (7 - b)) & 1 for c in codewords for b in range(8)]
    right = size - 1
    while right >= 1:
        if right == 6:
            right = 5
        for vert in range(size):
            for j in range(2):
                x = right - j
                upward = ((right + 1) & 2) == 0
                y = size - 1 - vert if upward else vert
                if not fn[y][x] and i < len(allbits):
                    m[y][x] = allbits[i] == 1
                    i += 1
        right -= 2

    masks = [lambda x, y: (x + y) % 2 == 0, lambda x, y: y % 2 == 0,
             lambda x, y: x % 3 == 0, lambda x, y: (x + y) % 3 == 0,
             lambda x, y: (x // 3 + y // 2) % 2 == 0,
             lambda x, y: x * y % 2 + x * y % 3 == 0,
             lambda x, y: (x * y % 2 + x * y % 3) % 2 == 0,
             lambda x, y: ((x + y) % 2 + x * y % 3) % 2 == 0]
    f = masks[mask]
    for y in range(size):
        for x in range(size):
            if not fn[y][x] and f(x, y):
                m[y][x] = not m[y][x]
    draw_format(mask)
    return m


def penalty(m):
    size = len(m)
    p = 0
    for grid in (m, [list(r) for r in zip(*m)]):
        for row in grid:
            run, prev = 0, None
            for v in row:
                if v == prev:
                    run += 1
                else:
                    if run >= 5:
                        p += run - 2
                    run, prev = 1, v
            if run >= 5:
                p += run - 2
            s = "".join("1" if v else "0" for v in row)
            for pat in ("10111010000", "00001011101"):
                p += 40 * s.count(pat)
    for y in range(size - 1):
        for x in range(size - 1):
            if m[y][x] == m[y][x + 1] == m[y + 1][x] == m[y + 1][x + 1]:
                p += 3
    dark = sum(v for row in m for v in row)
    total = size * size
    k = (abs(dark * 20 - total * 10) + total - 1) // total - 1
    return p + k * 10


def to_svg(m, border=4):
    size = len(m) + 2 * border
    path = []
    for y, row in enumerate(m):
        for x, v in enumerate(row):
            if v:
                path.append(f"M{x + border},{y + border}h1v1h-1z")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}" '
            f'shape-rendering="crispEdges"><rect x="0" y="0" width="{size}" height="{size}" fill="#ffffff"/>'
            f'<path d="{"".join(path)}" fill="#000000"/></svg>\n')


if __name__ == "__main__":
    ver, cw = encode(URL)
    best = min(range(8), key=lambda k: penalty(build(ver, cw, k)))
    matrix = build(ver, cw, best)
    OUT.write_text(to_svg(matrix), encoding="utf-8")
    print(f"QR version {ver}, mask {best}, {len(matrix)}x{len(matrix)} -> {OUT}")
