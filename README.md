# Bright Memory: Infinite — Android Graphics Research

This repository is the research scaffold for investigating graphics settings and Android rendering compatibility.

## Current target and requested controls

Target: Bright Memory: Infinite Android v1.34, ARM64, UE4.27.2, Samsung Galaxy M14 4G / Adreno 610, Android 15.

Menu order:
1. Resolution Controller
2. Graphics Quality (Low / Medium / High / Very High / Ultra / Extreme)
3. Render Scale
4. Upscaling Method: SGSR1, SGSR2, FSR Mobile, Nearest, Bilinear
5. Upscale Sharpness
6. Unified Upscale Preset
7. AMD CAS On/Off
8. CAS Sharpness
9. FPS Smooth Motion (camera reprojection; separate from FG)
10. AFME 1.0 On/Off (x2 only)
11. Independent GLES Frame Generation (Off / x2 / x3 / x4)
12. Low Latency
13. Performance HUD

MWSR and the user-facing Frame Pacing setting are removed.

These are desired controls, **not claims that every feature is integrated**. Each control must be verified against the actual APK, engine version, renderer and device before it is exposed.

## Verified baseline

- Original APK SHA-256: `c35b05ac7b19fd087844de2b6261d33fbe103a6a5714c5e42d6101fab07881e4`
- Package: `com.FYQD.BMD`, version 1.34, ARM64.
- Engine: UE4.27.2 / UE4.27Plus.
- Target GPU: Adreno 610.

## Implementation policy

- Preserve the original APK and work on copies.
- Use the engine's native GameUserSettings/scalability and RDG paths where proven.
- AFME must be runtime-probed; it is x2 only.
- Mob-FGSR is the current independent GLES-FG research candidate, but upstream code requires OpenGL 4.3+ and needs a GLES 3.1 port and target-device validation.
- FPS Smooth Motion camera reprojection stays separate from both FG paths.
- Hide unsupported/unimplemented controls. Never use fake frame duplication or placeholder switches.
- Do not edit cooked UAssets/UEXPs or patch guessed binary offsets until the UE4.27 unversioned Blueprint/save data is decoded.
- Do not claim a modified APK exists until it is built, integrity-checked and tested on the Galaxy M14.

See `config/graphics-settings.json` for the structured settings definition and `research/` for binary findings and integration notes.
