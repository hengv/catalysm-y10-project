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
zombie = (root / "src/Lawn/Zombie.cpp").read_text()
board = (root / "src/Lawn/Board.cpp").read_text()
tuning = (root / "src/Lawn/Cataclysm.cpp").read_text()
abilities = (root / "src/Lawn/CataclysmZombie.cpp").read_text()
challenge = (root / "src/Lawn/Challenge.cpp").read_text()
save = (root / "src/Lawn/System/SaveGame.cpp").read_text()
instant_bite = zombie.index("\tconst bool aInstantBite = mZombieType == ZOMBIE_SNORKEL")
bite_damage = zombie[instant_bite:zombie.index("\tthePlant->mRecentlyEatenCountdown", instant_bite)]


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
#include <array>
#include <cassert>
#include <cmath>
#include <iostream>
#include <ranges>
#include <vector>
""" + block(header, "enum PlantOnBungeeState :") + ";\n" + block(header, "enum PlantWeapon :") + r""";
constexpr int MAX_GRID_SIZE_X = 9, MAX_GRID_SIZE_Y = 6;
#define PVZP_ASSERT(condition) assert(condition)
enum ZombieAttackType { ATTACKTYPE_CHEW, ATTACKTYPE_DRIVE_OVER };
void PvzpTraceWithoutSpamming(const char*) {}
constexpr float PI = 3.14159265358979323846f;
struct Rect { int mX, mY, mWidth, mHeight; };
int GetRectOverlap(Rect a, Rect b) {
    return std::min(a.mX+a.mWidth,b.mX+b.mWidth)-std::max(a.mX,b.mX);
}
int teleportRoll=0;
int Rand(int limit) { assert(limit==5); return teleportRoll; }
struct Graphics { float mScaleX = 1, mScaleY = 1; };
struct SeedDraw { float x, y, scaleX, scaleY; };
struct Board;
struct LawnApp;
struct Plant;
""" + block(header, "class PlantHazard") + r""";
struct Zombie {
    Board* mBoard=nullptr;
    LawnApp* mApp=nullptr;
    int mRow = 2, mY = 200, mFromWave = 1, col = 4;
    int mX=500, mRenderOrder=0, stoppedEating=0;
    float mPosX=500,mPosY=200;
    ZombiePhase mZombiePhase=PHASE_ZOMBIE_NORMAL;
    bool ender=true, mHasHead=true, frozen=false;
    int health = 1000000, damage = 0, hits = 0;
    bool mDead = false, dying = false, mMindControlled = false, damageable = true;
    Rect GetZombieRect() { return {80 + col * 80 + 20,mY,40,100}; }
    bool IsDeadOrDying() { return dying || mDead; }
    bool IsImmobilizied() { return frozen; }
    Rect GetZombieAttackRect() { return {mX+50,mY,20,115}; }
    float GetPosYBasedOnRow(int row) { return row*100 + mPosX*0.1f; }
    void StopEating() { ++stoppedEating; }
    void TryEnderTeleport();
    void SquishAllInSquare(int,int,ZombieAttackType,bool=false);
    void TestGargSmash(Plant*);
    bool CrushSquareAndRaiseGrave(int,int,int=0);
    bool EffectedByDamage(unsigned flags) { assert(flags == 127); return damageable; }
    void TakeDamage(int value, unsigned flags) {
        assert(flags == 0);
        damage += value; health -= value; ++hits;
    }
};
struct Plant;
struct LawnApp {
    int teleportParticles=0;
    void AddPvzpParticle(float,float,int,ParticleEffect effect) {
        assert(effect==PARTICLE_STAR_SPLAT); ++teleportParticles;
    }
    GameMode mGameMode = GAMEMODE_ADVENTURE;
    bool IsAdventureMode() { return mGameMode == GAMEMODE_ADVENTURE; }
    bool IsWhackAZombieLevel() { return mGameMode == GAMEMODE_CHALLENGE_WHACK_A_ZOMBIE; }
    bool IsScaryPotterLevel() { return mGameMode == GAMEMODE_VASEBREAKER_VERSUS; }
    bool IsWallnutBowlingLevel() { return mGameMode == GAMEMODE_CHALLENGE_WALLNUT_BOWLING; }
};
struct Board {
    LawnApp app;
    LawnApp* mApp = &app;
    BackgroundType mBackground = BACKGROUND_1_DAY;
    int mLevel = 1;
    bool amplified = false;
    int mMainCounter = 0, mPlantsEaten = 0;
    struct GridItem {
        bool mDead=false;
        int mGridX=4,mGridY=2,mBungeeGraveSpawnCooldown=0;
        GridItemType mGridItemType=GRIDITEM_LADDER;
        void GridItemDie() { mDead=true; }
        void AddGraveStoneParticles() {}
    };
    struct Items : std::vector<GridItem*> { bool DataArrayCanFit(int) { return true; } } mGridItems;
    GridItem grave;
    bool mEnableGraveStones=false, hasGrave=false;
    GridItem* GetGraveStoneAt(int,int) { return hasGrave?&grave:nullptr; }
    GridItem* AddAGraveStone(int,int) { hasGrave=true; return &grave; }
    std::vector<Plant*> mPlants;
    std::vector<Zombie*> mZombies;
    int GridToPixelX(int col, int) { return 80 + col * 80; }
    int PixelToGridX(int x, int) { return x < 80 ? -1 : std::clamp((x - 80) / 80,0,8); }
    void KillAllPlantsInRadius(int,int,int);
};
using GridItem = Board::GridItem;
struct Challenge {
    Board* mBoard;
    void GraveDangerSpawnGraveAt(int,int);
};
namespace Cataclysm {
bool IsEnderConehead(const Zombie& z) { return z.ender; }
int PlantDamage(const Board*,int damage) { return damage; }
""" + tuning[tuning.index("constexpr World VANILLA"):tuning.index("// Add a seed")] + \
tuning[tuning.index("constexpr std::array ACTIVE_PLANT_MODS"):tuning.index("constexpr std::array ADVENTURE_VARIANTS")] + \
block(tuning, "constexpr auto PLANTS") + "();\n" + \
"\n".join(block(tuning, marker) for marker in (
    "const World& ForBoard(", "bool HasZombieAbilities(",
    "const PlantTuning* FindPlantTuning(", "const PlantTuning* PlantTuningFor(",
)) + r"""
}
struct Definition { int mLaunchRate = 150; };
struct Plant {
    Board* mBoard;
    LawnApp* mApp;
    SeedType mSeedType = SEED_TALLNUT;
    SeedType mImitaterType = SEED_NONE;
    int mPlantCol = 4, mRow = 2, mPlantHealth = 8000;
    int mPlantMaxHealth = 8000;
    int mLaunchCounter = 0, mRecentlyEatenCountdown = 0, mEatenFlashCountdown = 0, deaths = 0;
    PlantOnBungeeState mOnBungeeState = NOT_ON_BUNGEE;
    bool mDead = false, mIsAsleep = false, airborne = false, onBoard = true, mSquished=false;
    explicit Plant(Board* board) : mBoard(board), mApp(board->mApp) { ApplyNutHealthBalance(); }
    void ApplyNutHealthBalance();
    bool IsPumpkinShell() const;
    static inline std::vector<SeedDraw> draws;
    bool IsOnBoard() { return onBoard; }
    bool IsInPlay() { return onBoard; }
    bool NotOnGround() { return mDead || airborne || mSquished; }
    Rect GetPlantRect() { return {80 + mPlantCol*80,mRow*100,80,100}; }
    void Die() { mDead = true; ++deaths; }
    bool IsSpiky() { return false; }
    void SpikeRockTakeDamage() { mPlantHealth-=50; }
    void Squish();
    int DamageWithScaredyPulse(int damage) const { return damage * (mBoard->amplified ? 2 : 1); }
    static Definition GetPlantDefinition(SeedType type) { assert(type == SEED_PEASHOOTER); return {}; }
    static void DrawSeedType(Graphics* g, SeedType seed, SeedType imitater, DrawVariation variation, float x, float y) {
        assert(seed == SEED_WALLNUT && imitater == SEED_NONE && variation == DrawVariation::VARIATION_NORMAL);
        draws.push_back({x,y,g->mScaleX,g->mScaleY});
    }
    void TakeDamage(int);
    int GetDamageRangeFlags(PlantWeapon);
    void UpdateTallnut(int);
    void DrawTallnutOrbit(Graphics*, float);
};
"""
harness += "\n".join(block(source, marker) for marker in (
    "bool Plant::IsPumpkinShell()", "bool PlantHazard::Protect(Plant*", "bool PlantHazard::Protect(int",
    "void Plant::ApplyNutHealthBalance()",
    "void Plant::TakeDamage(", "int Plant::GetDamageRangeFlags(", "void Plant::UpdateTallnut(", "void Plant::DrawTallnutOrbit(",
))
harness += "\n" + block(zombie, "void Zombie::TryEnderTeleport()") + "\n"
harness += "\n" + block(zombie, "void Zombie::SquishAllInSquare(")
harness += "\n" + block(abilities, "bool Zombie::CrushSquareAndRaiseGrave(")
harness += "\n" + block(challenge, "void Challenge::GraveDangerSpawnGraveAt(")
garg = block(zombie, "void Zombie::UpdateZombieGargantuar()")
garg = garg[garg.index("\t\t\t\t\tconst bool aProtected"):
            garg.index("\t\t\t\t\tif (!mMindControlled")]
harness += "\nvoid Zombie::TestGargSmash(Plant* aPlant) {\n" + garg + "\n}\n"
squish = block(source, "void Plant::Squish()")
harness += "\n" + squish[:squish.index("\n\tif (mSeedType == SEED_WALLNUT")] + "\n mSquished=true;\n}\n"
harness += "\n" + block(board, "bool GetCircleRectOverlap(") + "\n" + block(board, "void Board::KillAllPlantsInRadius(")
health_save = block(save, "static void SyncPlantTailPortable(")
health_save = health_save[health_save.index("\ttheContext.SyncInt32(thePlant.mPlantHealth)"):
                          health_save.index("\ttheContext.SyncInt32(thePlant.mSubclass)")]
harness += r"""
struct HealthContext {
    bool reading=false; size_t index=0; std::vector<int> values;
    void SyncInt32(int& value) {
        if(reading) value=values.at(index++);
        else values.push_back(value);
    }
};
void SyncHealth(HealthContext& theContext, Plant& thePlant) {
""" + health_save + "\n}\n"
harness += r"""
void Bite(Plant* thePlant, ZombieType mZombieType) {
    constexpr int DAMAGE_PER_EAT = 4;
    const int mFromWave = 1;
    const bool mMindControlled = false;
    Board* mBoard = thePlant->mBoard;
""" + bite_damage + "\n}\n"
harness += r"""
int main() {
    for (float x : {430.0f,460.0f,490.5f,500.0f,510.0f}) {
        Board lawn; Plant guard{&lawn}, shell{&lawn}; shell.mSeedType=SEED_PUMPKINSHELL;
        lawn.mPlants={&shell,&guard};
        Zombie cone; cone.mBoard=&lawn; cone.mApp=lawn.mApp;
        cone.mPosX=x; cone.mX=static_cast<int>(x);
        cone.TryEnderTeleport();
        assert(cone.mPosX==x && cone.mX==static_cast<int>(x) && cone.mPosY==200);
        assert(cone.stoppedEating==0 && lawn.app.teleportParticles==0);
    }
    for (int exception=0;exception<8;++exception) {
        Board lawn; Plant guard{&lawn}; lawn.mPlants={&guard};
        Zombie cone; cone.mBoard=&lawn; cone.mApp=lawn.mApp;
        if(exception==0) guard.mDead=true;
        if(exception==1) guard.mPlantHealth=0;
        if(exception==2) guard.airborne=true;
        if(exception==3) guard.onBoard=false;
        if(exception==4) guard.mRow=1;
        if(exception==5) guard.mSeedType=SEED_WALLNUT;
        if(exception==6) guard.mPlantCol=1;
        if(exception==7) guard.mPlantCol=7;
        cone.TryEnderTeleport();
        assert(cone.mPosX==420 && cone.mX==420 && cone.mPosY==242 && cone.mY==242);
        assert(cone.stoppedEating==1 && lawn.app.teleportParticles==2);
    }
    for(int disabled=0;disabled<7;++disabled) {
        Board lawn; Zombie cone; cone.mBoard=&lawn; cone.mApp=lawn.mApp;
        if(disabled==0) cone.ender=false;
        if(disabled==1) cone.mHasHead=false;
        if(disabled==2) cone.mMindControlled=true;
        if(disabled==3) cone.dying=true;
        if(disabled==4) cone.frozen=true;
        if(disabled==5) cone.mZombiePhase=PHASE_ZOMBIE_DYING;
        if(disabled==6) teleportRoll=1;
        cone.TryEnderTeleport();
        assert(cone.mPosX==500 && cone.stoppedEating==0 && lawn.app.teleportParticles==0);
        teleportRoll=0;
    }
    for (auto seed : {SEED_TALLNUT,SEED_WALLNUT,SEED_PUMPKINSHELL}) {
        Board lawn; Plant saved{&lawn}; saved.mSeedType = seed;
        const int oldMax = seed == SEED_TALLNUT ? 8000 : 4000;
        const int newMax = seed == SEED_TALLNUT ? 12000 : seed == SEED_PUMPKINSHELL ? 5000 : 6000;
        for (int health : {1,oldMax/2,oldMax}) {
            saved.mDead = false;
            saved.mPlantHealth = health; saved.mPlantMaxHealth = oldMax;
            saved.ApplyNutHealthBalance();
            const int expected = std::max(1,health*newMax/oldMax);
            assert(saved.mPlantMaxHealth == newMax && saved.mPlantHealth == expected);
            saved.TakeDamage(1); saved.ApplyNutHealthBalance();
            assert(saved.mPlantHealth == expected-1 && saved.mPlantMaxHealth == newMax);
        }
        for (auto seed : {SEED_PUMPKINSHELL,SEED_IMITATER}) for (int health : {5000,3500,2500,1000,1})
        for (int path=0;path<8;++path) for (bool shellFirst : {false,true}) {
            Board lawn; Plant shell{&lawn}, inside{&lawn}, support{&lawn}, guard{&lawn};
            shell.mSeedType=seed; shell.mImitaterType=SEED_PUMPKINSHELL;
            shell.mPlantHealth=health; shell.mPlantMaxHealth=5000;
            inside.mSeedType=SEED_SUNFLOWER; inside.mPlantHealth=300;
            support.mSeedType=SEED_FLOWERPOT; support.mPlantHealth=300;
            guard.mPlantCol=3;
            lawn.mPlants=shellFirst?std::vector<Plant*>{&shell,&inside,&support,&guard}:
                std::vector<Plant*>{&inside,&support,&shell,&guard};
            const int guardHealth=guard.mPlantHealth;
            Zombie attacker; attacker.mBoard=&lawn;
            Challenge graves{&lawn};
            auto attack = [&] {
                if(path==0) attacker.SquishAllInSquare(4,2,ATTACKTYPE_CHEW,true);
                if(path==1) lawn.KillAllPlantsInRadius(440,250,10);
                if(path==2) assert(attacker.CrushSquareAndRaiseGrave(4,2,1500));
                if(path==3) graves.GraveDangerSpawnGraveAt(4,2);
                if(path==4) inside.Squish();
                if(path==5) {
                    PlantHazard hazard(&lawn);
                    for(Plant* plant:lawn.mPlants)
                        if(plant->mPlantCol==4 && !hazard.Protect(plant)) plant->Squish();
                }
                if(path==6) Bite(&inside,ZOMBIE_SNORKEL);
                if(path==7) attacker.TestGargSmash(&inside);
            };
            attack();
            assert(shell.mPlantHealth==std::max(0,health-2500));
            assert(shell.mDead==(health<=2500) && !shell.mSquished);
            assert(!inside.mDead && !inside.mSquished && inside.mPlantHealth==300);
            assert(!support.mDead && !support.mSquished && support.mPlantHealth==300);
            assert(guard.mPlantHealth==guardHealth && !lawn.hasGrave);
            if(health>2500) {
                attack();
                assert(shell.mDead && !inside.mDead && !inside.mSquished && !lawn.hasGrave);
            }
            attack(); // A subsequent independent hazard is not blocked by a dead shell.
            if(path==1 || path==3) assert(inside.mDead);
            else if(path==6) assert(inside.mPlantHealth==0);
            else assert(inside.mSquished);
            if(path==2 || path==3) assert(lawn.hasGrave);
        }
        for(auto seed:{SEED_PUMPKINSHELL,SEED_IMITATER}) {
            Board lawn; Plant shell{&lawn}; shell.mSeedType=seed;
            shell.mImitaterType=SEED_PUMPKINSHELL;
            shell.mPlantHealth=2000; shell.mPlantMaxHealth=4000;
            HealthContext old; SyncHealth(old,shell);
            Plant resumed{&lawn}; resumed.mSeedType=seed; resumed.mImitaterType=SEED_PUMPKINSHELL;
            old.reading=true; SyncHealth(old,resumed); resumed.ApplyNutHealthBalance();
            assert(resumed.mPlantHealth==2500 && resumed.mPlantMaxHealth==5000);
            resumed.ApplyNutHealthBalance(); assert(resumed.mPlantHealth==2500);
            lawn.mPlants={&resumed}; assert(PlantHazard(&lawn).Protect(4,2));
            assert(resumed.mDead && resumed.mPlantHealth==0);
            shell.mPlantHealth=5000; shell.mPlantMaxHealth=5000;
            lawn.mPlants={&shell}; assert(PlantHazard(&lawn).Protect(4,2));
            HealthContext current; SyncHealth(current,shell);
            resumed.mDead=false; current.reading=true; SyncHealth(current,resumed);
            resumed.ApplyNutHealthBalance(); lawn.mPlants={&resumed};
            assert(resumed.mPlantHealth==2500 && resumed.mPlantMaxHealth==5000);
            assert(PlantHazard(&lawn).Protect(4,2) && resumed.mDead);
        }
        for(int state=0;state<6;++state) {
            Board lawn; Plant shell{&lawn}; shell.mSeedType=SEED_PUMPKINSHELL;
            shell.mPlantHealth=5000; lawn.mPlants={&shell};
            if(state==0) shell.mDead=true;
            if(state==1) shell.mPlantHealth=0;
            if(state==2) shell.airborne=true;
            if(state==3) shell.onBoard=false;
            if(state==4) shell.mSquished=true;
            if(state==5) lawn.app.mGameMode=GAMEMODE_CHALLENGE_ZEN_GARDEN;
            assert(!PlantHazard(&lawn).Protect(4,2));
        }
        {
            Board lawn; Plant shell{&lawn},guard{&lawn};
            shell.mSeedType=SEED_PUMPKINSHELL; shell.mPlantHealth=5000;
            lawn.mPlants={&shell}; shell.TakeDamage(40); assert(shell.mPlantHealth==4960);
            lawn.mPlants.push_back(&guard); shell.TakeDamage(40);
            assert(shell.mPlantHealth==4960 && guard.mPlantHealth==11960);
        }
    }
    {
        Board lawn; lawn.app.mGameMode = GAMEMODE_CHALLENGE_WALLNUT_BOWLING;
        Plant nut{&lawn}; nut.mSeedType = SEED_WALLNUT;
        nut.mPlantHealth = nut.mPlantMaxHealth = 4000;
        nut.ApplyNutHealthBalance();
        assert(nut.mPlantHealth == 4000 && nut.mPlantMaxHealth == 4000);
    }
    for (auto mode : {GAMEMODE_ADVENTURE, GAMEMODE_CHALLENGE_WAR_AND_PEAS, GAMEMODE_CHALLENGE_WALLNUT_BOWLING,
                      GAMEMODE_VASEBREAKER_VERSUS, GAMEMODE_CHALLENGE_ZEN_GARDEN,
                      GAMEMODE_SCARY_POTTER_1}) for (int level : {0,1,21,41}) {
        Board lawn; lawn.app.mGameMode = mode; lawn.mLevel = level;
        Plant protector{&lawn}, recipient{&lawn}; Zombie enemy; Graphics graphics;
        recipient.mSeedType = SEED_SUNFLOWER; recipient.mPlantHealth = 300;
        lawn.mPlants = {&protector,&recipient}; lawn.mZombies = {&enemy};
        const bool active = (mode == GAMEMODE_ADVENTURE && level > 0) ||
            mode == GAMEMODE_CHALLENGE_WAR_AND_PEAS || mode == GAMEMODE_CHALLENGE_WALLNUT_BOWLING ||
            mode == GAMEMODE_VASEBREAKER_VERSUS;
        recipient.TakeDamage(40);
        protector.UpdateTallnut(1);
        Plant::draws.clear(); protector.DrawTallnutOrbit(&graphics,0);
        assert(recipient.mPlantHealth == (active ? 300 : 260));
        assert(protector.mPlantHealth == (active ? 11960 : 8000));
        assert(enemy.damage == (active ? 30 : 0));
        assert(Plant::draws.size() == (active ? 3 : 0));
        Plant shell{&lawn}; shell.mSeedType=SEED_PUMPKINSHELL; shell.mPlantHealth=5000;
        lawn.mPlants={&shell}; assert(PlantHazard(&lawn).Protect(4,2)==active);
        assert(shell.mPlantHealth==(active?2500:5000));
    }
    Plant::draws.clear();
    for (int dr = -2; dr <= 2; ++dr) for (int dc = -2; dc <= 2; ++dc) {
        Board board; Plant guard{&board}, target{&board};
        target.mSeedType = SEED_PEASHOOTER; target.mPlantHealth = 300;
        target.mRow += dr; target.mPlantCol += dc; board.mPlants = {&guard,&target};
        target.TakeDamage(40);
        const bool covered = std::abs(dr) <= 1 && std::abs(dc) <= 1;
        assert(target.mPlantHealth == (covered ? 300 : 260));
        assert(guard.mPlantHealth == (covered ? 11960 : 12000));
    }
    Board board; Plant guard{&board}, target{&board}, farther{&board};
    target.mSeedType = SEED_PEASHOOTER; target.mPlantHealth = 300;
    farther.mPlantCol = 3; board.mPlants = {&farther,&guard,&target};
    target.TakeDamage(40);
    assert(guard.mPlantHealth == 11960 && farther.mPlantHealth == 12000);
    guard.mPlantHealth = 15;
    target.TakeDamage(40);
    assert(guard.mDead && guard.deaths == 1 && target.mPlantHealth == 275);
    assert(farther.mPlantHealth == 12000);
    target.TakeDamage(40);
    assert(farther.mPlantHealth == 11960 && target.mPlantHealth == 275);
    farther.TakeDamage(40);
    assert(farther.mPlantHealth == 11920);
    Board bites; Plant shield{&bites}, food{&bites};
    food.mSeedType = SEED_SUNFLOWER; food.mPlantHealth = 300; bites.mPlants = {&shield,&food};
    Bite(&food,ZOMBIE_NORMAL);
    assert(food.mPlantHealth == 300 && shield.mPlantHealth == 11996);
    Bite(&food,ZOMBIE_SNORKEL);
    assert(food.mPlantHealth == 0 && shield.mPlantHealth == 11996);
    food.mPlantHealth = 300;
    bites.KillAllPlantsInRadius(440,250,100);
    assert(shield.mDead && food.mDead && bites.mPlantsEaten == 2);
    for (int invalid = 0; invalid < 7; ++invalid) {
        Board lawn; Plant protector{&lawn}, recipient{&lawn};
        recipient.mSeedType = SEED_SUNFLOWER; recipient.mPlantHealth = 300;
        lawn.mPlants = {&protector,&recipient};
        if (invalid == 0) protector.mDead = true;
        if (invalid == 1) protector.mPlantHealth = 0;
        if (invalid == 2) protector.airborne = true;
        if (invalid == 3) protector.mIsAsleep = true;
        if (invalid == 4) protector.mOnBungeeState = GETTING_GRABBED_BY_BUNGEE;
        if (invalid == 5) protector.onBoard = false;
        if (invalid == 6) lawn.app.mGameMode = GAMEMODE_CHALLENGE_ZEN_GARDEN;
        recipient.TakeDamage(40);
        assert(recipient.mPlantHealth == 260);
    }
    for (bool boosted : {false,true}) {
        Board lawn; lawn.amplified = boosted; Plant attacker{&lawn};
        std::vector<Zombie> targets;
        targets.reserve(25);
        for (int row = 0; row < 5; ++row) for (int col = 2; col < 7; ++col) {
            Zombie z; z.mRow = row; z.col = col;
            targets.push_back(z);
        }
        for (auto& z : targets) lawn.mZombies.push_back(&z);
        for (int tick = 0; tick < 14300; ++tick) attacker.UpdateTallnut(1);
        for (auto& z : targets) {
            const bool inRange = z.mRow >= 1 && z.mRow <= 3 && z.col >= 3 && z.col <= 5;
            const bool front = z.mRow == 2 && z.col == 5;
            assert(z.hits == (inRange ? 100 : 0));
            assert(z.damage == (inRange ? (front ? 4000 : 3000) * (boosted ? 2 : 1) : 0));
        }
    }
    for (int invalid = 0; invalid < 8; ++invalid) {
        Board lawn; Plant attacker{&lawn}; Zombie z; lawn.mZombies = {&z};
        if (invalid == 0) z.mDead = true;
        if (invalid == 1) z.dying = true;
        if (invalid == 2) z.mMindControlled = true;
        if (invalid == 3) z.mFromWave = -1;
        if (invalid == 4) lawn.app.mGameMode = GAMEMODE_CHALLENGE_ZEN_GARDEN;
        if (invalid == 5) attacker.mPlantHealth = 0;
        if (invalid == 6) attacker.mOnBungeeState = GETTING_GRABBED_BY_BUNGEE;
        if (invalid == 7) z.damageable = false;
        attacker.UpdateTallnut(1);
        assert(z.hits == 0);
    }
    for (int col : {0,8}) {
        Board lawn; Plant attacker{&lawn}; attacker.mPlantCol = col;
        Zombie outside; outside.col = col == 0 ? -1 : 9; lawn.mZombies = {&outside};
        attacker.UpdateTallnut(1); assert(outside.hits == 0);
    }
    Board resumed; Plant saved{&resumed}; Zombie z; resumed.mZombies = {&z};
    saved.mLaunchCounter = 2;
    saved.UpdateTallnut(1); assert(z.hits == 0);
    saved.UpdateTallnut(1); assert(z.hits == 1 && saved.mLaunchCounter == 143);
    Graphics graphics; saved.DrawTallnutOrbit(&graphics,7);
    assert(Plant::draws.size() == 3 && graphics.mScaleX == 1 && graphics.mScaleY == 1);
    const auto first = Plant::draws;
    for (auto draw : first) assert(draw.scaleX == 0.5f && draw.scaleY == 0.5f);
    Plant::draws.clear(); resumed.mMainCounter = 36; saved.DrawTallnutOrbit(&graphics,7);
    assert(Plant::draws.size() == 3);
    assert(std::abs(Plant::draws[0].x-20) < 0.001f && std::abs(Plant::draws[0].y-92) < 0.001f);
    Plant::draws.clear(); resumed.mMainCounter = 144; saved.DrawTallnutOrbit(&graphics,7);
    for (int i=0;i<3;++i) {
        assert(std::abs(Plant::draws[i].x-first[i].x) < 0.001f);
        assert(std::abs(Plant::draws[i].y-first[i].y) < 0.001f);
    }
    Plant::draws.clear(); saved.mDead = true; saved.DrawTallnutOrbit(&graphics,7);
    assert(Plant::draws.empty());
    std::cout << "Passed: normal/Imitater Pumpkin 5000-HP proportional migration and saved health; exactly one direct 2500 hit per crush, Garg smash, explosion, Snorkel bite or grave event; all tile layers survive even on shell death, no Tall-nut redirection/overflow/grave, later independent hazards work, ordinary numeric hits and supported-mode gates preserved. Same-lane Tall-nuts block Ender teleport paths, contact and stacked shells without interrupting eating or particles; other lanes, plants and inactive barriers do not block; teleport eligibility preserved. Real Adventure/minigame activation and unsupported-mode exclusions; centered 3x3 Tall-nut protection, nearest-guard selection, no recursive sharing, excess damage, disabled guards; 1.5x vanilla Peashooter DPS throughout the 3x3 including own tile, 2x only directly ahead, amplification, saved cooldown and unchanged 144-tick Wall-nut orbits.\n";
}
"""

with tempfile.TemporaryDirectory(prefix="tallnut-guard-test-") as directory:
    executable = str(Path(directory) / "tallnut-test")
    subprocess.run(
        ["c++", "-std=c++20", "-x", "c++", "-I", str(root / "src"), "-", "-o", executable],
        input=harness, text=True, check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
