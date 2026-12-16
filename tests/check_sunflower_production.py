import argparse
from pathlib import Path
import subprocess
import tempfile


parser = argparse.ArgumentParser()
parser.add_argument("--compile-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
source = (root / "src/Lawn/Plant.cpp").read_text()
header = (root / "src/Lawn/Plant.h").read_text()
save = (root / "src/Lawn/System/SaveGame.cpp").read_text()


def block(text, marker):
    start = text.index(marker)
    opening = text.index("{", start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    return text[start:end]


twin_default = next(line for line in header.splitlines() if "uint32_t" in line and "mTwinSunProductionCount =" in line)
twin_initialize = next(line for line in source.splitlines() if "mTwinSunProductionCount =" in line)
harness = r"""
#include "Lawn/Cataclysm.h"
#include <algorithm>
#include <cassert>
#include <deque>
#include <iostream>
#include <vector>
""" + block(header, "enum PlantState :") + r""";
namespace Sexy { int Rand(int) { return 0; } }
int RandRangeInt(int, int high) { return high; }
int PvzpAnimateCurve(int, int, int, int, int, PvzpCurves) { return 100; }
enum class FoleyType { FOLEY_SPAWN_SUN };
struct Challenge { ChallengeState mChallengeState = STATECHALLENGE_NORMAL; };
struct Plant;
struct Board {
    Challenge challenge; Challenge* mChallenge = &challenge;
    int mCurrentWave = 1, mNumWaves = 10;
    bool award = false;
    std::vector<CoinType> drops;
    std::vector<Plant*> mPlants;
    bool HasLevelAwardDropped() { return award; }
    void AddCoin(int, int, CoinType type, CoinMotion) { drops.push_back(type); }
};
struct App {
    GameMode mGameMode = GAMEMODE_ADVENTURE;
    int sounds = 0;
    bool izombie = false;
    bool IsIZombieLevel() { return izombie; }
    void PlayFoley(FoleyType) { ++sounds; }
};
namespace Cataclysm {
bool HasZombieAbilities(const Board*) { return true; }
const PlantTuning* PlantTuningFor(const Board*, SeedType) { return nullptr; }
const World& ForBoard(const Board*) {
    static const World world{1, 100, 100, 100, 150, 15};
    return world;
}
}
struct Plant {
    static constexpr uint32_t ATTACK_RATE_SCALE = 200;
    static constexpr uint32_t GATLING_ACCELERATION_TICKS = 1500;
    App* mApp; Board* mBoard;
    uint32_t mGatlingFireTicks = 0;
    SeedType mSeedType = SEED_SUNFLOWER, mImitaterType = SEED_NONE;
    PlantState mState = STATE_READY;
    int mStateCountdown = 0, mLaunchCounter = 2500, mLaunchRate = 2500;
    int mEatenFlashCountdown = 0, mX = 0, mY = 0;
""" + twin_default + r"""
   uint32_t mScaredyPulseStacks = 0;
   bool mIsOnBoard = true, mDead = false, mSquished = false;
   int mPlantHealth = 300;
   PlantOnBungeeState mOnBungeeState = NOT_ON_BUNGEE;
    bool inPlay = true;
    void InitializeProductionState() {
""" + twin_initialize + r"""
    }
    bool IsInPlay() { return inPlay; }
   bool MakesSun() const;
   uint32_t AttackSpeedUnits() const;
    void UpdateProductionPlant(int theProductionTicks);
};
"""
harness = harness.replace("struct Plant;\n", block(header, "enum PlantOnBungeeState :") + ";\nstruct Plant;\n", 1)
harness += "\n".join(block(source, marker) for marker in (
   "void Plant::UpdateProductionPlant(", "bool Plant::MakesSun() const",
   "uint32_t Plant::AttackSpeedUnits() const",
))
save_tail = block(save, "static void SyncPlantTailPortable(")
twin_end = save_tail.index("\n\tif (!theContext.mReading", save_tail.index("mTwinSunProductionCount"))
twin_save = save_tail[save_tail.rfind("\tif (!theContext.mReading", 0, save_tail.index("mTwinSunProductionCount")):twin_end]
harness += r"""
struct Reader {
   std::deque<uint32_t> values;
   bool AtEnd() { return values.empty(); }
};
struct PortableSaveContext {
   bool mReading = true, mFailed = false;
   Reader reader; Reader* mReader = &reader;
   std::deque<uint32_t> output;
   void SyncUInt32(uint32_t& value) {
       if (!mReading) { output.push_back(value); return; }
       assert(!reader.AtEnd()); value = reader.values.front(); reader.values.pop_front();
   }
};
void SyncTwin(PortableSaveContext& theContext, Plant& thePlant) {
""" + twin_save + r"""
}
int main() {
    App app; Board board;
    for (SeedType copied : {SEED_NONE, SEED_SUNFLOWER}) {
        Plant sunflower{&app, &board};
        sunflower.mImitaterType = copied;
        board.drops.clear(); app.sounds = 0;
        // Force zero on every random roll, which previously triggered the nuke.
        for (int drop = 0; drop < 2000; ++drop) {
            sunflower.UpdateProductionPlant(2500);
            assert(board.drops.size() == drop + 1);
            assert(board.drops.back() == COIN_SUN);
            assert(sunflower.mLaunchCounter == 2500);
        }
        assert(app.sounds == 2000);
        sunflower.UpdateProductionPlant(5000);
        assert(board.drops.size() == 2002);
        board.award = true;
        sunflower.UpdateProductionPlant(2500);
        assert(board.drops.size() == 2002);
        board.award = false; sunflower.inPlay = false;
        sunflower.UpdateProductionPlant(2500);
        assert(board.drops.size() == 2002);
    }
    Plant twin{&app, &board}; twin.mSeedType = SEED_TWINSUNFLOWER;
    twin.InitializeProductionState();
    board.drops.clear(); twin.UpdateProductionPlant(2500);
    assert((board.drops == std::vector<CoinType>{COIN_SUN, COIN_SUN, COIN_PURPLE_SUN, COIN_RAINBOW_SUN, COIN_RED_DIAMOND}));
    assert(twin.mTwinSunProductionCount == 0);
    twin.UpdateProductionPlant(2500);
    assert(board.drops.size() == 8 && twin.mTwinSunProductionCount == 1 && board.drops.back() == COIN_PURPLE_SUN);
    PortableSaveContext writer; writer.mReading = false; SyncTwin(writer, twin);
    Plant resumed{&app, &board}; resumed.mSeedType = SEED_TWINSUNFLOWER;
    PortableSaveContext reader; reader.reader.values = writer.output; SyncTwin(reader, resumed);
    resumed.UpdateProductionPlant(2500);
    assert(board.drops.size() == 11 && board.drops.back() == COIN_PURPLE_SUN);
    assert(resumed.mTwinSunProductionCount == 2);
    resumed.UpdateProductionPlant(7500);
    assert(board.drops.size() == 21 && resumed.mTwinSunProductionCount == 5);
    resumed.UpdateProductionPlant(2500);
    assert(board.drops.size() == 26 && board.drops.back() == COIN_RED_DIAMOND);
    Plant fresh{&app, &board}; fresh.mSeedType = SEED_TWINSUNFLOWER;
    fresh.UpdateProductionPlant(2500);
    assert(board.drops.size() == 31 && fresh.mTwinSunProductionCount == 0);
    PortableSaveContext old; SyncTwin(old, fresh);
    assert(!old.mFailed && fresh.mTwinSunProductionCount == 0);
    for (uint32_t count = 0; count < 6; ++count) {
        Plant saved{&app,&board}; saved.mSeedType = SEED_TWINSUNFLOWER;
        saved.mTwinSunProductionCount = count;
        PortableSaveContext out; out.mReading = false; SyncTwin(out,saved);
        Plant restored{&app,&board}; restored.mSeedType = SEED_TWINSUNFLOWER;
        PortableSaveContext in; in.reader.values = out.output; SyncTwin(in,restored);
        board.drops.clear(); restored.UpdateProductionPlant(2500);
        const uint32_t next = (count + 1) % 6;
        assert(!in.mFailed && restored.mTwinSunProductionCount == next);
        assert(board.drops.size() == 3 + (next % 3 == 0) + (next == 0));
    }
    PortableSaveContext invalid; invalid.reader.values = {6};
    SyncTwin(invalid, fresh); assert(invalid.mFailed);
    Plant attacker{&app, &board}; attacker.mSeedType = SEED_PEASHOOTER;
    board.mPlants = {&twin, &resumed};
    for (SeedType type : {SEED_PEASHOOTER, SEED_REPEATER, SEED_GATLINGPEA, SEED_THREEPEATER}) {
        attacker.mSeedType = type;
        assert(attacker.AttackSpeedUnits() == 200);
    }
    for (SeedType type : {SEED_SUNFLOWER, SEED_TWINSUNFLOWER, SEED_SUNSHROOM}) {
        attacker.mSeedType = type;
        assert(attacker.AttackSpeedUnits() == 200);
    }
    std::cout << "Passed: normal/Imitater Sunflower production and stop guards; "
                 "Twins produce two normal suns and one purple, add rainbow every third cycle and red diamond every sixth, start on cycle six, "
                 "persist cycle progress, and do not boost attack or production speed.\n";
}
"""
with tempfile.TemporaryDirectory(prefix="sunflower-production-test-") as directory:
    executable = str(Path(directory) / "sunflower-production-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness, text=True, check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
