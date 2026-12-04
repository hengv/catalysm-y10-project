from pathlib import Path
import subprocess
import tempfile


root = Path(__file__).resolve().parents[1]
enums = (root / "src/ConstEnums.h").read_text()
start = enums.index("enum ZombieType : int32_t")
zombie_enum = enums[start : enums.index("};", start) + 2]
source = (root / "src/Lawn/Cataclysm.cpp").read_text()
start = source.index("ZombieType RollGraveZombie()")
grave_roll = source[start : source.index("\nconst Variant* FindVariant(", start)]

harness = r"""
#include <array>
#include <cassert>
#include <cstdint>
#include <iostream>
""" + zombie_enum + r"""

namespace Sexy {
int nextRoll = 0;
int Rand(int count) {
    assert(count == NUM_ZOMBIE_TYPES - 2);
    assert(nextRoll < count);
    return nextRoll++;
}
}
namespace Cataclysm {
""" + grave_roll + r"""
}

int main() {
    std::array<int, NUM_ZOMBIE_TYPES> counts{};
    for (int i = 0; i < NUM_ZOMBIE_TYPES - 2; ++i) {
        ZombieType type = Cataclysm::RollGraveZombie();
        assert(type >= ZOMBIE_NORMAL && type < NUM_ZOMBIE_TYPES);
        assert(type != ZOMBIE_BOSS && type != ZOMBIE_JALAPENO_HEAD);
        ++counts[type];
    }
    for (int type = ZOMBIE_NORMAL; type < NUM_ZOMBIE_TYPES; ++type) {
        int expected = (type == ZOMBIE_BOSS || type == ZOMBIE_JALAPENO_HEAD) ? 0 : 1;
        assert(counts[type] == expected);
    }
    std::cout << "Passed: every grave/Bungee roll excludes Jalapeno and Zomboss; "
                 "all other zombie types retain equal odds.\n";
}
"""

with tempfile.TemporaryDirectory(prefix="grave-roster-test-") as directory:
    executable = str(Path(directory) / "roster-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++17", "-x", "c++", "-", "-o", executable],
        input=harness,
        text=True,
        check=True,
    )
    subprocess.run([executable], check=True)
