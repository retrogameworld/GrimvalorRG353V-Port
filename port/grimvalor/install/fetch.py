#!/usr/bin/env python3
"""Grimvalor port: getting the game from the player's Android phone, on the handheld itself (first start).

  python3 fetch.py <port folder> <console tty>

When the port folder has no Grimvalor files yet, this screen offers to copy them from the player's phone over Wi-Fi
(Android's wireless debugging: the phone's IP address and port, and the first time a pairing code) or over USB
(USB debugging), with the handheld's pad. It copies Grimvalor's APK files and its save (Android/data/
com.direlight.grimvalor/files/db) into <port>/from-phone/, says whether the save has the full game unlocked, and
ends; install.py then sets the game up from them. Only reads from the phone (adb pull); nothing there is changed.
adb is the port's own (install/adb, Android's adb built for 64-bit ARM Linux), its key in install/adbhome.

Exit status: 0 files are there (found or copied), 1 cancelled or failed (the reason is on the screen)."""
import os, re, select, subprocess, sys, time

PORT = os.path.abspath(sys.argv[1])
TTY = sys.argv[2] if len(sys.argv) > 2 else '/dev/tty0'
HERE = os.path.dirname(os.path.abspath(__file__))
ADB = os.path.join(HERE, 'adb')
PKG = 'com.direlight.grimvalor'
WANT = '1.2.13'
OUT = os.path.join(PORT, 'from-phone')
SKIP_DIRS = {'game', 'game.new', 'install-tmp', 'install', 'logs', 'licenses', 'pmhwdec64'}
ENV = dict(os.environ, HOME=os.path.join(HERE, 'adbhome'), ANDROID_USER_HOME=os.path.join(HERE, 'adbhome', '.android'))

# ------------------------------------------------------------------ the console
out = open(TTY, 'w')
W = 60


def show(lines, foot=''):
    """The whole screen: a title, the lines, a footer with the buttons."""
    out.write('\033[2J\033[H\033[0;37m\n')
    out.write('  \033[1;36mGrimvalor: get the game from your phone\033[0;37m\n\n')
    for l in lines:
        out.write('  ' + l + '\n')
    if foot:
        out.write('\n  \033[0;33m' + foot + '\033[0;37m\n')
    out.flush()


def log(msg):
    with open(os.path.join(PORT, 'install.log'), 'a') as f:
        f.write(msg + '\n')


# ------------------------------------------------------------------ the pad
UP, DOWN, LEFT, RIGHT, OK, BACK, L1, R1 = 'up', 'down', 'left', 'right', 'ok', 'back', 'l1', 'r1'
KEYMAP = {544: UP, 545: DOWN, 546: LEFT, 547: RIGHT,       # BTN_DPAD_*
          305: OK, 315: OK,                                # A (right, as printed on the handheld), Start
          304: BACK, 314: BACK,                            # B (bottom), Select
          310: L1, 311: R1,
          103: UP, 108: DOWN, 105: LEFT, 106: RIGHT, 28: OK, 1: BACK}   # a keyboard's arrows, Enter, Esc
pads = []


def open_pads():
    try:
        import evdev
    except ImportError:
        return False
    for p in evdev.list_devices():
        try:
            d = evdev.InputDevice(p)
        except OSError:
            continue
        keys = d.capabilities().get(evdev.ecodes.EV_KEY, [])
        if 304 in keys or 305 in keys or 28 in keys:
            try:
                d.grab()                                   # the screen's alone: nothing else reacts meanwhile
            except OSError:
                pass
            pads.append(d)
    return bool(pads)


def close_pads():
    for d in pads:
        try:
            d.ungrab()
        except OSError:
            pass


def read_key(timeout=None):
    """The next button pressed (d-pad, hat or stick pushed), or None after timeout seconds."""
    end = None if timeout is None else time.time() + timeout
    while True:
        left = None if end is None else max(0, end - time.time())
        r, _, _ = select.select(pads, [], [], left)
        if not r:
            return None
        for d in r:
            for e in d.read():
                if e.type == 1 and e.value == 1 and e.code in KEYMAP:          # EV_KEY, pressed
                    return KEYMAP[e.code]
                if e.type == 3 and e.code in (16, 17) and e.value:             # EV_ABS: ABS_HAT0X / Y
                    return (RIGHT if e.value > 0 else LEFT) if e.code == 16 else (DOWN if e.value > 0 else UP)


def choose(lines, options):
    """One of options (left / right, A); None for B."""
    i = 0
    while True:
        row = '   '.join(('\033[7m %s \033[27m' % o) if j == i else (' %s ' % o) for j, o in enumerate(options))
        show(lines + ['', row], 'Left / Right: choose    A: OK    B: back')
        k = read_key()
        if k == LEFT:
            i = (i - 1) % len(options)
        elif k == RIGHT:
            i = (i + 1) % len(options)
        elif k == OK:
            return i
        elif k == BACK:
            return None


def enter(lines, slots, fmt, start=0):
    """Numbers entered with the pad. slots: [value, low, high, step10] each; fmt(values) draws them. Left / Right
    picks a number, Up / Down changes it by 1, L1 / R1 by 10. A: done (the values), B: back (None)."""
    i = start
    vals = [s[0] for s in slots]
    while True:
        parts = []
        for j, v in enumerate(vals):
            t = fmt(j, v)
            parts.append(('\033[7m%s\033[27m' % t) if j == i else t)
        show(lines + ['', '    ' + fmt(None, parts)],
             'Left/Right: move   Up/Down: +1/-1   L1/R1: +10/-10   A: OK   B: back')
        k = read_key()
        lo, hi = slots[i][1], slots[i][2]
        if k == LEFT:
            i = (i - 1) % len(vals)
        elif k == RIGHT:
            i = (i + 1) % len(vals)
        elif k in (UP, DOWN, L1, R1):
            d = {UP: 1, DOWN: -1, R1: 10, L1: -10}[k]
            vals[i] = lo + (vals[i] - lo + d) % (hi - lo + 1)
        elif k == OK:
            return vals
        elif k == BACK:
            return None


def enter_address(lines, ip, port):
    """IP (four numbers 0-255) and port (five digits)."""
    slots = [[n, 0, 255, 1] for n in ip] + [[int(c), 0, 9, 0] for c in '%05d' % port]

    def fmt(j, v):
        if j is None:                                   # the whole line from its drawn parts
            return '.'.join(v[:4]) + ' : ' + ''.join(v[4:])
        return str(v)
    r = enter(lines, slots, fmt, start=3)          # the IP's last number: usually the only one to change
    if r is None:
        return None
    return r[:4], int(''.join(str(d) for d in r[4:]))


def enter_code(lines):
    slots = [[0, 0, 9, 0] for _ in range(6)]
    r = enter(lines, slots, lambda j, v: ' '.join(v) if j is None else str(v))
    return None if r is None else ''.join(str(d) for d in r)


# ------------------------------------------------------------------ adb
def adb(*args, timeout=60):
    try:
        p = subprocess.run([ADB] + list(args), env=ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=timeout)
        return p.stdout.decode('utf-8', 'replace')
    except subprocess.TimeoutExpired:
        return 'timed out'


def devices():
    r = []
    for l in adb('devices').splitlines()[1:]:
        m = re.match(r'(\S+)\s+(device|unauthorized|offline)$', l.strip())
        if m:
            r.append((m.group(1), m.group(2)))
    return r


def my_ip():
    try:
        o = subprocess.run(['ip', '-4', '-o', 'addr', 'show', 'scope', 'global'], stdout=subprocess.PIPE).stdout.decode()
        m = re.search(r'inet (\d+)\.(\d+)\.(\d+)\.(\d+)/', o)
        if m:
            return [int(x) for x in m.groups()]
    except OSError:
        pass
    return None


# ------------------------------------------------------------------ connecting
def via_wifi():
    me = my_ip()
    if not me:
        choose(['This handheld is not on Wi-Fi.', '', 'Connect it to the same Wi-Fi as your phone first',
                '(in the handheld\'s network settings), then start Grimvalor again.'], ['OK'])
        return None
    ip, port = me[:3] + [1], 0
    hint = ['On the phone: Settings > Developer options > Wireless debugging: on.',
            '(No Developer options? Settings > About phone > Software information:',
            ' tap "Build number" 7 times.)', '',
            'Enter the "IP address & Port" shown on the Wireless debugging screen.',
            'This handheld: %s' % '.'.join(map(str, me))]
    while True:
        r = enter_address(hint, ip, port)
        if r is None:
            return None
        ip, port = r
        addr = '%s:%d' % ('.'.join(map(str, ip)), port)
        show(['Connecting to %s ...' % addr])
        o = adb('connect', addr, timeout=30)
        log('adb connect %s: %s' % (addr, o.strip()))
        time.sleep(1)
        if (addr, 'device') in devices():
            return addr
        adb('disconnect', addr)
        # not paired with this phone yet (or a wrong address): pairing
        pr = enter_address(['Not connected (%s).' % o.strip()[:W], '',
                            'If this is the first time: on the phone tap "Pair device with pairing code".',
                            'Enter the IP address & Port shown in THAT window (another port),',
                            'then its 6-digit code. Or press B to check the address.'], ip, 0)
        if pr is None:
            continue
        code = enter_code(['Pairing with %s:%d' % ('.'.join(map(str, pr[0])), pr[1]), '',
                           'The 6-digit Wi-Fi pairing code shown on the phone:'])
        if code is None:
            continue
        paddr = '%s:%d' % ('.'.join(map(str, pr[0])), pr[1])
        show(['Pairing with %s ...' % paddr])
        o = adb('pair', paddr, code, timeout=30)
        log('adb pair %s: %s' % (paddr, o.strip()))
        if 'Successfully paired' not in o:
            if choose(['Pairing failed:', o.strip()[:W], '', 'Check the address and the code (a new code',
                       'appears each time the pairing window opens).'], ['Try again', 'Cancel']) != 0:
                return None
            continue
        show(['Paired. Connecting to %s ...' % addr])
        adb('connect', addr, timeout=30)
        time.sleep(1)
        if (addr, 'device') in devices():
            return addr
        choose(['Paired, but %s does not answer.' % addr, 'Check the IP address & Port on the',
                'Wireless debugging screen (the port changes when it is turned off and on).'], ['OK'])


def via_usb():
    lines = ['Connect the phone to the handheld\'s USB-C port with a USB cable',
             '(this handheld has to be the host: an OTG adapter may be needed).', '',
             'On the phone: Settings > Developer options > USB debugging: on.',
             'When the phone asks "Allow USB debugging?", tap Allow.']
    end = time.time() + 180
    while time.time() < end:
        ds = [d for d in devices() if ':' not in d[0]]
        ok = [d for d in ds if d[1] == 'device']
        if ok:
            return ok[0][0]
        note = 'The phone asks to allow USB debugging: tap Allow on it.' if ds else 'Waiting for the phone...'
        show(lines + ['', note], 'B: back')
        if read_key(2) == BACK:
            return None
    choose(lines + ['', 'No phone found over USB.'], ['OK'])
    return None


# ------------------------------------------------------------------ copying
def sh(dev, cmd):
    return adb('-s', dev, 'shell', cmd, timeout=60)


def pull(dev, src, dst, size, label):
    """adb pull with the copied size on the screen."""
    p = subprocess.Popen([ADB, '-s', dev, 'pull', src, dst], env=ENV, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT)
    while p.poll() is None:
        got = os.path.getsize(dst) if os.path.exists(dst) else 0
        pct = 100 * got // size if size else 0
        show(label + ['', '  %-40s %3d %%  (%d of %d MB)' % (os.path.basename(src), pct, got >> 20, size >> 20)])
        time.sleep(1)
    o = p.stdout.read().decode('utf-8', 'replace')
    log('adb pull %s: %s' % (src, o.strip()[-200:]))
    return p.returncode == 0


def unlocked(path):
    """ClientData field 10 (fullGameUnlocked), as the game recorded it; None if unreadable."""
    try:
        with open(path, 'rb') as f:
            b = f.read()
        if not b:
            return None
    except OSError:
        return None
    i = 0

    def var():
        nonlocal i
        v = s = 0
        while True:
            x = b[i]; i += 1
            v |= (x & 0x7f) << s; s += 7
            if not x & 0x80:
                return v
    try:
        while i < len(b):
            k = var(); f, t = k >> 3, k & 7
            if t == 0:
                v = var()
                if f == 10:
                    return v != 0
            elif t == 1:
                i += 8
            elif t == 5:
                i += 4
            elif t == 2:
                n = var()
                i += n
            else:
                return None
    except IndexError:
        return None
    return False if i == len(b) else None


def fetch(dev):
    paths = [l[8:].strip() for l in sh(dev, 'pm path %s' % PKG).splitlines() if l.startswith('package:')]
    if not paths:
        choose(['Grimvalor is not installed on this phone.', '',
                'Install Grimvalor 1.2.13 from Google Play,',
                'then start the port again.'], ['OK'])
        return False
    m = re.search(r'versionName=(\S+)', sh(dev, 'dumpsys package %s' % PKG))
    ver = m.group(1) if m else '?'
    if ver != WANT:
        choose(['The phone has Grimvalor %s; this port is made for %s.' % (ver, WANT), '',
                'Update it from Google Play (or wait for a port update).'], ['OK'])
        return False
    dest = os.path.join(OUT, 'Grimvalor %s' % ver)
    os.makedirs(dest, exist_ok=True)
    need = [p for p in paths if re.search(r'/(base|split_UnityDataAssetPack|split_config\.arm64_v8a)\.apk$', p)]
    if not need:
        choose(['No compatible APK files found.'], ['OK'])
        return False
    for n, p in enumerate(need, 1):
        size = int((sh(dev, 'stat -c %%s %s' % p).strip() or '0').split()[0] or 0)
        label = ['Copying Grimvalor %s from your phone (%d of %d)' % (ver, n, len(need))]
        if not pull(dev, p, os.path.join(dest, os.path.basename(p)), size, label):
            choose(['Copying %s failed (see install.log).' % os.path.basename(p)], ['OK'])
            return False
    db = '/sdcard/Android/data/%s/files/db' % PKG
    # Only read data that exists already. No activity launch or sign-in.
    listing = sh(dev, 'ls %s 2>&1' % db)
    msg = ['No existing purchase record found. Act I is available.']
    if 'clientdata' in listing.split():
        show(['Copying existing game data...'])
        adb('-s', dev, 'pull', db, dest, timeout=120)
        state = unlocked(os.path.join(dest, 'db', 'clientdata'))
        if state is True:
            msg = ['The existing phone record shows the full game.']
        elif state is False:
            msg = ['The existing record shows Act I only.']
        else:
            msg = ['Could not read the existing purchase record.',
                   'Check Android file access or use a local backup.']
    elif any(error in listing.lower() for error in ('denied', 'not permitted', 'timed out', 'offline', 'error:')):
        msg = ['Phone storage could not be read.',
               'No purchase status could be confirmed.']
    choose(msg + ['', 'Continue with installation.'], ['OK'])
    return True


def have_files():
    for root, dirs, files in os.walk(PORT):
        rel = os.path.relpath(root, PORT)
        depth = 0 if rel == '.' else rel.count(os.sep) + 1
        dirs[:] = [d for d in dirs if not (depth == 0 and d in SKIP_DIRS)] if depth < 2 else []
        if any(n.lower().endswith(('.apk', '.xapk', '.apks', '.apkm')) for n in files):
            return True
    return False


def main():
    if have_files():
        return 0
    if not os.path.exists(ADB) or not open_pads():
        show(['No Grimvalor files found in ports/grimvalor.', '',
              'Copy your Grimvalor APK files there (see the README), then start again.'])
        time.sleep(8)
        return 1
    os.chmod(ADB, 0o755)
    try:
        while True:
            c = choose(['No Grimvalor files found in ports/grimvalor yet.', '',
                        'Copy your own Grimvalor (and its save) from your Android phone now?',
                        'The phone needs Grimvalor 1.2.13 from Google Play.'],
                       ['Wi-Fi', 'USB cable', 'Cancel'])
            if c is None or c == 2:
                return 1
            dev = via_wifi() if c == 0 else via_usb()
            if not dev:
                continue
            ok = fetch(dev)
            adb('disconnect')
            if ok:
                return 0
    finally:
        adb('kill-server')
        close_pads()


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:                                  # whatever happens: the reason in install.log
        log('fetch.py: %r' % e)
        close_pads()
        show(['Something went wrong: %s' % str(e)[:W], '', 'See ports/grimvalor/install.log.'])
        time.sleep(8)
        sys.exit(1)
