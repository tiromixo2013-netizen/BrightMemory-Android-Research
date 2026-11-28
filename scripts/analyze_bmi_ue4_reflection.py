#!/usr/bin/env python3
"""Static reflection-anchor inspection for the exact Bright Memory v1.34 UE4 ARM64 library.

Read-only: this script does not patch the APK or claim a complete USMAP mapping.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import re
import struct
import subprocess
from pathlib import Path

EXPECTED_SHA256 = "94ee451ed42c4aee4c885aac3e6b6ccef2d3ab109e01a86b10e527c32c82b35e"
EXPECTED_BUILD_ID = "09ae6051d345ede937255d6bd76abefbf6d2b7e8"

def run(*args: str) -> str:
    return subprocess.check_output(args, text=True, errors="replace")

def sign_extend(value: int, bits: int) -> int:
    return (value ^ (1 << (bits - 1))) - (1 << (bits - 1))

def decode_adrp(insn: int, pc: int):
    if (insn & 0x9F000000) != 0x90000000:
        return None
    rd = insn & 0x1F
    immlo = (insn >> 29) & 0x3
    immhi = (insn >> 5) & 0x7FFFF
    imm = sign_extend((immhi << 2) | immlo, 21) << 12
    return ((pc & ~0xFFF) + imm, rd)

def decode_add_imm(insn: int):
    if (insn & 0xFFC00000) != 0x91000000:
        return None
    rd = insn & 0x1F
    rn = (insn >> 5) & 0x1F
    imm = (insn >> 10) & 0xFFF
    shift = (insn >> 22) & 1
    return rd, rn, imm << (12 if shift else 0)

def parse_section(output: str, name: str):
    for line in output.splitlines():
        if re.search(r"\\]\\s+" + re.escape(name) + r"\\s+", line):
            m = re.search(
                r"\\]\\s+" + re.escape(name) +
                r"\\s+\\S+\\s+([0-9a-fA-F]+)\\s+([0-9a-fA-F]+)\\s+([0-9a-fA-F]+)",
                line
            )
            if m:
                return tuple(int(x, 16) for x in m.groups())
    raise RuntimeError(f"ELF section {name} not found")

def parse_symbol(output: str, name: str):
    for line in output.splitlines():
        m = re.match(
            r"\\s*\\d+:\\s+([0-9a-fA-F]+)\\s+(\\d+)\\s+(\\S+)\\s+(\\S+)\\s+(\\S+)\\s+(\\S+)\\s+(.+?)\\s*$",
            line
        )
        if m and m.group(7).strip() == name:
            return {
                "value": int(m.group(1), 16), "size": int(m.group(2)),
                "type": m.group(3), "bind": m.group(4),
                "visibility": m.group(5), "section": m.group(6), "name": name,
            }
    raise RuntimeError(f"Required dynamic symbol not found: {name}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("library", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    blob = args.library.read_bytes()
    sha = hashlib.sha256(blob).hexdigest()
    if sha != EXPECTED_SHA256:
        raise RuntimeError(f"Unexpected libUE4.so SHA256: {sha}")
    symbols = run("readelf", "-Ws", str(args.library))
    sections = run("readelf", "-WS", str(args.library))
    notes = run("readelf", "-n", str(args.library))
    build_match = re.search(r"Build ID:\\s*([0-9a-fA-F]+)", notes)
    build_id = build_match.group(1).lower() if build_match else None
    if build_id != EXPECTED_BUILD_ID:
        raise RuntimeError(f"Unexpected ELF BuildID: {build_id}")

    guobject = parse_symbol(symbols, "GUObjectArray")
    if guobject["type"] != "OBJECT" or guobject["bind"] != "GLOBAL":
        raise RuntimeError(f"GUObjectArray is not an exported global object: {guobject}")
    ctor = parse_symbol(symbols, "_ZN9FNamePoolC1Ev")
    num_entries = parse_symbol(symbols, "_ZNK9FNamePool10NumEntriesEv")
    debug_dump = parse_symbol(symbols, "_ZNK9FNamePool9DebugDumpEv")
    store = parse_symbol(symbols, "_ZN9FNamePool5StoreE15FNameStringView")

    text_va, text_off, text_size = parse_section(sections, ".text")
    bss_va, _, bss_size = parse_section(sections, ".bss")
    end = text_off + text_size
    if end > len(blob):
        raise RuntimeError(".text section exceeds library file length")

    refs = []
    for off in range(text_off, end - 4, 4):
        word = struct.unpack_from("<I", blob, off)[0]
        if (word & 0xFC000000) != 0x94000000:  # AArch64 BL
            continue
        pc = text_va + off - text_off
        target = pc + (sign_extend(word & 0x03FFFFFF, 26) << 2)
        if target != ctor["value"]:
            continue
        adrp = decode_adrp(struct.unpack_from("<I", blob, off - 8)[0], pc - 8)
        add = decode_add_imm(struct.unpack_from("<I", blob, off - 4)[0])
        if adrp and add and adrp[1] == 0 and add[:2] == (0, 0):
            refs.append({"call_va": pc, "instance_va": adrp[0] + add[2]})

    instances = sorted({x["instance_va"] for x in refs})
    if len(instances) != 1:
        raise RuntimeError(f"Expected one unique FNamePool singleton; found {list(map(hex, instances))}")
    fname_pool = instances[0]

    def in_bss(value: int, size: int = 1) -> bool:
        return bss_va <= value and value + size <= bss_va + bss_size
    if not in_bss(guobject["value"], guobject["size"]):
        raise RuntimeError("GUObjectArray symbol is not located in .bss")
    if not in_bss(fname_pool, 8):
        raise RuntimeError("FNamePool singleton candidate is not located in .bss")

    result = {
        "status": "static_anchors_verified",
        "read_only": True,
        "game": "Bright Memory: Infinite Android v1.34",
        "engine_family": "UE4.27",
        "abi": "arm64-v8a",
        "library_sha256": sha,
        "elf_build_id": build_id,
        "sections": {
            ".text": {"virtual_address": hex(text_va), "file_offset": hex(text_off), "size": hex(text_size)},
            ".bss": {"virtual_address": hex(bss_va), "size": hex(bss_size)},
        },
        "reflection_anchors": {
            "GUObjectArray": {**guobject, "virtual_address": hex(guobject["value"]), "in_bss": True},
            "FNamePool": {
                "virtual_address": hex(fname_pool), "in_bss": True,
                "constructor_symbol": {**ctor, "virtual_address": hex(ctor["value"])},
                "constructor_call_xrefs": len(refs),
                "supporting_symbols": [
                    {**num_entries, "virtual_address": hex(num_entries["value"])},
                    {**debug_dump, "virtual_address": hex(debug_dump["value"])},
                    {**store, "virtual_address": hex(store["value"])},
                ],
            },
        },
        "runtime_address_rule": "runtime address = loaded libUE4.so base + ELF virtual_address; verify process mapping before use",
        "not_yet_verified": [
            "exact UE4.27 UObject/FField property layout values for this build",
            "runtime object-array traversal and complete class/struct enumeration",
            "conversion of runtime reflection output into a game-matched .usmap",
            "Blueprint property schema and cooked asset write/cook compatibility",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\\n")
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
