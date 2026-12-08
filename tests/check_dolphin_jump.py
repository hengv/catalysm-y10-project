import argparse
from pathlib import Path
import subprocess
import tempfile


parser = argparse.ArgumentParser()
parser.add_argument("--compile-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
source = (root / "src/Lawn/Zombie.cpp").read_text()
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


walking = block(source, "void Zombie::UpdateZombieWalking()")
walking = walking[:walking.index("\n\t\tif (mZombieType == ZombieType::ZOMBIE_FOOTBALL")] + "\n\t}\n}"
anim = block(source, "void Zombie::UpdateAnimSpeed()")
anim = anim[:anim.index("\n\tif (mIsEating)")] + "\n}"
resume_start = save.index("\t\t\t\tauto* aBody = theBoard->mApp->ReanimationTryToGet")
resume = save[resume_start:save.index("\n\t\t\t\tif ((aZombie->mZombieType", resume_start)]

harness = r"""
#include "Lawn/Cataclysm.h"
#include <algorithm>
#include <cassert>
#include <cmath>
#include <iostream>
#include <vector>
constexpr int DOLPHIN_JUMP_TIME = 120, CATACLYSM_POGO_BOUNCE_TIME = 60, MAX_GRID_SIZE_X = 9;
constexpr float CHILLED_SPEED_FACTOR = 0.5f;
struct Rect { Rect(int, int, int, int) {} };
enum class FoleyType { FOLEY_ZOMBIE_ENTERING_WATER, FOLEY_DOLPHIN_BEFORE_JUMPING, FOLEY_PLANT_WATER, FOLEY_BONK };
enum ZombieAttackType { ATTACKTYPE_VAULT };
struct Plant {
    SeedType mSeedType = SEED_PEASHOOTER;
    int mPlantCol = 6, mX = 520, mY = 280;
};
struct Reanimation {
    float mAnimTime = 0, mLastFrameTime = 0, mAnimRate = 10;
    int mFrameCount = 23, mLoopCount = 0;
    bool ShouldTriggerTimedEvent(float time) { return mLastFrameTime < time && mAnimTime >= time; }
    void OverrideScale(float, float) {}
    bool TrackExists(const char*) { return false; }
    float GetTrackVelocity(const char*) { return 0; }
    void Advance() {
        mLastFrameTime = mAnimTime;
        mAnimTime += 0.01f * mAnimRate / mFrameCount;
        if (mAnimTime >= 1) { mAnimTime = 1; mLoopCount = 1; }
    }
};
struct LawnApp {
    Reanimation body, splash;
    int frames = 23;
    Reanimation* ReanimationGet(int) { return &body; }
    Reanimation* ReanimationTryToGet(int) { return &body; }
    Reanimation* AddReanimation(float, float, int, ReanimationType) { return &splash; }
    void AddPvzpParticle(float, float, int, ParticleEffect) {}
    void PlayFoley(FoleyType) {}
};
struct Board {
    LawnApp* mApp;
    bool adventure = true;
    float GridToPixelX(int col, int) { return 40 + 80 * col; }
    float GridToPixelY(int, int row) { return 80 + 85 * row; }
};
struct Zombie {
    LawnApp* mApp;
    Board* mBoard;
    ZombiePhase mZombiePhase = PHASE_DOLPHIN_RIDING;
    ZombieType mZombieType = ZOMBIE_DOLPHIN_RIDER;
    ZombieHeight mZombieHeight = HEIGHT_ZOMBIE_NORMAL;
    Plant target;
    bool golden = false, chilled = false, frozen = false, opening = false;
    bool mMindControlled = false, mHasHead = true, mInPool = true, mYuckyFace = false;
    int mFromWave = 1, mCataclysmJumpStart = -1, mTargetCol = -1, mPhaseCounter = 0;
    int mRow = 3, mX = 615, mY = 335, mRenderOrder = 0, mBodyReanimID = 0, mYuckyFaceCounter = 0;
    float mPosX = 615, mAltitude = 0, mVelX = 0.5f, mOriginalAnimRate = 10, mScaleZombie = 1;
    float mCataclysmFlightStartX = 0, mCataclysmFlightEndX = 0;
    Rect mZombieAttackRect{0,0,0,0}, mZombieRect{0,0,0,0};
    std::vector<int> crushed;
    bool IsTangleKelpTarget() { return false; }
    bool IsTanglekelpTarget() { return false; }
    bool IsWalkingBackwards() { return mMindControlled; }
    bool IsMovingAtChilledSpeed() { return chilled; }
    bool IsImmobilizied() { return frozen; }
    bool IsOnBoard() { return true; }
    bool IsDeadOrDying() { return false; }
    bool ZombieNotWalking() { return frozen; }
    bool IsBouncingPogo() { return false; }
    bool IsBobsledTeamWithSled() { return false; }
    bool HasOpeningSlow() const { return opening; }
    Plant* FindPlantTarget(ZombieAttackType) { return &target; }
    void PoolSplash(bool) {}
    void PickRandomSpeed() {}
    void SquishAllInSquare(int col, int, ZombieAttackType) { crushed.push_back(col); }
    void PlayZombieReanim(const char*, ReanimLoopType, int, float rate) {
        mApp->body = Reanimation{};
        mApp->body.mFrameCount = mApp->frames;
        mOriginalAnimRate = rate;
        UpdateAnimSpeed();
    }
    void StartWalkAnim(int) { mApp->body = Reanimation{}; }
    float OpeningWalkMultiplier() const;
    void ApplyAnimRate(float);
    void UpdateAnimSpeed();
    void UpdateZombieWalking();
    void UpdateZombieDolphinRider();
};
namespace Cataclysm {
bool HasZombieAbilities(const Board* board) { return board->adventure; }
const Variant* ActiveVariant(const Zombie& z) {
    static const Variant golden{ZOMBIE_DOLPHIN_RIDER, "Golden", "", 255, 255, 255};
    return z.golden ? &golden : nullptr;
}
float WalkMultiplier(const Zombie& z) { return z.golden ? 2.75f : 1; }
bool UsesLongPoleVault(const Zombie& z) { return z.mZombieType == ZOMBIE_POLEVAULTER; }
}
""" + block(source, "float Zombie::OpeningWalkMultiplier() const") + \
    block(source, "void Zombie::ApplyAnimRate(") + anim + walking + \
    block(source, "void Zombie::UpdateZombieDolphinRider()") + r"""
void Resume(Zombie* aZombie, Board* theBoard) {
""" + resume + r"""
    aZombie->UpdateAnimSpeed();
}
void Tick(Zombie& z) {
    z.mX = static_cast<int>(z.mPosX);
    if (!z.frozen) {
        if (z.mPhaseCounter > 0) --z.mPhaseCounter;
        z.UpdateZombieDolphinRider();
        if (z.mZombiePhase == PHASE_DOLPHIN_IN_JUMP) {
            assert(std::abs(z.mAltitude - 10 * z.mApp->body.mAnimTime) < 0.001f);
            z.UpdateZombieWalking();
        }
    }
    z.mApp->body.Advance();
}
int Flight(bool golden, int frames, int chillMode, bool opening, int col = 6, bool freeze = false, bool resume = false) {
    LawnApp app; app.frames = frames;
    Board board{&app};
    Zombie z{&app, &board};
    z.golden = golden; z.opening = opening;
    z.target.mPlantCol = col; z.target.mX = 40 + 80 * col;
    z.mPosX = z.target.mX + 95; z.mX = static_cast<int>(z.mPosX);
    z.chilled = chillMode == 1;
    z.UpdateZombieDolphinRider();
    assert(z.mZombiePhase == PHASE_DOLPHIN_IN_JUMP);
    const float landing = board.GridToPixelX(std::max(0, col - 4), z.mRow) - 5;
    const float end = landing + 94;
    const float start = z.mPosX;
    const float expectedSpeed = (start - end) / (frames * 10.0f);
    assert(std::abs(z.mVelX - expectedSpeed) < 0.0001f);
    int ticks = 0;
    bool changed = false, restored = false;
    while (z.mZombiePhase == PHASE_DOLPHIN_IN_JUMP) {
        if (!changed && app.body.mAnimTime >= 0.35f && chillMode >= 2) {
            z.chilled = chillMode == 2; z.UpdateAnimSpeed(); changed = true;
        }
        if (!restored && app.body.mAnimTime >= 0.4f && resume) {
            float oldX = z.mPosX;
            z.mVelX = 99; Resume(&z, &board);
            assert(z.mPosX == oldX && z.mVelX < 5);
            float velocity = z.mVelX; Resume(&z, &board);
            assert(std::abs(z.mVelX - velocity) < 0.00001f);
            restored = true;
        }
        if (freeze && ticks == 50) {
            z.frozen = true; z.UpdateAnimSpeed();
            float x = z.mPosX, progress = app.body.mAnimTime;
            for (int i = 0; i < 75; ++i) Tick(z);
            assert(z.mPosX == x && app.body.mAnimTime == progress);
            z.frozen = false; z.UpdateAnimSpeed();
        }
        if (chillMode == 3 && !changed) { z.chilled = true; z.UpdateAnimSpeed(); }
        Tick(z);
        ++ticks;
        assert(ticks < 2000);
        if (z.mZombiePhase == PHASE_DOLPHIN_IN_JUMP)
            assert(z.mPosX >= end - 3 && z.mPosX <= start);
    }
    assert(z.mZombiePhase == PHASE_DOLPHIN_WALKING_IN_POOL);
    assert(std::abs(z.mPosX - landing) < 0.001f);
    assert(z.mCataclysmJumpStart == -1);
    assert(z.crushed.size() == (golden ? static_cast<size_t>(col - std::max(0, col - 4) + 1) : 0));
    return ticks;
}
int main() {
    for (int frames : {23, 37}) for (bool golden : {false, true}) for (bool opening : {false, true}) {
        int normal = Flight(golden, frames, 0, opening);
        int chilled = Flight(golden, frames, 1, opening);
        assert(std::abs(chilled - normal * 2) <= 2);
        Flight(golden, frames, 2, opening);
        Flight(golden, frames, 3, opening);
        Flight(golden, frames, 2, opening, 1, true, true);
    }
    LawnApp app; Board board{&app}; Zombie z{&app, &board};
    z.golden = true; z.target.mSeedType = SEED_TALLNUT;
    z.UpdateZombieDolphinRider();
    for (int i = 0; i < 300 && z.mZombiePhase == PHASE_DOLPHIN_IN_JUMP; ++i) Tick(z);
    assert(z.mZombieHeight == HEIGHT_FALLING && z.crushed.empty());
    assert(z.mPosX == z.target.mX + 25 && z.mCataclysmJumpStart == -1);
    std::cout << "Passed: animation-synchronized Dolphin leaps, no Golden speed overshoot, chill/freeze changes, near-house clamping, Tall-nut, crushing and older mid-jump saves.\n";
}
"""

with tempfile.TemporaryDirectory(prefix="dolphin-jump-test-") as directory:
    executable = str(Path(directory) / "dolphin-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness, text=True, check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
