import argparse
from pathlib import Path
import re
import subprocess
import tempfile


parser = argparse.ArgumentParser()
parser.add_argument("--compile-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
plant = (root / "src/Lawn/Plant.cpp").read_text()
packet = (root / "src/Lawn/SeedPacket.cpp").read_text()


def block(text, marker):
    start = text.index(marker)
    opening = text.index("{", start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    return text[start:end]


kelp = next(line for line in plant.splitlines() if ".mSeedType = SeedType::SEED_TANGLEKELP," in line)
base_refresh = int(re.search(r"\.mRefreshTime = (\d+)", kelp).group(1))
harness = r"""
#include "Lawn/Cataclysm.h"
#include <cassert>
#include <iostream>
struct Plant {
    static int GetBaseRefreshTime(SeedType, SeedType) { return BASE_REFRESH; }
    static int GetRefreshTime(SeedType, SeedType);
};
struct SeedPacket {
    bool mActive = false, mRefreshing = true;
    int mRefreshTime = 3000, mRefreshCounter = 500, mTimesUsed = 1;
    SeedType mPacketType = SEED_TANGLEKELP, mImitaterType = SEED_NONE;
    int GetBaseInitialRefreshTime() const { return 2000; }
    void UpdateRechargeAfterLoad();
};
""".replace("BASE_REFRESH", str(base_refresh))
harness += block(plant, "int Plant::GetRefreshTime(") + "\n"
harness += block(packet, "void SeedPacket::UpdateRechargeAfterLoad()") + r"""
int main() {
    for (bool imitater : {false, true}) {
        SeedPacket seed;
        if (imitater) {
            seed.mPacketType = SEED_IMITATER;
            seed.mImitaterType = SEED_TANGLEKELP;
        }
        for (int oldDuration : {3000, 1800, 1250}) {
            seed.mRefreshTime = oldDuration;
            seed.mRefreshCounter = 500;
            seed.UpdateRechargeAfterLoad();
            assert(seed.mRefreshTime == 2000);
            assert(seed.mRefreshCounter == 500);
            assert(seed.mRefreshing && !seed.mActive);
        }
        seed.mRefreshCounter = 2500;
        seed.mRefreshTime = 3000;
        seed.UpdateRechargeAfterLoad();
        assert(seed.mRefreshTime == 2000 && seed.mRefreshCounter > seed.mRefreshTime);
        seed.mRefreshTime = 2000;
        seed.UpdateRechargeAfterLoad();
        assert(seed.mRefreshTime == 2000);
        seed.mRefreshTime = 777;
        seed.UpdateRechargeAfterLoad();
        assert(seed.mRefreshTime == 777);
        seed.mRefreshTime = 3000; seed.mActive = true;
        seed.UpdateRechargeAfterLoad();
        assert(seed.mRefreshTime == 3000);
        assert(Plant::GetRefreshTime(seed.mPacketType, seed.mImitaterType) == 2000);
    }
    assert(Plant::GetRefreshTime(SEED_SNOWPEA, SEED_NONE) == 600);
    assert(Plant::GetRefreshTime(SEED_POTATOMINE, SEED_NONE) == 1500);
    std::cout << "Passed: Kelp and Imitater recharge in 20 seconds; old saved "
                 "cooldowns migrate without losing elapsed time or altering "
                 "initial waits, custom deadlines, or active packets.\n";
}
"""
with tempfile.TemporaryDirectory(prefix="seed-recharge-test-") as directory:
    executable = str(Path(directory) / "seed-recharge-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness, text=True, check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
