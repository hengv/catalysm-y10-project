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
board_source = (root / "src/Lawn/Board.cpp").read_text()
zombie_source = (root / "src/Lawn/Zombie.cpp").read_text()


def block(text, marker):
    start = text.index(marker)
    opening = text.index("{", start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    return text[start:end]


plant_enums = "\n".join(
    block(header, marker) + ";"
    for marker in ("enum PlantWeapon :", "enum PlantOnBungeeState :", "enum PlantState :")
)
countdown = block(
    block(source, "void Plant::UpdateAbilities()"),
    "if (mStateCountdown > 0 && !IsSpiky())",
)
attack = block(source, "Rect Plant::GetPlantAttackRect(")
start = attack.index("\tcase SeedType::SEED_SQUASH:")
squash_rectangle = attack[start : attack.index("\n", start)]
freeze_countdown = block(
    block(zombie_source, "void Zombie::UpdatePlaying()"),
    "if (mIceTrapCounter > 0)",
)

harness = r"""
#include "ConstEnums.h"
#include <algorithm>
#include <cassert>
#include <cmath>
#include <iostream>
#include <string>
#include <vector>
#define PVZP_ASSERT(condition) assert(condition)
constexpr int MAX_GRID_SIZE_X = 9;
""" + plant_enums + r"""
struct Rect {
    int mX, mY, mWidth, mHeight;
    Rect(int x = 0, int y = 0, int width = 0, int height = 0)
        : mX(x), mY(y), mWidth(width), mHeight(height) {}
};
""" + block(board_source, "int GetRectOverlap(") + r"""
struct Reanimation { int mFrameCount = 20; float mAnimRate = 24; };
enum class FoleyType { FOLEY_SQUASH_HMM, FOLEY_SPLAT, FOLEY_THUMP, FOLEY_FROZEN };
struct LawnApp {
    Reanimation body;
    int splash = 0, particles = 0;
    bool IsScaryPotterLevel() { return false; }
    Reanimation* ReanimationTryToGet(int) { return &body; }
    void PlayFoley(FoleyType) {}
    void PlaySample(int) {}
    void AddReanimation(int, int, int, ReanimationType) { ++splash; }
    void AddPvzpParticle(int, int, int, ParticleEffect) { ++particles; }
};
constexpr int SOUND_ZOMBIESPLASH = 1;
bool useMaximumRandom = false;
int RandRangeInt(int low, int high) { return useMaximumRandom ? high : low; }
struct Board;
struct Zombie {
    bool mDead = false, mHasHead = true, mIsEating = false, targetable = true;
    bool kelp = false, sled = false, backwards = false;
    bool mMindControlled = false, mInPool = false, flying = false, bouncing = false;
    int mRow = 2, health = 3000, hits = 0;
    int mIceTrapCounter = 0, mChilledCounter = 0;
    unsigned lastDamageFlags = 0;
    bool soundStopped = false;
    LawnApp* mApp = nullptr;
    Board* mBoard = nullptr;
    float x = 500, speed = 0;
    ZombieType mZombieType = ZOMBIE_NORMAL;
    ZombiePhase mZombiePhase = PHASE_ZOMBIE_NORMAL;
    bool EffectedByDamage(int) { return targetable; }
    bool IsTangleKelpTarget() { return kelp; }
    bool IsBobsledTeamWithSled() { return sled; }
    bool IsWalkingBackwards() { return backwards; }
    bool IsDeadOrDying() { return mDead || health <= 0; }
    bool IsChilled() { return mChilledCounter > 0; }
    bool IsFlying() { return flying; }
    bool IsBouncingPogo() { return bouncing; }
    bool CanBeChilled();
    bool CanBeFrozen();
    void ApplyChill(bool, int duration = 0);
    void HitIceTrap(int duration = 0);
    void RemoveIceTrap();
    void UpdateAnimSpeed() {}
    void StopZombieSound() { soundStopped = true; }
    void StartZombieSound() { soundStopped = false; }
    void BalloonPropellerHatSpin(bool) {}
    void AddAttachedParticle(int, int, ParticleEffect) {}
    void TickCold() {
""" + freeze_countdown + r"""
    }
    Rect GetZombieRect() { return {static_cast<int>(x), 200, 40, 100}; }
    float ZombieTargetLeadX(float time) { return x + 20 - speed * time; }
    void TakeDamage(int damage, unsigned flags) {
        assert(flags == (18U | (1U << DAMAGE_INSTANT_USE_PLANT)) ||
            flags == (1U | (1U << DAMAGE_SUPPRESSES_BUCKET_SPLIT) | (1U << DAMAGE_INSTANT_USE_PLANT)));
        lastDamageFlags = flags;
        health -= damage; ++hits;
    }
};
struct Board {
    LawnApp app;
    std::vector<Zombie*> mZombies;
    bool water = false, roof = false;
    int shakes = 0;
    ZombieID ZombieGetID(Zombie* value) {
        auto it = std::find(mZombies.begin(), mZombies.end(), value);
        assert(it != mZombies.end());
        return static_cast<ZombieID>(it - mZombies.begin() + 1);
    }
    int PixelToGridXKeepOnBoard(int x, int) { return std::clamp(x / 80, 0, 8); }
    int GridToPixelX(int col, int) { return col * 80; }
    int GridToPixelY(int col, int row) { return 100 * row - (roof ? col * 10 : 0); }
    bool IsPoolSquare(int, int) { return water; }
    bool StageHasRoof() { return roof; }
    void RemoveParticleByType(ParticleEffect) {}
    void ShakeBoard(int, int) { ++shakes; }
    static int MakeRenderOrder(RenderLayer layer, int row, int offset) {
        return static_cast<int>(layer) + row * 10000 + offset;
    }
};
int PvzpAnimateCurve(int start, int end, int time, int from, int to, PvzpCurves) {
    if (time >= start) return from;
    if (time <= end) return to;
    return from + (to - from) * (start - time) / (start - end);
}
struct Plant {
    Board* mBoard;
    LawnApp* mApp;
    int mBodyReanimID = 0, mWidth = 80, mHeight = 80, mX = 400, mY = 200;
    int mRow = 2, mStartRow = 2, mPlantCol = 5, mTargetX = 0;
    int mStateCountdown = 0, mRenderOrder = 0;
    PlantState mState = STATE_NOTREADY;
    SeedType mSeedType = SEED_SQUASH;
    ZombieID mTargetZombieID = ZombieID::ZOMBIEID_NULL;
    bool mDead = false, mSquished = false;
    PlantOnBungeeState mOnBungeeState = NOT_ON_BUNGEE;
    explicit Plant(Board& board) : mBoard(&board), mApp(&board.app) {
        for (Zombie* zombie : board.mZombies) {
            zombie->mApp = mApp;
            zombie->mBoard = mBoard;
        }
    }
    int GetDamageRangeFlags(PlantWeapon) { return 13; }
    int DamageWithScaredyPulse(int damage) { return damage; }
    bool IsSpiky() { return false; }
    void Die() { mDead = true; }
    void PlayBodyReanim(const char* track, ReanimLoopType, int, float rate) {
        if (rate > 0) mApp->body.mAnimRate = rate;
        mApp->body.mFrameCount = std::string(track) == "anim_jumpdown" ? 10 : 20;
    }
    Rect GetPlantAttackRect(PlantWeapon) {
        Rect aRect{};
        switch (mSeedType) {
""" + squash_rectangle + r"""
        default: assert(false);
        }
        return aRect;
    }
    Zombie* FindSquashTarget();
    void DoSquashDamage();
    void UpdateSquash();
    bool NotOnGround();
    void Tick() {
        int anAttackTicks = 1;
""" + countdown + r"""
        UpdateSquash();
    }
};
"""
harness += "\n".join(
    block(zombie_source, marker)
    for marker in (
        "bool Zombie::CanBeChilled()",
        "bool Zombie::CanBeFrozen()",
        "void Zombie::ApplyChill(",
        "void Zombie::HitIceTrap(",
        "void Zombie::RemoveIceTrap()",
    )
)
harness += "\n".join(
    block(source, marker)
    for marker in (
        "void Plant::DoSquashDamage()",
        "Zombie* Plant::FindSquashTarget()",
        "void Plant::UpdateSquash()",
        "bool Plant::NotOnGround()",
    )
)
harness += r"""
int main() {
    Board board;
    Zombie runner, nearby, otherLane;
    runner.speed = 2.25f;
    nearby.x = 115; otherLane.x = 115; otherLane.mRow = 1;
    board.mZombies = {&runner, &nearby, &otherLane};
    Plant squash(board);
    int launched = -1, impacted = -1;
    for (int tick = 0; tick <= 280; ++tick) {
        if (squash.mDead) break;
        squash.Tick();
        if (squash.mState == STATE_SQUASH_STRIKING && launched < 0) {
            launched = tick;
            assert(squash.NotOnGround());
            assert(runner.x < 400);
            assert(std::abs(board.app.body.mFrameCount / board.app.body.mAnimRate
                            - 0.01f) < 0.000001f);
        }
        if (runner.hits && impacted < 0) impacted = tick;
        runner.x -= runner.speed;
    }
    assert(launched == 179 && impacted == 180 && impacted - launched == 1);
    assert(runner.hits == 1 && runner.health == 1200);
    assert(nearby.hits == 1 && nearby.health == 1200);
    assert(otherLane.hits == 0 && otherLane.health == 3000);
    assert(squash.mDead && board.shakes == 1);

    Board initial;
    Zombie passed;
    passed.x = 100;
    initial.mZombies = {&passed};
    Plant idle(initial);
    assert(idle.FindSquashTarget() == nullptr);
    idle.mState = STATE_SQUASH_PRE_LAUNCH;
    idle.mTargetZombieID = initial.ZombieGetID(&passed);
    assert(idle.FindSquashTarget() == &passed);
    passed.targetable = false;
    assert(idle.FindSquashTarget() == nullptr);
    passed.targetable = true; passed.mRow = 1;
    assert(idle.FindSquashTarget() == nullptr);
    passed.mRow = 2; passed.mDead = true;
    assert(idle.FindSquashTarget() == nullptr);

    Board area;
    std::vector<Zombie> targets(25);
    for (int row = 0; row < 5; ++row) {
        for (int col = 0; col < 5; ++col) {
            Zombie& zombie = targets[row * 5 + col];
            zombie.mRow = row;
            zombie.x = (col + 3) * 80 + 20;
            area.mZombies.push_back(&zombie);
        }
    }
    Plant impact(area);
    impact.mX = 400;
    impact.DoSquashDamage();
    int affected = 0;
    for (int row = 0; row < 5; ++row) {
        for (int col = 0; col < 5; ++col) {
            Zombie& zombie = targets[row * 5 + col];
            const bool inside = row >= 1 && row <= 3 && col >= 1 && col <= 3;
            const bool direct = row == 2 && col == 2;
            assert(zombie.hits == (direct ? 1 : 0));
            assert(zombie.health == (direct ? 1200 : 3000));
            assert(zombie.mIceTrapCounter == (inside ? 400 : 0));
            assert(zombie.mChilledCounter == 0);
            affected += inside;
        }
    }
    assert(affected == 9);
    Zombie& frozen = targets[7];
    for (int tick = 1; tick <= 400; ++tick) {
        frozen.TickCold();
        assert(frozen.mIceTrapCounter == 400 - tick);
        assert(frozen.soundStopped == (tick < 400));
    }

    Board conditions;
    Zombie immune, unfreezable, protectedTarget, deadTarget, alreadyFrozen, poolTarget;
    conditions.mZombies = {&immune, &unfreezable, &protectedTarget, &deadTarget,
                          &alreadyFrozen, &poolTarget};
    for (Zombie* zombie : conditions.mZombies) { zombie->x = 420; zombie->mRow = 1; }
    immune.mZombieType = ZOMBIE_ZAMBONI;
    unfreezable.mZombiePhase = PHASE_POLEVAULTER_IN_VAULT;
    protectedTarget.targetable = false;
    deadTarget.mDead = true;
    alreadyFrozen.mIceTrapCounter = 600;
    poolTarget.mInPool = true;
    Plant conditionalImpact(conditions);
    conditionalImpact.DoSquashDamage();
    assert(immune.health == 3000 && immune.mIceTrapCounter == 0);
    assert(unfreezable.health == 3000 && unfreezable.mIceTrapCounter == 0);
    assert(protectedTarget.hits == 0 && protectedTarget.mIceTrapCounter == 0);
    assert(deadTarget.hits == 0 && deadTarget.mIceTrapCounter == 0);
    assert(alreadyFrozen.health == 3000 && alreadyFrozen.mIceTrapCounter == 600);
    assert(poolTarget.health == 3000 && poolTarget.mIceTrapCounter == 400);

    for (int landingCol : {0, 8}) {
        Board edge;
        Zombie inside, outside;
        inside.x = (landingCol == 0 ? 1 : 7) * 80 + 20;
        outside.x = (landingCol == 0 ? 2 : 6) * 80 + 20;
        inside.mRow = outside.mRow = 1;
        edge.mZombies = {&inside, &outside};
        Plant edgeImpact(edge);
        edgeImpact.mX = landingCol * 80;
        edgeImpact.DoSquashDamage();
        assert(inside.health == 3000 && inside.mIceTrapCounter == 400);
        assert(outside.hits == 0 && outside.mIceTrapCounter == 0);
    }

    for (bool pool : {false, true}) {
        for (bool cold : {false, true}) {
            for (bool maximum : {false, true}) {
                Board iceShroom;
                Zombie original;
                original.mApp = &iceShroom.app;
                original.mBoard = &iceShroom;
                original.mInPool = pool;
                original.mChilledCounter = cold ? 100 : 0;
                useMaximumRandom = maximum;
                original.HitIceTrap();
                assert(original.mIceTrapCounter ==
                       (pool ? 300 : (cold ? (maximum ? 400 : 300) : (maximum ? 600 : 400))));
                assert(original.health == 2980 && original.hits == 1);
                assert(original.mChilledCounter == 2000);
            }
        }
    }

    for (bool water : {false, true}) {
        Board saved;
        saved.water = water;
        Zombie target;
        target.x = 420;
        saved.mZombies = {&target};
        Plant resume(saved);
        resume.mState = STATE_SQUASH_STRIKING;
        resume.mStateCountdown = 1;
        resume.mTargetX = resume.mX;
        resume.Tick();
        assert(target.hits == 1);
        assert(resume.mDead == water);
        assert(saved.app.splash == (water ? 1 : 0));
        if (!resume.mDead) resume.Tick();
        assert(target.hits == 1);
    }
    for (int remaining : {10, 5}) {
        Board legacy;
        Zombie target;
        target.x = 420;
        target.hits = remaining <= 5 ? 1 : 0;
        legacy.mZombies = {&target};
        Plant old(legacy);
        old.mState = STATE_SQUASH_FALLING;
        old.mStateCountdown = remaining;
        old.mTargetX = old.mX;
        for (int i = 0; i < remaining; ++i) old.Tick();
        assert(target.hits == 1);
    }
    std::cout << "Passed: 179-tick wind-up + 1-tick strike; fast passed targets "
                 "are hit once; only the main slam deals 1,800 damage, "
                 "while the 3x3 area freezes for 400 ticks; freeze immunity, "
                 "Ice-shroom behavior and old in-flight saves remain safe.\n";
}
"""

with tempfile.TemporaryDirectory(prefix="squash-timing-test-") as directory:
    executable = str(Path(directory) / "gameplay-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++17", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness,
        text=True,
        check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
