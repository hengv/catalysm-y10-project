import argparse
from pathlib import Path
import subprocess
import tempfile


parser = argparse.ArgumentParser()
parser.add_argument("--compile-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
plant = (root / "src/Lawn/Plant.cpp").read_text()
projectile = (root / "src/Lawn/Projectile.cpp").read_text()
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
volley = block(shooting[shooting.index("else if (mShootingCounter == 1)"):],
               "if (mSeedType == SeedType::SEED_THREEPEATER)")
fire = block(plant, "void Plant::Fire(")
motion = block(fire[fire.index("aProjectile->mMotionType = ProjectileMotion::MOTION_LOBBED"):],
               "else if (mSeedType == SeedType::SEED_THREEPEATER)")
marking = fire[fire.index("\taProjectile->mDamageRangeFlags = GetDamageRangeFlags"):
               fire.index("\tif (mSeedType == SEED_REPEATER &&")]
impact = block(projectile, "void Projectile::DoImpact(")
damage_dispatch = impact[impact.index("\tif ((mDamageRangeFlags & CATACLYSM_THREEPEATER)"):
                         impact.index("\n\tif (theZombie && mProjectileType == PROJECTILE_PEA")]
fan_step = block(block(projectile, "void Projectile::UpdateNormalMotion()"),
                 "else if (mMotionType == ProjectileMotion::MOTION_THREEPEATER)")

harness = r"""
#include "Lawn/Cataclysm.h"
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <format>
#include <iostream>
#include <limits>
#include <string>
#include <vector>
enum class PlantWeapon { WEAPON_PRIMARY };
struct Rect { int mX, mY = 0, mWidth = 40, mHeight = 100; };
struct Zombie {
    int mRow = 2, mY = 200, x = 400, health = 1000;
    bool mDead = false, eligible = true, cold = true;
    std::vector<int> damages;
    Rect GetZombieRect() { return {x}; }
    bool EffectedByDamage(unsigned flags) { return eligible && (flags & 1); }
    bool IsFireResistant() { return false; }
    void RemoveColdEffects() { cold = false; }
    void TakeDamage(int damage, unsigned flags) {
        assert(flags == 0);
        damages.push_back(damage);
        health -= damage;
    }
};
struct Reanimation {
    ReanimLoopType mLoopType = REANIM_LOOP;
    float mAnimRate = 12;
    std::string track;
    void StartBlend(int) {}
    void SetFramesForLayer(const char* name) { track = name; }
};
struct LawnApp {
    std::array<Reanimation, 3> heads;
    Reanimation* ReanimationGet(int id) { return &heads[id]; }
};
struct Board {
    bool pool = false;
    int rowHeight = 100;
    std::array<bool, 6> active{true, true, true, true, true, false};
    std::array<bool, 6> target{};
    std::vector<Zombie*> mZombies;
    bool StageHasPool() { return pool; }
    bool RowCanHaveZombies(int row) { return row >= 0 && row < 6 && active[row]; }
    float GetPosYBasedOnRow(int, int row) { return row * rowHeight; }
};
namespace Cataclysm {
""" + block(tuning, "int ScaredyPulseDamage(") + r"""
}
struct Projectile {
    static constexpr int CATACLYSM_THREEPEATER = 1 << 19;
    static constexpr int CATACLYSM_GATLING = 1 << 20;
    static constexpr int CATACLYSM_REPEATER = 1 << 21;
    static constexpr int CATACLYSM_PIERCE = 1 << 16;
    Board* mBoard;
    int mDamageRangeFlags = 0, mRow = 0;
    uint32_t mScaredyPulseStacks = 0;
    ProjectileType mProjectileType = PROJECTILE_PEA;
    ProjectileMotion mMotionType = MOTION_STRAIGHT;
    float mPosX = 0, mPosY = 0, mVelY = 0, mShadowY = 0;
    bool IsSplashDamage(Zombie*);
    void DoThreepeaterDamage(Zombie*);
    struct Definition { int mDamage = 20; };
    Definition GetProjectileDef() { return {}; }
    unsigned GetDamageFlags(Zombie*) { return 0; }
    void DoSplashDamage(Zombie*) { assert(false); }
    void Impact(Zombie* theZombie) {
""" + damage_dispatch + r"""
    }
    void Step() {
        if (false) {}
""" + fan_step + r"""
    }
};
struct Plant {
    Board* mBoard;
    LawnApp* mApp;
    int mRow = 2, mHeadReanimID = 0, mHeadReanimID2 = 1, mHeadReanimID3 = 2;
    int mShootingCounter = 0;
    uint32_t mScaredyPulseStacks = 0;
    SeedType mSeedType = SEED_THREEPEATER;
    uint32_t mGatlingIdleTicks = 500;
    std::vector<Projectile> fired;
    int ThreepeaterShotRow(int) const;
    void LaunchThreepeater();
    float AttackAnimationSpeedMultiplier() { return 1; }
    Zombie* FindTargetZombie(int row, PlantWeapon) {
        static Zombie zombie;
        return mBoard->target[row] ? &zombie : nullptr;
    }
    unsigned GetDamageRangeFlags(PlantWeapon) { return 1; }
    void Fire(Zombie*, int theRow, PlantWeapon thePlantWeapon) {
        fired.push_back(Projectile{mBoard});
        Projectile* aProjectile = &fired.back();
        aProjectile->mRow = theRow;
        int aOriginX = 400;
        aProjectile->mPosY = mBoard->GetPosYBasedOnRow(aOriginX, mRow) + 10;
        aProjectile->mShadowY = mBoard->GetPosYBasedOnRow(aOriginX, theRow) + 67;
""" + marking + r"""
        if (false) {}
""" + motion + r"""
    }
    void FinishVolley() {
""" + volley + r"""
    }
};
""" + block(plant, "int Plant::ThreepeaterShotRow(") + "\n"
harness += block(plant, "void Plant::LaunchThreepeater()") + "\n"
harness += block(projectile, "bool Projectile::IsSplashDamage(") + "\n"
harness += block(projectile, "void Projectile::DoThreepeaterDamage(")
harness += r"""
int main() {
    for (bool pool : {false, true}) {
        std::vector<std::array<int, 5>> expected{
            {0, 0, 0, 1, 2},
            {1, 0, 1, 2, 3},
            {0, 1, 2, 3, 4},
            {1, 2, 3, 4, 3},
            {2, 3, 4, 4, 4}
        };
        if (pool) {
            expected[3] = {1, 2, 3, 4, 5};
            expected[4] = {2, 3, 4, 5, 4};
            expected.push_back({3, 4, 5, 5, 5});
        }
        for (int height : {85, 100}) {
            std::vector<int> columnCounts(expected.size(), 0);
            for (int plantedRow = 0; plantedRow < static_cast<int>(expected.size()); ++plantedRow) {
                Board board;
                board.pool = pool; board.active[5] = pool; board.rowHeight = height;
                LawnApp app;
                Plant plant{&board, &app};
                plant.mRow = plantedRow;
                plant.LaunchThreepeater();
                assert(plant.mShootingCounter == 0);
                for (int targetRow = 0; targetRow < static_cast<int>(expected.size()); ++targetRow) {
                    board.target.fill(false);
                    board.target[targetRow] = true;
                    plant.mShootingCounter = 0;
                    plant.LaunchThreepeater();
                    const auto& pattern = expected[plantedRow];
                    const bool covered = std::find(pattern.begin(), pattern.end(), targetRow) != pattern.end();
                    assert(plant.mShootingCounter == (covered ? 35 : 0));
                }
                for (const auto& head : app.heads) assert(head.mLoopType == REANIM_PLAY_ONCE_AND_HOLD);
                plant.FinishVolley();
                assert(plant.fired.size() == 5);
                for (int i = 0; i < 5; ++i) {
                    Projectile& pea = plant.fired[i];
                    const int expectedRow = expected[plantedRow][i];
                    assert(pea.mRow == expectedRow);
                    ++columnCounts[pea.mRow];
                    assert(pea.mDamageRangeFlags & Projectile::CATACLYSM_THREEPEATER);
                    if (pea.mRow != plantedRow) {
                        for (int tick = 0; tick < 500; ++tick) pea.Step();
                        assert(std::abs(pea.mPosY - (expectedRow * height + 10)) < 0.1f);
                        assert(std::abs(pea.mShadowY - (expectedRow * height + 67)) < 0.1f);
                    }
                }
            }
            for (int count : columnCounts) assert(count == 5);
        }
    }
    Board singleLane;
    singleLane.active.fill(false);
    singleLane.active[2] = true;
    singleLane.target[2] = true;
    LawnApp app;
    Plant middle{&singleLane, &app};
    middle.LaunchThreepeater();
    assert(middle.mShootingCounter == 35);
    middle.FinishVolley();
    assert(middle.fired.size() == 5);
    for (const auto& pea : middle.fired) assert(pea.mRow == 2);

    for (uint32_t stacks : {0U, 20U, 40U, 120U}) {
        Board board;
        Zombie target, left, right, outside, otherRow, dead, excluded;
        left.x = 320; right.x = 480; outside.x = 481;
        otherRow.mRow = 1; dead.mDead = true; excluded.eligible = false;
        board.mZombies = {&target, &left, &right, &outside, &otherRow, &dead, &excluded};
        Projectile pea{&board};
        pea.mDamageRangeFlags = 1 | Projectile::CATACLYSM_THREEPEATER;
        pea.mScaredyPulseStacks = stacks;
        pea.Impact(&target);
        assert((target.damages == std::vector<int>{40}));
        for (Zombie* untouched : {&left, &right, &outside, &otherRow, &dead, &excluded})
            assert(untouched->damages.empty());
    }
    Board crowd;
    std::vector<Zombie> zombies(100);
    for (Zombie& zombie : zombies) crowd.mZombies.push_back(&zombie);
    Projectile fire{&crowd};
    fire.mDamageRangeFlags = 1 | Projectile::CATACLYSM_THREEPEATER;
    fire.mProjectileType = PROJECTILE_FIREBALL;
    assert(!fire.IsSplashDamage(&zombies[0]));
    fire.Impact(&zombies[0]);
    assert((zombies[0].damages == std::vector<int>{80}));
    for (int i = 1; i < 100; ++i) assert(zombies[i].damages.empty() && zombies[i].cold);
    assert(!zombies[0].cold);
    Projectile ordinary{&crowd};
    Zombie normalTarget;
    ordinary.Impact(&normalTarget);
    assert((normalTarget.damages == std::vector<int>{20}));
    ordinary.mProjectileType = PROJECTILE_FIREBALL;
    assert(ordinary.IsSplashDamage(&normalTarget));
    std::cout << "Passed: five shots centered on every planting row, own-lane edge/inactive-row redirection, "
                 "five peas per lane from full five/six-lane columns, covered-lane acquisition and fan trajectories; single 40-damage direct hits, "
                 "no splash against neighboring or overlapping zombies, "
                 "legacy Scaredy bonuses ignored and Torchwood behavior; other peas unchanged.\n";
}
"""

with tempfile.TemporaryDirectory(prefix="threepeater-test-") as directory:
    executable = str(Path(directory) / "threepeater-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness,
        text=True,
        check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
