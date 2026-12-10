# Tools: how the port's patch is made

Everything here works on files you extract from your own copy of the game; nothing of the game is in this
repository.

| | |
|---|---|
| `gvpatch.py` | the patch list: every instruction change to `libil2cpp.so` (1.2.13, arm64), each with its reason, and `nav.c`'s code put over unused Google Play code. `python gvpatch.py libil2cpp.so out/libil2cpp.so` writes the patched library and prints the list (`grimvalor-patches.txt`). Each change is checked against the original instruction first |
| `nav/nav.c`, `nav/build.sh` | the port's own code: the console-style menu navigation, the FPS counter and frame-rate options, the tab names, the music level. Freestanding C, linked at fixed addresses inside `libil2cpp.so` (no relocations: no tables of pointers) with an aarch64 cross compiler; `build.sh` prints the size and the entry points (`nav.syms`) |
| `gen_patch.py` | the installer's patch file (`grimvalor-patch.json`): the bytes that differ between the original and the patched library (only the port's own), the md5s, and the version checks (sizes and CRC32s of the APKs' entries) |
| `gvfind.py`, `gvcode.py`, `elfrel.py`, `fielduse.py` | reading the game's IL2CPP metadata (v39) and code: classes, methods and their addresses, fields, callers, disassembly (capstone) |
| `adb/build-adb.sh` | the port's `adb`: android-tools 37.0.1 cross-built as one static 64-bit ARM program |

`gvpatch.py` and `gvfind.py` expect `libil2cpp.so` and `global-metadata.dat` (from `split_config.arm64_v8a.apk` and
`base.apk`) in the working folder.
