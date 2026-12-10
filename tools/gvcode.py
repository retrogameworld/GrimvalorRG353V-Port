"""gvcode.py map | callers <Type.Method|0xaddr>... | dis <Type.Method|0xaddr> [count]
map: writes fnmap.pkl (code address -> Type.Method for every method of every assembly).
callers: every method with a BL/B to the target(s).
dis: arm64 disassembly with call targets named (capstone). Run in the work folder (see gvfind.py)."""
import bisect
import os
import pickle
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_argv = sys.argv
sys.argv = [sys.argv[0]]
import gvfind as G  # noqa: E402
sys.argv = _argv

data = G.data


def build_map():
    fnmap = {}
    for t in range(G.tc):
        mod = G.module_of_type(t)
        if not mod:
            continue
        A = G.code_module(mod)
        if not A:
            continue
        tns, tn = G.type_name(t)
        for name, tok, pn in G.methods(t):
            fp = G.rel.get(A + 8 * ((tok & 0xffffff) - 1))
            if fp:
                fnmap.setdefault(fp, f'{tn}.{name}')
    pickle.dump(fnmap, open('fnmap.pkl', 'wb'))
    return fnmap


def load_map():
    return pickle.load(open('fnmap.pkl', 'rb')) if os.path.exists('fnmap.pkl') else build_map()


def resolve(fnmap, s):
    if s.startswith('0x'):
        return [int(s, 16)]
    return [a for a, n in fnmap.items() if n == s or n.endswith('.' + s) and s.count('.') == 0]


def code_seg():
    for sva, off, fs in G.segs:
        if off <= 0x1000000 < off + fs or sva > 0x1000000:
            pass
    # the executable segment is the second PT_LOAD
    return G.segs[1]


def callers(fnmap, targets):
    starts = sorted(fnmap)
    sva, off, fs = code_seg()
    T = set(targets)
    res = {}
    for i in range(0, fs - 3, 4):
        w = struct.unpack_from('<I', data, off + i)[0]
        if (w >> 26) in (0b100101, 0b000101):
            o = w & 0x3ffffff
            if o & 0x2000000:
                o -= 0x4000000
            va = sva + i
            t = va + o * 4
            if t in T:
                k = bisect.bisect_right(starts, va) - 1
                res.setdefault(t, []).append((va, fnmap[starts[k]] if k >= 0 else '?'))
    return res


def dis(fnmap, addr, count):
    from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
    md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    fo = G.v2f(addr)
    for ins in md.disasm(data[fo:fo + 4 * count], addr):
        note = ''
        if ins.mnemonic in ('bl', 'b') and ins.op_str.startswith('#'):
            t = int(ins.op_str[1:], 16)
            note = fnmap.get(t, '')
        print(f'{ins.address:#x}: {ins.bytes.hex()}  {ins.mnemonic:6} {ins.op_str:30} {note}')
        if ins.mnemonic == 'ret' and count > 400:
            break


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'map':
        print(len(build_map()), 'methods')
    elif cmd == 'callers':
        fm = load_map()
        tg = []
        for s in sys.argv[2:]:
            tg += resolve(fm, s)
        for t, lst in callers(fm, tg).items():
            print(f'{fm.get(t, hex(t))} ({t:#x}):')
            for va, n in sorted(set(lst)):
                print(f'   {va:#x} in {n}')
    elif cmd == 'dis':
        fm = load_map()
        for a in resolve(fm, sys.argv[2]):
            print('==', fm.get(a), hex(a))
            dis(fm, a, int(sys.argv[3]) if len(sys.argv) > 3 else 80)
