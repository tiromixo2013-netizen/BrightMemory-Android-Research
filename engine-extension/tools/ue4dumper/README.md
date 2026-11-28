# Bright Memory v1.34 ARM64 reflection dumper profile

This directory contains the game-specific profile for a read-only, in-process
UE4 reflection dump of **Bright Memory: Infinite Android v1.34**.

## Evidence used

- Target `libUE4.so` SHA256:
  `94ee451ed42c4aee4c885aac3e6b6ccef2d3ab109e01a86b10e527c32c82b35e`
- ELF BuildID:
  `09ae6051d345ede937255d6bd76abefbf6d2b7e8`
- ABI: `arm64-v8a`
- UE4.27 family.

The exact `GUObjectArray` and `FNamePool` globals are recovered from this
library, not guessed from another title. The profile validates that the first
FName entry is `None` and that the object-array pointer/count look plausible
before returning the addresses.

Structure offsets were cross-checked from native constructor/allocator code.
See `engine-extension/renderer/ORIGINAL-UI-REVERSE-ENGINEERING.md` for the
evidence and limits.

## Build

Workflow:
`.github/workflows/build-brightmemory-reflection-dumper.yml`

It pins AndUE4Dumper at
`AndnixSH/AndUE4Dumper@9117f899e39ecb70c209634afb2b89df84a39d37`, adds this
profile, and builds an ARM64 Android shared library with NDK r25b.

The build artifact is named
`brightmemory-v1.34-reflection-dumper-arm64`.

Upstream project attribution: AndUE4Dumper by CyberCat, MIT License. Preserve
the upstream copyright and license notice when redistributing the binary or
source.

## Diagnostic APK

Workflow:
`.github/workflows/build-brightmemory-reflection-diagnostic-apk.yml`

The diagnostic package adds `libUE4Dump3r.so` as a dependency of the original
`libUE4.so`. Its in-process worker waits before scanning the engine and writes
header output to the app-specific external files directory under
`Android/data/<package>/files/UE4Dumper`.

**Important:** the diagnostic APK is signed with a new key. Android will not
install it as an update over the original signed game. Installing it requires
uninstalling the original app first, which can erase local game data. Do not
install it until local saves are backed up and the user explicitly chooses to
test it.

The diagnostic build is not the graphics-modified game. It is only a tool to
collect runtime reflection data. The library has been cross-compiled for
ARM64, but the in-process dump has not yet been run on a physical device.


## Side-by-side diagnostic package

A second workflow renames the diagnostic package ID from `com.FYQD.BMI` to
`com.FYQD.BMD` (same-length manifest/resource/dex string replacement), then
re-aligns and signs it. This allows it to be installed alongside the original
app rather than uninstalling the user's existing installation.

Workflow:
`.github/workflows/build-brightmemory-reflection-side-by-side-apk.yml`

Artifact:
`brightmemory-v1.34-reflection-side-by-side-apk`

The workflow verifies the resulting manifest package ID and APK v2/v3 signatures.
The app has not yet been launched on a physical device, so runtime dump success
is not yet established.

Expected output after launch and the dumper's 20-second delay:
`/storage/emulated/0/Android/data/com.FYQD.BMD/files/UE4Dumper/Headers`

The output directory is app-specific and is created by the dumper itself. Zip
the `Headers` folder and provide it for the next mapping-conversion stage.
