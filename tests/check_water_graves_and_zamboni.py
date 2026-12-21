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
constexpr int SOUND_BALLOON_POP = 1;
bool TestBit(unsigned flags, int bit) { return (flags & (1U << bit)) != 0; }
enum ZombieAttackType { ATTACKTYPE_CHEW, ATTACKTYPE_DRIVE_OVER };
struct Board;
struct Plant;
""" + block((root / "src/Lawn/Plant.h").read_text(), "class PlantHazard") + r""";
int choice = 0;
int Rand(int count) { assert(count > 0); return choice % count; }
namespace Sexy { int Rand(int count) { return ::Rand(count); } }
struct Rect {
    int mX, mY, mWidth, mHeight;
    Rect(int x = 0, int y = 0, int width = 42, int height = 115)
        : mX(x), mY(y), mWidth(width), mHeight(height) {}
};
int GetRectOverlap(const Rect& a, const Rect& b) {
    return std::min(a.mX+a.mWidth,b.mX+b.mWidth)-std::max(a.mX,b.mX);
}
int logs = 0;
void PvzpLogLn(const char*) { ++logs; }
void PvzpTraceWithoutSpamming(const char*) { ++logs; }
struct Plant {
    bool mDead = false, mSquished = false;
    SeedType mSeedType = SEED_PEASHOOTER;
    SeedType mImitaterType = SEED_NONE;
    int mPlantHealth=5000,mRecentlyEatenCountdown=0,mEatenFlashCountdown=0;
    bool IsInPlay() { return true; }
    bool NotOnGround() { return mDead||mSquished; }
    bool IsPumpkinShell() const;
    void Die() { mDead=true; }
    int mPlantCol = 2, mRow = 2;
    Rect GetPlantRect() { return {mPlantCol * 80 + 10, mRow * 100, 60, 80}; }
    bool IsSpiky() { return false; }
    void Squish() { mDead = mSquished = true; }
};
struct Zombie;
struct Board;
struct Zombies : std::vector<Zombie*> {
    Board* board = nullptr;
    std::vector<Zombie> storage;
    Zombies();
    Zombie* DataArrayAlloc();
};
struct GridItem {
    bool mDead = false;
    int mGridX = 0, mGridY = 0;
    GridItemType mGridItemType = GRIDITEM_GRAVESTONE;
    int particles = 0;
    int mGridItemCounter = 0, mRenderOrder = 0, mTransparentCounter = 0, mSunCount = 0;
    int mBungeeGraveSpawnCooldown = 0;
    float mPosX = 0, mPosY = 0;
    void AddGraveStoneParticles() { ++particles; }
    void GridItemDie() { mDead = true; }
    void Update() {}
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
    GameScenes mGameScene = SCENE_PLAYING;
    bool whack = false;
    int graveParticles = 0;
    int pops = 0;
    void PlaySample(int sound) { assert(sound == SOUND_BALLOON_POP); ++pops; }
    void AddPvzpParticle(int, int, int, ParticleEffect) { ++graveParticles; }
    bool IsAdventureMode() { return mGameMode == GAMEMODE_ADVENTURE; }
    bool IsWhackAZombieLevel() { return whack; }
    bool IsSurvivalMode() { return false; }
    bool IsIZombieLevel() { return false; }
};
struct Challenge {
    int mSurvivalStage = 0;
    GridItem* IZombieGetBrainTarget(Zombie*) { return nullptr; }
    void IZombieSquishBrain(GridItem*) { assert(false); }
};
struct Board {
    LawnApp app;
    LawnApp* mApp = &app;
    int mLevel = 21, mCurrentWave = 10, mNumWaves = 20;
    int spawnedZombies = 0;
    int mPlantsEaten = 0;
    std::vector<bool> bungeePayloadRises;
    int addAttempts = 0, failAt = -1;
    bool room = true;
    bool mZombieAllowed[NUM_ZOMBIE_TYPES]{};
    Zombies mZombies;
    std::vector<Plant*> mPlants;
    Board();
    bool HasRoomForZombies(unsigned count) { return room && mZombies.size() + count <= 64; }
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
    bool StageHasRoof() { return false; }
    void SpawnZombiesFromSky() { assert(false); }
    void SpawnZombiesFromPool() {}
    void SpawnZombiesFromGraves();
    void UpdateGridItems();
    int GetNumWavesPerSurvivalStage() { return 10; }
    int PixelToGridX(int x, int) { return x < 0 ? -1 : std::min(x / 80, 8); }
    int PixelToGridXKeepOnBoard(int x, int y) { return std::clamp(PixelToGridX(x, y), 0, 8); }
    Zombie* AddZombieInRow(ZombieType, int, int, bool = false, int = -1);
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
    GridItem* GetGraveStoneAt(int col, int row) {
        for (auto* item : mGridItems)
            if (!item->mDead && item->mGridItemType == GRIDITEM_GRAVESTONE &&
                item->mGridX == col && item->mGridY == row) return item;
        return nullptr;
    }
    Zombie* SpawnZombieFromGrave(int, int, int, bool rise = true) {
        bungeePayloadRises.push_back(rise);
        return nullptr;
    }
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
    ZombieHeight mZombieHeight = HEIGHT_ZOMBIE_NORMAL;
    CataclysmZombieRole mCataclysmRole = CataclysmZombieRole::NONE;
    bool mHasHead = true, mMindControlled = false, mFlatTires = false;
    bool mVariant = true, mCataclysmFootballGiga = false;
    bool dead = false, immobilized = false;
    bool mDead = false, mCataclysmReinforcementsReleased = false;
    int mCataclysmBucketDepth = -1, eliteReleases = 0;
    int mFromWave = 1, mZombieAge = 1, mRow = 2, mX = 0, mY = 230, mRenderOrder = 0;
    int mCataclysmGraveCounter = 0, mBodyHealth = 1350, mBodyMaxHealth = 1350;
    int mFlyingHealth = 20, mJustGotShotCounter = 0, mCataclysmCactusBalloonHits = 0;
    int mHelmMaxHealth = 0, mShieldMaxHealth = 0;
    int mCataclysmBalanceRevision = 1;
    int mTargetCol = -1, animUpdates = 0;
    ZombieID mRelatedZombieID = ZOMBIEID_NULL;
    float mPosX = 500, mPosY = 230, mAltitude = 0;
    Rect mZombieRect{36,0,42,115}, mZombieAttackRect{10,-13,133,140};
    HelmType mHelmType = HELMTYPE_NONE;
    int mHelmHealth = 0, deaths = 0;
    bool mInPool = false, mCataclysmDolphinEnteredPool = false, plantAliveAtDeath = false;
    void ZombieInitialize(int row, ZombieType type, bool variant, Zombie*, int wave) {
        mRow = row; mZombieType = type; mVariant = variant; mFromWave = wave;
        if (type == ZOMBIE_BOBSLED) mZombiePhase = PHASE_BOBSLED_SLIDING;
    }
    void StartWalkAnim(int) {}
    void PlayZombieReanim(const char*, ReanimLoopType, int, float) {}
    void CheckForPool() { mInPool = mBoard->mPlantRow[mRow] == PLANTROW_POOL && mZombieType != ZOMBIE_BALLOON; }
    bool CanTargetPlant(Plant*, ZombieAttackType) { return true; }
    Rect GetZombieAttackRect() { return {static_cast<int>(mPosX)+10,0,133,140}; }
    void CheckSquish(ZombieAttackType);
    void CheckForZombieStep();
    bool UpdateZamboniDeployment(bool = false);
    Zombie* SpawnRosterPassenger(ZombieType, int, int = -1);
    void ZamboniDeath(unsigned flags) {
        assert(flags == 0);
        for (auto* p : mBoard->mPlants)
            if (p->mPlantCol == 2 && p->mRow == mRow && !p->mDead) plantAliveAtDeath = true;
        ++deaths; DieNoLoot();
    }
    void UpdateZombiePosition() { mPosX -= 3.2f; CheckForZombieStep(); }
    void CheckIfPreyCaught() {}
    void MoveAndDeploy();
    bool IsDeadOrDying() { return dead; }
    bool IsImmobilizied() { return immobilized; }
    bool IsBouncingPogo() { return false; }
    bool ZombieNotWalking() { return immobilized; }
    void UpdateAnimSpeed() { ++animUpdates; }
    void SquishAllInSquare(int, int, ZombieAttackType, bool = false);
    bool RaiseCataclysmGrave(int) { return false; }
    bool CrushSquareAndRaiseGrave(int, int, int);
    bool DeliverCataclysmBungee();
    void LandFlyer(unsigned);
    int TakeFlyingDamage(int, unsigned);
    void TestBungeeLanding();
    void ApplyDayVariantArt() {}
    void SetRow(int);
    float GetPosYBasedOnRow(int row) { return row * 100.0f + 30.0f; }
    void UpdateCataclysmAbilities();
    void UpdateFlagGraveTrail();
    void TestStats();
    void ReleaseCataclysmReinforcements(bool = false);
    void FinishCataclysmRetreat();
    void DieNoLoot() { dead = mDead = true; }
    void DieWithLoot() { ++deaths; DieNoLoot(); }
    int GetBobsledPosition() { return 0; }
    void SpawnElitePassengers();
    static bool ZombieTypeCanGoInPool(ZombieType);
    static bool ZombieTypeCanGoOnHighGround(ZombieType);
};
Zombies::Zombies() { storage.reserve(128); }
Board::Board() { mZombieAllowed[ZOMBIE_NORMAL] = true; mZombies.board = this; }
Zombie* Zombies::DataArrayAlloc() {
    assert(storage.size() < storage.capacity());
    storage.emplace_back();
    auto* value = &storage.back();
    value->mBoard = board; value->mApp = board->mApp;
    push_back(value); return value;
}
Zombie* Board::AddZombieInRow(ZombieType type, int row, int wave, bool variant, int col) {
    if (++addAttempts == failAt) return nullptr;
    ++spawnedZombies;
    auto* value = mZombies.DataArrayAlloc();
    value->ZombieInitialize(row,type,variant,nullptr,wave); value->mTargetCol = col;
    return value;
}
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
        "void Zombie::CheckSquish(",
        "void Zombie::CheckForZombieStep()",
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
harness += "\n" + block(zombie, "void Zombie::SquishAllInSquare(")
harness += "\n" + block(abilities, "bool Zombie::CrushSquareAndRaiseGrave(")
harness += "\n" + block(abilities, "bool Zombie::DeliverCataclysmBungee()")
harness += "\n" + block(zombie, "void Zombie::LandFlyer(")
harness += "\n" + block(zombie, "int Zombie::TakeFlyingDamage(")
harness += "\n" + block(board, "void Board::SpawnZombiesFromGraves()")
harness += "\n" + block(board, "void Board::UpdateGridItems()")
plant_source = (root / "src/Lawn/Plant.cpp").read_text()
harness += "\n".join(block(plant_source, marker) for marker in (
    "bool Plant::IsPumpkinShell()", "bool PlantHazard::Protect(Plant*", "bool PlantHazard::Protect(int",
))
harness += r"""
struct SaveReader {
    bool atEnd = false;
    bool AtEnd() { return atEnd; }
};
struct SaveContext {
    bool mReading = false, mFailed = false;
    SaveReader reader;
    SaveReader* mReader = &reader;
    int value = 0;
    void SyncInt32(int& field) {
        if (mReading) field = value;
        else value = field;
    }
};
void SyncGraveCooldown(SaveContext& theContext, GridItem& theItem) {
""" + block(block(save, "static void SyncGridItemTailPortable("),
            "if (!theContext.mReading || !theContext.mReader->AtEnd())") + "\n}\n"
harness += "\nvoid Zombie::TestBungeeLanding() {\n" + block(
    block(zombie, "void Zombie::BungeeLanding()"), "if (mFromWave >= 0 && !mMindControlled"
) + "\n}\n"
harness += "\n" + block(abilities, "void Zombie::ReleaseCataclysmReinforcements(")
harness += "\n" + block(abilities, "void Zombie::FinishCataclysmRetreat()")
harness += "\n".join(block(abilities, marker) for marker in (
    "void PlaceReinforcement(", "Zombie* Zombie::SpawnRosterPassenger(",
    "bool Zombie::UpdateZamboniDeployment(", "void Zombie::SpawnElitePassengers()",
))
playing = block(zombie, "void Zombie::UpdatePlaying()")
harness += "\nvoid Zombie::MoveAndDeploy() {\n" + playing[
    playing.index("\t\tUpdateZombiePosition();"):playing.index("\t\tCheckForPool();")
] + "\n}\n"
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
    for (bool variant : {false,true}) for (bool shield : {false,true}) for (int col : {0,4,8})
        for (auto terrain : {GRIDSQUARE_GRASS,GRIDSQUARE_POOL,GRIDSQUARE_HIGH_GROUND})
        for (auto obstacle : {GRIDITEM_NONE,GRIDITEM_CRATER,GRIDITEM_LADDER,GRIDITEM_GRAVESTONE}) {
            Board lawn;
            lawn.mGridSquareType[col][2] = terrain;
            if (terrain == GRIDSQUARE_POOL) lawn.mPlantRow[2] = PLANTROW_POOL;
            Plant lower, upper, pumpkin, spikes, neighbor;
            lower.mSeedType = SEED_FLOWERPOT; pumpkin.mSeedType = shield?SEED_PUMPKINSHELL:SEED_WALLNUT;
            spikes.mSeedType = SEED_SPIKEROCK;
            for (auto* p : {&lower,&upper,&pumpkin,&spikes}) p->mPlantCol = col;
            neighbor.mPlantCol = col == 8 ? 7 : col + 1;
            lawn.mPlants = {&lower,&upper,&pumpkin,&spikes,&neighbor};
            GridItem* old = nullptr;
            if (obstacle != GRIDITEM_NONE) {
                old = lawn.AddAGraveStone(col,2); old->mGridItemType = obstacle;
                old->mBungeeGraveSpawnCooldown = 723;
            }
            Zombie balloon{lawn.mApp,&lawn}; balloon.mZombieType = ZOMBIE_BALLOON;
            balloon.mVariant = variant; balloon.mZombiePhase = PHASE_BALLOON_FLYING;
            balloon.mPosX = col * 80 + 40 - 60;
            balloon.LandFlyer(0U);
            assert(lower.mDead==!shield && upper.mDead==!shield && pumpkin.mDead==!shield && spikes.mDead==!shield && !neighbor.mDead);
            assert(pumpkin.mPlantHealth==(shield?2500:5000) && lawn.mPlantsEaten == (shield?0:4));
            auto* grave = lawn.GetGraveStoneAt(col,2);
            assert((grave!=nullptr)==(!shield||obstacle==GRIDITEM_GRAVESTONE));
            if(grave) assert(grave->mBungeeGraveSpawnCooldown==(obstacle==GRIDITEM_GRAVESTONE?723:0));
            assert(lawn.bungeePayloadRises.empty() && lawn.app.pops == 1);
            assert(balloon.mDead == (terrain == GRIDSQUARE_POOL));
            assert(balloon.mZombiePhase == PHASE_BALLOON_POPPING);
            if (terrain != GRIDSQUARE_POOL) assert(balloon.mZombieHeight == HEIGHT_FALLING);
            if (old) assert(old->mDead == (!shield && obstacle != GRIDITEM_GRAVESTONE));
            Plant replacement; replacement.mPlantCol = col; lawn.mPlants.push_back(&replacement);
            balloon.LandFlyer(0U);
            assert(!replacement.mDead && lawn.mPlantsEaten == (shield?0:4) && lawn.app.pops == 1);
            assert(std::count_if(lawn.mGridItems.begin(),lawn.mGridItems.end(),[](auto* item) {
                return !item->mDead && item->mGridItemType == GRIDITEM_GRAVESTONE;
            }) == (!shield||obstacle == GRIDITEM_GRAVESTONE ? 1 : 0));
        }
    {
        Board lawn; Zombie balloon{lawn.mApp,&lawn};
        balloon.mZombieType = ZOMBIE_BALLOON; balloon.mZombiePhase = PHASE_BALLOON_FLYING;
        balloon.mFlyingHealth = 100;
        balloon.mPosX = 140;
        for (int hit = 1; hit <= 8; ++hit) {
            assert(balloon.TakeFlyingDamage(14,1U << DAMAGE_CACTUS) == (hit==8 ? 12 : 0));
            assert((lawn.GetGraveStoneAt(2,2) != nullptr) == (hit == 8));
            assert(balloon.mZombiePhase == (hit < 8 ? PHASE_BALLOON_FLYING : PHASE_BALLOON_POPPING));
        }
    }
    for (int excluded = 0; excluded < 8; ++excluded) {
        Board lawn; Plant plant; lawn.mPlants = {&plant};
        Zombie balloon{lawn.mApp,&lawn}; balloon.mZombieType = ZOMBIE_BALLOON;
        balloon.mZombiePhase = PHASE_BALLOON_FLYING; balloon.mPosX = 140;
        if (excluded == 0) balloon.mMindControlled = true;
        if (excluded == 1) balloon.mFromWave = -1;
        if (excluded == 2) lawn.app.mGameMode = GAMEMODE_SURVIVAL_NORMAL_STAGE_1;
        if (excluded == 3) balloon.mZombieHeight = HEIGHT_GETTING_BUNGEE_DROPPED;
        if (excluded == 4) balloon.mPosX = -70;
        if (excluded == 5) balloon.mPosX = 800;
        if (excluded == 6) balloon.mZombiePhase = PHASE_BALLOON_WALKING;
        balloon.LandFlyer(excluded == 7 ? 1U << DAMAGE_DOESNT_LEAVE_BODY : 0U);
        assert(!plant.mDead && lawn.mGridItems.empty() && !lawn.mEnableGraveStones);
    }
    {
        Board lawn; Plant plant; lawn.mPlants = {&plant}; lawn.mGridItems.room = false;
        Zombie balloon{lawn.mApp,&lawn}; balloon.mZombieType = ZOMBIE_BALLOON;
        balloon.mZombiePhase = PHASE_BALLOON_FLYING; balloon.mPosX = 140;
        const int before = logs;
        balloon.LandFlyer(0U);
        assert(plant.mDead && logs == before + 1 && lawn.mGridItems.empty());
        assert(balloon.mZombiePhase == PHASE_BALLOON_POPPING);
    }
    for (bool variant : {false,true}) for (int col : {0,4})
        for (auto terrain : {GRIDSQUARE_GRASS,GRIDSQUARE_POOL,GRIDSQUARE_HIGH_GROUND})
        for (auto obstacle : {GRIDITEM_NONE,GRIDITEM_CRATER,GRIDITEM_LADDER,GRIDITEM_GRAVESTONE}) {
            Board lawn;
            lawn.mGridSquareType[col][2] = terrain;
            Plant lower, upper; lower.mPlantCol = upper.mPlantCol = col;
            lawn.mPlants = {&lower,&upper};
            GridItem* old = nullptr;
            if (obstacle != GRIDITEM_NONE) {
                old = lawn.AddAGraveStone(col,2); old->mGridItemType = obstacle;
            }
            if (col == 0) assert(!lawn.CanAddGraveStoneAt(col,2));
            Zombie bungee{lawn.mApp,&lawn}; bungee.mZombieType = ZOMBIE_BUNGEE;
            bungee.mVariant = variant; bungee.mTargetCol = col; bungee.mZombiePhase = PHASE_BUNGEE_DIVING;
            bungee.TestBungeeLanding();
            assert(lower.mDead && upper.mDead && lawn.mEnableGraveStones);
            assert(lawn.GetGraveStoneAt(col,2) && bungee.mZombiePhase == PHASE_BUNGEE_RISING);
            assert(lawn.GetGraveStoneAt(col,2)->mBungeeGraveSpawnCooldown ==
                (obstacle == GRIDITEM_GRAVESTONE ? 0 : 1500));
            assert(lawn.bungeePayloadRises.empty());
            if (old) assert(old->mDead == (obstacle != GRIDITEM_GRAVESTONE));
            assert(std::count_if(lawn.mGridItems.begin(),lawn.mGridItems.end(),[](auto* item) {
                return !item->mDead && item->mGridItemType == GRIDITEM_GRAVESTONE;
            }) == 1);
        }
    {
        Board lawn;
        Zombie bungee{lawn.mApp,&lawn}; bungee.mZombieType = ZOMBIE_BUNGEE;
        bungee.mVariant = false; bungee.mTargetCol = 2;
        assert(bungee.DeliverCataclysmBungee());
        auto* grave = lawn.GetGraveStoneAt(2,2);
        for (int tick = 0; tick < 100; ++tick) lawn.UpdateGridItems();
        lawn.SpawnZombiesFromGraves();
        assert(grave->mGridItemCounter == 100 && lawn.bungeePayloadRises.empty());
        for (int tick = 100; tick < 1499; ++tick) lawn.UpdateGridItems();
        assert(grave->mGridItemCounter == 100 && grave->mBungeeGraveSpawnCooldown == 1);
        lawn.SpawnZombiesFromGraves();
        assert(lawn.bungeePayloadRises.empty());
        lawn.app.mGameScene = SCENE_MENU; lawn.UpdateGridItems();
        assert(grave->mBungeeGraveSpawnCooldown == 1);
        lawn.app.mGameScene = SCENE_PLAYING; lawn.award = true; lawn.UpdateGridItems();
        assert(grave->mBungeeGraveSpawnCooldown == 1);
        lawn.award = false; lawn.UpdateGridItems();
        assert(grave->mBungeeGraveSpawnCooldown == 0 && lawn.bungeePayloadRises.empty());
        lawn.SpawnZombiesFromGraves();
        assert(lawn.bungeePayloadRises == std::vector<bool>{true});
        for (int tick = 0; tick < 100; ++tick) lawn.UpdateGridItems();
        assert(grave->mBungeeGraveSpawnCooldown == 0);
    }
    {
        Board lawn;
        auto* grave = lawn.AddAGraveStone(4,2); grave->mGridItemCounter = 100;
        lawn.SpawnZombiesFromGraves();
        assert(lawn.bungeePayloadRises == std::vector<bool>{true});
        SaveContext writer; grave->mBungeeGraveSpawnCooldown = 723;
        SyncGraveCooldown(writer,*grave);
        GridItem loaded;
        SaveContext reader; reader.mReading = true; reader.value = writer.value;
        SyncGraveCooldown(reader,loaded);
        assert(!reader.mFailed && loaded.mBungeeGraveSpawnCooldown == 723);
        GridItem legacy; reader.reader.atEnd = true;
        SyncGraveCooldown(reader,legacy);
        assert(legacy.mBungeeGraveSpawnCooldown == 0);
        for (int invalid : {-1,1501}) {
            reader.reader.atEnd = false; reader.mFailed = false; reader.value = invalid;
            SyncGraveCooldown(reader,loaded);
            assert(reader.mFailed);
        }
    }
    {
        Board lawn; lawn.mGridItems.room = false;
        Zombie bungee{lawn.mApp,&lawn}; bungee.mZombieType = ZOMBIE_BUNGEE;
        bungee.mTargetCol = 0; bungee.mZombiePhase = PHASE_BUNGEE_DIVING;
        bungee.TestBungeeLanding(); bungee.TestBungeeLanding();
        assert(bungee.mZombiePhase == PHASE_BUNGEE_DIVING && lawn.bungeePayloadRises.empty());
        lawn.mGridItems.room = true; bungee.TestBungeeLanding();
        assert(bungee.mZombiePhase == PHASE_BUNGEE_RISING && lawn.bungeePayloadRises.empty());
    }
    for (bool variant : {false,true}) {
        Board lawn; Plant plant; lawn.mPlants = {&plant};
        Zombie carrier{lawn.mApp,&lawn}; carrier.mZombieType = ZOMBIE_BUNGEE;
        carrier.mTargetCol = 2; carrier.mVariant = variant;
        carrier.mRelatedZombieID = static_cast<ZombieID>(1);
        carrier.TestBungeeLanding();
        assert(!plant.mDead && lawn.mGridItems.empty() && lawn.bungeePayloadRises.empty());
    }
    for (GameMode mode : {GAMEMODE_ADVENTURE,GAMEMODE_CHALLENGE_WAR_AND_PEAS,GAMEMODE_VASEBREAKER_VERSUS}) {
        for (bool variant : {false,true}) for (bool water : {false,true}) for (int row = 0; row < (water ? 6 : 5); ++row) {
            Board cargo; cargo.app.mGameMode = mode;
            if (water) {
                cargo.mPlantRow[2] = cargo.mPlantRow[3] = PLANTROW_POOL;
                cargo.mPlantRow[5] = PLANTROW_NORMAL;
            }
            assert(cargo.RowCanHaveZombieType(row,ZOMBIE_ZAMBONI));
            Plant target; target.mRow = row; cargo.mPlants = {&target};
            cargo.mZombieAllowed[ZOMBIE_TRAFFIC_CONE] = true;
            cargo.mZombieAllowed[ZOMBIE_PAIL] = true;
            cargo.mZombieAllowed[ZOMBIE_ZAMBONI] = cargo.mZombieAllowed[ZOMBIE_BOSS] = true;
            Zombie vehicle{cargo.mApp,&cargo}; vehicle.mVariant = variant; vehicle.mRow = row;
            const float trigger = cargo.GridToPixelX(2,row) + 40.0f - 60.0f;
            vehicle.mPosX = trigger + 0.01f;
            assert(!vehicle.UpdateZamboniDeployment(true) && !target.mDead && cargo.mZombies.empty());
            vehicle.mPosX = trigger;
            assert(vehicle.UpdateZamboniDeployment(true));
            assert(vehicle.mDead && vehicle.deaths == 1 && vehicle.mCataclysmReinforcementsReleased);
            assert(target.mDead && !vehicle.plantAliveAtDeath && cargo.mZombies.size() == 4);
            std::array<std::pair<int,int>,4> expected{{
                {2,row > 0 ? row-1 : row+1}, {2,row < (water ? 5 : 4) ? row+1 : row-1},
                {1,row}, {3,row}}};
            if (water && row == 1) expected[1] = {2,0};
            if (water && row == 2) expected.fill({2,1});
            if (water && row == 3) expected.fill({2,4});
            if (water && row == 4) expected[0] = {2,5};
            for (int i = 0; i < 4; ++i) {
                auto* passenger = cargo.mZombies[i];
                assert(passenger->mZombieType == ZOMBIE_DOOR);
                assert(!passenger->mVariant && passenger->mFromWave == vehicle.mFromWave);
                assert(passenger->mRow == expected[i].second);
                const float center = passenger->mPosX + passenger->mZombieRect.mX + passenger->mZombieRect.mWidth / 2.0f;
                assert(center == cargo.GridToPixelX(expected[i].first,passenger->mRow) + 40);
                assert(passenger->mX == static_cast<int>(passenger->mPosX) && passenger->mY == passenger->mPosY);
            }
            assert(!vehicle.UpdateZamboniDeployment(true) && cargo.mZombies.size() == 4 && vehicle.deaths == 1);
        }
        Board eligibility; eligibility.app.mGameMode = mode;
        eligibility.mPlantRow[2] = eligibility.mPlantRow[3] = PLANTROW_POOL;
        for (int wave : {0,4,5,10}) for (int row : {2,3}) {
            eligibility.mCurrentWave = wave;
            assert(eligibility.RowCanHaveZombieType(row,ZOMBIE_ZAMBONI) == (wave >= 5));
            assert(eligibility.RowCanHaveZombieType(row,ZOMBIE_NORMAL) == (wave >= 5));
            assert(!eligibility.RowCanHaveZombieType(row,ZOMBIE_CATAPULT));
        }
        eligibility.mPlantRow[1] = PLANTROW_HIGH_GROUND;
        assert(!eligibility.RowCanHaveZombieType(1,ZOMBIE_ZAMBONI));
        assert(!eligibility.RowCanHaveZombieType(-1,ZOMBIE_ZAMBONI));
        assert(!eligibility.RowCanHaveZombieType(6,ZOMBIE_ZAMBONI));
        eligibility.mPlantRow[3] = PLANTROW_DIRT;
        assert(!eligibility.RowCanHaveZombieType(3,ZOMBIE_ZAMBONI));
        eligibility.app.mGameMode = GAMEMODE_CHALLENGE_ZEN_GARDEN;
        assert(!eligibility.RowCanHaveZombieType(2,ZOMBIE_ZAMBONI));
    }
    for (int roll = 0; roll < 3; ++roll) {
        Board cargo; cargo.mZombieAllowed[ZOMBIE_TRAFFIC_CONE] = cargo.mZombieAllowed[ZOMBIE_PAIL] = true;
        choice = roll;
        Zombie vehicle{cargo.mApp,&cargo}; vehicle.mPosX = 140;
        assert(vehicle.UpdateZamboniDeployment(true));
        for (auto* passenger : cargo.mZombies) assert(passenger->mZombieType == ZOMBIE_DOOR);
    }
    choice = 0;
    {
        Board cargo; cargo.mZombieAllowed[ZOMBIE_NORMAL] = false; cargo.mZombieAllowed[ZOMBIE_BOBSLED] = true;
        std::fill(std::begin(cargo.mIceTimer),std::end(cargo.mIceTimer),3000);
        Zombie vehicle{cargo.mApp,&cargo}; vehicle.mPosX = 140;
        vehicle.SpawnElitePassengers();
        assert(cargo.mZombies.size() == 4 && cargo.addAttempts == 0);
        for (auto* passenger : cargo.mZombies)
            assert(passenger->mZombieType == ZOMBIE_BOBSLED && passenger->mZombiePhase == PHASE_ZOMBIE_NORMAL &&
                   passenger->mHelmHealth == 0 && passenger->mAltitude == 0);
    }
    Board full; full.room = false; Plant crush; full.mPlants = {&crush};
    Zombie waiting{full.mApp,&full}; waiting.mPosX = 141;
    waiting.MoveAndDeploy();
    assert(!waiting.mDead && crush.mDead && full.mZombies.empty());
    const float stoppedAt = waiting.mPosX;
    assert(waiting.UpdateZamboniDeployment(true) && waiting.mPosX == stoppedAt);
    full.room = true;
    assert(waiting.UpdateZamboniDeployment(true) && waiting.mDead && full.mZombies.size() == 4);

    Board failure; failure.failAt = 3;
    Zombie retry{failure.mApp,&failure}; retry.mPosX = 140;
    assert(retry.UpdateZamboniDeployment(true) && !retry.mDead && !retry.mCataclysmReinforcementsReleased);
    for (auto* passenger : failure.mZombies) assert(passenger->mDead);
    assert(retry.UpdateZamboniDeployment(true) && retry.mDead && retry.deaths == 1);
    assert(std::ranges::count_if(failure.mZombies,[](Zombie* z) { return !z->mDead; }) == 4);
    Board emptyRoster; emptyRoster.mZombieAllowed[ZOMBIE_NORMAL] = false;
    emptyRoster.mZombieAllowed[ZOMBIE_ZAMBONI] = emptyRoster.mZombieAllowed[ZOMBIE_BOSS] = true;
    Zombie fallback{emptyRoster.mApp,&emptyRoster}; fallback.mPosX = 140;
    assert(fallback.UpdateZamboniDeployment(true) && emptyRoster.mZombies.size() == 4);
    for (auto* passenger : emptyRoster.mZombies) assert(passenger->mZombieType == ZOMBIE_DOOR);
    {
        Board waterOnly;
        std::fill(std::begin(waterOnly.mPlantRow),std::end(waterOnly.mPlantRow),PLANTROW_POOL);
        Zombie vehicle{waterOnly.mApp,&waterOnly}; vehicle.mPosX = 140;
        const int logged = logs;
        assert(vehicle.UpdateZamboniDeployment(true) && logs > logged && waterOnly.mZombies.size() == 4);
        for (auto* passenger : waterOnly.mZombies)
            assert(passenger->mZombieType == ZOMBIE_DOOR && !passenger->mVariant);
    }
    for (int guard = 0; guard < 8; ++guard) {
        Board cargo; Zombie vehicle{cargo.mApp,&cargo}; vehicle.mPosX = 140;
        if (guard == 0) vehicle.mDead = true;
        if (guard == 1) vehicle.dead = true;
        if (guard == 2) vehicle.mMindControlled = true;
        if (guard == 3) vehicle.mFromWave = -1;
        if (guard == 4) cargo.award = true;
        if (guard == 5) cargo.app.mGameMode = GAMEMODE_CHALLENGE_ZEN_GARDEN;
        if (guard == 6) vehicle.mZombieType = ZOMBIE_CATAPULT;
        if (guard == 7) vehicle.immobilized = true;
        assert(!vehicle.UpdateZamboniDeployment(true) && cargo.mZombies.empty());
    }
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
    assert(sledBoard.mZombies.size() == 4 && sled.mCataclysmReinforcementsReleased);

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
        assert(std::abs(Cataclysm::WalkMultiplier(ice) - 8.0f) < 0.0001f);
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
    choice = 0;
    edge.mRow = 1; edge.mZombieAge = 100;
    edge.UpdateCataclysmAbilities();
    assert(edge.mRow == 0);
    edge.mRow = 1; choice = 1;
    edge.UpdateCataclysmAbilities();
    assert(edge.mRow == 2);
    edge.UpdateCataclysmAbilities();
    assert(edge.mRow == 3);
    edge.UpdateCataclysmAbilities();
    assert(edge.mRow == 4);
    edge.UpdateCataclysmAbilities();
    assert(edge.mRow == 5);
    edge.UpdateCataclysmAbilities();
    assert(edge.mRow == 4);
    pool.mPlantRow[5] = PLANTROW_HIGH_GROUND;
    edge.UpdateCataclysmAbilities();
    assert(edge.mRow == 3);
    pool.mPlantRow[3] = PLANTROW_DIRT;
    edge.mRow = 4;
    edge.UpdateCataclysmAbilities();
    assert(edge.mRow == 4);

    land.app.mGameMode = GAMEMODE_CHALLENGE_WHACK_A_ZOMBIE;
    land.app.whack = true;
    land.mLevel = 0;
    assert(Cataclysm::VariantAllowed(&land, ZOMBIE_ZAMBONI));
    assert(Cataclysm::WalkMultiplier(ice) == 8.0f);
    land.mCurrentWave = 0;
    land.mGridSquareType[1][0] = GRIDSQUARE_GRASS;
    const auto previousGraves = land.mGridItems.size();
    land.SpawnAdventureWaveGrave();
    assert(land.mGridItems.size() == previousGraves + 1);
    std::cout << "Passed: regular grave restrictions preserved; Bungees leave graves on every target, replace craters/ladders and kill plant layers without immediate payloads, including formerly variant saves; new graves skip ambushes for exactly 1500 active ticks with saved cooldowns; full-array retry and ambush exemption; "
                 "column-3 Zomboni deployment after real crushing checks; four regular Screen Doors regardless of roster, edge/terrain redirects, water-only delivery, unchanged Elite Sled cargo, capacity wait/retry and no early-death cargo; restored walking Flag trails, 8x Zombonis with 1350/2000 health and one-time save migration, "
                 "water-lane Zomboni eligibility and deployment, unchanged early-pool/high-ground/inactive-row restrictions, 15% Black Ice rolls and one-second legal adjacent-lane switches across pool banks.\n";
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
