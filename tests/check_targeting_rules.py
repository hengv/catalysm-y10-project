import argparse
from pathlib import Path
import subprocess
import tempfile


parser = argparse.ArgumentParser()
parser.add_argument("--compile-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
zombie = (root / "src/Lawn/Zombie.cpp").read_text()
plant = (root / "src/Lawn/Plant.cpp").read_text()
plant_header = (root / "src/Lawn/Plant.h").read_text()
zombie_header = (root / "src/Lawn/Zombie.h").read_text()
board = (root / "src/Lawn/Board.cpp").read_text()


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
#define PVZP_ASSERT(condition) assert(condition)
constexpr int WIDE_BOARD_WIDTH = 800, SOUND_LADDER_ZOMBIE = 1, NUM_BACKUP_DANCERS = 4;
""" + block(zombie_header, "enum ZombieAttackType :") + ";\n"
harness += block(plant_header, "enum PlantState :") + ";\n"
harness += block(plant_header, "enum PlantWeapon :") + r""";
enum class FoleyType { FOLEY_SPLAT, FOLEY_SQUISH, FOLEY_FUME };
struct Rect { int mX = 0, mY = 0, mWidth = 80, mHeight = 100; };
""" + block(board, "int GetRectOverlap(") + r"""
bool TestBit(unsigned flags, int bit) { return flags & (1U << bit); }
struct Reanimation { int mLoopCount = 1; float mAnimTime = 0; };
struct LawnApp {
    Reanimation body;
    bool bowling = false;
    bool IsWallnutBowlingLevel() { return bowling; }
    Reanimation* ReanimationGet(int) { return &body; }
    Reanimation* ReanimationTryToGet(int) { return &body; }
    void PlayFoley(FoleyType) {}
    void PlaySample(int) {}
};
struct Board;
struct Zombie;
struct Plant {
    Board* mBoard;
    LawnApp* mApp;
    SeedType mSeedType = SEED_PEASHOOTER;
    PlantState mState = STATE_READY;
    int mPlantCol = 4, mRow = 2;
    bool mDead = false, mIsAsleep = false, airborne = false;
    bool NotOnGround() { return airborne; }
    bool IsSpiky() { return mSeedType == SEED_SPIKEWEED || mSeedType == SEED_SPIKEROCK; }
    Rect GetPlantRect() { return {mPlantCol * 80}; }
    Rect GetPlantAttackRect(PlantWeapon) { return {100, 0, 700, 100}; }
    int GetDamageRangeFlags(PlantWeapon);
    bool IsOnHighGround();
    int DamageWithScaredyPulse(int damage) { return damage; }
    void SpikeRockTakeDamage() {}
    void Die() { mDead = true; }
    void DoRowAreaDamage(int, unsigned);
    void FireBurst();
};
struct GridItem {};
struct Board {
    LawnApp app;
    std::vector<Plant*> mPlants;
    std::vector<Zombie*> mZombies;
    GridSquareType mGridSquareType[9][6]{};
    bool ladder = false, abilities = true;
    int laddersAdded = 0, mIceTrapCounter = 0;
    GridItem item;
    Plant* top = nullptr;
    bool IsPoolSquare(int col, int row) {
        return col >= 0 && col < 9 && row >= 0 && row < 6 &&
            mGridSquareType[col][row] == GRIDSQUARE_POOL;
    }
    int PixelToGridXKeepOnBoard(int x, int) { return std::clamp(x / 80, 0, 8); }
    int PixelToGridX(int x, int) { return x < 0 ? -1 : std::min(x / 80, 8); }
    Plant* GetFlowerPotAt(int, int) { return nullptr; }
    GridItem* GetLadderAt(int, int) { return ladder ? &item : nullptr; }
    Plant* GetTopPlantAt(int, int, PlantPriority) { return top; }
    void AddALadder(int, int) { ++laddersAdded; ladder = true; }
    Zombie* ZombieTryToGet(int) { return nullptr; }
};
struct Zombie {
    Board* mBoard;
    LawnApp* mApp;
    ZombieType mZombieType = ZOMBIE_NORMAL;
    ZombiePhase mZombiePhase = PHASE_ZOMBIE_NORMAL;
    ZombieHeight mZombieHeight = HEIGHT_ZOMBIE_NORMAL;
    int mRow = 2, mX = 320, mY = 200, mBodyReanimID = 0, mIceTrapCounter = 0;
    int mUseLadderCol = -1, mFromWave = 1;
    int mCataclysmFlightDuration = 0, mRelatedZombieID = 0, mFollowerZombieID[NUM_BACKUP_DANCERS]{};
    int mCataclysmJackCountdown = 0, mCataclysmJackDeathAnimation = 0;
    int placementAnims = 0, walkAnims = 0;
    int mShieldHealth = 1500, mShieldMaxHealth = 1500, hits = 0, damage = 0, splashes = 0;
    unsigned expectedDamageFlags = 1U << DAMAGE_BYPASSES_SHIELD;
    ShieldType mShieldType = SHIELDTYPE_LADDER;
    bool mDead = false, mHasHead = true, mMindControlled = false, mInPool = false;
    bool mIsEating = false, mOnHighGround = false, flying = false, immobilized = false;
    bool IsImmobilizied() { return immobilized; }
    bool IsFlying() { return flying; }
    bool IsDeadOrDying() { return mDead; }
    int GetBobsledPosition() { return 0; }
    int CataclysmDamageReductionPercent() { return 0; }
    Rect GetZombieRect() { return {mX}; }
    Rect GetZombieAttackRect() { return {mX, 0, 100, 100}; }
    bool CanTargetPlant(Plant*, ZombieAttackType);
    Plant* FindPlantTarget(ZombieAttackType);
    bool EffectedByDamage(unsigned);
    static bool ZombieTypeCanGoInPool(ZombieType);
    void CheckForPool();
    void UpdateLadder();
    bool ZombieNotWalking();
    void StopEating() { mIsEating = false; }
    void PlayZombieReanim(const char*, ReanimLoopType, int, float) {
        ++placementAnims; mApp->body.mLoopCount = 0;
    }
    void StartWalkAnim(int) { ++walkAnims; }
    void DetachShield() { mShieldType = SHIELDTYPE_NONE; mShieldHealth = 0; mZombiePhase = PHASE_ZOMBIE_NORMAL; }
    void AttachShield() {}
    void PoolSplash(bool) { ++splashes; }
    void ApplyChill(bool) {}
    void TakeDamage(int amount, unsigned flags) {
        assert(flags == expectedDamageFlags);
        ++hits; damage += amount;
    }
};
namespace Cataclysm { bool HasZombieAbilities(const Board* board) { return board->abilities; } }
"""
harness += "\n".join(block(zombie, marker) for marker in (
    "bool Zombie::CanTargetPlant(", "Plant* Zombie::FindPlantTarget(",
    "bool Zombie::ZombieTypeCanGoInPool(", "void Zombie::CheckForPool()",
    "void Zombie::UpdateLadder()", "bool Zombie::ZombieNotWalking()", "bool Zombie::EffectedByDamage(",
))
harness += "\n".join(block(plant, marker) for marker in (
    "int Plant::GetDamageRangeFlags(", "bool Plant::IsOnHighGround()",
    "void Plant::DoRowAreaDamage(",
))
harness += "\nvoid Plant::FireBurst() {\n" + block(
    block(plant, "void Plant::Fire("),
    "if (mSeedType == SeedType::SEED_FUMESHROOM)",
) + "\n}\n"
harness += "\nvoid GloomBurst(Plant& plant) {\n" + block(
    block(plant, "void Plant::Fire("),
    "if (mSeedType == SeedType::SEED_GLOOMSHROOM)",
).replace("mSeedType", "plant.mSeedType").replace("mBoard", "plant.mBoard").replace(
    "DoRowAreaDamage(", "plant.DoRowAreaDamage("
) + "\n}\n"
harness += r"""
int main() {
    for (bool enabled : {false,true}) {
        Board lawn; lawn.abilities=enabled;
        Plant gloom{&lawn,&lawn.app}; gloom.mSeedType=SEED_GLOOMSHROOM;
        Zombie target{&lawn,&lawn.app}, flying{&lawn,&lawn.app};
        target.expectedDamageFlags=1U<<DAMAGE_HITS_SHIELD_AND_BODY;
        flying.flying=true; flying.mZombieType=ZOMBIE_BALLOON;
        lawn.mZombies={&target,&flying};
        for(int pulse=1;pulse<=4;++pulse) {
            GloomBurst(gloom);
            assert(target.hits==pulse && target.damage==pulse*(enabled?50:20));
            assert(flying.hits==0);
        }
    }
    {
        Board lawn;
        Plant nut{&lawn,&lawn.app}; nut.mSeedType = SEED_TALLNUT;
        lawn.mPlants = {&nut}; lawn.top = &nut;
        for (auto type : {ZOMBIE_BALLOON,ZOMBIE_POGO,ZOMBIE_POLEVAULTER}) {
            Zombie grounded{&lawn,&lawn.app}; grounded.mZombieType = type;
            grounded.mZombiePhase = type == ZOMBIE_BALLOON ? PHASE_BALLOON_WALKING :
                type == ZOMBIE_POLEVAULTER ? PHASE_POLEVAULTER_POST_VAULT : PHASE_ZOMBIE_NORMAL;
            assert(grounded.FindPlantTarget(ATTACKTYPE_CHEW) == &nut);
        }
    }
    Board water;
    for (auto& col : water.mGridSquareType) col[2] = GRIDSQUARE_POOL;
    Plant padPlant{&water, &water.app};
    water.top = &padPlant; water.mPlants = {&padPlant};
    for (ZombieType type : {ZOMBIE_NEWSPAPER, ZOMBIE_DANCER, ZOMBIE_LADDER, ZOMBIE_IMP}) {
        Zombie delivered{&water, &water.app};
        delivered.mZombieType = type;
        delivered.mFromWave = -1;
        assert(delivered.FindPlantTarget(ATTACKTYPE_CHEW) == &padPlant);
        delivered.mX = 700;
        water.mGridSquareType[8][2] = GRIDSQUARE_GRASS;
        assert(!delivered.CanTargetPlant(&padPlant, ATTACKTYPE_CHEW));
        water.mGridSquareType[8][2] = GRIDSQUARE_POOL;
        delivered.mX = 320; delivered.flying = true;
        assert(!delivered.CanTargetPlant(&padPlant, ATTACKTYPE_CHEW));
    }
    Zombie swimmer{&water, &water.app};
    water.mIceTrapCounter = 300;
    assert(!swimmer.CanTargetPlant(&padPlant, ATTACKTYPE_CHEW));
    swimmer.CheckForPool();
    assert(swimmer.mInPool && swimmer.mZombieHeight == HEIGHT_IN_TO_POOL);
    assert(swimmer.mIceTrapCounter == 300 && swimmer.splashes == 1);
    swimmer.mZombieHeight = HEIGHT_ZOMBIE_NORMAL;
    assert(swimmer.CanTargetPlant(&padPlant, ATTACKTYPE_CHEW));

    Zombie vehicle{&water, &water.app};
    vehicle.mZombieType = ZOMBIE_ZAMBONI;
    assert(vehicle.CanTargetPlant(&padPlant, ATTACKTYPE_DRIVE_OVER));
    vehicle.CheckForPool();
    assert(!vehicle.mInPool && vehicle.mZombieHeight == HEIGHT_ZOMBIE_NORMAL && vehicle.splashes == 0);
    assert(vehicle.mZombiePhase == PHASE_ZOMBIE_NORMAL);

    for (int seed = SEED_PEASHOOTER; seed < SEED_IMITATER; ++seed) {
        Board lawn;
        Plant plant{&lawn, &lawn.app};
        plant.mSeedType = static_cast<SeedType>(seed);
        lawn.top = &plant; lawn.mPlants = {&plant};
        Zombie ladder{&lawn, &lawn.app};
        ladder.mZombieType = ZOMBIE_LADDER;
        ladder.mZombiePhase = PHASE_LADDER_CARRYING;
        ladder.mShieldHealth = 100;
        assert(ladder.FindPlantTarget(ATTACKTYPE_LADDER) == &plant);
        ladder.UpdateLadder();
        assert(lawn.laddersAdded == 1 && ladder.mUseLadderCol == 4);
        assert(ladder.mZombiePhase == PHASE_LADDER_CARRYING && !ladder.ZombieNotWalking());
        assert(ladder.mShieldHealth == 1500 && ladder.mShieldType == SHIELDTYPE_LADDER);
        assert(ladder.placementAnims == 0 && ladder.walkAnims == 0);
        assert(ladder.mZombieHeight == HEIGHT_UP_LADDER);
        assert(!ladder.CanTargetPlant(&plant, ATTACKTYPE_LADDER));
        assert(!ladder.FindPlantTarget(ATTACKTYPE_CHEW));
        ladder.UpdateLadder();
        assert(lawn.laddersAdded == 1 && !ladder.ZombieNotWalking());
        ladder.mZombieHeight = HEIGHT_ZOMBIE_NORMAL;
        ladder.UpdateLadder();
        assert(lawn.laddersAdded == 1 && !ladder.ZombieNotWalking());
        ladder.immobilized = true;
        assert(ladder.ZombieNotWalking());
        plant.airborne = true;
        lawn.ladder = false;
        assert(!ladder.CanTargetPlant(&plant, ATTACKTYPE_LADDER));
    }
    Board stacked;
    Plant lily{&stacked, &stacked.app}, main{&stacked, &stacked.app};
    lily.mSeedType = SEED_LILYPAD;
    stacked.top = &main; stacked.mPlants = {&lily, &main};
    stacked.mGridSquareType[4][2] = GRIDSQUARE_POOL;
    Zombie waterLadder{&stacked, &stacked.app};
    waterLadder.mZombieType = ZOMBIE_LADDER;
    waterLadder.mZombiePhase = PHASE_LADDER_CARRYING;
    assert(waterLadder.FindPlantTarget(ATTACKTYPE_LADDER) == &main);
    assert(!waterLadder.CanTargetPlant(&main, ATTACKTYPE_CHEW));
    waterLadder.UpdateLadder();
    waterLadder.UpdateLadder();
    assert(stacked.laddersAdded == 1);

    for (bool targetRemains : {false, true}) {
        Board resumed;
        Plant plant{&resumed, &resumed.app};
        resumed.top = &plant;
        if (targetRemains) resumed.mPlants = {&plant};
        resumed.app.body.mLoopCount = 0;
        Zombie ladder{&resumed, &resumed.app};
        ladder.mZombieType = ZOMBIE_LADDER;
        ladder.mZombiePhase = PHASE_LADDER_PLACING;
        ladder.mIsEating = true;
        ladder.UpdateLadder();
        assert(!ladder.mIsEating && !ladder.ZombieNotWalking());
        assert(ladder.mZombiePhase == PHASE_LADDER_CARRYING);
        assert(ladder.walkAnims == 1 && ladder.placementAnims == 0);
        assert(resumed.laddersAdded == (targetRemains ? 1 : 0));
    }
    for (bool abilitiesDisabled : {false, true}) {
        Board legacy;
        legacy.abilities = !abilitiesDisabled;
        Plant plant{&legacy, &legacy.app};
        legacy.top = &plant; legacy.mPlants = {&plant};
        Zombie ladder{&legacy, &legacy.app};
        ladder.mZombieType = ZOMBIE_LADDER;
        ladder.mZombiePhase = PHASE_LADDER_CARRYING;
        ladder.mFromWave = abilitiesDisabled ? 1 : -1;
        ladder.UpdateLadder();
        assert(ladder.mZombiePhase == PHASE_LADDER_PLACING && ladder.ZombieNotWalking());
        assert(legacy.laddersAdded == 0 && ladder.placementAnims == 1);
        legacy.app.body.mLoopCount = 1;
        ladder.UpdateLadder();
        assert(legacy.laddersAdded == 1 && ladder.mShieldType == SHIELDTYPE_NONE);
        assert(ladder.mZombiePhase == PHASE_ZOMBIE_NORMAL);
    }
    {
        Board lawn;
        Plant plant{&lawn, &lawn.app};
        lawn.top = &plant; lawn.mPlants = {&plant};
        Zombie unarmed{&lawn, &lawn.app};
        unarmed.mZombieType = ZOMBIE_LADDER;
        unarmed.mShieldType = SHIELDTYPE_NONE;
        unarmed.mIsEating = true;
        unarmed.UpdateLadder();
        assert(!unarmed.ZombieNotWalking() && !unarmed.FindPlantTarget(ATTACKTYPE_CHEW));
        assert(lawn.laddersAdded == 0);
        unarmed.mMindControlled = true;
        assert(unarmed.FindPlantTarget(ATTACKTYPE_CHEW) == &plant);
        unarmed.mZombiePhase = PHASE_LADDER_CARRYING;
        unarmed.UpdateLadder();
        assert(lawn.laddersAdded == 0);
    }

    Board lawn;
    Plant fume{&lawn, &lawn.app};
    fume.mSeedType = SEED_FUMESHROOM;
    Zombie normal{&lawn, &lawn.app}, balloon{&lawn, &lawn.app},
        digger{&lawn, &lawn.app}, snorkel{&lawn, &lawn.app},
        high{&lawn, &lawn.app}, otherRow{&lawn, &lawn.app},
        dropped{&lawn, &lawn.app};
    balloon.mZombieType = ZOMBIE_BALLOON; balloon.flying = true;
    digger.mZombieType = ZOMBIE_DIGGER; digger.mZombiePhase = PHASE_DIGGER_TUNNELING;
    snorkel.mZombieType = ZOMBIE_SNORKEL; snorkel.mInPool = true;
    high.mOnHighGround = true;
    otherRow.mRow = 1;
    dropped.mZombieHeight = HEIGHT_GETTING_BUNGEE_DROPPED;
    lawn.mZombies = {&normal, &balloon, &digger, &snorkel, &high, &otherRow, &dropped};
    fume.FireBurst();
    assert(normal.hits == 1 && normal.damage == 30);
    for (Zombie* excluded : {&balloon, &digger, &snorkel, &high, &otherRow, &dropped})
        assert(excluded->hits == 0);
    balloon.flying = false;
    digger.mZombiePhase = PHASE_DIGGER_WALKING;
    snorkel.mIsEating = true;
    fume.FireBurst();
    assert(balloon.damage == 30 && digger.damage == 30 && snorkel.damage == 30);
    assert(high.hits == 0);
    lawn.mGridSquareType[4][2] = GRIDSQUARE_HIGH_GROUND;
    fume.FireBurst();
    assert(high.damage == 30 && normal.damage == 60);
    std::cout << "Passed: land zombies delivered to water target plants without "
                 "bank/flying bypasses; frozen-water swimmers enter correctly; "
                 "Ladders cover all grounded plants instantly without eating, movement stops, animation resets or duplicates; "
                 "saved placement/eating states recover, while immobilization and legacy behavior remain intact; "
                 "Fume-shroom respects flying, underground, submerged, elevation "
                 "and airdrop restrictions while hitting surfaced targets.\n";
}
"""

with tempfile.TemporaryDirectory(prefix="targeting-rules-test-") as directory:
    executable = str(Path(directory) / "targeting-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness,
        text=True,
        check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
