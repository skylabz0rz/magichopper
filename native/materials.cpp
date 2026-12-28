#include "modloader.h"

#include <cmath>
#include <cstring>
#include <string_view>

namespace {
constexpr char mod[] = "magic_hopper_materials";
constexpr char build[] = "8bc760ee0dcf";
constexpr uintptr_t materialTable = 0x31b8;
constexpr uintptr_t grainPool = 0x4ac8;
constexpr uintptr_t findMaterial = 0x6a3e00;
constexpr uintptr_t queueGrain = 0x13cf580;

using FindMaterial = int (*)(uintptr_t, const std::string_view*);
using QueueGrain = bool (*)(uintptr_t, const float*, const float*, int);

const MLApi* ml = nullptr;
thread_local uintptr_t currentSite = 0;
thread_local unsigned addedThisTick = 0;

void BeginTick(uintptr_t site) {
    currentSite = site;
    addedThisTick = 0;
}

bool Available() {
    return currentSite && !ml->Session(nullptr);
}

int IsAvailable(void* L) {
    ml->luau->pushboolean(L, Available());
    return 1;
}

int Feed(void* L) {
    const int selection = ml->luau->checkinteger(L, 1);
    float point[3];
    for (int i = 0; i < 3; ++i) {
        const double v = ml->luau->checknumber(L, i + 2);
        if (!std::isfinite(v) || std::abs(v) > 100000) {
            ml->luau->pushboolean(L, false);
            return 1;
        }
        point[i] = static_cast<float>(v);
    }
    float velocity[3]{0.0f, -0.65f, 0.0f};
    if (ml->luau->gettop(L) >= 7) {
        for (int i = 0; i < 3; ++i) {
            const double speed = ml->luau->checknumber(L, i + 5);
            if (!std::isfinite(speed) || std::abs(speed) > 100) {
                ml->luau->pushboolean(L, false);
                return 1;
            }
            velocity[i] += static_cast<float>(speed);
        }
    }

    bool queued = false;
    if (Available() && addedThisTick < 64 && (selection == 1 || selection == 2)) {
        const std::string_view material = selection == 1 ? "dirt" : "gravel";
        const int id = reinterpret_cast<FindMaterial>(ml->game + findMaterial)(
            currentSite + materialTable, &material);
        if (id >= 0 && id < 16) {
            queued = reinterpret_cast<QueueGrain>(ml->game + queueGrain)(
                currentSite + grainPool, point, velocity, id);
            addedThisTick += queued;
        }
    }
    ml->luau->pushboolean(L, queued);
    return 1;
}
}

BOOL WINAPI DllMain(HINSTANCE instance, DWORD reason, LPVOID) {
    if (reason != DLL_PROCESS_ATTACH) {
        return TRUE;
    }
    DisableThreadLibraryCalls(instance);
    ml = MLBind();
    if (!ml || ml->version < 5 || !ml->game_id || std::strcmp(ml->game_id, build) != 0) {
        return TRUE;
    }
    if (!ml->luau) {
        ml->Log(mod, "Enable Extended Luau to use the material feed.");
        return TRUE;
    }
    constexpr unsigned char materialEntry[]{0x41, 0x55, 0x41, 0x54, 0x55, 0x57, 0x56, 0x53};
    constexpr unsigned char grainEntry[]{0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54};
    if (std::memcmp(ml->game + findMaterial, materialEntry, sizeof materialEntry)
        || std::memcmp(ml->game + queueGrain, grainEntry, sizeof grainEntry)) {
        ml->Log(mod, "The material feed does not recognize this executable.");
        return TRUE;
    }

    if (ml->Subscribe(mod, ML_TICK, reinterpret_cast<void*>(&BeginTick))
        && ml->LuauFunction(mod, "magic_hopper", "available", &IsAvailable)
        && ml->LuauFunction(mod, "magic_hopper", "feed", &Feed)) {
        ml->Log(mod, "Registered the Dirt and Crushed Rock material feed for %s.", build);
    }
    return TRUE;
}
