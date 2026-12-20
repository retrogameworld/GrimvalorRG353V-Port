#!/bin/bash
# Grimvalor for the Anbernic RG353V (ArkOS) and other arm64 PortMaster devices.
# The game is the player's own Android copy (Grimvalor 1.2.13 from Google Play): put its APK files (base.apk,
# split_UnityDataAssetPack.apk, split_config.arm64_v8a.apk; loose, in a folder, or an .xapk / .apks) in
# ports/grimvalor/ and start the port; the first start builds game/ from them (install/install.py) and applies the
# port's changes. It runs on portmaster-unity's ua_host64 (MIT, licenses/).
# The port's changes (game/lib/grimvalor-patches.txt lists every one): no Google services (Play Games sign-in,
# cloud saves, ad consent, store, rating prompt; the full game as bought), pads through Unity's input, console-style
# menus (d-pad, A, B, L1/R1 tabs, sliders), an FPS counter and a 30/60 frame rate in Options > Graphics Settings,
# no real-time shadows, music a little lower against the sound effects.

XDG_DATA_HOME=${XDG_DATA_HOME:-$HOME/.local/share}
if [ -d "/opt/system/Tools/PortMaster/" ]; then
  controlfolder="/opt/system/Tools/PortMaster"
elif [ -d "/opt/tools/PortMaster/" ]; then
  controlfolder="/opt/tools/PortMaster"
elif [ -d "$XDG_DATA_HOME/PortMaster/" ]; then
  controlfolder="$XDG_DATA_HOME/PortMaster"
else
  controlfolder="/roms/ports/PortMaster"
fi
source $controlfolder/control.txt
[ -f "${controlfolder}/mod_${CFW_NAME}.txt" ] && source "${controlfolder}/mod_${CFW_NAME}.txt"
get_controls

GAMEDIR="/$directory/ports/grimvalor"
cd "$GAMEDIR" || exit 1

# First start: the game set up from the player's own copy (install/install.py builds game/ from their APKs)
if [ ! -f "$GAMEDIR/game/.installed" ]; then
  printf "\033c" > $CUR_TTY
  printf "\033[0;37mGrimvalor: first start\n\n" > $CUR_TTY
  python3 "$GAMEDIR/install/install.py" "$GAMEDIR" --first-start "$CUR_TTY" 2>&1 | tee -a "$GAMEDIR/install.log" > "$CUR_TTY"
  if [ "${PIPESTATUS[0]}" = 2 ]; then
    printf "\033c" > "$CUR_TTY"
    exit 1
  fi
  if [ ! -f "$GAMEDIR/game/.installed" ]; then
    printf "\n\nSee ports/grimvalor/install.log. Closing in 20 s.\033[0m" > $CUR_TTY
    sleep 20
    printf "\033c" > $CUR_TTY
    exit 1
  fi
  sleep 3
fi

# "Loading..." in the middle while the game starts (as in NoX Core and Sword of Xolan), cursor blink off meanwhile
printf "\033c" > $CUR_TTY
CURSOR_BLINK=$(cat /sys/class/graphics/fbcon/cursor_blink 2>/dev/null)
echo 0 | $ESUDO tee /sys/class/graphics/fbcon/cursor_blink > /dev/null 2>&1
printf "\033[?25l" > $CUR_TTY
ROWS=30; COLS=80
read -r ROWS COLS < <(stty -F $CUR_TTY size 2>/dev/null) || true
[ "${ROWS:-0}" -gt 0 ] 2>/dev/null || ROWS=30; [ "${COLS:-0}" -gt 0 ] 2>/dev/null || COLS=80
printf "\033[2J\033[%d;%dH\033[0;37mLoading...\033[0m" $((ROWS / 2)) $(((COLS - 10) / 2 + 1)) > $CUR_TTY

export SDL_GAMECONTROLLERCONFIG="${SDL_GAMECONTROLLERCONFIG:-$sdl_controllerconfig}"
# the game reads the pad by position (Xbox layout); ArkOS names the built-in buttons by their printed letters
# (Nintendo: A right, B bottom), so A/B and X/Y swap for it
SDL_GAMECONTROLLERCONFIG=$(printf '%s\n' "$SDL_GAMECONTROLLERCONFIG" | sed 's/,a:/,@:/; s/,b:/,a:/; s/,@:/,b:/; s/,x:/,@:/; s/,y:/,x:/; s/,@:/,y:/')
export UA_PAD_NAME="${UA_PAD_NAME:-Xbox Wireless Controller}"   # a pad Rewired knows (by position)
export UA_SDK_INT=26   # Android 8.0: Unity 6000.3's audio then takes OpenSL ES (AAudio is not in the host)
export UA_FPS=10       # a frame-rate line every 10 s in log.txt
export UA_DPAD_STICK=${UA_DPAD_STICK:-0}   # the d-pad stays a d-pad (the game moves and navigates with it itself)
export UA_AUDIO_RATE=${UA_AUDIO_RATE:-44100}   # the game mixes at the output's own rate (no resampling)
# Draw at 512x384 and scale to the panel using the present thread.
# Set GRIMVALOR_FULL_RES=1 in port.env to render at full resolution.
[ -f port.env ] && source port.env
if [ "${GRIMVALOR_FULL_RES:-0}" = 1 ]; then
  CPUMAX=${GRIMVALOR_CPUMAX:-1416000}
else
  export UA_RENDER_SCALE=${UA_RENDER_SCALE:-0.8}
  export UA_PRESENT_THREAD=${UA_PRESENT_THREAD:-1}
  CPUMAX=${GRIMVALOR_CPUMAX:-1608000}
fi
chmod +x ua_host64

# Use the performance governors and cap CPU speed. The GPU limit below applies only
# to the standard scaled mode. Restore the system settings after play.
GOV=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor 2>/dev/null)
# restored at exit: the hardware maximum (heat throttling lowers what scaling_max_freq reads, so a saved value
# could leave the CPU capped after a hot session)
OLDMAX=$(cat /sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_max_freq 2>/dev/null)
GPUGOV=/sys/devices/platform/fde60000.gpu/devfreq/fde60000.gpu/governor
DMCGOV=/sys/devices/platform/dmc/devfreq/dmc/governor
OLDGPU=$(cat $GPUGOV 2>/dev/null); OLDDMC=$(cat $DMCGOV 2>/dev/null)
echo performance | $ESUDO tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor > /dev/null 2>&1
echo $CPUMAX | $ESUDO tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_max_freq > /dev/null 2>&1
echo performance | $ESUDO tee $GPUGOV $DMCGOV > /dev/null 2>&1

$GPTOKEYB2 "ua_host64" &   # Select+Start quits; the game reads the pad itself
pm_platform_helper "$GAMEDIR/ua_host64"
# the log goes to memory while it runs, copied over after
# The RG353V has spare GPU capacity here. Limit heat while the CPU handles combat.
# Set GRIMVALOR_GPU_LIMIT=0 in port.env to use the original GPU settings.
# Run in a subshell to leave PortMaster's EXIT trap intact.
(
  gv_gpu_dir=${GPUGOV%/governor}
  gv_restore_gpu() {
    printf '%s\n' "$gv_old_max" | $ESUDO tee "$gv_gpu_dir/max_freq" >/dev/null
  }
  if [ "${GRIMVALOR_GPU_LIMIT:-1}" = 1 ] && [ "${GRIMVALOR_FULL_RES:-0}" != 1 ] &&
     [ "$UA_RENDER_SCALE" = 0.8 ] && [ "$CPUMAX" = 1608000 ] &&
     [ -n "$OLDGPU" ] && [ -r "$gv_gpu_dir/max_freq" ] &&
     read -r gv_old_max < "$gv_gpu_dir/max_freq" && [ "$gv_old_max" = 800000000 ] &&
     grep -qw 600000000 "$gv_gpu_dir/available_frequencies" 2>/dev/null; then
    trap gv_restore_gpu EXIT
    trap 'exit 130' HUP INT TERM
    printf '%s\n' 600000000 | $ESUDO tee "$gv_gpu_dir/max_freq" >/dev/null
  fi
  ./ua_host64 "$GAMEDIR/game"
) > /tmp/grimvalor-log.txt 2>&1
cp /tmp/grimvalor-log.txt "$GAMEDIR/log.txt" 2>/dev/null
mkdir -p "$GAMEDIR/logs" && cp /tmp/grimvalor-log.txt "$GAMEDIR/logs/log-$(date +%Y%m%d-%H%M%S).txt" 2>/dev/null
ls -1t "$GAMEDIR"/logs/log-*.txt 2>/dev/null | tail -n +11 | xargs -r rm -f
pm_finish

[ -n "$GOV" ] && echo "$GOV" | $ESUDO tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor > /dev/null 2>&1
[ -n "$OLDMAX" ] && echo "$OLDMAX" | $ESUDO tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_max_freq > /dev/null 2>&1
[ -n "$OLDGPU" ] && echo "$OLDGPU" | $ESUDO tee $GPUGOV > /dev/null 2>&1
[ -n "$OLDDMC" ] && echo "$OLDDMC" | $ESUDO tee $DMCGOV > /dev/null 2>&1
[ -n "$CURSOR_BLINK" ] && echo "$CURSOR_BLINK" | $ESUDO tee /sys/class/graphics/fbcon/cursor_blink > /dev/null 2>&1
printf "\033c" > $CUR_TTY
