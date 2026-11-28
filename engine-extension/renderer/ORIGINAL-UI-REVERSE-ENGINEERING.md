# Bright Memory Android v1.34 — Original UMG / graphics settings findings

## Evidence and provenance

- Original APK SHA-256: `c35b05ac7b19fd087844de2b6261d33fbe103a6a5714c5e42d6101fab07881e4`.
- Engine package version: UE4.27 family; extracted package metadata reports effective UE4 version 522 and `unversioned: true`.
- Read-only Blueprint inspection workflow: `46170146282`.
- Recovery artifact: `brightmemory-v1.34-blueprint-bytecode-inspection`.
- Parser: UE4Decompiler pinned to `d52ae0edd95c3289363c0dea213e35fa64393bb7`.
- The original nine PAK containers were mounted. The target UI assets were extracted with Oodle-capable repak, repacked without Oodle for parser compatibility, and parsed without changing the original APK or PAKs.

## Recovered UI assets

The recovery pass scanned 215 packages: 167 recovered, 46 partial, 2 stubs, 45 skipped, 0 failed. The six target widgets below were each reported as full WidgetBlueprint recovery with an editor-loadable uncooked copy and a widget-tree JSON sidecar. These are recovery outputs, not yet game-cooked replacements.

| Asset | Widget objects | Bound variables | Animations |
|---|---:|---:|---:|
| `BMI_Menu_Seting_UMG` | 59 | 6 | 3 |
| `BMI_Graphics_UMG` | 14 | 1 | 0 |
| `BMI_Graphics_Shadows` | 22 | 3 | 0 |
| `BMI_Graphics_SSAO` | 28 | 3 | 1 |
| `BMI_Graphics_FPSLimb_Android` | 22 | 3 | 0 |
| `BMI_Graphics_Screen` | 24 | 3 | 0 |

### Parent menu and graphics page

- Parent settings page: `/Game/UISystem_BMI/Menu/MainMenu/Two/BMI_Menu_Seting_UMG`.
- The parent widget has the existing `Audio_Button`, `Control_Button`, `DIY_Button`, `GamePlay_Button`, and `Graphics_Button`; the event/function names include `GraphicsSelect`, `AudioSelect`, `ControlSelect`, `GamePlaySelect`, and `DIYSelect`.
- The parent contains a `Seting_WidgetSwitcher` and references the existing graphics page.
- Graphics page: `/Game/UISystem_BMI/Menu/Seting/Graphics/BMI_Graphics_UMG`.
- Its root is `CanvasPanel_0`; the bound scroll container is `ScrollBoxs`, with recovered layout offsets `[7, 7, 870, 783.1406]`.
- The graphics page references these existing setting widgets: `BMI_GamePlay_AdvGraphics_TexBox`, `BMI_GamePlay_DisPlay_TexBox`, `BMI_GamePlay_TPS`, `BMI_Graphics_FANSHE`, `BMI_Graphics_FOV`, `BMI_Graphics_FPSLimb_Android`, `BMI_Graphics_Screen`, `BMI_Graphics_Shadows`, and `BMI_Graphics_SSAO`.
- The import table confirms the set of children, but the recovered tree sidecar does not yet expose the exact ScrollBox child order. Do not infer an ordering from import order.

### Existing setting-row structure

- Shadows and SSAO rows expose `Left`, `Right`, and `Next` buttons, plus bound `SkillName` and `State` text blocks.
- The Android FPS row exposes the same button/state pattern.
- Screen scale exposes `Prev` and `Next` as well as `Left` and `Right`, with bound `SkillName` and `State`.
- The row widgets use the original UMG CanvasPanel / HorizontalBox / ScaleBox layout. The recovered sidecars include widget class, bound-variable flags, visibility, and slot geometry.
- The original Blueprint decompiler emitted function names and Kismet opcode-level pseudo code. It does not yet reconstruct every node's semantic pin values or exact event wiring.

## Confirmed original renderer commands and choices

| Setting widget | Original command/value strings | Confirmed persistence field |
|---|---|---|
| `BMI_Graphics_Shadows` | `r.ShadowQuality 0`, `r.ShadowQuality 1` | `UserSave.Windows_Shadows` |
| `BMI_Graphics_SSAO` | `r.Mobile.AmbientOcclusionQuality 0`, `r.Mobile.AmbientOcclusionQuality 1` | `UserSave.Windows_SSAOs` |
| `BMI_Graphics_Screen` | `r.MobileContentScaleFactor 0`, `0.75`, `0.85`, `1`, `1.2`, `1.35`, `1.5` | `UserSave.Windows_Screen` |
| `BMI_Graphics_FPSLimb_Android` | `t.maxfps 45`, `60`, `90`, `120` | `UserSave.Windows_FPSLimb` |

The row Blueprints import and use `AsyncLoadGameFromSlot`, `AsyncSaveGameToSlot`, and `KismetSystemLibrary.ExecuteConsoleCommand`. This confirms that the original setting flow loads a `UserSave` object, applies console-variable commands, and saves the setting asynchronously. Preserve this save flow when integrating new controls.

The native Android FPS choices found in this widget are 45/60/90/120. A 30 FPS option is not present in these four command strings; if 30 is added, it is a new option and must be tested separately.

## Editing boundary / remaining blocker

- The original target packages are unversioned (`unversioned: true`). A matching UE4.27.2 `.usmap` is still not available in the repository or recovered artifact. UAssetAPI documents that mappings are required when unversioned properties are present: https://github.com/atenfyr/UAssetAPI/blob/master/docs/src/api/uassetapi.uasset.md
- The recovery tool can emit editor-loadable uncooked widget copies and sidecar metadata, but this does not constitute an Android cook and does not prove that the generated copies are safe replacements for the original cooked assets.
- The current `BMIGraphicsRuntime` Blueprint-callable functions are not yet bound to the original UMG events. The recovered menu's event graphs have not yet been semantically rebuilt or rebound.
- No modified APK has been built or installed on the Galaxy M14 4G. Do not report the game menu as integrated or any new setting as active until the modified assets are cooked, packaged, and verified in-game.

## Next safe implementation path

1. Obtain a matching UE4.27.2 property mapping or the exact UE4 project/editor environment for these cooked assets.
2. Resolve the ScrollBox child order and the row Blueprint event semantics from the mapping-backed asset parse.
3. Add the agreed new controls to the original graphics page and bind each event to `UBMIGraphicsSettingsLibrary` with verified readback/capability gating.
4. Preserve `UserSave` load/save behavior and existing localization/layout conventions.
5. Cook for Android ARM64, rebuild/sign the APK, run package/asset validation, then test the settings in the actual game on the target device.


## Mapping probe result

A second read-only recovery pass used a public UE4.27 mapping from a different title (Lies of P) strictly as a compatibility probe. It produced the same widget-tree JSON and the same recovery counts as the no-mapping pass; it is not a matching Bright Memory mapping and must not be used to write or cook these assets.

A game-matched mapping can be generated from live Unreal reflection data by tools such as UE4SS `DumpUSMAP` / `DumpJMAP`, but Android compatibility for this title is not established. The public UE Mobile Dumper advertises no-root APK injection, but its offsets are initialized to zero and its README says offsets must be obtained manually. The Android external dumper UnrealMemoryTools has an AutoFix path, but its README states that reading another process through `/proc/<pid>/mem` requires root or equivalent access. These are research leads, not verified drop-in solutions for this game/device.

Therefore the current blocker remains a game-matched reflection mapping or a compatible runtime reflection dump. Do not substitute a mapping from another game.


## Static ARM64 reflection-anchor analysis (exact v1.34 library)

A new read-only analyzer was run against the already verified original `libUE4.so` (SHA256 `94ee451ed42c4aee4c885aac3e6b6ccef2d3ab109e01a86b10e527c32c82b35e`, BuildID `09ae6051d345ede937255d6bd76abefbf6d2b7e8`). It confirmed:

- Exported global object `GUObjectArray`: ELF virtual address `0xA80B9B8`, size 184 bytes, located in `.bss`.
- `FNamePool` constructor and supporting methods are exported in `.dynsym`.
- The constructor call sites consistently load one `FNamePool` singleton at ELF virtual address `0xA7C7680`; 25 ARM64 constructor call cross-references resolved to this same address.
- The singleton and `GUObjectArray` both lie inside the library's `.bss` range.

The runtime address is not the ELF virtual address by itself: it is the loaded `libUE4.so` base plus the reported ELF virtual address. The base must be verified from the live process mapping before any runtime access.

Analyzer: `scripts/analyze_bmi_ue4_reflection.py`.
The workflow `decompile-graphics-blueprints.yml` now extracts the exact original library, verifies its SHA256, and reruns this analysis into `inspection/static-reflection/anchors.json`.

### What this establishes — and what it does not

This removes the need to guess the two global anchors for this exact library build. It does **not** yet prove the complete `FUObjectArray` traversal layout, every `FNamePool`/property offset, runtime reflection access, or generation of a valid game-matched `.usmap`. No runtime dumper has been injected and no game process has been read. The next implementation step is to validate the UE4.27 ARM64 object/property layout and build a read-only runtime reflection dumper using these verified anchors; only then can a game-specific mapping be emitted and checked against the recovered unversioned packages.


## UE4.27 ARM64 runtime layout cross-checks from native constructors

The static anchor report is now supplemented by instruction-level layout checks against the same exact `libUE4.so`:

- `FUObjectArray::AllocateObjectPool` passes `this + 0x10` to `FChunkedFixedUObjectArray::PreAllocate`, confirming `FUObjectArray.ObjObjects = 0x10`.
- The allocator reads `NumElements` at global-object offset `0x24`, i.e. `ObjObjects + 0x14`; chunk entries are advanced by `0x18`, confirming `FUObjectItem.Size = 0x18`.
- `FNameEntry::GetDataOffset` returns `2`. `FNameEntryAllocator::Create` rounds each entry allocation to a 2-byte boundary, reads/writes the header at entry offset 0, and masks the low six header bits; this confirms the UE4.27 FName header data offset `2`, stride `2`, and length bit shift `6`.
- `FNameEntryAllocator` accesses its block pointer array at `+0x40`; the singleton address is independently recovered from 25 constructor call sites.
- `UObjectBase` constructor stores flags at `+0x8`, internal index at `+0xC`, class at `+0x10), and outer at `+0x20); `UObjectBase::AddObject` stores the FName at `+0x18`.
- `UField` constructor initializes `Next` at `+0x28).
- `UStruct` constructor confirms `SuperStruct=0x40`, `Children=0x48`, `ChildProperties=0x50), and `PropertiesSize=0x58).
- `UEnum::Serialize` accesses its `TArray<TPair<FName,int64>>` at `+0x40).
- `UFunction` constructor writes `FunctionFlags` at `+0xB0); the associated profile now uses `NumParams=0xB4`, `ParamSize=0xB6`, and the native function pointer slot at `0xD8`.

These checks are why the profile uses the engine-specific layout rather than copying an unrelated game's offsets. The runtime dumper still has to prove the values against live objects before its output can be used to create a `.usmap`.
