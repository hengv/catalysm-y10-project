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

harness = r"""
#include "ConstEnums.h"
#include <algorithm>
#include <cassert>
#include <cmath>
#include <iostream>
#include <string>
#include <vector>
#define PVZP_ASSERT(condition) assert(condition)
""" + plant_enums + r"""
struct Rect {
    int mX, mY, mWidth, mHeight;
    Rect(int x = 0, int y = 0, int width = 0, int height = 0)
        : mX(x), mY(y), mWidth(width), mHeight(height) {}
};
""" + block(board_source, "int GetRectOverlap(") + r"""
struct Reanimation { int mFrameCount = 20; float mAnimRate = 24; };
enum class FoleyType { FOLEY_SQUASH_HMM, FOLEY_SPLAT, FOLEY_THUMP };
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
struct Zombie {
    bool mDead = false, mHasHead = true, mIsEating = false, targetable = true;
    bool kelp = false, sled = false, backwards = false;
    int mRow = 2, health = 3000, hits = 0;
    float x = 500, speed = 0;
    ZombieType mZombieType = ZOMBIE_NORMAL;
    ZombiePhase mZombiePhase = PHASE_ZOMBIE_NORMAL;
    bool EffectedByDamage(int) { return targetable; }
    bool IsTangleKelpTarget() { return kelp; }
    bool IsBobsledTeamWithSled() { return sled; }
    bool IsWalkingBackwards() { return backwards; }
    Rect GetZombieRect() { return {static_cast<int>(x), 200, 40, 100}; }
    float ZombieTargetLeadX(float time) { return x + 20 - speed * time; }
    void TakeDamage(int damage, unsigned flags) {
        assert(flags == 18U);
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
    explicit Plant(Board& board) : mBoard(&board), mApp(&board.app) {}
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
    assert(nearby.hits == 1 && otherLane.hits == 0);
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
                 "are hit once; normal range, AoE and old in-flight saves remain safe.\n";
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
