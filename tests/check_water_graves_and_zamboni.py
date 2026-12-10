import argparse
from pathlib import Path
import subprocess
import tempfile


parser = argparse.ArgumentParser()
parser.add_argument("--compile-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
board = (root / "src/Lawn/Board.cpp").read_text()
zombie = (root / "src/Lawn/Zombie.cpp").read_text()
abilities = (root / "src/Lawn/CataclysmZombie.cpp").read_text()
tuning = (root / "src/Lawn/Cataclysm.cpp").read_text()
save = (root / "src/Lawn/System/SaveGame.cpp").read_text()


def block(source, marker):
    start = source.index(marker)
    opening = source.index("{", start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (source[end] == "{") - (source[end] == "}")
        end += 1
    return source[start:end]


active_roster = tuning[
    tuning.index("constexpr std::array ADVENTURE_VARIANTS") :
    tuning.index(";", tuning.index("constexpr std::array ADVENTURE_VARIANTS")) + 1
]
variants = block(tuning, "constexpr Variant VARIANTS[]") + ";"
spawn = block(board, "Zombie* Board::AddZombieInRow(")
flag_spawn = block(spawn, "if (theFromWave >= 0)")
stats = block(zombie, "void Zombie::ApplyCataclysmStats(")
zamboni_stats = stats[
    stats.index("\tcase ZOMBIE_ZAMBONI:") :
    stats.index("\tcase ZOMBIE_LADDER:")
]

harness = r"""
#include "Lawn/Cataclysm.h"
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <deque>
#include <iostream>
#include <ranges>
#include <vector>
#define PVZP_ASSERT(condition) assert(condition)
constexpr int MAX_GRID_SIZE_X = 9, MAX_GRID_SIZE_Y = 6;
constexpr int ATTACKTYPE_CHEW = 0;
int choice = 0;
int Rand(int count) { assert(count > 0); return choice % count; }
namespace Sexy { int Rand(int count) { return ::Rand(count); } }
struct Plant {};
struct Zombie;
struct GridItem {
    bool mDead = false;
    int mGridX = 0, mGridY = 0;
    GridItemType mGridItemType = GRIDITEM_GRAVESTONE;
    int particles = 0;
    int mGridItemCounter = 0, mRenderOrder = 0, mTransparentCounter = 0, mSunCount = 0;
    float mPosX = 0, mPosY = 0;
    void AddGraveStoneParticles() { ++particles; }
};
struct Items : std::vector<GridItem*> {
    std::deque<GridItem> storage;
    bool room = true;
    int mSize = 0, mMaxSize = 64;
    bool DataArrayCanFit(int) { return room; }
    GridItem* DataArrayAlloc() {
        storage.emplace_back();
        push_back(&storage.back());
        ++mSize;
        return back();
    }
};
struct LawnApp {
    GameMode mGameMode = GAMEMODE_ADVENTURE;
    bool whack = false;
    int graveParticles = 0;
    void AddPvzpParticle(int, int, int, ParticleEffect) { ++graveParticles; }
    bool IsAdventureMode() { return mGameMode == GAMEMODE_ADVENTURE; }
    bool IsWhackAZombieLevel() { return whack; }
    bool IsSurvivalMode() { return false; }
};
struct Challenge { int mSurvivalStage = 0; };
struct Board {
    LawnApp app;
    LawnApp* mApp = &app;
    int mLevel = 21, mCurrentWave = 10, mNumWaves = 20;
    int spawnedZombies = 0;
    bool mLevelComplete = false, mEnableGraveStones = false, award = false;
    Items mGridItems;
    GridSquareType mGridSquareType[MAX_GRID_SIZE_X][MAX_GRID_SIZE_Y]{};
    bool planted[MAX_GRID_SIZE_X][MAX_GRID_SIZE_Y]{};
    Plant plant;
    PlantRowType mPlantRow[MAX_GRID_SIZE_Y]{
        PLANTROW_NORMAL, PLANTROW_NORMAL, PLANTROW_NORMAL,
        PLANTROW_NORMAL, PLANTROW_NORMAL, PLANTROW_DIRT};
    int mIceTimer[MAX_GRID_SIZE_Y]{};
    Challenge challenge;
    Challenge* mChallenge = &challenge;
    bool HasLevelAwardDropped() { return award; }
    bool StageHasPool() { return mPlantRow[2] == PLANTROW_POOL; }
    int GetNumWavesPerSurvivalStage() { return 10; }
    int PixelToGridX(int x, int) { return x / 80; }
    int PixelToGridXKeepOnBoard(int x, int y) { return std::clamp(PixelToGridX(x, y), 0, 8); }
    Zombie* AddZombieInRow(ZombieType, int, int, bool) { ++spawnedZombies; return nullptr; }
    int GridToPixelX(int col, int) { return col * 80; }
    int GridToPixelY(int, int row) { return row * 100; }
    Plant* GetTopPlantAt(int col, int row, int) {
        return planted[col][row] ? &plant : nullptr;
    }
    GridItem* AddAGraveStone(int col, int row) {
        mGridItems.storage.emplace_back();
        GridItem* item = &mGridItems.storage.back();
        item->mGridX = col; item->mGridY = row;
        mGridItems.push_back(item);
        ++mGridItems.mSize;
        return item;
    }
    static int MakeRenderOrder(RenderLayer layer, int row, int offset) {
        return row * 10000 + static_cast<int>(layer) + offset;
    }
    bool CanAddGraveStoneAt(int, int);
    bool SpawnRandomGrave();
    void SpawnAdventureWaveGrave();
    bool RowCanHaveZombies(int);
    bool RowCanHaveZombieType(int, ZombieType);
    bool IsZombieTypePoolOnly(ZombieType);
    void TestFlagSpawn(ZombieType, int);
};
struct Zombie {
    static constexpr int ZOMBIE_WAVE_UI = -1;
    LawnApp* mApp;
    Board* mBoard;
    ZombieType mZombieType = ZOMBIE_ZAMBONI;
    ZombiePhase mZombiePhase = PHASE_ZOMBIE_NORMAL;
    CataclysmZombieRole mCataclysmRole = CataclysmZombieRole::NONE;
    bool mHasHead = true, mMindControlled = false, mFlatTires = false;
    bool mVariant = true, mCataclysmFootballGiga = false;
    bool dead = false, immobilized = false;
    bool mDead = false, mCataclysmReinforcementsReleased = false;
    int mCataclysmBucketDepth = -1, eliteReleases = 0;
    int mFromWave = 1, mZombieAge = 1, mRow = 2, mY = 230, mRenderOrder = 0;
    int mCataclysmGraveCounter = 0, mBodyHealth = 1350, mBodyMaxHealth = 1350;
    int mHelmMaxHealth = 0, mShieldMaxHealth = 0;
    int mCataclysmBalanceRevision = 1;
    int mTargetCol = -1, animUpdates = 0;
    float mPosX = 500, mPosY = 230, mAltitude = 0;
    bool IsDeadOrDying() { return dead; }
    bool IsImmobilizied() { return immobilized; }
    bool IsBouncingPogo() { return false; }
    bool ZombieNotWalking() { return immobilized; }
    void UpdateAnimSpeed() { ++animUpdates; }
    void SquishAllInSquare(int, int, int, bool) {}
    bool RaiseCataclysmGrave(int) { return false; }
    void ApplyDayVariantArt() {}
    void SetRow(int);
    float GetPosYBasedOnRow(int row) { return row * 100.0f + 30.0f; }
    void UpdateCataclysmAbilities();
    void UpdateFlagGraveTrail();
    void TestStats();
    void ReleaseCataclysmReinforcements(bool = false);
    void FinishCataclysmRetreat();
    void DieNoLoot() { dead = mDead = true; }
    int GetBobsledPosition() { return 0; }
    void SpawnElitePassengers() { ++eliteReleases; }
    static bool ZombieTypeCanGoInPool(ZombieType);
    static bool ZombieTypeCanGoOnHighGround(ZombieType);
};
"""
harness += "\n".join(
    block(board, marker)
    for marker in (
        "bool Board::CanAddGraveStoneAt(",
        "bool Board::SpawnRandomGrave()",
        "void Board::SpawnAdventureWaveGrave()",
        "bool Board::RowCanHaveZombies(",
        "bool Board::IsZombieTypePoolOnly(",
        "bool Board::RowCanHaveZombieType(",
    )
)
harness += "\n".join(
    block(zombie, marker)
    for marker in (
        "bool Zombie::ZombieTypeCanGoInPool(",
        "bool Zombie::ZombieTypeCanGoOnHighGround(",
        "void Zombie::SetRow(",
        "void Zombie::UpdateFlagGraveTrail()",
    )
)
harness += "\nnamespace Cataclysm {\n" + active_roster + variants + "\n"
harness += "\n".join(
    block(tuning, marker)
    for marker in (
        "bool HasZombieAbilities(",
        "const Variant* FindVariant(",
        "bool VariantAllowed(",
        "const Variant& ConeThrowerVariant()",
        "const Variant* ActiveVariant(",
        "int VariantChance(",
        "ZombieVariantRoll RollVariant(",
        "int FlagSpeedPercent(",
        "static float BaseWalkMultiplier(",
        "float WalkMultiplier(",
    )
)
harness += "\n}\n" + block(abilities, "void Zombie::UpdateCataclysmAbilities()")
harness += "\n" + block(abilities, "void Zombie::ReleaseCataclysmReinforcements(")
harness += "\n" + block(abilities, "void Zombie::FinishCataclysmRetreat()")
harness += r"""
void Board::TestFlagSpawn(ZombieType theZombieType, int theFromWave) {
    Zombie value{mApp, this};
    Zombie* aZombie = &value;
    Cataclysm::ZombieVariantRoll aVariant;
""" + flag_spawn + r"""
}
void Zombie::TestStats() {
    const auto* aVariant = Cataclysm::ActiveVariant(*this);
    const bool aRegularAdventure = Cataclysm::HasZombieAbilities(mBoard);
    switch (mZombieType) {
""" + zamboni_stats + r"""
    default: break;
    }
}

void MigrateZamboni(Board* theBoard, Zombie* aZombie) {
""" + block(save, "if (aZombie->mZombieType == ZOMBIE_ZAMBONI && aZombie->mCataclysmBalanceRevision < 6") + r"""
}

int main() {
    for (GameMode mode : {GAMEMODE_ADVENTURE, GAMEMODE_VASEBREAKER_VERSUS}) {
        Board wreck;
        wreck.app.mGameMode = mode;
        for (bool variant : {false, true}) for (bool allowBucketSplit : {false, true}) {
            Zombie vehicle{wreck.mApp, &wreck};
            vehicle.mVariant = variant;
            vehicle.ReleaseCataclysmReinforcements(allowBucketSplit);
            assert(wreck.spawnedZombies == 0 && wreck.mGridItems.empty());
        }
        Zombie legacyDriver{wreck.mApp, &wreck};
        legacyDriver.mZombieType = ZOMBIE_NORMAL;
        legacyDriver.mCataclysmRole = CataclysmZombieRole::ZAMBONI_DRIVER;
        legacyDriver.FinishCataclysmRetreat();
        assert(legacyDriver.dead && wreck.spawnedZombies == 0);
    }
    Board sledBoard;
    Zombie sled{sledBoard.mApp, &sledBoard};
    sled.mZombieType = ZOMBIE_BOBSLED;
    sled.ReleaseCataclysmReinforcements();
    assert(sled.eliteReleases == 1);

    Board firstColumn;
    for (int row = 0; row < MAX_GRID_SIZE_Y; ++row) {
        firstColumn.mGridSquareType[0][row] = row % 3 == 0 ? GRIDSQUARE_GRASS :
            (row % 3 == 1 ? GRIDSQUARE_HIGH_GROUND : GRIDSQUARE_POOL);
        assert(!firstColumn.CanAddGraveStoneAt(0, row));
    }
    assert(!firstColumn.SpawnRandomGrave());
    assert(firstColumn.mGridItems.empty());

    Board water;
    water.mGridSquareType[0][2] = GRIDSQUARE_POOL;
    water.mGridSquareType[1][2] = GRIDSQUARE_POOL;
    water.mGridSquareType[2][2] = GRIDSQUARE_POOL;
    water.mGridSquareType[3][2] = GRIDSQUARE_POOL;
    water.TestFlagSpawn(ZOMBIE_FLAG, 0);
    assert(water.mGridItems.empty());
    for (int i = 0; i < 3; ++i) assert(water.SpawnRandomGrave());
    assert(water.mGridItems.size() == 3 && water.mEnableGraveStones);
    for (auto* grave : water.mGridItems) {
        assert(grave->mGridX >= 1);
        assert(grave->mGridY == 2 && grave->particles == 1);
        assert(!water.CanAddGraveStoneAt(grave->mGridX, grave->mGridY));
    }
    assert(!water.SpawnRandomGrave());

    Board blocked;
    blocked.mGridSquareType[0][0] = GRIDSQUARE_GRASS;
    blocked.mGridSquareType[1][0] = GRIDSQUARE_HIGH_GROUND;
    blocked.mGridSquareType[2][2] = GRIDSQUARE_POOL;
    blocked.planted[2][2] = true;
    blocked.AddAGraveStone(0, 0)->mGridItemType = GRIDITEM_CRATER;
    blocked.TestFlagSpawn(ZOMBIE_FLAG, 1);
    assert(blocked.mGridItems.size() == 1);
    assert(blocked.SpawnRandomGrave());
    assert(blocked.mGridItems.size() == 2);
    assert(blocked.mGridItems.back()->mGridX == 1);

    Board capacity;
    capacity.mGridSquareType[1][0] = GRIDSQUARE_GRASS;
    capacity.mGridItems.room = false;
    assert(!capacity.SpawnRandomGrave());
    Board preview;
    preview.mGridSquareType[1][0] = GRIDSQUARE_GRASS;
    preview.TestFlagSpawn(ZOMBIE_FLAG, -1);
    preview.TestFlagSpawn(ZOMBIE_NORMAL, 0);
    assert(preview.mGridItems.empty());
    preview.app.mGameMode = GAMEMODE_CHALLENGE_WHACK_A_ZOMBIE;
    preview.TestFlagSpawn(ZOMBIE_FLAG, 0);
    assert(preview.mGridItems.empty());

    Board wave;
    wave.mGridSquareType[0][2] = GRIDSQUARE_POOL;
    wave.mGridSquareType[1][2] = GRIDSQUARE_POOL;
    wave.SpawnAdventureWaveGrave();
    assert(wave.mGridItems.size() == 1);
    assert(wave.mGridItems.back()->mGridX == 1);
    Board early;
    early.mGridSquareType[1][0] = GRIDSQUARE_GRASS;
    early.mLevel = 13;
    early.SpawnAdventureWaveGrave();
    assert(early.mGridItems.empty());

    Board trail;
    for (int col = 0; col < 5; ++col)
        trail.mGridSquareType[col][2] = GRIDSQUARE_POOL;
    Zombie flag{trail.mApp, &trail};
    flag.mZombieType = ZOMBIE_FLAG;
    flag.mPosX = 0; flag.mZombieAge = 10;
    flag.UpdateFlagGraveTrail();
    assert(trail.mGridItems.empty() && flag.animUpdates == 1);
    flag.mPosX = 80;
    flag.UpdateFlagGraveTrail();
    assert(trail.mGridItems.size() == 1 && flag.animUpdates == 2);
    assert(trail.mGridItems.back()->mGridX == 1);
    flag.UpdateFlagGraveTrail();
    assert(trail.mGridItems.size() == 1);
    trail.planted[2][2] = true;
    flag.mPosX = 160;
    flag.UpdateFlagGraveTrail();
    assert(trail.mGridItems.size() == 1);
    flag.mPosX = 240;
    flag.UpdateFlagGraveTrail();
    assert(trail.mGridItems.size() == 2);
    assert(trail.mGridItems.back()->mGridX == 3);
    flag.immobilized = true; flag.mPosX = 320;
    flag.UpdateFlagGraveTrail();
    assert(trail.mGridItems.size() == 2);

    Board land;
    for (int level : {23, 24, 25}) {
        land.mLevel = level;
        int bucketVariants = 0;
        for (choice = 0; choice < 100; ++choice)
            bucketVariants += Cataclysm::RollVariant(land, ZOMBIE_PAIL).variant;
        assert(bucketVariants == (level == 24 ? 0 : 22));
        Zombie bucket{land.mApp, &land};
        bucket.mZombieType = ZOMBIE_PAIL;
        assert((Cataclysm::ActiveVariant(bucket) != nullptr) == (level != 24));
        assert(Cataclysm::VariantAllowed(&land, ZOMBIE_TRAFFIC_CONE));
        assert(Cataclysm::VariantAllowed(&land, ZOMBIE_ZAMBONI));
    }
    land.mLevel = 21;
    Zombie ice{land.mApp, &land};
    for (bool variant : {false, true}) {
        ice.mVariant = variant;
        assert(std::abs(Cataclysm::WalkMultiplier(ice) - 6.5f) < 0.0001f);
    }
    ice.TestStats();
    assert(ice.mBodyHealth == 2000);
    Zombie regular{land.mApp, &land};
    regular.mVariant = false;
    regular.TestStats();
    assert(regular.mBodyHealth == 1350);
    for (int revision : {0, 1, 2, 3, 4, 5, 6}) for (int previousMax : {1350, 2362}) {
        Zombie saved{land.mApp, &land};
        const int oldMultiplier = revision < 2 ? 1 : revision == 2 ? 3 : 2;
        saved.mVariant = previousMax == 2362;
        const int newMax = saved.mVariant ? 2000 : 1350;
        saved.mCataclysmBalanceRevision = revision;
        saved.mBodyMaxHealth = revision == 6 ? newMax :
            revision == 5 ? (saved.mVariant ? 4300 : 2500) :
            revision == 4 ? (saved.mVariant ? 3600 : 1800) : previousMax * oldMultiplier;
        saved.mBodyHealth = saved.mBodyMaxHealth / 2;
        MigrateZamboni(&land, &saved);
        assert(saved.mBodyMaxHealth == newMax && saved.mBodyHealth == newMax / 2);
        assert(saved.mCataclysmBalanceRevision == 6);
        MigrateZamboni(&land, &saved);
        assert(saved.mBodyMaxHealth == newMax && saved.mBodyHealth == newMax / 2);
    }
    Zombie nearlyDead{land.mApp, &land};
    nearlyDead.mCataclysmBalanceRevision = 2;
    nearlyDead.mVariant = false;
    nearlyDead.mBodyHealth = 1; nearlyDead.mBodyMaxHealth = 4050;
    MigrateZamboni(&land, &nearlyDead);
    assert(nearlyDead.mBodyHealth == 1 && nearlyDead.mBodyMaxHealth == 1350);
    int variantCount = 0;
    for (choice = 0; choice < 100; ++choice)
        variantCount += Cataclysm::RollVariant(land, ZOMBIE_ZAMBONI).variant;
    assert(variantCount == 15);
    choice = 0;

    ice.mZombieAge = 99;
    ice.UpdateCataclysmAbilities();
    assert(ice.mRow == 2);
    ice.mZombieAge = 100;
    ice.UpdateCataclysmAbilities();
    assert(ice.mRow == 1 && ice.mPosY == 130 && ice.mY == 130);
    assert(ice.mPosX == 500);
    ice.mRow = 2; choice = 1;
    ice.mZombieAge = 200;
    ice.UpdateCataclysmAbilities();
    assert(ice.mRow == 3);
    Zombie clock{land.mApp, &land};
    for (int tick = 1; tick <= 300; ++tick) {
        int previous = clock.mRow;
        clock.mZombieAge = tick;
        clock.UpdateCataclysmAbilities();
        assert((clock.mRow != previous) == (tick % 100 == 0));
    }

    for (int guard = 0; guard < 5; ++guard) {
        Zombie stopped{land.mApp, &land};
        stopped.mZombieAge = 100;
        if (guard == 0) stopped.mFlatTires = true;
        if (guard == 1) stopped.immobilized = true;
        if (guard == 2) stopped.mMindControlled = true;
        if (guard == 3) stopped.dead = true;
        if (guard == 4) stopped.mVariant = false;
        stopped.UpdateCataclysmAbilities();
        assert(stopped.mRow == 2);
    }
    Board pool;
    pool.mPlantRow[2] = pool.mPlantRow[3] = PLANTROW_POOL;
    pool.mPlantRow[5] = PLANTROW_NORMAL;
    Zombie edge{pool.mApp, &pool};
    edge.mRow = 1; edge.mZombieAge = 100;
    edge.UpdateCataclysmAbilities();
    assert(edge.mRow == 0);
    edge.mRow = 4;
    edge.UpdateCataclysmAbilities();
    assert(edge.mRow == 5);
    edge.UpdateCataclysmAbilities();
    assert(edge.mRow == 4);
    pool.mPlantRow[5] = PLANTROW_HIGH_GROUND;
    edge.UpdateCataclysmAbilities();
    assert(edge.mRow == 4);

    land.app.mGameMode = GAMEMODE_CHALLENGE_WHACK_A_ZOMBIE;
    land.app.whack = true;
    land.mLevel = 0;
    assert(Cataclysm::VariantAllowed(&land, ZOMBIE_ZAMBONI));
    assert(Cataclysm::WalkMultiplier(ice) == 6.5f);
    land.mCurrentWave = 0;
    land.mGridSquareType[1][0] = GRIDSQUARE_GRASS;
    const auto previousGraves = land.mGridItems.size();
    land.SpawnAdventureWaveGrave();
    assert(land.mGridItems.size() == previousGraves + 1);
    std::cout << "Passed: first-column graves blocked, water graves in other columns, "
                 "restored walking Flag trails, 6.5x Zombonis with 1350/2000 health and one-time save migration, "
                 "15% Black Ice rolls and one-second legal adjacent-lane switches.\n";
}
"""

with tempfile.TemporaryDirectory(prefix="water-grave-zamboni-test-") as directory:
    executable = str(Path(directory) / "gameplay-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness,
        text=True,
        check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
