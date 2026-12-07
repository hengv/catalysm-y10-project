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


def block(text, marker):
    start = text.index(marker)
    opening = text.index("{", start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    return text[start:end]


harness = r"""
#include "Lawn/Cataclysm.h"
#include <algorithm>
#include <cassert>
#include <iostream>
#include <vector>
""" + block(header, "enum PlantState :") + r""";
namespace Sexy { int Rand(int) { return 0; } }
int RandRangeInt(int, int high) { return high; }
int PvzpAnimateCurve(int, int, int, int, int, PvzpCurves) { return 100; }
enum class FoleyType { FOLEY_SPAWN_SUN };
struct Challenge { ChallengeState mChallengeState = STATECHALLENGE_NORMAL; };
struct Board {
    Challenge challenge; Challenge* mChallenge = &challenge;
    int mCurrentWave = 1, mNumWaves = 10;
    bool award = false;
    std::vector<CoinType> drops;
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
const PlantTuning* PlantTuningFor(const Board*, SeedType) { return nullptr; }
}
struct Plant {
    App* mApp; Board* mBoard;
    SeedType mSeedType = SEED_SUNFLOWER, mImitaterType = SEED_NONE;
    PlantState mState = STATE_READY;
    int mStateCountdown = 0, mLaunchCounter = 2500, mLaunchRate = 2500;
    int mEatenFlashCountdown = 0, mX = 0, mY = 0;
    bool inPlay = true;
    bool IsInPlay() { return inPlay; }
    void UpdateProductionPlant(int theProductionTicks);
};
""" + block(source, "void Plant::UpdateProductionPlant(") + r"""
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
    board.drops.clear(); twin.UpdateProductionPlant(2500);
    assert(board.drops.size() == 2 && board.drops[0] == COIN_SUN && board.drops[1] == COIN_SUN);
    std::cout << "Passed: Sunflower and transformed Imitater produce sun normally "
                 "even with zero random rolls; boosted production, stop guards "
                 "and Twin Sunflower drops are preserved.\n";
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
