"""gvfind.py [-s regex] [Namespace.]Type[:Method] ...
Methods of IL2CPP types in global-metadata.dat (v39) with their code address in libil2cpp.so (arm64), parameter
names, and how many method pointers share the code. -s lists the types whose namespace.name matches the regex.
Run in the folder holding global-metadata.dat, libil2cpp.so and rel.pkl (tools/elfrel.py)."""
import pickle
import re
import struct
import sys
from collections import Counter

md = open('global-metadata.dat', 'rb').read()
h = struct.unpack_from('<95I', md, 0)
sec = [h[2 + 3 * i:5 + 3 * i] for i in range(31)]
S = sec[2][0]


def sat(i):
    e = md.index(b'\0', S + i)
    return md[S + i:e].decode(errors='replace')


mo, ms, mc = sec[5]; mrs = ms // mc
po, ps, pcn = sec[10]; prs = ps // pcn
to, ts, tc = sec[19]; trs = ts // tc
io, isz, ic = sec[20]; irs = isz // ic
data = open('libil2cpp.so', 'rb').read()
R = pickle.load(open('rel.pkl', 'rb'))
rel, segs = R['rel'], R['segs']
inv = {}
for k, v in rel.items():
    inv.setdefault(v, []).append(k)
cnt = Counter(rel.values())


def v2f(va):
    for sva, off, fs in segs:
        if sva <= va < sva + fs:
            return va - sva + off
    return None


def f2v(fo):
    for sva, off, fs in segs:
        if off <= fo < off + fs:
            return fo - off + sva
    return None


images = []
for k in range(ic):
    o = io + k * irs
    words = struct.unpack_from('<%dI' % (irs // 4), md, o)
    images.append((sat(words[0]), words))


def module_of_type(t):
    for name, w in images:
        if (w[2] & 0xffff) <= t < (w[2] & 0xffff) + (w[2] >> 16):
            return name
    return None


_cm = {}


def code_module(name):
    """The Il2CppCodeGenModule of an image: {name ptr, methodPointerCount, methodPointers ...}."""
    if name in _cm:
        return _cm[name]
    b = name.encode() + b'\0'
    res = None
    i = data.find(b)
    while i >= 0:
        if data[i - 1] == 0:
            va = f2v(i)
            for L in inv.get(va, []):
                if L + 16 in rel:
                    res = rel[L + 16]
                    break
        if res:
            break
        i = data.find(b, i + 1)
    _cm[name] = res
    return res


def type_name(k):
    o = to + k * trs
    return sat(struct.unpack_from('<I', md, o + 4)[0]), sat(struct.unpack_from('<I', md, o)[0])


def types(name, ns=None):
    for k in range(tc):
        tns, tn = type_name(k)
        if tn == name and (ns is None or tns == ns):
            yield k, tns


def methods(t):
    for k in range(mc):
        o = mo + k * mrs
        if struct.unpack_from('<H', md, o + 4)[0] == t:
            name = sat(struct.unpack_from('<I', md, o)[0])
            tok = struct.unpack_from('<I', md, o + 18)[0]
            n = struct.unpack_from('<H', md, o + 28)[0]
            ps0 = struct.unpack_from('<i', md, o + 12)[0]
            pn = [sat(struct.unpack_from('<I', md, po + (ps0 + j) * prs)[0]) for j in range(n)] if ps0 >= 0 else []
            yield name, tok, pn


def method_addr(t, tok):
    mod = module_of_type(t)
    A = code_module(mod) if mod else None
    return rel.get(A + 8 * ((tok & 0xffffff) - 1)) if A else None


if __name__ == '__main__':
    args = sys.argv[1:]
    if args and args[0] == '-s':
        rx = re.compile(args[1], re.I)
        for k in range(tc):
            tns, tn = type_name(k)
            if rx.search(f'{tns}.{tn}'):
                print(k, f'{tns}.{tn}', module_of_type(k))
        sys.exit()
    for arg in args:
        tn, _, mn = arg.partition(':')
        ns, _, tn2 = tn.rpartition('.')
        for t, tns in types(tn2, ns or None):
            mod = module_of_type(t)
            print(f"type {t} {tns}.{tn2} in {mod}")
            for name, tok, pn in methods(t):
                if mn and name != mn:
                    continue
                fp = method_addr(t, tok)
                print(f"  {name:42} tok {tok:#x} params {pn} fn {fp and hex(fp)} shared {cnt[fp] if fp else '-'}")
