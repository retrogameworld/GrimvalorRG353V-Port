"""gvpatch.py <libil2cpp.so in> <out> : applies PATCHES to Grimvalor 1.2.13's libil2cpp.so (arm64) and writes
patches.txt next to the output. Each patch: (code address, [instructions], why). Instructions are encoded here
(a few arm64 forms) so no assembler is needed."""
import hashlib
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ORIG_MD5 = None  # filled on first run below

RET = 0xd65f03c0
MOV_W0_0 = 0x2a1f03e0
MOV_X0_0 = 0xaa1f03e0
MOV_X1_0 = 0xaa1f03e1
MOV_W0_1 = 0x52800020


def B(pc, t):
    return 0x14000000 | (((t - pc) >> 2) & 0x3ffffff)


def BL(pc, t):
    return 0x94000000 | (((t - pc) >> 2) & 0x3ffffff)


OBJECT_CTOR = 0x2a739cc

# ---- 1. Google Play Games / cloud saves: GameServices_Android acts as the base GameServices (signed out) ----
GS = [
    (0x1970460, lambda pc: [MOV_X1_0, B(pc + 4, OBJECT_CTOR)],
     'GameServices_Android..ctor: only Object..ctor (no Java GamesSignIn / GameServices / CloudSync objects)'),
    (0x1970700, lambda pc: [RET], 'GameServices_Android.Update: nothing'),
    (0x1970740, lambda pc: [MOV_W0_0, RET], 'GameServices_Android.IsAuthenticated: false'),
    (0x1970748, lambda pc: [RET], 'GameServices_Android.Authenticate: nothing (never signs in)'),
    (0x1970780, lambda pc: [RET], 'GameServices_Android.ShowAchievements: nothing'),
    (0x19707a4, lambda pc: [RET], 'GameServices_Android.ReportAchievementProgress: nothing'),
    (0x19708c4, lambda pc: [MOV_W0_0, RET], 'GameServices_Android.CloudServicesAvailable: false'),
    (0x19708cc, lambda pc: [MOV_X0_0, RET], 'GameServices_Android.GetCloudString: null'),
    (0x197093c, lambda pc: [RET], 'GameServices_Android.SetCloudString: nothing'),
    (0x1970960, lambda pc: [RET], 'GameServices_Android.DoCloudSyncMaybe: nothing'),
    (0x19709a0, lambda pc: [RET], 'GameServices_Android.FetchRemoteChanges: nothing'),
    (0x19709f8, lambda pc: [RET], 'GameServices_Android.CommitLocalChanges: nothing'),
    (0x1970a5c, lambda pc: [RET], 'GameServices_Android.IncreaseAccumulatedPlayingTime: nothing'),
]

MOV_W1_1 = 0x52800021
MOV_W19_1 = 0x52800033
ON_FINISHED_RESTORING = 0x184eca8

# ---- 2. Google Play billing: no store here. The purchase check ends at once as "could not check" (success false):
# the game then keeps what its own save says (ClientData.fullGameUnlocked, set on the player's phone when Google
# Play confirmed the purchase), as it does on a phone that is offline. The port never unlocks anything itself. ----
IAP = [
    (0x184e7c0, lambda pc: [MOV_W1_0, B(pc + 4, ON_FINISHED_RESTORING)],
     'IAPHandler.RestorePurchases: OnFinishedRestoringPurchases(false) right away (no Play billing client): '
     'neither unlocked nor revoked, the save decides'),
    (0x184e450, lambda pc: [RET],
     'IAPHandler.RequestBillingProducts: nothing (no store prices without Google Play)'),
]

# ---- 3. Google UMP ad consent: the request completes at once, without the form ----
HANDLE_COMPLETED_REQUEST = 0x18450a0
CONSENT = [
    (0x1844e70, lambda pc: [0xaa1303e0,   # mov x0, x19 (this)
                            0xa9424ff4,   # ldp x20, x19, [sp, #0x20]
                            0xa94157fe,   # ldp x30, x21, [sp, #0x10]
                            0xfc4307e8,   # ldr d8, [sp], #0x30
                            B(pc + 16, HANDLE_COMPLETED_REQUEST)],
     'ConsentManager.RequestConsent: after adding the completion handler, HandleCompletedRequest at once '
     '(no UserMessagingPlatform)'),
    (0x1844ca4, lambda pc: [MOV_W0_0, RET],
     'ConsentManager.get_consentState: 0 (unknown) without asking UMP: no ad or analytics consent, '
     'the main menu skips the privacy dialog'),
]

# ---- 4. Rewired: read pads through Unity's input (its native Android helper needs Java's InputDevice.getDeviceIds,
# which ua_host does not have, so it saw no pads) ----
REWIRED = [
    (0x2bfb2f8, lambda pc: [0x52800c80, RET],   # mov w0, #0x64
     'Rewired ConfigVars.GetAndroidPrimaryInputSource: 0x64 = Unity Input Manager (pads through Unity, which '
     'gets them from ua_host)'),
]

# ---- 5. Main menu: no Google Play Games / social / privacy / cloud buttons ----
# InitialScreen fields (0x20 + 8 * declaration index): socialButtonsAndroid 0x88, privacyPolicyArea 0xb8,
# loggedOutIndicatorAndroid 0xa8 ("Sign in"), cloudIndicatorAndroid 0x90
MOV_W1_0 = 0x2a1f03e1
MENU = [
    (0x17cd980, lambda pc: [MOV_W1_0], 'MainMenuController.InitInitialScreen: socialButtonsAndroid '
     '(Facebook, Twitter, Play Games) SetActive(false)'),
    (0x17cd908, lambda pc: [MOV_W1_0], 'MainMenuController.InitInitialScreen: privacyPolicyArea SetActive(false)'),
    (0x17cd150, lambda pc: [MOV_W1_0], 'MainMenuController.Update: loggedOutIndicatorAndroid ("Sign in") '
     'SetActive(false)'),
    (0x17cf900, lambda pc: [RET], 'MainMenuController.OnFacebook: nothing'),
    (0x17cf984, lambda pc: [RET], 'MainMenuController.OnTwitter: nothing'),
    (0x17cfa08, lambda pc: [RET], 'MainMenuController.OnCloudButton: nothing'),
    (0x17cfc98, lambda pc: [RET], 'MainMenuController.OnGoogleGameServices: nothing'),
    (0x17cfe50, lambda pc: [RET], 'MainMenuController.OnPrivacyPolicy: nothing'),
]

# ---- 6. Performance: no real-time shadows (they cost the Mali-G52 a steady 60 fps) ----
def BCOND(pc, t, cond):
    return 0x54000000 | ((((t - pc) >> 2) & 0x7ffff) << 5) | cond


PERF = [
    (0x184bf00, lambda pc: [BCOND(pc, 0x184bf14, 3)],   # b.lo -> the quality-2 block
     'GraphicsSettings.ApplyQuality: qualities 0-1 (real shadows, shader LOD 5000) behave as quality 2 '
     '(no real shadows, LOD 1000); quality 3 (LOD 500) stays as it is'),
]

# ---- 7. Menus: d-pad button navigation (nav.c), no cloud-restore buttons ----
NAV_BIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'nav', 'nav.bin')
_SYMS = {l.split()[2]: int(l.split()[0], 16) for l in open(os.path.join(os.path.dirname(NAV_BIN), 'nav.syms'))}
NAV_BASE, NAV_HOOK, SAVE_HOOK = 0x1974d00, _SYMS['nav_hook'], _SYMS['save_hook']
BACK_HOOK = _SYMS['back_hook']
assert NAV_HOOK == NAV_BASE


NAV2_BIN, NAV2_BASE, NAV2_LIMIT = os.path.join(os.path.dirname(NAV_BIN), 'nav2.bin'), 0x1973670, 0x1974a3c


def nav2_words(pc):
    b = open(NAV2_BIN, 'rb').read()
    assert len(b) <= NAV2_LIMIT - NAV2_BASE, 'nav2.bin too big: %d bytes' % len(b)
    b += b'\0' * (-len(b) % 4)
    return list(struct.unpack('<%dI' % (len(b) // 4), b))


def nav_words(pc):
    b = open(NAV_BIN, 'rb').read()
    assert len(b) <= 0x19766ac - NAV_BASE, 'nav.bin too big: %d bytes' % len(b)
    # the code is copied in without relocations: a stored pointer (a table of strings) would be a link-time address
    for f, base in ((NAV_BIN, NAV_BASE), (NAV2_BIN, NAV2_BASE)):
        bb = open(f, 'rb').read()
        bad = [hex(base + i) for i in range(0, len(bb) - 7, 4)
               if 0x1973000 <= struct.unpack_from('<Q', bb, i)[0] < 0x1977000]
        assert not bad, '%s holds pointers into itself at %s: use PC-relative references' % (f, bad)
    b += b'\0' * (-len(b) % 4)
    return list(struct.unpack('<%dI' % (len(b) // 4), b))


NAV = [
    (NAV2_BASE, nav2_words, 'nav.c, its .nav2 part (FPS counter, Graphics Settings, sliders) over the unused NativeCloudSync / CloudSyncListener code'),
    (NAV_BASE, nav_words, 'nav.c (nav_hook %#x, save_hook %#x) over the unused NativeGameServices / NativeGamesSignIn / Play review code' % (NAV_HOOK, SAVE_HOOK)),
    (0x17be448, lambda pc: [BL(pc, NAV_HOOK)], 'GamePad.UpdateGamepad: ProcessCursorTouches through nav_hook '
     '(the d-pad jumps the cursor to the next button in that direction)'),
    (0x17cd2c4, lambda pc: [BL(pc, SAVE_HOOK)], 'MainMenuController.Update: InitChooseSaveScreen through save_hook '
     '(no cloud-restore button on the save list)'),
    (0x17ce6f4, lambda pc: [BL(pc, SAVE_HOOK)], 'MainMenuController.OnContinue: InitChooseSaveScreen through save_hook'),
    (0x17d0c8c, lambda pc: [MOV_W1_0], 'InitialScreen.DisableContinueButton: cloudButton SetActive(false) '
     '(no cloud-restore button on the main menu)'),
    (0x17be3ec, lambda pc: [0xd503201f], 'GamePad.UpdateGamepad: the stick no longer slides the cursor '
     '(its Transform.set_localPosition skipped): nav_hook moves it from button to button'),
    (0x18542b8, lambda pc: [BL(pc, BACK_HOOK)], 'MainController.Update: the system Back check (Escape) through '
     'back_hook: the pad\'s back button (B) also counts while the menu cursor is shown'),
    (0x17cabb8, lambda pc: [MOV_W1_0], 'ExtrasDialog.UpdatePrivacyPolicyButton: privacyPolicyButton SetActive(false)'),
    (0x17be268, lambda pc: [0x52800028], 'GamePad.UpdateGamepad: the cursor a menu asks for '
     '(ShowCursorInGamePadMode) is shown at once, as if the pad had been used (no touchscreen here)'),
    (0x17cce00, lambda pc: [B(pc, 0x17cce38)], 'MainMenuController.OnCustomInput: the main menu makes its pad cursor '
     'as soon as a pad is connected, not on the first stick move (so it opens with a button selected)'),
    (0x17beac0, lambda pc: [0xf9402e68], 'GamePad.ProcessCursorTouches: menus click with menuBackButton (+0x58), the right-hand A on this console (the game reads Xbox positions; see back_hook for B)'),
    (0x17ccb8c, lambda pc: [0xd503201f], 'MainMenuController.OnSystemBackButtonPressed: Back on the main screen no longer quits the game (its Android "move to background" fails here and fell back to Application.Quit); quit with Select+Start'),
    (0x174c180, lambda pc: [B(pc, 0x174c2a8)], 'Controls.ProcessGamepad: menuBackButton (+0x58, the right-hand A here) '
     'no longer closes the pause menu: it is the menu click (see 0x17beac0); B closes it through back_hook'),
    # the FPS counter (the game's own debug FPSCounter) with its switch in Options > Graphics Settings
    (0x17dc4f8, lambda pc: [BL(pc, _SYMS['fps_create_hook'])], 'UIOverlay.Awake: CreateFPSCounter through '
     'fps_create_hook (the saved FPS counter choice into DebugSettings.fpsCounter first)'),
    (0x17a6f3c, lambda pc: [BL(pc, _SYMS['gfx_init_hook'])], 'OptionsTab.OnGraphicsSettings: GraphicsSettingsDialog.Init '
     'through gfx_init_hook (its "Resolution scaling" row becomes the FPS counter switch)'),
    (0x17561a8, lambda pc: [BL(pc, _SYMS['gfx_reset_hook'])], 'GraphicsSettingsDialog.OnResetButton: Init through gfx_reset_hook (the FPS counter off and 60 fps too, then as on opening)'),
    (0x17a50cc, lambda pc: [BL(pc, _SYMS['tab_state_hook'])], 'MenuController.UpdateTabButtons: MenuTabButton.SetState through tab_state_hook (the tab names bigger, brighter, outlined)'),
    # the frame rate (60, or 30) in place of Texture Quality
    (0x1853bf4, lambda pc: [B(pc, _SYMS['frame_rate_hook'])], 'MainController.SetDefaultTargetFrameRate: Application.targetFrameRate = 60 through frame_rate_hook (30 when chosen)'),
    (0x1755cfc, lambda pc: [B(pc, _SYMS['fr60_hook'])], 'GraphicsSettingsDialog.OnFullTextureQualitySelected: fr60_hook instead (the High box is 60 fps)'),
    (0x1755d60, lambda pc: [B(pc, _SYMS['fr30_hook'])], 'GraphicsSettingsDialog.OnHalfTextureQualitySelected: fr30_hook instead (the Medium box is 30 fps)'),
    (0x17559d4, lambda pc: [BL(pc, _SYMS['checks_hook'])], 'GraphicsSettingsDialog.Init: UpdateCheckmarks through checks_hook (the frame-rate boxes)'),
    (0x1755e20, lambda pc: [B(pc, _SYMS['checks_hook'])], 'OnBestQualitySelected: UpdateCheckmarks through checks_hook'),
    (0x1755e84, lambda pc: [B(pc, _SYMS['checks_hook'])], 'OnBestPerformanceSelected: UpdateCheckmarks through checks_hook'),
    (0x1755ee8, lambda pc: [B(pc, _SYMS['checks_hook'])], 'OnBestestPerformanceSelected: UpdateCheckmarks through checks_hook'),
    (0x1744190, lambda pc: [0x2f00e400], 'FPSCounter.CreateFPSCounter: the left edge of the counter anchored to the left of the screen (was right)'),
    (0x174419c, lambda pc: [0x2f00e402], 'FPSCounter.CreateFPSCounter: its right edge too: the counter sits top left, below the health bar'),
    (0x16a31f0, lambda pc: [BL(pc, _SYMS['music_level'])], 'AudioManager.GlobalMusicVolumeChanged: the music slider read through music_level (music -6 dB against the sound effects)'),
    (0x1744128, lambda pc: [0x52800601], 'FPSCounter.CreateFPSCounter: font size 48 (was 24; it shrinks to its box)'),
    (0x17441a8, lambda pc: [0x52800102, 0x12801523, 0x52801e04, 0x12800da5], 'FPSCounter.CreateFPSCounter: its box '
     'x 8..240, y -170..-110, below the pause menu tabs (was x -400..0 from the right, y -30..0)'),
    (0x1755bfc, lambda pc: [B(pc, _SYMS['gfx_changed_hook'])], 'GraphicsSettingsDialog.OnResolutionScaleChanged: '
     'gfx_changed_hook instead (the slider is the FPS counter switch, Off/On; the render scale stays 1)'),
]
EXPECT = {0x17be448: BL(0x17be448, 0x17be9ec), 0x17cd2c4: BL(0x17cd2c4, 0x17cdb1c),
          0x17ce6f4: BL(0x17ce6f4, 0x17cdb1c), 0x17d0c8c: 0x52800021,
          0x17be3ec: BL(0x17be3ec, 0x2fb6d94), 0x18542b8: BL(0x18542b8, 0x3005a40), 0x17cabb8: 0x52800021,
          0x17be268: 0x39452268, 0x17cce00: 0xf9401288, 0x17ccb8c: BL(0x17ccb8c, 0x2f68db4), 0x17beac0: 0xf9402a68,
          0x17dc4f8: BL(0x17dc4f8, 0x1743f18), 0x17a6f3c: BL(0x17a6f3c, 0x17558a0), 0x17561a8: BL(0x17561a8, 0x17558a0),
          0x1755bfc: 0xd100c3ff, 0x174c180: 0x34000949, 0x1744190: 0x1e2e1000, 0x174419c: 0x1e2e1002, 0x17441a8: 0x128031e2, 0x1744128: 0x52800301, 0x17a50cc: BL(0x17a50cc, 0x17a50ec), 0x1853bf4: B(0x1853bf4, 0x2f697dc), 0x1755cfc: 0xf81e0ffe, 0x1755d60: 0xf81e0ffe, 0x17559d4: BL(0x17559d4, 0x17559ec), 0x1755e20: B(0x1755e20, 0x17559ec), 0x1755e84: B(0x1755e84, 0x17559ec), 0x1755ee8: B(0x1755ee8, 0x17559ec), 0x16a31f0: 0xbd402500}

# ---- 8. Google Play in-app review ("rate this game"): never offered; its NativeRatingHelper code is reused by nav.c ----
RATING = [
    (0x1970048, lambda pc: [MOV_W0_0, RET], 'RatingHelper.NativeReviewFlowAvailable: false (no Play review flow)'),
    (0x1970050, lambda pc: [RET], 'RatingHelper.RequestNativeReviewFlow: nothing'),
]

PATCHES = GS + IAP + CONSENT + REWIRED + MENU + PERF + RATING + NAV


def main():
    src, dst = sys.argv[1], sys.argv[2]
    d = bytearray(open(src, 'rb').read())
    import pickle
    segs = pickle.load(open(os.path.join(os.path.dirname(src), 'rel.pkl'), 'rb'))['segs']

    def v2f(va):
        for sva, off, fs in segs:
            if sva <= va < sva + fs:
                return va - sva + off
        raise ValueError(hex(va))

    lines = [f'Grimvalor 1.2.13 libil2cpp.so patches (in md5 {hashlib.md5(open(src, "rb").read()).hexdigest()})', '']
    for addr, gen, why in PATCHES:
        words = gen(addr)
        fo = v2f(addr)
        if addr in EXPECT and struct.unpack_from('<I', d, fo)[0] != EXPECT[addr]:
            raise SystemExit(f'{addr:#x}: not the expected instruction, patch list out of step')
        old = d[fo:fo + 4 * len(words)].hex()
        for i, w in enumerate(words):
            struct.pack_into('<I', d, fo + 4 * i, w)
        lines.append(f'{addr:#x}: {old} -> {d[fo:fo + 4 * len(words)].hex()}  {why}')
    open(dst, 'wb').write(d)
    lines.insert(1, f'out md5 {hashlib.md5(d).hexdigest()}')
    open(os.path.join(os.path.dirname(dst) or '.', 'patches.txt'), 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
