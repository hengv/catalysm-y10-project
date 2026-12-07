import argparse
from pathlib import Path
import subprocess
import tempfile


parser = argparse.ArgumentParser()
parser.add_argument("--compile-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
plant = (root / "src/Lawn/Plant.cpp").read_text()
board = (root / "src/Lawn/Board.cpp").read_text()
zombie = (root / "src/Lawn/Zombie.cpp").read_text()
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
#include <cmath>
#include <cstdint>
#include <iostream>
#include <vector>
#define PVZP_ASSERT(condition) assert(condition)
constexpr int MAX_GRID_SIZE_X = 9, MAX_GRID_SIZE_Y = 6, WIDE_BOARD_WIDTH = 800;
""" + block(header, "enum PlantState :") + ";\n"
harness += block(header, "enum PlantOnBungeeState :") + ";\n"
harness += block(header, "enum PlantWeapon :") + r""";
struct Rect { int mX = 0, mY = 0, mWidth = 80, mHeight = 100; };
""" + block(board, "int GetRectOverlap(") + r"""
bool TestBit(unsigned flags, int bit) { return flags & (1U << bit); }
void SetBit(uint32_t& flags, int bit, bool set) {
    if (set) flags |= 1U << bit; else flags &= ~(1U << bit);
}
int Distance2D(float x, float y, float xx, float yy) { return std::hypot(x-xx, y-yy); }
struct Reanimation { float mAnimTime = 0, mAnimRate = 0; ReanimLoopType mLoopType{};
    void SetFramesForLayer(const char*) {} void OverrideScale(float, float) {} };
enum class FoleyType { FOLEY_FLOOP, FOLEY_ZOMBIE_ENTERING_WATER };
struct PlayerInfo { unsigned mPurchases[80]{}; };
struct ZenGarden { GardenType mGardenType = GARDEN_MAIN; };
struct App {
    PlayerInfo profile; PlayerInfo* mPlayerInfo = &profile;
    ZenGarden garden; ZenGarden* mZenGarden = &garden;
    GameMode mGameMode = GAMEMODE_ADVENTURE;
    bool mEasyPlantingCheat = false;
    Reanimation reanim;
    Reanimation* ReanimationGet(int) { return &reanim; }
    Reanimation* AddReanimation(float, float, int, ReanimationType) { return &reanim; }
    void AddPvzpParticle(float, float, int, ParticleEffect) {}
    void PlayFoley(FoleyType) {}
};
struct Board;
struct Zombie;
struct Plant {
    Board* mBoard; App* mApp;
    SeedType mSeedType = SEED_TANGLEKELP;
    PlantOnBungeeState mOnBungeeState = NOT_ON_BUNGEE;
    int mPlantHealth = 300, mPlantMaxHealth = 300, mPlantCol = 4, mRow = 2;
    int mX = 320, mY = 200, mStateCountdown = 0, mTargetZombieID = -1;
    PlantState mState = STATE_READY;
    bool mDead = false;
    static bool IsAquatic(SeedType);
    static bool IsNocturnal(SeedType) { return false; }
    static bool IsFlying(SeedType) { return false; }
    static bool IsUpgrade(SeedType) { return false; }
    bool IsUpgradableTo(SeedType) { return false; }
    bool IsOnHighGround();
    Rect GetPlantAttackRect(PlantWeapon) { return {mX, mY, 80, 100}; }
    int GetDamageRangeFlags(PlantWeapon);
    bool IsInPotatoMineRange(Zombie*) { return false; }
    Zombie* FindTargetZombie(int, PlantWeapon);
    void UpdateTanglekelp();
    void Die() { mDead = true; }
};
struct PlantsOnLawn {
    Plant *mUnderPlant = nullptr, *mPumpkinPlant = nullptr, *mFlyingPlant = nullptr;
    Plant *mNormalPlant = nullptr, *mScaredySupport = nullptr;
};
struct Challenge {
    PlantingReason reason = PLANTING_OK;
    int CanTargetZombieWithPortals(Plant*, Zombie*) { return true; }
    static bool IsZombieSeedType(SeedType) { return false; }
    PlantingReason CanPlantAt(int, int, SeedType) { return reason; }
};
struct Board {
    App* mApp; Challenge challenge; Challenge* mChallenge = &challenge;
    GridSquareType mGridSquareType[9][6]{};
    PlantsOnLawn plants;
    std::vector<Zombie*> mZombies;
    bool grave = false, crater = false, ice = false, vase = false, roof = false, pool = false;
    void GetPlantsOnLawn(int, int, PlantsOnLawn* out) { *out = plants; }
    bool GetGraveStoneAt(int, int) { return grave; }
    bool GetCraterAt(int, int) { return crater; }
    bool GetScaryPotAt(int, int) { return vase; }
    bool IsIceAt(int, int) { return ice; }
    bool IsPoolSquare(int x, int y) { return mGridSquareType[x][y] == GRIDSQUARE_POOL; }
    bool StageHasRoof() { return roof; }
    bool StageHasPool() { return pool; }
    bool StageIsNight() { return false; }
    bool StageHasGraveStones() { return grave; }
    bool StageHasFog() { return false; }
    Plant* GetCoffeeBeanTarget(int, int) { return nullptr; }
    bool IsValidCobCannonSpot(int, int) { return false; }
    int ZombieGetID(Zombie*) { return 0; }
    Zombie* ZombieTryToGet(int id) { return id == 0 ? mZombies[0] : nullptr; }
    static int MakeRenderOrder(RenderLayer, int, int) { return 0; }
    PlantingReason CanPlantAt(int, int, SeedType);
    unsigned SeedNotRecommendedForLevel(SeedType);
};
struct Zombie {
    Board* mBoard; App* mApp;
    ZombieType mZombieType = ZOMBIE_NORMAL;
    ZombiePhase mZombiePhase = PHASE_ZOMBIE_NORMAL;
    ZombieHeight mZombieHeight = HEIGHT_ZOMBIE_NORMAL;
    int mRow = 2, mTargetCol = 4, mBodyReanimID = 0, x = 340, kills = 0, drags = 0;
    bool mDead = false, mHasHead = true, mInPool = false, mIsEating = false;
    bool mOnHighGround = false, mMindControlled = false, flying = false, grabbed = false, mHasObject = false;
    Rect GetZombieRect() { return {x, 200}; }
    bool IsDeadOrDying() { return mDead; }
    bool IsTangleKelpTarget() { return grabbed; }
    bool IsFlying() { return flying; }
    int GetBobsledPosition() { return 0; }
    bool EffectedByDamage(unsigned);
    void PoolSplash(bool) {}
    Reanimation* AddAttachedReanim(float, float, ReanimationType) { return &mApp->reanim; }
    void DragUnder() { ++drags; }
    void DieWithLoot() { ++kills; mDead = true; }
};
namespace Cataclysm {
const PlantTuning* PlantTuningFor(const Board*, SeedType) { return nullptr; }
bool IsDay(const Board*) { return true; }
}
"""
harness += "\n".join((
    block(board, "PlantingReason Board::CanPlantAt("),
    block(board, "unsigned int Board::SeedNotRecommendedForLevel("),
    block(plant, "bool Plant::IsAquatic("),
    block(plant, "bool Plant::IsOnHighGround()"),
    block(plant, "int Plant::GetDamageRangeFlags("),
    block(plant, "Zombie* Plant::FindTargetZombie("),
    block(plant, "void Plant::UpdateTanglekelp()"),
    block(zombie, "bool Zombie::EffectedByDamage("),
))
harness += r"""
int main() {
    App app; Board board{&app}; Plant kelp{&board, &app};
    for (auto& col : board.mGridSquareType)
        std::fill(std::begin(col), std::end(col), GRIDSQUARE_GRASS);
    assert(board.CanPlantAt(4, 2, SEED_TANGLEKELP) == PLANTING_OK);
    assert(board.CanPlantAt(4, 2, SEED_LILYPAD) == PLANTING_ONLY_IN_POOL);
    assert(board.CanPlantAt(4, 2, SEED_SEASHROOM) == PLANTING_ONLY_IN_POOL);
    assert(!TestBit(board.SeedNotRecommendedForLevel(SEED_TANGLEKELP), NOT_RECOMMENDED_NEEDS_POOL));
    assert(TestBit(board.SeedNotRecommendedForLevel(SEED_LILYPAD), NOT_RECOMMENDED_NEEDS_POOL));
    board.roof = true;
    assert(board.CanPlantAt(4, 2, SEED_TANGLEKELP) == PLANTING_NEEDS_POT);
    Plant pot{&board, &app}; pot.mSeedType = SEED_FLOWERPOT;
    board.plants.mUnderPlant = &pot;
    assert(board.CanPlantAt(4, 2, SEED_TANGLEKELP) == PLANTING_OK);
    board.plants.mNormalPlant = &kelp;
    assert(board.CanPlantAt(4, 2, SEED_TANGLEKELP) == PLANTING_NOT_HERE);
    board.plants = {}; board.roof = false;
    for (bool* hazard : {&board.grave, &board.crater, &board.ice, &board.vase}) {
        *hazard = true;
        assert(board.CanPlantAt(4, 2, SEED_TANGLEKELP) != PLANTING_OK);
        *hazard = false;
    }
    board.mGridSquareType[4][2] = GRIDSQUARE_NONE;
    assert(board.CanPlantAt(4, 2, SEED_TANGLEKELP) == PLANTING_NOT_HERE);
    board.mGridSquareType[4][2] = GRIDSQUARE_POOL;
    assert(board.CanPlantAt(4, 2, SEED_TANGLEKELP) == PLANTING_OK);
    board.plants.mUnderPlant = &pot;
    assert(board.CanPlantAt(4, 2, SEED_TANGLEKELP) == PLANTING_NOT_HERE);
    board.plants = {};
    for (bool water : {false, true}) {
        board.mGridSquareType[4][2] = water ? GRIDSQUARE_POOL : GRIDSQUARE_GRASS;
        Zombie zombie{&board, &app}; board.mZombies = {&zombie};
        assert(kelp.FindTargetZombie(2, WEAPON_PRIMARY) == &zombie);
        zombie.mZombieType = ZOMBIE_BALLOON; zombie.flying = true;
        assert(!kelp.FindTargetZombie(2, WEAPON_PRIMARY));
        zombie = Zombie{&board, &app};
        zombie.mZombieType = ZOMBIE_DIGGER; zombie.mZombiePhase = PHASE_DIGGER_TUNNELING;
        assert(!kelp.FindTargetZombie(2, WEAPON_PRIMARY));
        zombie = Zombie{&board, &app};
        zombie.mZombieType = ZOMBIE_SNORKEL; zombie.mInPool = true;
        assert(kelp.FindTargetZombie(2, WEAPON_PRIMARY) == &zombie);
        zombie.mOnHighGround = true;
        assert(!kelp.FindTargetZombie(2, WEAPON_PRIMARY));
        zombie = Zombie{&board, &app}; zombie.x = 700;
        assert(!kelp.FindTargetZombie(2, WEAPON_PRIMARY));
        zombie.x = 340; zombie.mRow = 1;
        assert(!kelp.FindTargetZombie(2, WEAPON_PRIMARY));
        zombie.mRow = 2; zombie.grabbed = true;
        assert(!kelp.FindTargetZombie(2, WEAPON_PRIMARY));
        zombie.grabbed = false;
        kelp.mState = STATE_READY; kelp.mDead = false;
        kelp.UpdateTanglekelp();
        assert(kelp.mState == STATE_TANGLEKELP_GRABBING && kelp.mStateCountdown == 100);
        kelp.mStateCountdown = 50; kelp.UpdateTanglekelp();
        assert(zombie.drags == 1);
        kelp.mStateCountdown = 0; kelp.UpdateTanglekelp();
        assert(kelp.mDead && zombie.kills == 1);
    }
    std::cout << "Passed: land/water/roof planting, occupied tiles and hazards, "
                 "land and submerged targets, normal immunities/range, and "
                 "single-target grab/kill lifecycle on land and water.\n";
}
"""
with tempfile.TemporaryDirectory(prefix="land-kelp-test-") as directory:
    executable = str(Path(directory) / "land-kelp-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness, text=True, check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
