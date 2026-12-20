# Grimvalor for the RG353V (PortMaster port)

**Grimvalor** (Direlight), the dark action platformer, on the **Anbernic RG353V** and other 64-bit ARM Linux
handhelds, as a **PortMaster port**. It runs the game's own Android version natively, with no Android system,
through [portmaster-unity](https://github.com/wild1walker/portmaster-unity)'s `ua_host`, with the handheld's
buttons and without Google's services.

![Grimvalor on the RG353V](images/preview.png)

**No game files are or will be included.** You need your own copy of **Grimvalor 1.2.13 for Android** from Google
Play. Copy a complete ARM64 APK or a bundle to `ports/grimvalor/`. If no files are present, the installer
offers phone transfer over Wi-Fi or USB. No character or phone launch is required to install.
The Play version includes Act I and uses a one-time purchase for the full game.

## What's new in v1.0.2 (2026-12-20)

The RG353V launcher now limits the GPU to 600 MHz during standard 512x384 play and restores the previous
limit on exit. In a short test on one RG353V, the chip ran about 2°C cooler over the same stretch of the
opening level. Movement averaged close to 60 FPS in both runs. Heavy combat effects still dipped to about 52 FPS.

**Already playing?** Close the game and copy only `Grimvalor.sh` from the
[release ZIP](https://github.com/retrogameworld/GrimvalorRG353V-Port/releases/download/v1.0.2/GrimvalorRG353V-Port-v1.0.2.zip)
into your ports folder. This preserves your settings and saves. You can skip APK setup and phone transfer.

## What's new in v1.0.1 (2026-12-19)
- Copy a complete Grimvalor 1.2.13 ARM64 APK to `ports/grimvalor/` for setup without a phone. The installer checks the Unity assets and native libraries against the Play build.
- Split APKs and bundles still work. Use one source at a time.
- Wi-Fi and USB transfer read existing data without opening the game on the phone. Access to the full game still requires your existing purchase record.

## What's new in v1.0.0 (2026-12-10)
- First release, tested on the RG353V (ArkOS 2.0, PortMaster 2026.11).

## What the port changes

| | The Android game | This port |
|---|---|---|
| Google | Play Games sign-in, cloud saves, ad consent form, store, rating prompts | none of them: the game starts straight away |
| Full game | bought in the app, checked with Google Play | your phone's save says whether you bought it (see below); without it, the game's own trial (Act I) |
| Menus | touch, or a pad cursor like a mouse | console-style: the d-pad moves between buttons and sliders, **A** chooses, **B** goes back, **L1 / R1** switch the pause menu's tabs; the pause menu's tab names bigger |
| Options > Graphics Settings | resolution, texture and shader quality | an **FPS counter** (top left) and the **frame rate: 60 or 30** |
| Picture | phone resolution, real-time shadows | 512x384 scaled to 640x480 by default, no real-time shadows |
| Sound | | music a little lower against the sound effects; a tap sound when moving through menus |

The game itself is unchanged: its levels, saves and music. Every change to its code is listed in
`grimvalor/install/grimvalor-patches.txt`.

## The full game and your save
Grimvalor on Google Play is free to try (Act I); the full game is a one-time purchase in the app. The game keeps
the result in its own save on your phone (Google Play confirmed the purchase: "full game unlocked"). The port never
unlocks anything itself: it copies your save from your phone, and the game plays as that save says, as it does on
a phone without internet. Without a save (or if you haven't bought it) you play the trial.

The installer cannot check a Google account. It reads the existing purchase record if one is available.
If you install from just an APK, the title screen shows **Unlock Full Game**. This is expected for Act I.
For full access, import your existing purchase record during setup by using phone transfer or copying your own
db folder alongside your APK. The port cannot process purchases.

## Requirements
- Grimvalor 1.2.13 from Google Play, ARM64, version code 76. Use the matching unmodified game code.
- A 64-bit ARM handheld with PortMaster and Python 3. Allow 2.5 GB free before copying a bundle.
- Phone transfer is optional.

| | |
|---|---|
| **Tested** | Anbernic **RG353V**: ArkOS 2.0, PortMaster 2026.11, with a Samsung Galaxy phone (Android 17) |
| **Should work** | other RK3566 devices (RG353P/M/VS, RG503) and 64-bit ARM PortMaster systems; the buttons assume the device's own pad has Nintendo-style letters (A right, B bottom) |

## Installing
1. **Download** `GrimvalorRG353V-Port-<version>.zip` from [Releases](../../releases).
2. **Unzip it into your ports folder** (on ArkOS `roms/ports/` or `roms2/ports/`): you get `Grimvalor.sh`, the
   `grimvalor` folder, and `images/Grimvalor.png` for the Ports menu.
3. **Local install** - Copy your complete APK or bundle to `ports/grimvalor/` and start Grimvalor.
   Setup uses it directly. See below for split files.

### Optional phone transfer

Leave out the local files to use this option.

1. **On your phone** - Settings > Developer options > **Wireless debugging**: on. (No Developer options? Settings >
   About phone > Software information: tap "Build number" 7 times.)
2. **Start Grimvalor** from Ports. The first start shows the setup screen:
   - choose **Wi-Fi**, enter the phone's **IP address & Port** shown on its Wireless debugging screen (the
     handheld fills in the first part of the address; usually only the last number changes);
   - the first time, the phone isn't paired yet: on the phone tap **Pair device with pairing code** and enter the
     port and the 6-digit code it shows;
   - the port copies the game (about 700 MB: a minute or two) and any existing save, tells you whether the full game is
     unlocked, and sets the game up (about a minute). Then the game starts.

   Buttons on the setup screen: d-pad Left / Right picks a number, Up / Down changes it (L1 / R1 by 10), A confirms,
   B goes back.

**USB instead of Wi-Fi:** choose **USB cable**, turn on **USB debugging** on the phone, connect the phone to the
handheld's USB-C port and allow the debugging prompt on the phone. The handheld has to be the USB host, which not
every cable allows: Wi-Fi is the easier way.

**Copying the files yourself:** you can also put your APK files into `ports/grimvalor/` (the folder the APK has
on your phone: `base.apk`, `split_UnityDataAssetPack.apk` and `split_config.arm64_v8a.apk`, loose or in a folder, or
an `.xapk` / `.apks`), optionally with your save's `db` folder (`Android/data/com.direlight.grimvalor/files/db` on the phone),
before the first start: the setup then uses them.

If something is wrong (another version, no connection) the screen says so; `ports/grimvalor/install.log` has the
details. Your saves are kept in `grimvalor/game/data/`; setting the game up again keeps them.

## Playing
| | |
|---|---|
| Menus | d-pad, **A** choose, **B** back, **L1 / R1** pause-menu tabs; sliders: Left / Right |
| In play | the game's own pad controls (Options > Modify Controls shows and changes them) |
| Pause | **Start** |
| Quit | **Select + Start** |

**Options > Graphics Settings** lets you show the FPS counter and choose a target of 60 FPS (default) or 30 FPS.

**Display and heat** - The default mode scales 512x384 to 640x480 and keeps the CPU limit at 1608 MHz.
The launcher applies the 600 MHz GPU limit only when the current limit is 800 MHz and the driver lists
600 MHz as an available speed. To change the defaults, add or uncomment a line in `ports/grimvalor/port.env`
and restart the game.

- `GRIMVALOR_GPU_LIMIT=0` keeps the original GPU limit at the default resolution.
- `GRIMVALOR_FULL_RES=1` draws at 640x480 for a sharper picture and skips the GPU limit. Frame rates may drop in fights.

## How it works
The game is Unity 6000.3 (IL2CPP) for Android. The port runs its own player (`libunity.so`, `libil2cpp.so`) with
portmaster-unity's `ua_host`, which stands in for Android. Setup uses local files when available. For phone transfers it copies your APKs with `adb`
(Android's own tool, built for 64-bit ARM Linux from the open-source
[android-tools](https://github.com/nmeum/android-tools) 37.0.1: `tools/adb/`). The installer extracts the required assets and native libraries, then applies the port changes to `libil2cpp.so`
using a list of instruction changes and code from the port
(`tools/nav/nav.c`: the console-style menus, the FPS counter and frame-rate options, the tab names), applied after
checking the game's files. The patch holds only the port's own bytes, nothing of the game's. `tools/` has everything
used to make it.

## Credits
- **Grimvalor** by Direlight: the game.
- **portmaster-unity** (`ua_host`) by wild1walker (MIT).
- **adb** from the Android Open Source Project, packaged by android-tools (Apache 2.0, with BoringSSL, libusb
  (LGPL 2.1), fmt, protobuf, zstd, lz4, brotli, xxhash and zlib: `grimvalor/licenses/`).
- The port: **retrogameworld** (Reddit u/evillurkz).

The port's own files (scripts, patch, tools) are MIT (`LICENSE`). The game is Direlight's; this port contains none
of it.
