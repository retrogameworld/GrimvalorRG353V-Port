"""elfrel.py <libil2cpp.so> <out.pkl>: the R_AARCH64_RELATIVE relocations of an arm64 shared library
(plain RELA, Android's packed APS2 RELA, and RELR) as {vaddr: target vaddr}, plus the load segments."""
import pickle
import struct
import sys

d = open(sys.argv[1], 'rb').read()
phoff, = struct.unpack_from('<Q', d, 0x20)
phn, = struct.unpack_from('<H', d, 0x38)
segs, dyn = [], None
for i in range(phn):
    t, f, off, va, pa, fs, ms, al = struct.unpack_from('<IIQQQQQQ', d, phoff + i * 56)
    if t == 1:
        segs.append((va, off, fs))
    if t == 2:
        dyn = (off, fs)


def v2f(va):
    for sva, off, fs in segs:
        if sva <= va < sva + fs:
            return va - sva + off
    raise ValueError(hex(va))


tags = {}
for i in range(dyn[1] // 16):
    tag, val = struct.unpack_from('<qQ', d, dyn[0] + i * 16)
    if tag == 0:
        break
    tags[tag] = val
print({hex(k): hex(v) for k, v in tags.items() if k in (7, 8, 9, 0x24, 0x23, 0x25, 0x60000011, 0x60000012, 0x6fffe000, 0x6fffe001, 0x6fffe003)})

rel = {}
R_REL = 1027
if 7 in tags:
    o, n = v2f(tags[7]), tags[8] // 24
    for i in range(n):
        off, info, add = struct.unpack_from('<QQq', d, o + i * 24)
        if info & 0xffffffff == R_REL:
            rel[off] = add


def sleb(b, i):
    r = s = 0
    while True:
        x = b[i]; i += 1
        r |= (x & 0x7f) << s; s += 7
        if not x & 0x80:
            if x & 0x40:
                r -= 1 << s
            return r, i


if 0x60000011 in tags:  # DT_ANDROID_RELA, "APS2"
    o = v2f(tags[0x60000011]); sz = tags[0x60000012]
    b = d[o:o + sz]
    assert b[:4] == b'APS2', b[:4]
    i = 4
    n, i = sleb(b, i); off, i = sleb(b, i)
    while n > 0:
        gsz, i = sleb(b, i); gflags, i = sleb(b, i)
        by_off = gflags & 1; by_info = gflags & 2; has_add = gflags & 8; add_grp = gflags & 4
        if by_off:
            goff, i = sleb(b, i)
        if by_info:
            ginfo, i = sleb(b, i)
        if has_add and add_grp:
            gadd, i = sleb(b, i)
        add = 0
        for _ in range(gsz):
            if by_off:
                off += goff
            else:
                dlt, i = sleb(b, i); off += dlt
            if by_info:
                info = ginfo
            else:
                info, i = sleb(b, i)
            if has_add:
                if add_grp:
                    add = gadd
                else:
                    dlt, i = sleb(b, i); add += dlt
            if info & 0xffffffff == R_REL:
                rel[off] = add
        n -= gsz

if 0x24 in tags:  # DT_RELR
    o, sz = v2f(tags[0x24]), tags[0x23]
    where = 0
    for k in range(sz // 8):
        e, = struct.unpack_from('<Q', d, o + k * 8)
        if e & 1 == 0:
            where = e
            rel[where] = struct.unpack_from('<Q', d, v2f(where))[0]
            where += 8
        else:
            for j in range(63):
                if (e >> (j + 1)) & 1:
                    a = where + 8 * j
                    rel[a] = struct.unpack_from('<Q', d, v2f(a))[0]
            where += 8 * 63

print(len(rel), 'relative relocations')
pickle.dump({'rel': rel, 'segs': segs}, open(sys.argv[2], 'wb'))
