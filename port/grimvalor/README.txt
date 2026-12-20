Grimvalor for RG353V - v1.0.2

Updating an existing port
Close the game and replace only Grimvalor.sh in your ports folder.
Keep your settings and saves. You can skip setup.

RG353V performance
The default 512x384 mode now limits the GPU to 600 MHz to reduce heat.
The launcher restores the previous limit on exit. Combat effects can
still cause dips below 60 FPS. To keep the original GPU settings,
set GRIMVALOR_GPU_LIMIT=0 in ports/grimvalor/port.env.

First installation
Extract the installer ZIP into the ArkOS ports folder. Use one source.

Local installation
Copy one complete Grimvalor 1.2.13 ARM64 APK to ports/grimvalor/.
A base APK from a split install also needs split_UnityDataAssetPack.apk
and split_config.arm64_v8a.apk. A bundle with all three also works.
Start Grimvalor from Ports. No phone, character or sign-in is needed.

Phone transfer
Leave out the APK files and start Grimvalor from Ports. Choose Wi-Fi
or USB and authorize debugging on your phone. Setup reads the APKs
and existing data without opening Grimvalor on the phone.

Purchases and progress
Act I is available without a purchase record. For full access the
existing data must record a purchase. To import your own data manually,
place your db folder beside the APK before the first start. Preserve
game/data when updating. An existing handheld save takes priority.

Use the matching Play release. Modified game code is unsupported.
First-start errors are in install.log. Select + Start quits.
