# Changelog

## v1.0.2 (2026-12-20)
- Limit the GPU to 600 MHz during standard 512x384 play on the RG353V to reduce heat. The launcher restores the previous limit on exit.
- Keep the original GPU settings in full-resolution mode or when `GRIMVALOR_GPU_LIMIT=0` is set in `grimvalor/port.env`.
- Existing installations only need the new `Grimvalor.sh`. APK verification, purchase checks and saves are unchanged.

## v1.0.1 (2026-12-19)
- Install from a complete Grimvalor 1.2.13 ARM64 APK, split APKs or an APK bundle. Copy one source into `ports/grimvalor/` and start the port.
- Local setup skips phone transfer and checks the standalone APK's game assets and native libraries against the Play build.
- Wi-Fi and USB transfer read existing data without starting the game on the phone.
- Act I works without a save. Full access still requires an existing purchase record. No game files or saves are included.
- Existing installations skip setup. Back up `grimvalor/game/data/` and any custom `port.env` before updating.

## v1.0.0 (2026-12-10)
- First release: Grimvalor 1.2.13 for Android on the RG353V (ArkOS 2.0, PortMaster 2026.11).
- The first start copies the game and its save from the player's phone (Wi-Fi or USB, adb built for the handheld)
  and sets it up; or from APK files copied in by hand.
- No Google services; the full game as the player's own save records it (else the trial).
- Console-style menus (d-pad, A, B, L1/R1 tabs, sliders), bigger tab names, FPS counter and 30/60 frame rate in
  Graphics Settings, 80 % picture with a faster CPU for big fights (full size in port.env).
