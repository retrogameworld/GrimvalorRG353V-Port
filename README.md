# Grimvalor for the RG353V (PortMaster port)

**Grimvalor** (Direlight), the dark action platformer, on the **Anbernic RG353V** and other 64-bit ARM Linux
handhelds, as a **PortMaster port**. It runs the game's own Android version natively, with no Android system,
through [portmaster-unity](https://github.com/wild1walker/portmaster-unity)'s `ua_host`, with the handheld's
buttons and without Google's services.

![Grimvalor on the RG353V](images/preview.png)

**No game files are or will be included.** You need your own copy of **Grimvalor 1.2.13 for Android** from Google
Play. On the first start the port copies it from your phone over Wi-Fi (or USB), checks that it's the right version,
and sets the game up. Please support the developer: the full game is a one-time purchase in the Play version.

## What's new in v1.0.0 (2026-12-10)
- First release, tested on the RG353V (ArkOS 2.0, PortMaster 2026.11).

## What the port changes

| | The Android game | This port |
|---|---|---|
| Google | Play Games sign-in, cloud saves, ad consent form, store, rating prompts | none of them: the game starts straight away |
| Full game | bought in the app, checked with Google Play | your phone's save says whether you bought it (see below); without it, the game's own trial (Act I) |
| Menus | touch, or a pad cursor like a mouse | console-style: the d-pad moves between buttons and sliders, **A** chooses, **B** goes back, **L1 / R1** switch the pause menu's tabs; the pause menu's tab names bigger |
| Options > Graphics Settings | resolution, texture and shader quality | an **FPS counter** (top left) and the **frame rate: 60 or 30** |
| Picture | phone resolution, real-time shadows | the handheld's 640x480, drawn at 80 % and scaled up (it keeps big fights near 60 fps within the handheld's heat budget), no real-time shadows |
| Sound | | music a little lower against the sound effects; a tap sound when moving through menus |

The game itself is unchanged: its levels, saves and music. Every change to its code is listed in
`grimvalor/install/grimvalor-patches.txt`.

## The full game and your save
Grimvalor on Google Play is free to try (Act I); the full game is a one-time purchase in the app. The game keeps
the result in its own save on your phone (Google Play confirmed the purchase: "full game unlocked"). The port never
unlocks anything itself: it copies your save from your phone, and the game plays as that save says, as it does on
a phone without internet. Without a save (or if you haven't bought it) you play the trial.

So on your phone: **install Grimvalor, buy the full game if you want it, and open the game once with internet until
the main menu.** You don't need to play: the save is written on that first start. If you played on the phone, your
characters and progress come along too.

## Requirements
- **Grimvalor 1.2.13 for Android from Google Play** (package `com.direlight.grimvalor`, version code 76) on your
  phone. Another version is refused with a message: the port's changes are made for this one.
- **The phone and the handheld on the same Wi-Fi**, or a USB cable (see below).
- **A 64-bit ARM handheld with PortMaster**, Python 3 (ArkOS has it), and about 1.5 GB free for the setup
  (700 MB stay).

| | |
|---|---|
| **Tested** | Anbernic **RG353V**: ArkOS 2.0, PortMaster 2026.11, with a Samsung Galaxy phone (Android 17) |
| **Should work** | other RK3566 devices (RG353P/M/VS, RG503) and 64-bit ARM PortMaster systems; the buttons assume the device's own pad has Nintendo-style letters (A right, B bottom) |

## Installing
1. **Download** `GrimvalorRG353V-Port-<version>.zip` from [Releases](../../releases).
2. **Unzip it into your ports folder** (on ArkOS `roms/ports/` or `roms2/ports/`): you get `Grimvalor.sh`, the
   `grimvalor` folder, and `images/Grimvalor.png` for the Ports menu.
3. **On your phone:** Settings > Developer options > **Wireless debugging**: on. (No Developer options? Settings >
   About phone > Software information: tap "Build number" 7 times.)
4. **Start Grimvalor** from Ports. The first start shows the setup screen:
   - choose **Wi-Fi**, enter the phone's **IP address & Port** shown on its Wireless debugging screen (the
     handheld fills in the first part of the address; usually only the last number changes);
   - the first time, the phone isn't paired yet: on the phone tap **Pair device with pairing code** and enter the
     port and the 6-digit code it shows;
   - the port copies the game (about 700 MB: a minute or two) and your save, tells you whether the full game is
     unlocked, and sets the game up (about a minute). Then the game starts.

   Buttons on the setup screen: d-pad Left / Right picks a number, Up / Down changes it (L1 / R1 by 10), A confirms,
   B goes back.

**USB instead of Wi-Fi:** choose **USB cable**, turn on **USB debugging** on the phone, connect the phone to the
handheld's USB-C port and allow the debugging prompt on the phone. The handheld has to be the USB host, which not
every cable allows: Wi-Fi is the easier way.

**Copying the files yourself:** you can also put your APK files into `ports/grimvalor/` (the folder the APK has
on your phone: `base.apk`, `split_UnityDataAssetPack.apk` and `split_config.arm64_v8a.apk`, loose or in a folder, or
an `.xapk` / `.apks`), with your save's `db` folder (`Android/data/com.direlight.grimvalor/files/db` on the phone),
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

**Options > Graphics Settings:** the FPS counter (top left) and the frame rate. 60 is the default; 30 is steady in
the biggest fights and runs cooler.

**The sharper picture:** the port draws the game at 80 % (512x384) and the handheld's GPU scales it up: the GPU's
lower heat lets the CPU run faster, which big fights need (about 50 fps at the full size, close to 60 at 80 %). For
the full size, remove the `#` before `GRIMVALOR_FULL_RES=1` in `ports/grimvalor/port.env`.

## How it works
The game is Unity 6000.3 (IL2CPP) for Android. The port runs its own player (`libunity.so`, `libil2cpp.so`) with
portmaster-unity's `ua_host`, which stands in for Android. The setup copies your APKs from the phone with `adb`
(Android's own tool, built for 64-bit ARM Linux from the open-source
[android-tools](https://github.com/nmeum/android-tools) 37.0.1: `tools/adb/`), merges the game's data pack into its
APK unchanged, and patches `libil2cpp.so`: a list of instruction changes plus a little code of the port's own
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
