#!/usr/bin/env python3
"""Check the runtime UMG probe against the pinned public UE4.27 API headers.

This is an API declaration check, not a C++ compile or a Bright Memory engine build.
"""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
probe = Path(__file__).resolve().parents[1] / "engine-extension/Source/BMIGraphicsRuntime/Private/BMIRuntimeUMGInjectionProbe.cpp"
source = probe.read_text()

checks = {
    "UserWidget": (
        "Engine/Source/Runtime/UMG/Public/Blueprint/UserWidget.h",
        [r"UWidget\*\s+GetWidgetFromName\(const FName& Name\) const",
         r"UWidgetTree\*\s+WidgetTree\s*;"],
    ),
    "WidgetTree": (
        "Engine/Source/Runtime/UMG/Public/Blueprint/WidgetTree.h",
        [r"template\s*<\s*typename\s+WidgetT\s*>\s*FORCEINLINE_DEBUGGABLE\s+WidgetT\*\s+ConstructWidget\s*\("],
    ),
    "PanelWidget": (
        "Engine/Source/Runtime/UMG/Public/Components/PanelWidget.h",
        [r"UPanelSlot\*\s+AddChild\(UWidget\* Content\)"],
    ),
    "TextBlock": (
        "Engine/Source/Runtime/UMG/Public/Components/TextBlock.h",
        [r"void\s+SetColorAndOpacity\(FSlateColor InColorAndOpacity\)",
         r"void\s+SetFont\(FSlateFontInfo InFontInfo\)",
         r"void\s+SetAutoWrapText\(bool InAutoTextWrap\)",
         r"FSlateFontInfo\s+Font\s*;"],
    ),
    "Ticker": (
        "Engine/Source/Runtime/Core/Public/Containers/Ticker.h",
        [r"static FTicker& GetCoreTicker\(\)",
         r"FDelegateHandle AddTicker\(const FTickerDelegate& InDelegate",
         r"void RemoveTicker\(FDelegateHandle Handle\)"],
    ),
    "ObjectIterator": (
        "Engine/Source/Runtime/CoreUObject/Public/UObject/UObjectIterator.h",
        [r"template\s*<\s*class T\s*>\s*class TObjectIterator"],
    ),
}

failed = []
for name, (relative, patterns) in checks.items():
    path = root / relative
    if not path.is_file():
        failed.append(f"{name}: missing header {relative}")
        continue
    text = path.read_text(errors="replace")
    for pattern in patterns:
        if not re.search(pattern, text, re.S):
            failed.append(f"{name}: declaration not found: {pattern}")

required_probe_tokens = [
    "GetWidgetFromName(TEXT(\"ScrollBoxs\"))",
    "ConstructWidget<UTextBlock>",
    "GraphicsList->AddChild(Marker)",
    "Marker->Font",
    "FTicker::GetCoreTicker().AddTicker",
    "FTicker::GetCoreTicker().RemoveTicker",
]
for token in required_probe_tokens:
    if token not in source:
        failed.append(f"probe: missing expected API use: {token}")
if "Marker->GetFont()" in source:
    failed.append("probe: invalid UTextBlock::GetFont() use remains")

if failed:
    print("\n".join("FAIL: " + item for item in failed))
    sys.exit(1)
print(f"PASS: {len(checks)} UE4.27 header groups and {len(required_probe_tokens)} probe API usages verified.")
print("NOTE: declaration check only; not a C++ compile, game-engine link, cooked UMG test, or device test.")
