// What the few files of the core that count.cpp builds ask of the rest of it: logging, asserts, the memory system's one
// call, and xxHash from its header.
#include <cstddef>
#include <cstdio>
#include <cstdlib>

#define XXH_STATIC_LINKING_ONLY
#define XXH_IMPLEMENTATION
#include "xxhash.h"

#include "common/logging/log.h"
#include "core/memory.h"
#include "env.h"

namespace Common::Log {
void Stop() {}
void FmtLogMessageImpl(Class, Level, const char*, unsigned int, const char*, fmt::string_view,
                       const fmt::format_args&) {}
} // namespace Common::Log

namespace T {
u8* ram = nullptr;
std::size_t ram_size = 0;

Memory::MemorySystem& Mem() { // never constructed: the one member function below does not read it
    alignas(64) static unsigned char storage[256];
    return *reinterpret_cast<Memory::MemorySystem*>(storage);
}
} // namespace T

u8* Memory::MemorySystem::GetPhysicalPointer(PAddr address) {
    if (address >= 0x20000000 && address < 0x20000000 + T::ram_size) {
        return T::ram + (address - 0x20000000);
    }
    return nullptr;
}
