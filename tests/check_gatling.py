import argparse
from pathlib import Path
import subprocess
import tempfile


parser = argparse.ArgumentParser()
parser.add_argument("--compile-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
plant = (root / "src/Lawn/Plant.cpp").read_text()
header = (root / "src/Lawn/Plant.h").read_text()
projectile = (root / "src/Lawn/Projectile.cpp").read_text()
projectile_header = (root / "src/Lawn/Projectile.h").read_text()
save = (root / "src/Lawn/System/SaveGame.cpp").read_text()
tuning = (root / "src/Lawn/Cataclysm.cpp").read_text()


def block(text, marker):
    start = text.index(marker)
    opening = text.index("{", start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    return text[start:end]


shooting = block(plant, "void Plant::UpdateShooting()")
volley = block(shooting, "else if (mSeedType == SeedType::SEED_GATLINGPEA)")
ordinary_shot = block(shooting, "else if (mShootingCounter == 1)")
ordinary_shot = block(ordinary_shot[ordinary_shot.rindex("\n\t\telse\n"):], "else")[len("else"):]
repeater_setup = block(plant, "if (mSeedType == SeedType::SEED_REPEATER || mSeedType == SeedType::SEED_SPLITPEA || mSeedType == SeedType::SEED_LEFTPEATER)")
repeater_counter = next(line for line in repeater_setup.splitlines() if "mShootingCounter =" in line)
fire = block(plant, "void Plant::Fire(")
marking = fire[fire.index("\taProjectile->mDamageRangeFlags = GetDamageRangeFlags"):
               fire.index("\n\tif (mSeedType == SeedType::SEED_CABBAGEPULT")]
repeater_tuning = next(line.split("=", 1)[1].strip() for line in tuning.splitlines()
                       if "aPlants[SEED_REPEATER]" in line)
impact = block(projectile, "void Projectile::DoImpact(")
impact_body = impact[impact.index("\tif ((mDamageRangeFlags & CATACLYSM_THREEPEATER)"):
                     impact.index("\n\tfloat aLastPosX")]
save_tail = block(save, "static void SyncPlantTailPortable(")
gatling_save = save_tail[save_tail.rindex("\tif (!theContext.mReading"):-1]
projectile_save = block(save, "static void SyncProjectileTailPortable(")
projectile_save = projectile_save[projectile_save.index("\tif (!theContext.mReading"):-1]
assert "DrawGatlingSpeedMeter(g, aOffsetY);" in block(plant, "void Plant::Draw(")
definition = next(line for line in plant.splitlines() if ".mSeedType = SeedType::SEED_GATLINGPEA," in line)
assert ".mSeedCost = 350," in definition and ".mRefreshTime = 5000," in definition
assert "SEED_GATLINGPEA" not in block(tuning, "const PlantTuning* FindPlantTuning(")
assert "SEED_GATLINGPEA" in block(plant, "bool Plant::IsUpgradableTo(")
cleanup = block(projectile, "void Projectile::Update()")
assert "(mDamageRangeFlags & CATACLYSM_GATLING) == 0" in cleanup[:cleanup.index("mProjectileAge++;")]

harness = r"""
#include "Lawn/Cataclysm.h"
#include <algorithm>
#include <cassert>
#include <cmath>
#include <deque>
#include <format>
#include <iostream>
#include <limits>
#include <string>
#include <vector>
#define PVZP_ASSERT(condition) assert(condition)
""" + block(header, "enum PlantOnBungeeState :") + ";\n" + block(header, "enum PlantState :") + ";\n" + block(header, "enum PlantWeapon :") + r""";
struct Rect { int mX, mY, mWidth, mHeight; };
int GetRectOverlap(Rect a, Rect b) {
    return std::min(a.mX+a.mWidth,b.mX+b.mWidth) - std::max(a.mX,b.mX);
}
struct Color {
    Color(int = 0, int = 0, int = 0, int = 255) {}
    static const Color White;
};
const Color Color::White{};
struct Graphics {
    std::vector<Rect>* draws;
    void SetColor(Color) {}
    void FillRect(int x, int y, int w, int h) { draws->push_back({x,y,w,h}); }
};
std::string meterText;
constexpr int FONT_TINYBOLD = 0;
void PvzpDrawString(Graphics*, std::string text, int, int, int, Color, int) { meterText = text; }
struct Plant;
struct Zombie {
    bool mDead = false, eligible = true, cold = true;
    int mX = 0, mRow = 2, health = 1000, hits = 0;
    ZombieType mZombieType = ZOMBIE_NORMAL;
    ZombiePhase mZombiePhase = PHASE_ZOMBIE_NORMAL;
    bool EffectedByDamage(unsigned) { return eligible; }
    Rect GetZombieRect() { return {mX,0,20,20}; }
    void TakeDamage(int amount, unsigned flags) {
        assert(flags == 0); health -= amount; ++hits;
    }
    bool IsFireResistant() { return false; }
    void RemoveColdEffects() { cold = false; }
};
struct Board {
    int world = 1;
    bool target = true;
    std::vector<Plant*> mPlants;
    std::vector<Zombie*> mZombies;
    int ZombieGetID(Zombie* zombie) {
        return static_cast<int>(std::find(mZombies.begin(), mZombies.end(), zombie) - mZombies.begin()) + 1;
    }
};
struct App {
    void AddPvzpParticle(float, float, int, ParticleEffect) {}
};
namespace Sexy { int Rand(int) { return 0; } }
int Rand(int count) { return Sexy::Rand(count); }
namespace Cataclysm {
const World& ForBoard(const Board* board) {
    static World world{};
    world.number = board->world;
    return world;
}
const PlantTuning* PlantTuningFor(const Board* board, SeedType seed) {
    static const PlantTuning repeater = """ + repeater_tuning + r"""
    return board->world != 0 && seed == SEED_REPEATER ? &repeater : nullptr;
}
bool IsDay(const Board*) { return false; }
""" + block(tuning, "int ScaredyPulseDamage(") + r"""
}
""" + block(projectile_header, "class ProjectileDefinition") + ";\n" + block(projectile, "constinit const ProjectileDefinition gProjectileDefinition[]") + r""";
struct Projectile {
""" + "\n".join(line for line in projectile_header.splitlines() if "static constexpr int CATACLYSM_" in line) + r"""
    Board* mBoard;
    App* mApp;
    int mDamageRangeFlags = 0, mTargetZombieID = 0, mFirstPiercedZombieID = 0, mRow = 2, mRenderOrder = 0, mProjectileAge = 0;
    float mPosX = 0, mPosY = 0, mPosZ = 0, mVelX = 1;
    uint32_t mScaredyPulseStacks = 0;
    ProjectileType mProjectileType = PROJECTILE_PEA;
    bool mDead = false;
    bool PeaAboutToHitTorchwood() { return false; }
    Rect GetProjectileRect() { return {static_cast<int>(mPosX),0,100,20}; }
    Zombie* FindCollisionTarget();
    bool IsSplashDamage(Zombie*);
    unsigned GetDamageFlags(Zombie*) { return 0; }
    const ProjectileDefinition& GetProjectileDef();
    void DoThreepeaterDamage(Zombie*) { assert(false); }
    bool IsZombieHitBySplash(Zombie* zombie) { return zombie->eligible && zombie->mRow == mRow; }
    void DoSplashDamage(Zombie*);
    void Hit(Zombie* theZombie) {
        assert(!mDead);
""" + impact_body + r"""
        mDead = true;
    }
};
""" + "\n".join(block(projectile, marker) for marker in (
    "Zombie* Projectile::FindCollisionTarget()", "bool Projectile::IsSplashDamage(",
    "const ProjectileDefinition& Projectile::GetProjectileDef()", "void Projectile::DoSplashDamage(")) + r"""
struct Plant {
    static constexpr uint32_t ATTACK_RATE_SCALE = 200;
    static constexpr uint32_t GATLING_ACCELERATION_TICKS = 1500, GATLING_IDLE_RESET_TICKS = 500;
    Board* mBoard;
    App* mApp;
    SeedType mSeedType = SEED_GATLINGPEA;
    PlantState mState = STATE_NOTREADY;
    int mRow = 2, mShootingCounter = 0, mLaunchCounter = 0, mLaunchRate = 150;
    int mLaunches = 0, realTicks = 0;
    uint32_t mScaredyPulseStacks = 0, mGatlingFireTicks = 0, mGatlingIdleTicks = 500, remainder = 0;
    bool mDead = false, mSquished = false, onBoard = true, boost = false, paused = false;
    PlantOnBungeeState mOnBungeeState = NOT_ON_BUNGEE;
    std::vector<Projectile> shots;
    std::vector<int> shotTicks;
    bool MakesSun() const { return false; }
    bool ProvidesAttackSpeedBoost() const { return boost; }
    bool IsOnBoard() { return onBoard; }
    bool NotOnGround() { return false; }
    void LaunchThreepeater() { assert(false); }
    void LaunchStarFruit() { assert(false); }
    Zombie* FindTargetZombie(int, PlantWeapon) {
        static Zombie zombie;
        return mBoard->target ? &zombie : nullptr;
    }
    bool FindTargetAndFire(int, PlantWeapon) {
        if (!mBoard->target) return false;
        const auto* aTuning = Cataclysm::PlantTuningFor(mBoard, mSeedType);
        if (mSeedType == SEED_GATLINGPEA) mShootingCounter = 100;
        else {
""" + repeater_counter + r"""
        }
        ++mLaunches; return true;
    }
    unsigned GetDamageRangeFlags(PlantWeapon) { return 1; }
    void Fire(Zombie*, int, PlantWeapon thePlantWeapon) {
        shots.push_back(Projectile{mBoard, mApp});
        shotTicks.push_back(realTicks);
        auto* aProjectile = &shots.back();
""" + marking + r"""
    }
    uint32_t AttackSpeedUnits() const;
    void UpdateShooter();
    void DrawGatlingSpeedMeter(Graphics*, float);
    void UpdateShooting() {
""" + shooting[shooting.index("\tif (NotOnGround()"):shooting.index("\tif (mSeedType ==")] + r"""
        if (false) {}
""" + block(shooting, "else if (aTuning && aTuning->shots > 0)") + "\n" + volley + \
    "\nelse if (mShootingCounter == 1)" + ordinary_shot + r"""
    }
    void Tick() {
        if (paused) return;
        ++realTicks;
        remainder += AttackSpeedUnits();
        const int ticks = remainder / ATTACK_RATE_SCALE;
        remainder %= ATTACK_RATE_SCALE;
        for (int i=0; i<ticks; ++i) UpdateShooting();
        for (int i=0; i<ticks; ++i) UpdateShooter();
    }
};
""" + "\n".join(block(plant, marker) for marker in (
    "uint32_t Plant::AttackSpeedUnits() const",
    "void Plant::UpdateShooter()", "void Plant::DrawGatlingSpeedMeter(")) + r"""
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
void SyncGatling(PortableSaveContext& theContext, Plant& thePlant) {
""" + gatling_save + r"""
}
void SyncEnumU32(PortableSaveContext& context, int& id) {
    uint32_t value = id;
    context.SyncUInt32(value);
    id = value;
}
void SyncProjectileExtras(PortableSaveContext& theContext, Projectile& theProjectile) {
""" + projectile_save + r"""
}
int main() {
    Board board; App app; Plant gun{&board, &app};
    gun.mShootingCounter = 100;
    for (int i=0; i<100; ++i) gun.UpdateShooting();
    assert(gun.shots.size() == 6);
    assert(gun.mShootingCounter == 0);
    assert(gun.mGatlingIdleTicks == 500);
    for (const auto& shot : gun.shots) {
        assert(shot.mDamageRangeFlags & Projectile::CATACLYSM_GATLING);
        assert(shot.mDamageRangeFlags & Projectile::CATACLYSM_PIERCE);
    }

    Plant twin{&board,&app}; twin.boost = true;
    for (int withAura : {0,1}) {
        board.mPlants = withAura ? std::vector<Plant*>{&twin} : std::vector<Plant*>{};
        Plant sustained{&board,&app};
        const uint32_t expectedRate = (withAura ? 222 : 200) * 7 / 5;
        assert(sustained.AttackSpeedUnits() == expectedRate);
        for (int tick=1; tick<=2000; ++tick) {
            sustained.Tick();
            assert(sustained.AttackSpeedUnits() == expectedRate);
        }
        assert(!sustained.shots.empty());
        const int attackTicks = 2000 * expectedRate / Plant::ATTACK_RATE_SCALE;
        assert(sustained.mLaunches == (attackTicks - 1) / sustained.mLaunchRate + 1);
        sustained.paused = true;
        const auto shotsBeforePause = sustained.shots.size();
        for (int tick=0; tick<600; ++tick) sustained.Tick();
        assert(sustained.shots.size() == shotsBeforePause && sustained.AttackSpeedUnits() == expectedRate);
        sustained.paused = false;
        board.target = false;
        for (int tick=0; tick<600; ++tick) sustained.Tick();
        assert(sustained.AttackSpeedUnits() == expectedRate);
        board.target = true;
    }
    board.mPlants.clear();
    for (uint32_t oldRamp : {0, 700, 1500}) for (uint32_t oldIdle : {0, 100, 500}) {
        Plant legacyRate{&board,&app};
        legacyRate.mGatlingFireTicks = oldRamp; legacyRate.mGatlingIdleTicks = oldIdle;
        assert(legacyRate.AttackSpeedUnits() == 280);
    }

    Zombie first, second, third, fourth, immune;
    second.mX = 10; third.mX = 20; fourth.mX = 30; immune.mX = -1; immune.eligible = false;
    board.mZombies = {&immune,&first,&second,&third,&fourth};
    for (int world : {0,1}) for (bool fireball : {false,true}) for (uint32_t stacks : {0,1,20,120,121}) {
        board.world = world;
        for (auto* zombie : board.mZombies) { zombie->health = 1000; zombie->hits = 0; zombie->cold = true; }
        Projectile pea = gun.shots.front();
        pea.mScaredyPulseStacks = stacks;
        if (fireball) pea.mProjectileType = PROJECTILE_FIREBALL;
        assert(!pea.IsSplashDamage(&first));
        assert(pea.FindCollisionTarget() == &first);
        pea.Hit(&first);
        assert(!pea.mDead);
        assert(pea.FindCollisionTarget() == &second);
        Projectile resumed = pea;
        assert(resumed.FindCollisionTarget() == &second);
        PortableSaveContext savedPea; savedPea.mReading = false;
        SyncProjectileExtras(savedPea, resumed);
        Projectile loadedPea = resumed; loadedPea.mFirstPiercedZombieID = 0;
        PortableSaveContext loadPea; loadPea.reader.values = savedPea.output;
        SyncProjectileExtras(loadPea, loadedPea);
        assert(!loadedPea.mDead && loadedPea.FindCollisionTarget() == &second);
        loadedPea.Hit(&second);
        assert(loadedPea.mDead);
        const int expected = ((fireball ? 70 : 35) * (100 + 5 * std::min(stacks, 120U)) + 50) / 100;
        assert(first.health == 1000 - expected && second.health == 1000 - expected && third.health == 1000);
        assert(first.hits == 1 && second.hits == 1 && third.hits == 0 && fourth.hits == 0 && immune.hits == 0);
        if (fireball) assert(!first.cold && !second.cold && third.cold);
    }
    third.health = 1000;
    Projectile ordinary{&board,&app};
    ordinary.Hit(&third); assert(ordinary.mDead && third.health == 980);
    board.world = 1;
    Projectile snowPiercing{&board,&app}; snowPiercing.mDamageRangeFlags = Projectile::CATACLYSM_PIERCE;
    snowPiercing.Hit(&first); assert(!snowPiercing.mDead);
    snowPiercing.Hit(&second); assert(snowPiercing.mDead);

    Plant repeater{&board,&app}; repeater.mSeedType = SEED_REPEATER;
    for (int tick=0; tick<500; ++tick) repeater.Tick();
    assert(repeater.mLaunches == 7 && repeater.shots.size() == 7);
    assert((repeater.shotTicks == std::vector<int>{26,151,176,301,326,451,476}));
    for (const auto& shot : repeater.shots) {
        assert(shot.mDamageRangeFlags & Projectile::CATACLYSM_REPEATER);
        assert(shot.mDamageRangeFlags & Projectile::CATACLYSM_PIERCE);
        assert(shot.mProjectileType == PROJECTILE_PEA);
    }
    for (uint32_t stacks : {0,20}) {
        first.health = second.health = third.health = 1000;
        Projectile pea = repeater.shots.front();
        pea.mScaredyPulseStacks = stacks;
        assert(pea.GetProjectileDef().mDamage == 30);
        assert(pea.FindCollisionTarget() == &first);
        pea.Hit(&first);
        Projectile resumedPea = pea;
        PortableSaveContext writeRepeater; writeRepeater.mReading = false;
        SyncProjectileExtras(writeRepeater, pea);
        PortableSaveContext readRepeater; readRepeater.reader.values = writeRepeater.output;
        SyncProjectileExtras(readRepeater, resumedPea);
        assert(!resumedPea.mDead && resumedPea.FindCollisionTarget() == &second);
        resumedPea.Hit(&second);
        const int expected = stacks == 0 ? 30 : 60;
        assert(resumedPea.mDead && first.health == 1000-expected && second.health == 1000-expected);
        assert(third.health == 1000 && fourth.health == 1000);
    }
    first.health = second.health = third.health = fourth.health = 1000;
    first.cold = true;
    board.mZombies = {&first,&second,&third,&fourth};
    Projectile firePea = repeater.shots.front();
    firePea.mProjectileType = PROJECTILE_FIREBALL;
    assert(firePea.GetProjectileDef().mDamage == 60 && !firePea.IsSplashDamage(&first));
    firePea.Hit(&first);
    assert(!firePea.mDead && firePea.FindCollisionTarget() == &second);
    firePea.Hit(&second);
    assert(firePea.mDead && first.health == 940 && second.health == 940 && third.health == 1000 && fourth.health == 1000 && !first.cold);
    for (const Projectile& templatePea : {repeater.shots.front(),gun.shots.front()}) for (int previousHits : {1, 2}) {
        Projectile olderRepeater = templatePea;
        olderRepeater.mDamageRangeFlags |= Projectile::CATACLYSM_PIERCED;
        olderRepeater.mFirstPiercedZombieID = board.ZombieGetID(&first);
        olderRepeater.mTargetZombieID = board.ZombieGetID(previousHits == 1 ? &first : &second);
        PortableSaveContext olderWrite; olderWrite.mReading = false;
        SyncProjectileExtras(olderWrite, olderRepeater);
        PortableSaveContext olderRead; olderRead.reader.values = olderWrite.output;
        SyncProjectileExtras(olderRead, olderRepeater);
        assert((olderRepeater.mDamageRangeFlags & Projectile::CATACLYSM_PIERCE) == 0);
        assert(olderRepeater.mDead == (previousHits == 2));
        if (previousHits == 1) {
            assert(olderRepeater.FindCollisionTarget() == &second);
            olderRepeater.Hit(&second);
            assert(olderRepeater.mDead && third.health == 1000);
        }
    }
    Projectile legacyPea{&board,&app};
    assert(legacyPea.GetProjectileDef().mDamage == 20);
    legacyPea.mProjectileType = PROJECTILE_FIREBALL;
    assert(legacyPea.GetProjectileDef().mDamage == 40);

    PortableSaveContext writing; writing.mReading = false;
    gun.mGatlingFireTicks = 999; gun.mGatlingIdleTicks = 123;
    SyncGatling(writing,gun);
    Plant loaded{&board,&app}; PortableSaveContext reading;
    reading.reader.values = writing.output; SyncGatling(reading,loaded);
    assert(!reading.mFailed && loaded.mGatlingFireTicks == 999 && loaded.mGatlingIdleTicks == 123);
    PortableSaveContext old; Plant legacy{&board,&app}; SyncGatling(old,legacy);
    assert(!old.mFailed && legacy.mGatlingFireTicks == 0 && legacy.mGatlingIdleTicks == 500);
    assert(loaded.AttackSpeedUnits() == 280 && legacy.AttackSpeedUnits() == 280);
    Projectile oldProjectile{&board,&app}; PortableSaveContext oldProjectileSave;
    oldProjectileSave.reader.values = {0};
    SyncProjectileExtras(oldProjectileSave, oldProjectile);
    assert(oldProjectile.mFirstPiercedZombieID == 0);
    for (auto values : {std::deque<uint32_t>{1501,0}, std::deque<uint32_t>{1,501}}) {
        PortableSaveContext invalid; invalid.reader.values = values; SyncGatling(invalid,legacy);
        assert(invalid.mFailed);
    }

    std::vector<Rect> draws; Graphics graphics{&draws};
    for (uint32_t ticks : {0,750,1500}) {
        draws.clear(); gun.mGatlingFireTicks = ticks;
        gun.DrawGatlingSpeedMeter(&graphics,4);
        assert(draws.size() == 2 && draws[0].mX == 70 && draws[0].mHeight == 40);
        assert(draws[1].mHeight == 36);
        assert(draws[1].mY + draws[1].mHeight == 52);
        assert(meterText == "1.40x");
    }
    draws.clear(); gun.onBoard = false; gun.DrawGatlingSpeedMeter(&graphics,0); assert(draws.empty());
    gun.onBoard = true; gun.mSquished = true; gun.DrawGatlingSpeedMeter(&graphics,0); assert(draws.empty());
    gun.mSquished = false; gun.mDead = true; gun.DrawGatlingSpeedMeter(&graphics,0); assert(draws.empty());
    std::cout << "Passed: six-shot Gatling and two-shot Repeater each hit two targets; "
                 "35 base / 70 Torchwood Gatling damage and 30 / 60 Repeater damage without splash; "
                 "constant 1.4x Gatling speed, pause, gaps, legacy saves and 11% Twin aura; "
                 "distinct overlapping targets, Scaredy buffs, saved piercing history and speed meter.\n";
}
"""

with tempfile.TemporaryDirectory(prefix="gatling-test-") as directory:
    executable = str(Path(directory) / "gatling-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness, text=True, check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
