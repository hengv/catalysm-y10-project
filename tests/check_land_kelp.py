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

save_tail = block(save, "static void SyncPlantTailPortable(")
kelp_save = block(save_tail[save_tail.index("thePlant.mScaredyPulseSources.clear()"):],
                  "if (!theContext.mReading")
kelp_death = block(block(plant, "void Plant::Die()"),
                   "if (IsOnBoard() && mSeedType == SeedType::SEED_TANGLEKELP)")
sleep_init = plant[plant.index("\tif (mBoard && mBoard->SeedShouldSleep("):].split("\n\n", 1)[0]
sleep_update = block(plant, "void Plant::UpdateAbilities()")
sleep_update = sleep_update[sleep_update.index("\tif (mIsAsleep && Cataclysm::HasZombieAbilities("):].split("\n\n", 1)[0]

harness = r"""
#include "Lawn/Cataclysm.h"
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <deque>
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
struct PottedPlant { SeedType mSeedType = SEED_PEASHOOTER; };
struct ZenGarden {
    GardenType mGardenType = GARDEN_MAIN;
    PottedPlant* GetPottedPlantInWheelbarrow() { return nullptr; }
};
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
    int mX = 320, mY = 200, mStateCountdown = 0;
    ZombieID mTargetZombieID = ZOMBIEID_NULL;
    ZombieID mKelpExtraTargetIDs[2] = {ZOMBIEID_NULL, ZOMBIEID_NULL};
    PlantState mState = STATE_READY;
    bool mDead = false, mIsAsleep = false;
    static bool IsAquatic(SeedType);
    static bool IsNocturnal(SeedType);
    static bool IsFlying(SeedType) { return false; }
    static bool IsUpgrade(SeedType);
    bool IsUpgradableTo(SeedType);
    bool IsOnHighGround();
    Rect GetPlantAttackRect(PlantWeapon) { return {mX, mY, 80, 100}; }
    int GetDamageRangeFlags(PlantWeapon);
    bool IsInPotatoMineRange(Zombie*) { return false; }
    Zombie* FindTargetZombie(int, PlantWeapon);
    void StartTangleKelpGrab(Zombie*);
    void KillTangleKelpTargets();
    void UpdateTanglekelp();
    bool IsOnBoard() { return true; }
    void SetSleeping(bool value) { mIsAsleep = value; }
    void InitSleep();
    void UpdateSleep();
    void Die() {
        if (mDead) return;
""" + kelp_death + r"""
        mDead = true;
    }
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
    bool VersusCanPlant(int, int, SeedType) { return reason == PLANTING_OK; }
};
struct Board {
    App* mApp; Challenge challenge; Challenge* mChallenge = &challenge;
    struct Cursor {
        CursorType mCursorType = CURSOR_TYPE_PLANT_FROM_BANK;
        SeedType mType = SEED_TANGLEKELP, mImitaterType = SEED_TANGLEKELP;
    } cursor;
    Cursor* mCursorObject = &cursor;
    bool IsPlantInCursor() { return true; }
    SeedType GetSeedTypeInCursor();
    GridSquareType mGridSquareType[9][6]{};
    PlantsOnLawn plants;
    std::vector<Zombie*> mZombies;
    std::vector<Plant*> mPlants;
    bool grave = false, crater = false, ice = false, vase = false, roof = false, pool = false;
    bool night = false, custom = true;
    void GetPlantsOnLawn(int, int, PlantsOnLawn* out) { *out = plants; }
    bool GetGraveStoneAt(int, int) { return grave; }
    bool GetCraterAt(int, int) { return crater; }
    bool GetScaryPotAt(int, int) { return vase; }
    bool IsIceAt(int, int) { return ice; }
    bool IsPoolSquare(int x, int y) { return mGridSquareType[x][y] == GRIDSQUARE_POOL; }
    bool StageHasRoof() { return roof; }
    bool StageHasPool() { return pool; }
    bool StageIsNight() { return night; }
    bool SeedShouldSleep(SeedType);
    bool StageHasGraveStones() { return grave; }
    bool StageHasFog() { return false; }
    Plant* GetCoffeeBeanTarget(int, int) { return nullptr; }
    Plant* GetTopPlantAt(int, int, PlantPriority) { return plants.mNormalPlant; }
    bool IsValidCobCannonSpot(int, int) { return false; }
    int CountPlantByType(SeedType type) {
        return plants.mNormalPlant && !plants.mNormalPlant->mDead && plants.mNormalPlant->mSeedType==type;
    }
    int CountEmptyPotsOrLilies(SeedType) { return 0; }
    bool HasValidCobCannonSpot() { return false; }
    bool PlantingRequirementsMet(SeedType);
    ZombieID ZombieGetID(Zombie* zombie) {
        for (size_t i = 0; i < mZombies.size(); ++i)
            if (mZombies[i] == zombie) return static_cast<ZombieID>(i + 1);
        assert(false); return ZOMBIEID_NULL;
    }
    Zombie* ZombieTryToGet(ZombieID id) {
        return id > 0 && id <= mZombies.size() ? mZombies[id - 1] : nullptr;
    }
    static int MakeRenderOrder(RenderLayer, int, int) { return 0; }
    PlantingReason CanPlantAt(int, int, SeedType);
    unsigned SeedNotRecommendedForLevel(SeedType);
};
struct Zombie {
    Board* mBoard; App* mApp;
    ZombieType mZombieType = ZOMBIE_NORMAL;
    ZombiePhase mZombiePhase = PHASE_ZOMBIE_NORMAL;
    ZombieHeight mZombieHeight = HEIGHT_ZOMBIE_NORMAL;
    int mRow = 2, mTargetCol = 4, mBodyReanimID = 0, x = 340, kills = 0, drags = 0, vines = 0, reduction = 0;
    bool mDead = false, mHasHead = true, mInPool = false, mIsEating = false;
    bool mOnHighGround = false, mMindControlled = false, flying = false, grabbed = false, mHasObject = false;
    Rect GetZombieRect() { return {x, 200}; }
    bool IsDeadOrDying() { return mDead; }
    bool IsTangleKelpTarget();
    bool IsTanglekelpTarget();
    bool IsFlying() { return flying; }
    int GetBobsledPosition() { return 0; }
    int CataclysmDamageReductionPercent() { return reduction; }
    bool EffectedByDamage(unsigned);
    void PoolSplash(bool) {}
    Reanimation* AddAttachedReanim(float, float, ReanimationType) { ++vines; return &mApp->reanim; }
    void DragUnder() { ++drags; }
    void DieWithLoot(unsigned flags) {
        assert(flags == (1U << DAMAGE_INSTANT_USE_PLANT)); ++kills; mDead = true;
    }
};
namespace Cataclysm {
const PlantTuning* PlantTuningFor(const Board*, SeedType) { return nullptr; }
bool IsDay(const Board*) { return true; }
bool HasZombieAbilities(const Board* board) { return board->custom; }
}
"""
harness += "\nvoid Plant::InitSleep() {\n" + sleep_init + "\n}\n"
harness += "\nvoid Plant::UpdateSleep() {\n" + sleep_update + "\n}\n"
harness += "\n".join((
    block(board, "SeedType Board::GetSeedTypeInCursor()"),
    block(board, "PlantingReason Board::CanPlantAt("),
    block(board, "bool Board::PlantingRequirementsMet("),
    block(board, "bool Board::SeedShouldSleep("),
    block(board, "unsigned int Board::SeedNotRecommendedForLevel("),
    block(plant, "bool Plant::IsNocturnal("),
    block(plant, "bool Plant::IsAquatic("),
    block(plant, "bool Plant::IsUpgrade("),
    block(plant, "bool Plant::IsUpgradableTo("),
    block(plant, "bool Plant::IsOnHighGround()"),
    block(plant, "int Plant::GetDamageRangeFlags("),
    block(plant, "Zombie* Plant::FindTargetZombie("),
    block(plant, "void Plant::StartTangleKelpGrab("),
    block(plant, "void Plant::KillTangleKelpTargets()"),
    block(plant, "void Plant::UpdateTanglekelp()"),
    block(zombie, "bool Zombie::EffectedByDamage("),
    block(zombie, "bool Zombie::IsTangleKelpTarget()"),
    block(zombie, "bool Zombie::IsTanglekelpTarget()"),
))
harness += r"""
struct Reader {
    std::deque<uint32_t> values;
    bool AtEnd() { return values.empty(); }
};
struct PortableSaveContext {
    bool mReading = true;
    Reader reader;
    Reader* mReader = &reader;
    std::deque<uint32_t> output;
};
void SyncEnumU32(PortableSaveContext& context, ZombieID& value) {
    if (!context.mReading) { context.output.push_back(value); return; }
    assert(!context.reader.AtEnd());
    value = static_cast<ZombieID>(context.reader.values.front());
    context.reader.values.pop_front();
}
void SyncKelp(PortableSaveContext& theContext, Plant& thePlant) {
""" + kelp_save + r"""
}
int main() {
    {
        App app; Board board{&app}; Plant sunflower{&board,&app}, pot{&board,&app};
        board.mGridSquareType[4][2]=GRIDSQUARE_GRASS;
        sunflower.mSeedType=SEED_SUNFLOWER; pot.mSeedType=SEED_FLOWERPOT;
        assert(Plant::IsUpgrade(SEED_TWINSUNFLOWER) && sunflower.IsUpgradableTo(SEED_TWINSUNFLOWER));
        assert(!board.PlantingRequirementsMet(SEED_TWINSUNFLOWER));
        assert(!board.PlantingRequirementsMet(SEED_GATLINGPEA));
        assert(board.CanPlantAt(4,2,SEED_TWINSUNFLOWER)==PLANTING_NEEDS_UPGRADE);
        assert(board.CanPlantAt(4,2,SEED_GATLINGPEA)==PLANTING_NEEDS_UPGRADE);
        board.plants.mNormalPlant=&sunflower;
        assert(board.PlantingRequirementsMet(SEED_TWINSUNFLOWER));
        assert(board.CanPlantAt(4,2,SEED_TWINSUNFLOWER)==PLANTING_OK);
        sunflower.mSeedType=SEED_PEASHOOTER;
        assert(board.CanPlantAt(4,2,SEED_TWINSUNFLOWER)==PLANTING_NEEDS_UPGRADE);
        sunflower.mSeedType=SEED_SUNFLOWER;
        board.plants.mNormalPlant=nullptr; board.roof=true;
        assert(board.CanPlantAt(4,2,SEED_TWINSUNFLOWER)==PLANTING_NEEDS_POT);
        board.plants.mUnderPlant=&pot;
        assert(board.CanPlantAt(4,2,SEED_TWINSUNFLOWER)==PLANTING_NEEDS_UPGRADE);
        board.plants.mNormalPlant=&sunflower;
        assert(board.CanPlantAt(4,2,SEED_TWINSUNFLOWER)==PLANTING_OK);
    }
    App app; Board board{&app}; Plant kelp{&board, &app};
    for (bool custom : {false,true}) for (bool roof : {false,true}) for (bool night : {false,true}) {
        Board b{&app}; b.custom=custom; b.roof=roof; b.night=night;
        for (auto seed : {SEED_FUMESHROOM,SEED_GLOOMSHROOM,SEED_SCAREDYSHROOM,SEED_HYPNOSHROOM,
                          SEED_PUFFSHROOM,SEED_SUNSHROOM,SEED_MAGNETSHROOM,SEED_ICESHROOM,
                          SEED_DOOMSHROOM,SEED_SEASHROOM,SEED_PEASHOOTER}) {
            bool roofAwake = custom && roof &&
                (seed==SEED_FUMESHROOM || seed==SEED_GLOOMSHROOM ||
                 seed==SEED_SCAREDYSHROOM || seed==SEED_HYPNOSHROOM);
            bool shouldSleep = seed!=SEED_PEASHOOTER && !night && !roofAwake;
            Plant p{&b,&app}; p.mSeedType=seed;
            p.InitSleep(); assert(p.mIsAsleep==shouldSleep);
            assert(TestBit(b.SeedNotRecommendedForLevel(seed),NOT_RECOMMENDED_NOCTURNAL)==shouldSleep);
            if (!night && seed!=SEED_PEASHOOTER) {
                p.mIsAsleep=true; p.UpdateSleep();
                assert(p.mIsAsleep==!roofAwake);
            }
        }
    }
    board.mPlants = {&kelp};
    for (auto& col : board.mGridSquareType)
        std::fill(std::begin(col), std::end(col), GRIDSQUARE_GRASS);
    Plant scaredy{&board, &app}; scaredy.mSeedType = SEED_SCAREDYSHROOM;
    assert(board.CanPlantAt(4, 2, SEED_SCAREDYSHROOM) == PLANTING_OK);
    board.plants.mNormalPlant = &kelp;
    assert(board.CanPlantAt(4, 2, SEED_SCAREDYSHROOM) == PLANTING_NOT_HERE);
    board.plants.mNormalPlant = nullptr;
    board.plants.mScaredySupport = &scaredy;
    for (SeedType seed : {SEED_PEASHOOTER, SEED_FUMESHROOM, SEED_TANGLEKELP,
                          SEED_SCAREDYSHROOM, SEED_CATTAIL, SEED_GATLINGPEA})
        assert(board.CanPlantAt(4, 2, seed) == PLANTING_NOT_HERE);
    app.mEasyPlantingCheat = true;
    assert(board.CanPlantAt(4, 2, SEED_PEASHOOTER) == PLANTING_NOT_HERE);
    app.mEasyPlantingCheat = false;
    assert(board.CanPlantAt(4, 2, SEED_PUMPKINSHELL) == PLANTING_OK);
    board.plants = {};
    for (bool water : {false, true}) {
        board.roof = !water;
        board.mGridSquareType[4][2] = water ? GRIDSQUARE_POOL : GRIDSQUARE_GRASS;
        assert(board.CanPlantAt(4, 2, SEED_SCAREDYSHROOM) ==
               (water ? PLANTING_NOT_ON_WATER : PLANTING_NEEDS_POT));
        Plant support{&board, &app}; support.mSeedType = water ? SEED_LILYPAD : SEED_FLOWERPOT;
        board.plants.mUnderPlant = &support;
        assert(board.CanPlantAt(4, 2, SEED_SCAREDYSHROOM) == PLANTING_OK);
        board.plants.mNormalPlant = &kelp;
        assert(board.CanPlantAt(4, 2, SEED_SCAREDYSHROOM) == PLANTING_NOT_HERE);
        board.plants.mNormalPlant = nullptr;
        board.plants.mScaredySupport = &scaredy;
        assert(board.CanPlantAt(4, 2, SEED_PEASHOOTER) == PLANTING_NOT_HERE);
        board.plants = {};
    }
    board.roof = false;
    board.mGridSquareType[4][2] = GRIDSQUARE_GRASS;
    assert(board.CanPlantAt(4, 2, SEED_TANGLEKELP) == PLANTING_OK);
    assert(board.CanPlantAt(4, 2, SEED_LILYPAD) == PLANTING_ONLY_IN_POOL);
    assert(board.CanPlantAt(4, 2, SEED_SEASHROOM) == PLANTING_ONLY_IN_POOL);
    assert(!TestBit(board.SeedNotRecommendedForLevel(SEED_TANGLEKELP), NOT_RECOMMENDED_NEEDS_POOL));
    assert(TestBit(board.SeedNotRecommendedForLevel(SEED_LILYPAD), NOT_RECOMMENDED_NEEDS_POOL));
    board.roof = true;
    assert(board.CanPlantAt(4, 2, SEED_TANGLEKELP) == PLANTING_OK);
    board.cursor.mType = SEED_IMITATER;
    assert(board.GetSeedTypeInCursor() == SEED_TANGLEKELP);
    assert(board.CanPlantAt(4, 2, board.GetSeedTypeInCursor()) == PLANTING_OK);
    assert(board.CanPlantAt(4, 2, SEED_PEASHOOTER) == PLANTING_NEEDS_POT);
    board.plants.mNormalPlant = &kelp;
    assert(board.CanPlantAt(4, 2, SEED_TANGLEKELP) == PLANTING_NOT_HERE);
    board.plants = {};
    for (bool* hazard : {&board.grave, &board.crater, &board.ice, &board.vase}) {
        *hazard = true;
        assert(board.CanPlantAt(4, 2, SEED_TANGLEKELP) != PLANTING_OK);
        assert(board.CanPlantAt(4, 2, board.GetSeedTypeInCursor()) != PLANTING_OK);
        *hazard = false;
    }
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
    for (int terrain : {0, 1, 2}) {
        const bool water = terrain == 1;
        board.roof = terrain == 2;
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
        zombie.mRow = 2; zombie.mZombieHeight = HEIGHT_DRAGGED_UNDER;
        assert(!kelp.FindTargetZombie(2, WEAPON_PRIMARY));
        zombie.mZombieHeight = HEIGHT_ZOMBIE_NORMAL;
        kelp.mState = STATE_READY; kelp.mDead = false;
        kelp.UpdateTanglekelp();
        assert(kelp.mState == STATE_TANGLEKELP_GRABBING && kelp.mStateCountdown == 100);
        kelp.mStateCountdown = 50; kelp.UpdateTanglekelp();
        assert(zombie.drags == 1);
        kelp.mStateCountdown = 0; kelp.UpdateTanglekelp();
        assert(kelp.mDead && zombie.kills == 1);
    }
    board.roof = false;
    for (bool water : {false, true}) {
        for (int count : {1, 2, 3, 5}) {
            std::vector<Zombie> swarm(count, Zombie{&board, &app});
            board.mZombies.clear();
            kelp = Plant{&board, &app};
            board.mPlants = {&kelp};
            board.mGridSquareType[4][2] = water ? GRIDSQUARE_POOL : GRIDSQUARE_GRASS;
            for (int i = 0; i < count; ++i) {
                swarm[i].x = 340 + 10 * i;
                if (water) { swarm[i].mZombieType = ZOMBIE_SNORKEL; swarm[i].mInPool = true; }
                board.mZombies.push_back(&swarm[i]);
            }
            kelp.UpdateTanglekelp();
            const int captureLimit = 1;
            for (int i = 0; i < count; ++i) {
                if (swarm[i].vines != (i < captureLimit))
                    std::cerr << "Kelp grab mismatch: water=" << water << " count=" << count
                              << " index=" << i << " vines=" << swarm[i].vines
                              << " targets=" << kelp.mTargetZombieID << ","
                              << kelp.mKelpExtraTargetIDs[0] << "," << kelp.mKelpExtraTargetIDs[1] << "\n";
                assert(swarm[i].vines == (i < captureLimit));
                assert(swarm[i].IsTangleKelpTarget() == (i < captureLimit));
            }
            Plant other{&board, &app};
            board.mPlants.push_back(&other);
            assert((other.FindTargetZombie(2, WEAPON_PRIMARY) != nullptr) == (count > captureLimit));
            board.mPlants.pop_back();
            kelp.mStateCountdown = 50;
            kelp.UpdateTanglekelp();
            for (int i = 0; i < count; ++i) assert(swarm[i].drags == (i < captureLimit));

            PortableSaveContext writing;
            writing.mReading = false; SyncKelp(writing, kelp);
            Plant resumed = kelp;
            resumed.mKelpExtraTargetIDs[0] = resumed.mKelpExtraTargetIDs[1] = ZOMBIEID_NULL;
            PortableSaveContext reading;
            reading.reader.values = writing.output; SyncKelp(reading, resumed);
            assert(resumed.mKelpExtraTargetIDs[0] == kelp.mKelpExtraTargetIDs[0]);
            assert(resumed.mKelpExtraTargetIDs[1] == kelp.mKelpExtraTargetIDs[1]);
            board.mPlants = {&resumed};
            resumed.mStateCountdown = 0; resumed.UpdateTanglekelp();
            resumed.Die();
            for (int i = 0; i < count; ++i) assert(swarm[i].kills == (i < captureLimit));
        }
    }
    // Nearby water targets are not captured alongside the main target.
    kelp = Plant{&board, &app}; board.mPlants = {&kelp};
    board.mGridSquareType[4][2] = GRIDSQUARE_POOL;
    std::vector<Zombie> edge(11, Zombie{&board, &app});
    board.mZombies.clear();
    for (Zombie& z : edge) board.mZombies.push_back(&z);
    edge[0].x = 179; // Just beyond the main target's -80 edge.
    edge[1].x = 420; // Too far; must not chain from another captured zombie.
    edge[2].mRow = 1;
    edge[3].mOnHighGround = true;
    edge[4].flying = true;
    edge[5].mZombiePhase = PHASE_DIGGER_TUNNELING;
    edge[6].mMindControlled = true;
    edge[7].mHasHead = false;
    edge[8].x = 340; // Exactly +80 from main.
    edge[9].x = 180; // Exactly -80, outside the plant's initial trigger rectangle.
    edge[10].x = 260;
    kelp.UpdateTanglekelp();
    assert(kelp.mTargetZombieID == board.ZombieGetID(&edge[10]));
    assert(edge[8].vines == 0 && edge[9].vines == 0 && edge[0].vines == 0 && edge[1].vines == 0);
    kelp.Die();
    assert(edge[8].kills == 0 && edge[9].kills == 0 && edge[10].kills == 1);
    for (int i : {0, 1, 2, 3, 4, 5, 6, 7}) assert(edge[i].kills == 0);

    kelp = Plant{&board, &app}; board.mPlants = {&kelp};
    for (Zombie& z : edge) z = Zombie{&board, &app};
    for (int i = 0; i < 10; ++i) edge[i].mRow = 1;
    edge[0].mRow = 2; edge[0].x = 420;
    edge[1].mRow = 2; edge[1].x = 500;
    kelp.UpdateTanglekelp();
    assert(edge[0].vines == 0 && edge[1].vines == 0);
    edge[0].mDead = true; // Another attack kills a captured zombie.
    kelp.Die();
    assert(edge[0].kills == 0 && edge[10].kills == 1);
    // An old single-target save has no extra IDs and must not acquire more on resume.
    kelp = Plant{&board, &app}; board.mPlants = {&kelp};
    for (Zombie& z : edge) z = Zombie{&board, &app};
    kelp.mState = STATE_TANGLEKELP_GRABBING; kelp.mStateCountdown = 0;
    kelp.mTargetZombieID = board.ZombieGetID(&edge[10]);
    PortableSaveContext old; SyncKelp(old, kelp);
    kelp.UpdateTanglekelp();
    assert(edge[10].kills == 1);
    for (int i = 0; i < 10; ++i) assert(edge[i].kills == 0);
    edge[10] = Zombie{&board, &app};
    edge[10].mZombieType = ZOMBIE_DOLPHIN_RIDER;
    edge[10].reduction = 100;
    kelp.mTargetZombieID = board.ZombieGetID(&edge[10]);
    kelp.KillTangleKelpTargets();
    assert(edge[10].kills == 0 && kelp.mTargetZombieID == ZOMBIEID_NULL);
    std::cout << "Passed: Scaredy-shroom non-stacking, land/water/roof planting, occupied tiles and hazards, "
                 "land and submerged targets, normal immunities/range, and "
                 "one-target land and water grabs and saved grab/kill lifecycle.\n";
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
