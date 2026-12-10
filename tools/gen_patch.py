"""gen_patch.py <original libil2cpp.so> <patched libil2cpp.so> <play-apk folder> <out.json>

The port's patch as the installer applies it: every run of bytes that differs between the original and the patched
libil2cpp.so (only the port's own bytes: its instructions and nav.c's code; nothing of the game's), the original's and
the result's md5, and the version checks the installer makes on the player's APKs (sizes and CRC32s read from their
zip directories, so nothing large is read to tell a wrong version)."""
import hashlib
import json
import sys
import zipfile

orig = open(sys.argv[1], 'rb').read()
new = open(sys.argv[2], 'rb').read()
apks = sys.argv[3]
assert len(orig) == len(new), 'the patched library must keep its size'

runs = []
i, n = 0, len(orig)
while i < n:
    if orig[i] == new[i]:
        i += 1
        continue
    j = i
    while j < n and orig[j] != new[j]:
        j += 1
    runs.append([i, new[i:j].hex()])
    i = j


def entry(apk, name):
    inf = zipfile.ZipFile(apks + '/' + apk).getinfo(name)
    return {'size': inf.file_size, 'crc': '%08x' % inf.CRC}


patch = {
    'game': 'Grimvalor 1.2.13 (Google Play, versionCode 76), arm64',
    'checks': {
        'base': {'assets/bin/Data/Managed/Metadata/global-metadata.dat':
                 entry('base.apk', 'assets/bin/Data/Managed/Metadata/global-metadata.dat'),
                 'assets/bin/Data/data.unity3d': entry('base.apk', 'assets/bin/Data/data.unity3d')},
        'pack': {'assets/bin/Data/datapack.unity3d':
                 entry('split_UnityDataAssetPack.apk', 'assets/bin/Data/datapack.unity3d')},
        'libs': {'lib/arm64-v8a/libil2cpp.so': entry('split_config.arm64_v8a.apk', 'lib/arm64-v8a/libil2cpp.so')},
    },
    'libil2cpp': {'md5_in': hashlib.md5(orig).hexdigest(), 'md5_out': hashlib.md5(new).hexdigest(), 'runs': runs},
}
json.dump(patch, open(sys.argv[4], 'w'), indent=1)
print('%d runs, %d bytes changed' % (len(runs), sum(len(r[1]) // 2 for r in runs)))
