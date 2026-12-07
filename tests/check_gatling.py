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
abilities = block(plant, "void Plant::UpdateAbilities()")
assert abilities.index("UpdateGatlingAcceleration();") < abilities.index("AttackSpeedUnits();")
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
    int mDamageRangeFlags = 0, mTargetZombieID = 0, mRow = 2, mRenderOrder = 0, mProjectileAge = 0;
    float mPosX = 0, mPosY = 0, mPosZ = 0, mVelX = 1;
    uint32_t mScaredyPulseStacks = 0;
    ProjectileType mProjectileType = PROJECTILE_PEA;
    bool dead = false;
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
        assert(!dead);
""" + impact_body + r"""
        dead = true;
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
    int mLaunches = 0;
    uint32_t mScaredyPulseStacks = 0, mGatlingFireTicks = 0, mGatlingIdleTicks = 500, remainder = 0;
    bool mDead = false, mSquished = false, onBoard = true, boost = false, paused = false;
    PlantOnBungeeState mOnBungeeState = NOT_ON_BUNGEE;
    std::vector<Projectile> shots;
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
        const auto* tuning = Cataclysm::PlantTuningFor(mBoard, mSeedType);
        mShootingCounter = mSeedType == SEED_GATLINGPEA ? 100 : tuning && tuning->shots ? 35 : 26;
        ++mLaunches; return true;
    }
    unsigned GetDamageRangeFlags(PlantWeapon) { return 1; }
    void Fire(Zombie*, int, PlantWeapon thePlantWeapon) {
        shots.push_back(Projectile{mBoard, mApp});
        auto* aProjectile = &shots.back();
""" + marking + r"""
    }
    void UpdateGatlingAcceleration();
    uint32_t AttackSpeedUnits() const;
    void UpdateShooter();
    void DrawGatlingSpeedMeter(Graphics*, float);
    void UpdateShooting() {
""" + shooting[shooting.index("\tif (NotOnGround()"):shooting.index("\tif (mSeedType ==")] + r"""
        if (false) {}
""" + block(shooting, "else if (aTuning && aTuning->shots > 0)") + "\n" + volley + r"""
    }
    void Tick() {
        if (paused) return;
        if (mSeedType == SEED_GATLINGPEA) UpdateGatlingAcceleration();
        remainder += AttackSpeedUnits();
        const int ticks = remainder / ATTACK_RATE_SCALE;
        remainder %= ATTACK_RATE_SCALE;
        for (int i=0; i<ticks; ++i) UpdateShooting();
        for (int i=0; i<ticks; ++i) UpdateShooter();
    }
};
""" + "\n".join(block(plant, marker) for marker in (
    "void Plant::UpdateGatlingAcceleration()", "uint32_t Plant::AttackSpeedUnits() const",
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
int main() {
    Board board; App app; Plant gun{&board, &app};
    gun.mShootingCounter = 100;
    for (int i=0; i<100; ++i) gun.UpdateShooting();
    assert(gun.shots.size() == 6);
    assert(gun.mShootingCounter == 0);
    assert(gun.mGatlingIdleTicks == 0);
    for (const auto& shot : gun.shots) {
        assert(shot.mDamageRangeFlags & Projectile::CATACLYSM_GATLING);
        assert(shot.mDamageRangeFlags & Projectile::CATACLYSM_PIERCE);
    }

    Plant twin{&board,&app}; twin.boost = true;
    for (int withAura : {0,1}) {
        board.mPlants = withAura ? std::vector<Plant*>{&twin} : std::vector<Plant*>{};
        Plant sustained{&board,&app};
        while (sustained.shots.empty()) sustained.Tick();
        for (int tick=1; tick<=1500; ++tick) {
            sustained.Tick();
            assert(sustained.mGatlingFireTicks == static_cast<uint32_t>(tick));
            const uint32_t base = withAura ? 230 : 200;
            assert(sustained.AttackSpeedUnits() == base * (1500 + tick) / 1500);
        }
        for (int tick=0; tick<100; ++tick) sustained.Tick();
        assert(sustained.mGatlingFireTicks == 1500);
        sustained.paused = true;
        const auto idleBeforePause = sustained.mGatlingIdleTicks;
        for (int tick=0; tick<600; ++tick) sustained.Tick();
        assert(sustained.mGatlingIdleTicks == idleBeforePause && sustained.mGatlingFireTicks == 1500);
        sustained.paused = false;
        board.target = false;
        while (sustained.mShootingCounter > 0) sustained.Tick();
        while (sustained.mGatlingIdleTicks < 499) sustained.Tick();
        assert(sustained.mGatlingFireTicks == 1500);
        sustained.Tick();
        assert(sustained.mGatlingIdleTicks == 500 && sustained.mGatlingFireTicks == 0);
        board.target = true;
    }
    board.mPlants.clear();
    Plant interrupted{&board,&app};
    interrupted.mGatlingFireTicks = 700; interrupted.mGatlingIdleTicks = 100;
    board.target = false;
    for (int i=0; i<100; ++i) interrupted.Tick();
    assert(interrupted.mGatlingFireTicks == 700);
    board.target = true; interrupted.Tick();
    assert(interrupted.mGatlingFireTicks == 701);

    Zombie first, second, third, immune;
    second.mX = 10; third.mX = 20; immune.mX = -1; immune.eligible = false;
    board.mZombies = {&immune,&first,&second,&third};
    for (int world : {0,1}) for (bool fireball : {false,true}) for (uint32_t stacks : {0,1,20,120,121}) {
        board.world = world;
        for (auto* zombie : board.mZombies) { zombie->health = 1000; zombie->hits = 0; zombie->cold = true; }
        Projectile pea = gun.shots.front();
        pea.mScaredyPulseStacks = stacks;
        if (fireball) pea.mProjectileType = PROJECTILE_FIREBALL;
        assert(!pea.IsSplashDamage(&first));
        assert(pea.FindCollisionTarget() == &first);
        pea.Hit(&first);
        assert(!pea.dead);
        assert(pea.FindCollisionTarget() == &second);
        // mDamageRangeFlags and mTargetZombieID are already serialized projectile fields.
        Projectile resumed = pea;
        assert(resumed.FindCollisionTarget() == &second);
        resumed.Hit(&second);
        assert(resumed.dead);
        const int expected = (fireball ? 80 : 40) * (100 + 5 * std::min(stacks, 120U)) / 100;
        assert(first.health == 1000 - expected && second.health == 1000 - expected);
        assert(first.hits == 1 && second.hits == 1 && third.hits == 0 && immune.hits == 0);
        if (fireball) assert(!first.cold && !second.cold);
    }
    Projectile ordinary{&board,&app};
    ordinary.Hit(&third); assert(ordinary.dead && third.health == 980);
    board.world = 1;

    Plant repeater{&board,&app}; repeater.mSeedType = SEED_REPEATER;
    for (int tick=0; tick<500; ++tick) repeater.Tick();
    assert(repeater.mLaunches == 4 && repeater.shots.size() == 12);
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
        assert(!resumedPea.dead && resumedPea.FindCollisionTarget() == &second);
        resumedPea.Hit(&second);
        const int expected = stacks == 0 ? 30 : 60;
        assert(resumedPea.dead && first.health == 1000-expected && second.health == 1000-expected);
        assert(third.health == 1000);
    }
    first.health = second.health = 1000;
    first.cold = true;
    board.mZombies = {&first,&second};
    Projectile firePea = repeater.shots.front();
    firePea.mProjectileType = PROJECTILE_FIREBALL;
    assert(firePea.GetProjectileDef().mDamage == 60 && firePea.IsSplashDamage(&first));
    firePea.Hit(&first);
    assert(firePea.dead && first.health == 940 && second.health == 980 && !first.cold);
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
    for (auto values : {std::deque<uint32_t>{1501,0}, std::deque<uint32_t>{1,501}}) {
        PortableSaveContext invalid; invalid.reader.values = values; SyncGatling(invalid,legacy);
        assert(invalid.mFailed);
    }

    std::vector<Rect> draws; Graphics graphics{&draws};
    for (uint32_t ticks : {0,750,1500}) {
        draws.clear(); gun.mGatlingFireTicks = ticks;
        gun.DrawGatlingSpeedMeter(&graphics,4);
        assert(draws.size() == 2 && draws[0].mX == 70 && draws[0].mHeight == 40);
        assert(draws[1].mHeight == static_cast<int>(36*ticks/1500));
        assert(draws[1].mY + draws[1].mHeight == 52);
        assert(meterText == (ticks == 0 ? "1.00x" : ticks == 750 ? "1.50x" : "2.00x"));
    }
    draws.clear(); gun.onBoard = false; gun.DrawGatlingSpeedMeter(&graphics,0); assert(draws.empty());
    gun.onBoard = true; gun.mSquished = true; gun.DrawGatlingSpeedMeter(&graphics,0); assert(draws.empty());
    gun.mSquished = false; gun.mDead = true; gun.DrawGatlingSpeedMeter(&graphics,0); assert(draws.empty());
    std::cout << "Passed: six-shot Gatling and three-shot Repeater bursts, 30-damage Repeater "
                 "piercing hits and 60-damage Torchwood with splash; real-time 15-second ramp and five-second reset; "
                 "pause, gaps and Twin aura; two full-strength 40/80-damage hits, targeting, "
                 "Scaredy buffs and resumed pierce; compatible saves and speed meter.\n";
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
