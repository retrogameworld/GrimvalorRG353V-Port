"""fielduse.py <Type> <holder-offset> [methods...]: in the named methods (default: every method of the types given
in TYPES), find loads 'ldr xN, [xM, #off]' where xM was loaded from [x19|x20, #holder] (the holder field that
points at the object of interest), and print the calls that follow each, to tell each field's type by use."""
import os
import pickle
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_a = sys.argv
sys.argv = [sys.argv[0]]
import gvfind as G  # noqa: E402
sys.argv = _a
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM  # noqa: E402

fnmap = pickle.load(open('fnmap.pkl', 'rb'))
starts = sorted(fnmap)
holder = int(sys.argv[1], 16)
names = sys.argv[2:]
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
uses = {}
for a in starts:
    n = fnmap[a]
    if not any(n.startswith(p) for p in names):
        continue
    i = starts.index(a)
    end = starts[i + 1] if i + 1 < len(starts) else a + 0x2000
    fo = G.v2f(a)
    ins = list(md.disasm(G.data[fo:fo + (end - a)], a))
    hregs = set()
    for k, x in enumerate(ins):
        m = re.match(r'(x\d+), \[x(19|20|21|22), #(0x[0-9a-f]+)\]$', x.op_str)
        if x.mnemonic == 'ldr' and m and int(m.group(3), 16) == holder:
            hregs.add(m.group(1))
            continue
        m = re.match(r'(x\d+), \[(x\d+), #(0x[0-9a-f]+)\]$', x.op_str)
        if x.mnemonic == 'ldr' and m and m.group(2) in hregs:
            off = int(m.group(3), 16)
            calls = []
            for y in ins[k + 1:k + 9]:
                if y.mnemonic in ('bl', 'b') and y.op_str.startswith('#'):
                    calls.append(fnmap.get(int(y.op_str[1:], 16), y.op_str))
                    if len(calls) == 2:
                        break
            uses.setdefault(off, set()).add((n, ' > '.join(calls)))
for off in sorted(uses):
    print(f'{off:#x}:')
    for n, c in sorted(uses[off])[:6]:
        print(f'    {n:45} {c}')
