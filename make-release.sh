#!/bin/bash
# Packs the zip players download: dist/GrimvalorRG353V-Port-<version>.zip, unzipped straight into a ports folder:
#   Grimvalor.sh, grimvalor/ (ua_host64, pmhwdec64, the installer and patch, licences, readme, VERSION,
#   gameinfo.xml), images/Grimvalor.png (the Ports menu picture).
# The version is port/grimvalor/VERSION; CHANGELOG.md needs a section for it.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
VERSION=$(tr -d '\r\n' < "$HERE/port/grimvalor/VERSION")
grep -q "^## $VERSION " "$HERE/CHANGELOG.md" || { echo "CHANGELOG.md has no $VERSION section"; exit 1; }
mkdir -p "$HERE/dist"
ZIP="$HERE/dist/GrimvalorRG353V-Port-$VERSION.zip"
rm -f "$ZIP"
PY=""; for p in python3 python; do "$p" -c "import zipfile" >/dev/null 2>&1 && { PY=$p; break; }; done; [ -n "$PY" ] || { echo "no working python"; exit 1; }
(cd "$HERE/port" && "$PY" - "$ZIP" <<'PY'
import os, sys, zipfile, stat
out = sys.argv[1]
EXEC = {"ua_host64", "pmhwdec-cedard", "pmhwdec-test", "install.py", "fetch.py", "adb"}
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for root, dirs, files in os.walk("."):
        dirs.sort()
        for name in sorted(files):
            path = os.path.join(root, name)[2:].replace(os.sep, "/")
            data = open(path, "rb").read()
            if name.endswith((".sh", ".py", ".txt", ".xml", ".json")) or name == "VERSION":
                data = data.replace(b"\r\n", b"\n")
            info = zipfile.ZipInfo(path, (2026, 12, 10, 0, 0, 0))
            mode = 0o755 if name.endswith(".sh") or name in EXEC else 0o644
            info.create_system = 3  # Unix: unzip applies the permissions
            info.external_attr = (stat.S_IFREG | mode) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)
PY
)
echo "$ZIP ($(du -h "$ZIP" | cut -f1))"
