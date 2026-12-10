#!/bin/bash
# build.sh: nav.c -> nav.bin, linked at its place in Grimvalor 1.2.13's libil2cpp.so: the unused NativeGameServices,
# NativeGamesSignIn code and GamesSignInListener (from 0x1975520, 32-byte aligned, and the unused Play review code (NativeRatingHelper, ReviewFlowListener), up to 0x19766ac). Needs the aarch64 cross
# toolchain (the laptop's WSL /opt/x-tools). Prints the size and the entry addresses.
set -e
cd "$(dirname "$0")"
TC=/opt/x-tools/aarch64-unknown-linux-gnu/bin/aarch64-unknown-linux-gnu
BASE=0x1974d00; LIMIT=0x19766ac
# .nav2 (functions marked SEC2 in nav.c): the unused NativeCloudSync and CloudSyncListener code
BASE2=0x1973670; LIMIT2=0x1974a3c
cat > nav.ld <<EOF
SECTIONS {
  .nav2 $BASE2 : { *(.nav2) }
  .text $BASE : { *(.text.entry) *(.text .text.*) *(.rodata .rodata.*) }
  /DISCARD/ : { *(.comment) *(.note*) *(.eh_frame*) *(.data*) *(.bss*) *(.got*) }
}
EOF
$TC-gcc -Os ${NAV_CFLAGS:-} -ffreestanding -fno-builtin -fno-stack-protector -fno-pic -fno-pie -fno-asynchronous-unwind-tables \
  -mcmodel=small -fno-jump-tables -c nav.c -o nav.o
$TC-ld -static -no-pie -T nav.ld -o nav.elf nav.o \
  --defsym=il2cpp_domain_get=0x15a8d04 --defsym=il2cpp_domain_get_assemblies=0x15a8d10 \
  --defsym=il2cpp_assembly_get_image=0x15a8808 --defsym=il2cpp_class_from_name=0x15a8840 \
  --defsym=il2cpp_class_get_type=0x15a88e8 --defsym=il2cpp_type_get_object=0x15a91b4 \
  --defsym=Object_FindObjectsOfType=0x2faff28 --defsym=Component_get_transform=0x2fa6680 \
  --defsym=Component_get_gameObject=0x2fa6750 --defsym=GameObject_get_activeInHierarchy=0x2faa174 \
  --defsym=Transform_get_position=0x2fb6b14 --defsym=Transform_set_position=0x2fb6bec \
  --defsym=UIButton_get_isEnabled=0x188ef18 --defsym=GamePad_ProcessCursorTouches=0x17be9ec \
  --defsym=GameObject_SetActive=0x2fa9ffc --defsym=MainMenuController_InitChooseSaveScreen=0x17cdb1c \
  --defsym=NGUIMath_CalculateAbsoluteWidgetBounds=0x18ba3ac --defsym=il2cpp_string_new=0x15a9144 \
  --defsym=Debug_Log=0x2f75ccc --defsym=ButtonHoverEffect_OnHoverChanged=0x17decfc \
  --defsym=UIButton_SetState=0x1890214 --defsym=Transform_get_localScale=0x2fb7a40 \
  --defsym=Transform_set_localScale=0x2fb7b18 --defsym=Input_GetKeyDown=0x3005a40 --defsym=Input_GetKey=0x30059c8 --defsym=Input_GetKeyUp=0x3005a04 \
  --defsym=GamePad_get_Instance=0x17bd91c --defsym=GamePad_get_isCursorActive=0x17bd7dc --defsym=Time_get_frameCount=0x2fb3b48 \
  --defsym=Component_GetComponentsInChildren=0x2fa6c20 --defsym=UIWidget_get_color=0x18dcf9c --defsym=UIWidget_set_color=0x18dcfa8 \
  --defsym=Component_GetComponent=0x2fa6820 --defsym=Collider_get_bounds=0x30192d8 --defsym=Collider_get_enabled=0x3018f18 \
  --defsym=Camera_WorldToScreenPoint=0x2f71684 --defsym=UICamera_Raycast=0x18f593c --defsym=MenuTabButton_OnPress=0x17a56a4 \
  --defsym=UICamera_get_hoveredObject=0x18f1b9c --defsym=GameObject_GetComponent=0x2fa6840 --defsym=Transform_get_root=0x2fba374 \
  --defsym=PlayerPrefs_GetInt=0x2fa1408 --defsym=PlayerPrefs_SetInt=0x2fa13b0 --defsym=PlayerPrefs_Save=0x2fa1edc \
  --defsym=FPSCounter_CreateFPSCounter=0x1743f18 --defsym=GraphicsSettingsDialog_Init=0x17558a0 \
  --defsym=UIProgressBar_get_value=0x18a6cf0 --defsym=UIProgressBar_set_value=0x18a6d98 \
  --defsym=UILabel_set_text=0x19045b0 --defsym=UILabel_get_text=0x19078f0 \
  --defsym=Component_GetComponentsInChildrenAll=0x2fa6b5c --defsym=Behaviour_set_enabled=0x2fa5e74 --defsym=Transform_get_parent=0x2fb6a3c --defsym=Object_get_name=0x2faf21c --defsym=GameObject_get_transform=0x2fa9db4 --defsym=Transform_IsChildOf=0x2fbadb0 --defsym=Application_set_targetFrameRate=0x2f697dc --defsym=MenuTabButton_SetState=0x17a50ec --defsym=UILabel_set_effectStyle=0x1908ea4 --defsym=UILabel_set_effectColor=0x1908ed8 --defsym=UILabel_set_overflowMethod=0x1907f24 --defsym=UILabel_set_fontSize=0x1907a08 --defsym=UILabel_get_fontSize=0x1907a00 --defsym=GraphicsSettingsDialog_UpdateCheckmarks=0x17559ec --defsym=EffectTemplates_get_Instance=0x19987d0 --defsym=SoundEffect_PlayOneShot=0x199c86c
$TC-objcopy -O binary -j .text nav.elf nav.bin
$TC-objcopy -O binary -j .nav2 nav.elf nav2.bin
$TC-objdump -d nav.elf > nav.dis
$TC-nm nav.elf | grep -E ' T (nav_hook|save_hook|back_hook|fps_create_hook|gfx_init_hook|gfx_changed_hook|music_level|fr60_hook|fr30_hook|checks_hook|frame_rate_hook|gfx_reset_hook|tab_state_hook)$' > nav.syms
SIZE=$(stat -c %s nav.bin)
echo "nav.bin $SIZE bytes at $BASE (room $((LIMIT - BASE)))"
cat nav.syms
[ $SIZE -le $((LIMIT - BASE)) ] || { echo "TOO BIG"; exit 1; }
SIZE2=$(stat -c %s nav2.bin)
echo "nav2.bin $SIZE2 bytes at $BASE2 (room $((LIMIT2 - BASE2)))"
[ $SIZE2 -le $((LIMIT2 - BASE2)) ] || { echo "NAV2 TOO BIG"; exit 1; }
