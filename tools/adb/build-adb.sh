#!/bin/bash
# build-adb.sh: the port's adb (port/grimvalor/install/adb): Android's adb for 64-bit ARM Linux, one static program
# that runs on any handheld's system, cross-built on Debian 13 (x86_64) from android-tools 37.0.1
# (https://github.com/nmeum/android-tools/releases/download/37.0.1/android-tools-37.0.1.tar.xz,
# sha256 bf9647dd9cdfebf9540765c075c002b4a562bae911d226ef47be4db38a37cc03). Run as root in an empty folder that
# holds the tarball; the result is ./adb. Its libraries' licences: port/grimvalor/licenses/adb-*.
# (libusb is LGPL 2.1 and linked in statically: this script and the release above are its complete source, so
# anyone can rebuild adb with a changed libusb.)
set -e
export DEBIAN_FRONTEND=noninteractive
dpkg --add-architecture arm64
apt-get update -qq
apt-get install -y -qq crossbuild-essential-arm64 cmake ninja-build pkg-config protobuf-compiler xz-utils libgtest-dev \
  libprotobuf-dev:arm64 libbrotli-dev:arm64 liblz4-dev:arm64 libpcre2-dev:arm64 libzstd-dev:arm64 \
  libxxhash-dev:arm64 zlib1g-dev:arm64
tar xf android-tools-37.0.1.tar.xz
cat > aarch64.cmake <<'TC'
set(CMAKE_SYSTEM_NAME Linux)
set(CMAKE_SYSTEM_PROCESSOR aarch64)
set(CMAKE_C_COMPILER aarch64-linux-gnu-gcc)
set(CMAKE_CXX_COMPILER aarch64-linux-gnu-g++)
set(CMAKE_FIND_ROOT_PATH /usr/aarch64-linux-gnu /usr/lib/aarch64-linux-gnu)
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY BOTH)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE BOTH)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE BOTH)
set(CMAKE_FIND_LIBRARY_SUFFIXES .a)
TC
export PKG_CONFIG_LIBDIR=/usr/lib/aarch64-linux-gnu/pkgconfig:/usr/share/pkgconfig PKG_CONFIG_PATH=
L=/usr/lib/aarch64-linux-gnu
rm -rf build && mkdir build && cd build
cmake -G Ninja ../android-tools-37.0.1 -DCMAKE_TOOLCHAIN_FILE=../aarch64.cmake -DCMAKE_BUILD_TYPE=Release \
  -DANDROID_TOOLS_USE_BUNDLED_LIBUSB=ON -DANDROID_TOOLS_USE_BUNDLED_FMT=ON \
  -DANDROID_TOOLS_ADB_ENABLE_MDNS=OFF -DANDROID_TOOLS_LIBUSB_ENABLE_UDEV=OFF \
  -DProtobuf_PROTOC_EXECUTABLE=/usr/bin/protoc -DProtobuf_LIBRARY=$L/libprotobuf.a -DProtobuf_INCLUDE_DIR=/usr/include \
  -DCMAKE_EXE_LINKER_FLAGS="-static"
# pkg-config hands CMake the shared libraries: the static ones instead (brotlicommon after the encoder, as the
# linker needs it)
sed -i -E "s#$L/lib(brotlicommon|brotlidec|brotlienc|lz4|xxhash|zstd)\.so#$L/lib\1.a#g" build.ninja
sed -i "s#$L/libbrotlienc.a#$L/libbrotlienc.a $L/libbrotlicommon.a#g" build.ninja
ninja adb
aarch64-linux-gnu-strip -o ../adb vendor/adb
file ../adb
