#pragma once

#include "../GameProfile.h"
#include <cstring>

// Bright Memory: Infinite Android v1.34, UE4.27, ARM64.
// Static anchors and layout constants are derived from the exact verified
// libUE4.so BuildID 09ae6051d345ede937255d6bd76abefbf6d2b7e8.
//
// This profile is intentionally read-only. It validates the NamePool "None"
// entry and a plausible GUObjectArray before returning either global address.
// Runtime reflection has not yet been executed on a device.

class BrightMemoryProfile final : public IGameProfile
{
public:
    bool ArchSupprted() const override
    {
        return GetBaseInfo().ehdr.e_machine == EM_AARCH64;
    }

    std::string GetAppName() const override
    {
        return "Bright Memory: Infinite Android v1.34";
    }

    std::vector<std::string> GetAppIDs() const override
    {
        // The library is loaded in-process, so identify the current app
        // without hard-coding a package name from a different build.
        return { getCurrentProcName() };
    }

    bool IsUsingFNamePool() const override
    {
        return true;
    }

    uintptr_t GetGUObjectArrayPtr() const override
    {
        const uintptr_t base = GetBaseInfo().map.startAddress;
        if (!base)
            return 0;

        // GUObjectArray is an exported GLOBAL OBJECT in this exact libUE4.so.
        const uintptr_t address = base + 0x0A80B9B8;
        const uintptr_t objObjects = PMemory::vm_rpm_ptr<uintptr_t>((void *)(address + 0x10));
        const int32 numElements = PMemory::vm_rpm_ptr<int32>((void *)(address + 0x24));

        // Guard against a mismatched engine build or an uninitialized array.
        if (!objObjects || numElements < 1000 || numElements > 2000000)
        {
            LOGE("BrightMemoryProfile: GUObjectArray validation failed (objects=%p, count=%d).",
                 (void *)objObjects, numElements);
            return 0;
        }
        return address;
    }

    uintptr_t GetNamesPtr() const override
    {
        const uintptr_t base = GetBaseInfo().map.startAddress;
        if (!base)
            return 0;

        // FNamePool singleton: 25 constructor xrefs resolve to this one .bss object.
        const uintptr_t pool = base + 0x0A7C7680;
        const uintptr_t block = PMemory::vm_rpm_ptr<uintptr_t>((void *)(pool + 0x40));
        if (!block)
        {
            LOGE("BrightMemoryProfile: FNamePool block zero is not initialized.");
            return 0;
        }

        uint16 header = 0;
        if (!PMemory::vm_rpm_ptr((void *)block, &header, sizeof(header)))
            return 0;

        const uint16 length = (header >> 6);
        if (length != 4)
        {
            LOGE("BrightMemoryProfile: first FNameEntry length mismatch (%u).", length);
            return 0;
        }

        char firstName[5] = {};
        if (!PMemory::vm_rpm_ptr((void *)(block + 2), firstName, 4) ||
            memcmp(firstName, "None", 4) != 0)
        {
            LOGE("BrightMemoryProfile: FNamePool entry zero is not 'None'.");
            return 0;
        }
        return pool;
    }

    UE_Offsets *GetOffsets() const override
    {
        // UE4.27 ARM64 layout checked against constructors and allocator code
        // in the exact game library. All offsets below are relative to the
        // relevant Unreal structure, not absolute ELF addresses.
        static UE_Offsets profile = []()
        {
            UE_Offsets p{};

            p.Stride = 2;
            p.FNamePoolBlocks = 0x40;
            p.FNameMaxSize = 0xFF;
            p.FName.Number = 4;
            p.FNameEntry23.Info = 0;
            p.FNameEntry23.WideBit = 0;
            p.FNameEntry23.LenBit = 6;
            p.FNameEntry23.HeaderSize = 2;

            p.FUObjectArray.ObjObjects = 0x10;
            p.TUObjectArray.NumElements = 0x14;
            p.FUObjectItem.Size = 0x18;

            p.UObject.ObjectFlags = 0x08;
            p.UObject.InternalIndex = 0x0C;
            p.UObject.ClassPrivate = 0x10;
            p.UObject.NamePrivate = 0x18;
            p.UObject.OuterPrivate = 0x20;

            p.UField.Next = 0x28;

            p.UStruct.SuperStruct = 0x40;
            p.UStruct.Children = 0x48;
            p.UStruct.ChildProperties = 0x50;
            p.UStruct.PropertiesSize = 0x58;

            p.UEnum.Names = 0x40;

            p.UFunction.EFunctionFlags = 0xB0;
            p.UFunction.NumParams = 0xB4;
            p.UFunction.ParamSize = 0xB6;
            p.UFunction.Func = 0xD8;

            p.FField.ClassPrivate = 0x08;
            p.FField.Next = 0x20;
            p.FField.NamePrivate = 0x28;
            p.FField.FlagsPrivate = 0x30;

            p.FProperty.ArrayDim = 0x34;
            p.FProperty.ElementSize = 0x38;
            p.FProperty.PropertyFlags = 0x40;
            p.FProperty.Offset_Internal = 0x4C;
            p.FProperty.Size = 0x78;

            // UProperty is not used by UE4.25+ FField-based properties.
            return p;
        }();
        return &profile;
    }
};
