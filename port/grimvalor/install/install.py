#!/usr/bin/env python3
"""Grimvalor port installer: builds game/ from the player's own copy of Grimvalor 1.2.13 for Android (the Google
Play version: base.apk, split_UnityDataAssetPack.apk and split_config.arm64_v8a.apk, as the APK Puller or SAI saves
them, loose or in a folder, or an .xapk / .apks / .apkm bundle) and applies the port's changes (grimvalor-patch.json).

  python3 install.py <port folder>

Standard library only (Python 3.7+). Every input is checked against the version the patch was made for (sizes and
CRC32s from the zip directories, the code library's md5), and the patched library is checked after patching; on any
mismatch nothing is installed. The game's files are copied as they are: the asset pack's data is merged into
base.apk byte for byte (no recompression), the native libraries are extracted, libil2cpp.so gets the patch."""
import hashlib, json, os, shutil, struct, subprocess, sys, zipfile, zlib

PORT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.join(PORT, 'game')
TMP = os.path.join(PORT, 'install-tmp')
META = 'assets/bin/Data/Managed/Metadata/global-metadata.dat'
PACK = 'assets/bin/Data/datapack.unity3d'
IL2CPP = 'lib/arm64-v8a/libil2cpp.so'
SKIP_DIRS = {'game', 'game.new', 'install-tmp', 'install', 'logs', 'licenses', 'pmhwdec64'}   # (from-phone: searched)


class Fail(Exception):
    pass


def say(msg):
    print(msg, flush=True)


# ---------------------------------------------------------------- finding the player's game files
def candidates():
    """Every .apk / bundle in the port folder and its subfolders (two levels), the port's own folders left out."""
    out = []
    for root, dirs, files in os.walk(PORT):
        rel = os.path.relpath(root, PORT)
        depth = 0 if rel == '.' else rel.count(os.sep) + 1
        dirs[:] = [d for d in sorted(dirs) if not (depth == 0 and d in SKIP_DIRS)] if depth < 2 else []
        for n in sorted(files):
            if n.lower().endswith(('.apk', '.xapk', '.apks', '.apkm', '.zip')):
                out.append(os.path.join(root, n))
    return out


def find_inputs():
    """{'base': path, 'pack': path, 'libs': path} (one APK may be more than one of them)."""
    paths = candidates()
    if not paths:
        raise Fail('No game files found.\nCopy your Grimvalor APK files (the folder the APK Puller saved,\n'
                   'or an .xapk / .apks) into\n' + PORT)
    os.makedirs(TMP, exist_ok=True)
    apks = []
    for path in paths:
        try:
            z = zipfile.ZipFile(path)
        except zipfile.BadZipFile:
            continue
        names = z.namelist()
        inner = [i for i in names if i.lower().endswith('.apk')]
        if inner and 'AndroidManifest.xml' not in names:          # a bundle of APKs (xapk / apks / apkm)
            for i in inner:
                low = i.lower()
                if 'armeabi' in low or 'x86' in low or 'dpi' in low:   # 32-bit / x86 / screen-density parts: not used
                    continue
                out = os.path.join(TMP, os.path.basename(i))
                say('  unpacking %s' % os.path.basename(i))
                with z.open(i) as src, open(out, 'wb') as dst:
                    shutil.copyfileobj(src, dst, 1 << 20)
                apks.append(out)
        else:
            apks.append(path)
        z.close()
    found = {}
    for a in apks:
        try:
            with zipfile.ZipFile(a) as zz:
                names = set(zz.namelist())
        except zipfile.BadZipFile:
            continue
        if {META, PACK, IL2CPP}.issubset(names):
            return dict(base=a, pack=a, libs=a)
        for role, key in (('base', META), ('pack', PACK), ('libs', IL2CPP)):
            if key in names and role not in found:
                found[role] = a
    if 'base' not in found:
        raise Fail('The game files found are not Grimvalor for Android\n(no base.apk with the Unity data in it).')
    if 'pack' not in found:
        raise Fail("The game's data part is missing:\nadd split_UnityDataAssetPack.apk (or use the .xapk / .apks).")
    if 'libs' not in found:
        raise Fail('The 64-bit ARM part of the game is missing:\nadd split_config.arm64_v8a.apk (or use the .xapk / .apks).')
    return found


def check_version(found, P):
    """The player's files are the version the patch was made for: sizes and CRC32s from the zip directories."""
    bad = []
    for role, entries in P['checks'].items():
        with zipfile.ZipFile(found[role]) as z:
            for name, want in entries.items():
                try:
                    inf = z.getinfo(name)
                except KeyError:
                    bad.append(os.path.basename(name)); continue
                if inf.file_size != want['size'] or '%08x' % inf.CRC != want['crc']:
                    bad.append(os.path.basename(name))
    if bad:
        raise Fail('These game files are a different version (%s).\nThis port needs Grimvalor 1.2.13 from Google Play.'
                   % ', '.join(bad))


def apply_runs(data, runs):
    b = bytearray(data)
    for off, hx in runs:
        v = bytes.fromhex(hx); b[off:off + len(v)] = v
    return bytes(b)


# ---------------------------------------------------------------- the APK: base.apk's entries, then the pack's assets/
def dos_time(info):
    y, mo, d, h, mi, s = info.date_time
    return ((h << 11) | (mi << 5) | (s // 2), ((y - 1980) << 9) | (mo << 5) | d)


def merge_apk(sources, dst_path):
    """[(apk path, filter)] into one APK: every entry copied byte for byte (stored ones 16-byte aligned, as zipalign
    does); a name already written is skipped."""
    out = open(dst_path, 'wb'); central = []; seen = set()
    for src_path, keep in sources:
        zin = zipfile.ZipFile(src_path); f = open(src_path, 'rb')
        for info in zin.infolist():
            if info.filename in seen or info.filename.endswith('/') or not keep(info.filename):
                continue
            seen.add(info.filename)
            f.seek(info.header_offset); lh = f.read(30)
            n, m = struct.unpack_from('<HH', lh, 26)
            name = f.read(n); f.read(m)
            off = out.tell()
            extra = b''
            if info.compress_type == zipfile.ZIP_STORED:
                pad = (-(off + 30 + len(name) + 4)) % 16
                extra = struct.pack('<HH', 0xD935, pad) + bytes(pad)
            flag = info.flag_bits & ~0x08                          # sizes go in the header: no data descriptor
            out.write(struct.pack('<IHHHHHIIIHH', 0x04034b50, info.extract_version, flag, info.compress_type,
                                  *dos_time(info), info.CRC, info.compress_size, info.file_size, len(name),
                                  len(extra)) + name + extra)
            left = info.compress_size
            while left:
                chunk = f.read(min(left, 1 << 20))
                if not chunk:
                    raise Fail('%s is cut short (a copy that did not finish?)' % os.path.basename(src_path))
                out.write(chunk); left -= len(chunk)
            central.append(struct.pack('<IHHHHHHIIIHHHHHII', 0x02014b50, info.create_version, info.extract_version,
                                       flag, info.compress_type, *dos_time(info), info.CRC, info.compress_size,
                                       info.file_size, len(name), 0, 0, 0, info.internal_attr, info.external_attr,
                                       off) + name)
        f.close(); zin.close()
    cd = out.tell()
    for c in central:
        out.write(c)
    if len(central) > 0xffff or cd > 0xffffffff:
        raise Fail('the merged APK is too large for a plain zip')
    out.write(struct.pack('<IHHHHIIH', 0x06054b50, 0, 0, len(central), len(central), out.tell() - cd, cd, 0))
    out.close()


# ---------------------------------------------------------------- the player's save from their phone
def phone_save():
    """The folder holding the save the player copied from their phone (Android/data/com.direlight.grimvalor/files/db:
    clientdata, and account / character_* with their progress), or None. A 'db' folder, or a clientdata file,
    anywhere in the port folder (the APK Puller puts it in <its folder>/data/files/db), the port's own
    folders left out."""
    for root, dirs, files in os.walk(PORT):
        rel = os.path.relpath(root, PORT)
        depth = 0 if rel == '.' else rel.count(os.sep) + 1
        dirs[:] = [d for d in sorted(dirs) if not (depth == 0 and d in SKIP_DIRS)] if depth < 5 else []
        if 'clientdata' in files:
            return root
    return None


def place_save(game):
    """The phone's save into game/data/external/db (where the port's Unity keeps it), only when there is no save
    yet: a save already there (progress made on the handheld) is never overwritten. Whether the full game is
    unlocked is the save's own record (ClientData field 10, written by the game when Google Play confirmed the
    purchase on the phone); the port neither reads nor changes it."""
    src = phone_save()
    dst = os.path.join(game, 'data', 'external', 'db')
    if not src:
        return
    if os.path.isfile(os.path.join(dst, 'clientdata')):
        say('  a save from your phone was found, but there is already a save here: kept as it is')
        return
    os.makedirs(dst, exist_ok=True)
    for n in sorted(os.listdir(src)):
        if n == 'clientdata' or n == 'account' or n.startswith('character_'):
            shutil.copy(os.path.join(src, n), os.path.join(dst, n))
    say('  your save from your phone was copied in')


def standalone_inputs(path):
    """Import only known Unity resources and stock native libraries. No Android app code."""
    with open(os.path.join(HERE, 'play-files.json')) as f:
        files = json.load(f)
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        for n, (size, digest) in files.items():
            if names.count(n) != 1 or z.getinfo(n).file_size != size:
                raise Fail('Missing, duplicate or incompatible game file: ' + n)
        code = z.read(IL2CPP)
        if hashlib.sha256(code).hexdigest() != files[IL2CPP][1]:
            raise Fail('Unsupported game code. Use the original 1.2.13 ARM64 build.')
    return files, code


def verify_contents(z, n, files):
    digest = hashlib.sha256()
    with z.open(n) as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            digest.update(block)
    if digest.hexdigest() != files[n][1]:
        raise Fail('The game file does not match the Play version: ' + n)


# ---------------------------------------------------------------- main
def main():
    P = json.load(open(os.path.join(HERE, 'grimvalor-patch.json')))
    say('Grimvalor: setting the game up from your copy')
    found = find_inputs()
    say('  checking the game version')
    standalone = len(set(found.values())) == 1
    check_version(found, P)
    allowed = None
    if standalone:
        say('  installing from a single APK without phone transfer')
        allowed, lib = standalone_inputs(found['base'])
    else:
        with zipfile.ZipFile(found['libs']) as libs:
            lib = libs.read(IL2CPP)
    say('  patching the game code')
    if hashlib.md5(lib).hexdigest() != P['libil2cpp']['md5_in']:
        raise Fail('The game code is a different version.\nThis port needs Grimvalor 1.2.13 from Google Play.')
    lib = apply_runs(lib, P['libil2cpp']['runs'])
    if hashlib.md5(lib).hexdigest() != P['libil2cpp']['md5_out']:
        raise Fail('patching the game code failed')
    new = GAME + '.new'
    if os.path.isdir(new):
        shutil.rmtree(new)
    os.makedirs(os.path.join(new, 'lib'))
    say('  writing the game folder (a few minutes: about 700 MB)')
    if standalone:
        sources = [(found['base'], lambda n: n.startswith('assets/') and n in allowed)]
    else:
        sources = [(found['base'], lambda n: True), (found['pack'], lambda n: n.startswith('assets/'))]
    merge_apk(sources, os.path.join(new, 'base.apk'))
    with zipfile.ZipFile(os.path.join(new, 'base.apk')) as z:      # the new APK's directory reads back
        if standalone:
            say('  verifying game assets')
            for name in allowed:
                if name.startswith('assets/'):
                    verify_contents(z, name, allowed)
        for name in (META, PACK):
            if z.getinfo(name).file_size != P['checks']['base' if name == META else 'pack'][name]['size']:
                raise Fail('writing base.apk failed')
    with zipfile.ZipFile(found['libs']) as libs:
        for name in (allowed if standalone else libs.namelist()):
            if name.startswith('lib/arm64-v8a/') and name.endswith('.so'):
                data = lib if name == IL2CPP else libs.read(name)
                if standalone and name != IL2CPP and hashlib.sha256(data).hexdigest() != allowed[name][1]:
                    raise Fail('Incompatible ARM64 library: ' + name)
                with open(os.path.join(new, 'lib', os.path.basename(name)), 'wb') as o:
                    o.write(data)
    shutil.copy(os.path.join(HERE, 'android_package.json'), new)
    shutil.copy(os.path.join(HERE, 'grimvalor-patches.txt'), os.path.join(new, 'lib'))
    # keep the player's saves and settings (game/data) when the port is set up again
    if os.path.isdir(os.path.join(GAME, 'data')):
        shutil.move(os.path.join(GAME, 'data'), os.path.join(new, 'data'))
    if os.path.isdir(GAME):
        shutil.rmtree(GAME)
    os.rename(new, GAME)
    place_save(GAME)
    with open(os.path.join(GAME, '.installed'), 'w') as o:
        o.write(P['libil2cpp']['md5_out'] + '\n')
    shutil.rmtree(TMP, ignore_errors=True)
    # what fetch.py copied from the phone (about 700 MB) is not needed any more
    shutil.rmtree(os.path.join(PORT, 'from-phone'), ignore_errors=True)
    say('Done. Your APK files can now be deleted from the port folder.')


if __name__ == '__main__':
    try:
        # A local install needs neither a phone connection nor the fetch helper.
        if sys.argv[2:3] == ['--first-start'] and not candidates():
            if subprocess.call([sys.executable, os.path.join(HERE, 'fetch.py'), PORT] + sys.argv[3:]):
                sys.exit(2)
        main()
    except (Fail, zipfile.BadZipFile) as e:
        shutil.rmtree(TMP, ignore_errors=True)
        shutil.rmtree(GAME + '.new', ignore_errors=True)
        say('\n' + str(e)); sys.exit(1)
