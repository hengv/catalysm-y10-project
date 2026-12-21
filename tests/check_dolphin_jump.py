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
tuning = (root / "src/Lawn/Cataclysm.cpp").read_text()
abilities = (root / "src/Lawn/CataclysmZombie.cpp").read_text()
mower = (root / "src/Lawn/LawnMower.cpp").read_text()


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
anim = anim[:anim.index("\n\tif (mIsEating)")] + "\n" + block(anim, "if (mIsEating)") + "\n}"
resume_start = save.index("\t\t\t\tauto* aBody = theBoard->mApp->ReanimationTryToGet")
resume = save[resume_start:save.index("\n\t\t\t\tif ((aZombie->mZombieType", resume_start)]
stats = block(source, "void Zombie::ApplyCataclysmStats(")
stats = stats[stats.index("\tcase ZOMBIE_DOLPHIN_RIDER:"):stats.index("\tcase ZOMBIE_ZAMBONI:")]
migration_start = save.index("\t\t\tcase ZOMBIE_DOLPHIN_RIDER:", save.index("aZombie->mApp = theBoard->mApp"))
migration = save[migration_start:save.index("\t\t\tcase ZOMBIE_PAIL:", migration_start)]
burn = block(source, "void Zombie::ApplyBurn(")
burn = burn[:burn.index("\n\tif (mDead")]
transport_tail_start = save.index("\tif (theContext.mReading)\n\t\ttheZombie.mCataclysmDolphinEnteredPool")
transport_tail_end = save.index("\n\tif (!theContext.mReading || !theContext.mReader->AtEnd())", transport_tail_start)
transport_tail_end += len(block(save[transport_tail_end:], "\n\tif (!theContext.mReading || !theContext.mReader->AtEnd())"))
transport_tail = save[transport_tail_start:transport_tail_end]
pole_landing = block(block(source, "void Zombie::UpdateZombiePolevaulter()"),
                     "if (!aJumpEnds && aBodyReanim->mLoopCount > 0)")
pogo_update = block(source, "void Zombie::UpdateZombiePogo()")
pole_update = block(source, "void Zombie::UpdateZombiePolevaulter()")
mower_collision = block(mower, "void LawnMower::Update()")
mower_collision = mower_collision[mower_collision.index("\tRect aAttackRect"):
                                  mower_collision.index("\n\tif (mMowerState != LawnMowerState::MOWER_TRIGGERED")]
jump_draw = block(block(source, "void Zombie::GetDrawPos("),
                  "else if (mZombiePhase == ZombiePhase::PHASE_DOLPHIN_IN_JUMP)")
jump_in_place_start = save.index("\tif (theContext.mReading)\n\t\ttheZombie.mCataclysmDolphinJumpInPlace")
jump_in_place_tail = save[jump_in_place_start:save.index("\n}", jump_in_place_start)]

harness = r"""
#include "Lawn/Cataclysm.h"
#include <algorithm>
#include <cassert>
#include <cmath>
#include <iostream>
#include <string>
#include <vector>
constexpr int DOLPHIN_JUMP_TIME = 120, CATACLYSM_POGO_BOUNCE_TIME = 60, MAX_GRID_SIZE_X = 9;
constexpr int POGO_BOUNCE_TIME = 80;
constexpr int TICKS_BETWEEN_EATS = 4, WIDE_BOARD_WIDTH = 800;
constexpr float CHILLED_SPEED_FACTOR = 0.5f;
bool TestBit(unsigned flags, int bit) { return flags & (1U << bit); }
void AttachmentUpdateAndMove(int, float, float) {}
struct Rect {
    int mX, mWidth;
    Rect(int x, int, int width, int) : mX(x), mWidth(width) {}
};
int GetRectOverlap(Rect a, Rect b) {
    return std::min(a.mX+a.mWidth,b.mX+b.mWidth) - std::max(a.mX,b.mX);
}
enum class FoleyType { FOLEY_ZOMBIE_ENTERING_WATER, FOLEY_DOLPHIN_BEFORE_JUMPING, FOLEY_PLANT_WATER, FOLEY_BONK, FOLEY_SHIELD_HIT, FOLEY_GRASSSTEP, FOLEY_POLEVAULT };
constexpr auto FOLEY_SHIELD_HIT = FoleyType::FOLEY_SHIELD_HIT;
enum ZombieAttackType { ATTACKTYPE_VAULT, ATTACKTYPE_CHEW };
struct PlantHazard {
    explicit PlantHazard(void*) {}
    bool Protect(void*) { return false; }
};
struct Plant {
    SeedType mSeedType = SEED_PEASHOOTER;
    int mPlantCol = 6, mX = 520, mY = 280, mRow = 3, mPlantHealth = 12000;
    bool mDead = false, mSquished = false, airborne = false, inPlay = true;
    bool IsInPlay() { return inPlay; }
    bool NotOnGround() { return airborne; }
    void Squish() { mSquished = true; }
    Rect GetPlantRect() { return Rect(mX + 10, mY, mSeedType == SEED_TALLNUT ? 80 : 60, 80); }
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
    bool IsAdventureMode() { return true; }
    bool IsWallnutBowlingLevel() { return false; }
    bool IsIZombieLevel() { return false; }
    Reanimation* ReanimationGet(int) { return &body; }
    Reanimation* ReanimationTryToGet(int) { return &body; }
    Reanimation* AddReanimation(float, float, int, ReanimationType) { return &splash; }
    void AddPvzpParticle(float, float, int, ParticleEffect) {}
    void PlayFoley(FoleyType) {}
};
struct Board {
    LawnApp* mApp;
    struct Challenge { bool IZombieGetBrainTarget(Zombie*) { return false; } } challenge;
    Challenge* mChallenge = &challenge;
    bool adventure = true;
    bool realTargeting = false;
    std::vector<Plant*> mPlants;
    std::vector<Zombie*> mZombies;
    float GridToPixelX(int col, int) { return 40 + 80 * col; }
    float GridToPixelY(int, int row) { return 80 + 85 * row; }
    int PixelToGridXKeepOnBoard(int x, int) { return std::clamp((x - 40) / 80, 0, 8); }
    Plant* GetLadderAt(int, int) { return nullptr; }
    bool RowCanHaveZombies(int row) { return row >= 0 && row < 6; }
    void ShakeBoard(int, int) {}
};
struct Zombie {
    enum { ZOMBIE_WAVE_DEBUG = -1, ZOMBIE_WAVE_CUTSCENE = -2,
           ZOMBIE_WAVE_UI = -3, ZOMBIE_WAVE_WINNER = -4 };
    LawnApp* mApp;
    Board* mBoard;
    ZombiePhase mZombiePhase = PHASE_DOLPHIN_RIDING;
    ZombieType mZombieType = ZOMBIE_DOLPHIN_RIDER;
    ZombieHeight mZombieHeight = HEIGHT_ZOMBIE_NORMAL;
    Plant target;
    bool golden = false, chilled = false, frozen = false, opening = false, dieWhenCrushing = false;
    bool hasTarget = true;
    bool mMindControlled = false, mHasHead = true, mInPool = true, mYuckyFace = false;
    bool mIsEating = false, mDead = false, mCataclysmFootballGiga = false;
    bool mHasObject = true;
    int mUseLadderCol = -1;
    bool mCataclysmDolphinEnteredPool = false;
    bool mCataclysmDolphinJumpInPlace = false;
    std::string animation;
    bool mCataclysmJackExploding = false;
    int mCataclysmJackDeathAnimation = 0;
    int pogoBreaks = 0;
    CataclysmZombieRole mCataclysmRole = CataclysmZombieRole::NONE;
    ShieldType mShieldType = SHIELDTYPE_NONE;
    HelmType mHelmType = HELMTYPE_NONE;
    int mBodyHealth = 500, mBodyMaxHealth = 500, mZombieAge = 0, mCataclysmGrantedDoorHealth = 0;
    int burns = 0, mFlyingHealth = 20, mJustGotShotCounter = 0, mCataclysmCactusBalloonHits = 0;
    int mFromWave = 1, mCataclysmJumpStart = -1, mTargetCol = -1, mPhaseCounter = 0;
    int mRow = 3, mX = 615, mY = 335, mRenderOrder = 0, mBodyReanimID = 0, mYuckyFaceCounter = 0;
    float mPosX = 615, mAltitude = 0, mVelX = 0.5f, mOriginalAnimRate = 10, mScaleZombie = 1;
    float mCataclysmFlightStartX = 0, mCataclysmFlightEndX = 0;
    float mCataclysmJumpOffsetX = 0, mPosY = 335, mCataclysmFlightTime = 0;
    int mCataclysmFlightDuration = 0, mAttachmentID = 0, rendered = 0;
    Rect mZombieAttackRect{-29,0,70,115}, mZombieRect{0,0,0,0};
    std::vector<int> crushed;
    bool IsTangleKelpTarget() { return false; }
    bool IsTanglekelpTarget() { return false; }
    bool IsWalkingBackwards() { return mMindControlled; }
    bool IsMovingAtChilledSpeed() { return chilled; }
    bool IsImmobilizied() { return frozen; }
    bool IsOnBoard() { return mFromWave != ZOMBIE_WAVE_CUTSCENE && mFromWave != ZOMBIE_WAVE_UI; }
    bool IsDeadOrDying() { return mDead || mZombiePhase == PHASE_ZOMBIE_DYING; }
    bool IsChilled() const { return chilled; }
    bool IsFlying();
    int GetBobsledPosition() { return 0; }
    Rect GetZombieRect() { return Rect(300, 0, 42, 115); }
    bool HasCataclysmDoorProtection() { return false; }
    bool HasCataclysmGrantedDoor() { return false; }
    bool HasCataclysmJackDeathBlast() const { return false; }
    void GetGrantedDoorCenter(float&, float&) {}
    void TryEnderTeleport() {}
    void ThrowCataclysmGargantuar(bool) {}
    int TakeFlyingDamage(int, unsigned);
    void LandFlyer(unsigned) { mZombiePhase = PHASE_BALLOON_POPPING; }
    int TakeShieldDamage(int damage, unsigned) { return damage; }
    int TakeHelmDamage(int damage, unsigned) { return damage; }
    void TakeBodyDamage(int damage, unsigned) { mBodyHealth -= damage; }
    void TakeDamage(int, unsigned);
    void ApplyBurn(int,unsigned = 18U);
    bool EffectedByDamage(unsigned);
    int CataclysmDamageReductionPercent();
    void TestStats();
    bool ZombieNotWalking() { return frozen; }
    bool IsBouncingPogo() { return false; }
    bool IsBobsledTeamWithSled() { return false; }
    bool HasOpeningSlow() const { return opening; }
    Rect GetZombieAttackRect() { return Rect(static_cast<int>(mPosX) + mZombieAttackRect.mX, 0, mZombieAttackRect.mWidth, 115); }
    bool CanTargetPlant(Plant* plant, ZombieAttackType) { return !plant->NotOnGround(); }
    Plant* FindPlantTargetFromBoard(ZombieAttackType);
    Plant* FindPlantTarget(ZombieAttackType type) {
        return mBoard->realTargeting ? FindPlantTargetFromBoard(type) : (hasTarget ? &target : nullptr);
    }
    void PoolSplash(bool) {}
    void PickRandomSpeed() {}
    void SquishAllInSquare(int col, int, ZombieAttackType) {
        crushed.push_back(col);
        if (dieWhenCrushing) mDead = true;
    }
    void PlayZombieReanim(const char* name, ReanimLoopType, int, float rate) {
        animation = name;
        mApp->body = Reanimation{};
        mApp->body.mFrameCount = mApp->frames;
        mOriginalAnimRate = rate;
        UpdateAnimSpeed();
    }
    void StartWalkAnim(int) { animation = "anim_walk"; mVelX = 0.5f; mApp->body = Reanimation{}; }
    float OpeningWalkMultiplier() const;
    void ApplyAnimRate(float);
    void UpdateAnimSpeed();
    void UpdateZombieWalking();
    void UpdateZombieDolphinRider();
    Plant* FindTallnutJumpBlocker(float, float);
    void CarryZombiesWithDolphin(float);
    void UpdateReanim() { ++rendered; }
    float GetPosYBasedOnRow(int row) { return mBoard->GridToPixelY(0, row); }
    bool UpdateCataclysmFlight();
    void TestPoleLanding();
    void UpdateZombiePolevaulter();
    void TestPogoTallnutCollision();
    bool TestPoleTallnutCollision();
    void PogoBreak(unsigned) { ++pogoBreaks; mZombiePhase = PHASE_ZOMBIE_NORMAL; }
    float TestJumpDraw();
};
namespace Cataclysm {
bool HasZombieAbilities(const Board* board) { return board->adventure; }
const Variant* ActiveVariant(const Zombie& z) {
    static const Variant golden{ZOMBIE_DOLPHIN_RIDER, "Golden", "", 255, 255, 255};
    return z.golden ? &golden : nullptr;
}
bool UsesLongPoleVault(const Zombie& z) { return z.mZombieType == ZOMBIE_POLEVAULTER; }
""" + "\n".join(block(tuning, marker) for marker in (
    "int FlagSpeedPercent(", "static float BaseWalkMultiplier(", "float WalkMultiplier(",
    "bool IsRoadrunner(", "int ChewSpeedPercent(")) + r"""
}
""" + block(source, "float Zombie::OpeningWalkMultiplier() const") + \
    block(source, "void Zombie::ApplyAnimRate(") + anim + \
    block(source, "Plant* Zombie::FindPlantTarget(").replace("Zombie::FindPlantTarget(", "Zombie::FindPlantTargetFromBoard(") + \
    block(source, "Plant* Zombie::FindTallnutJumpBlocker(") + \
    block(source, "void Zombie::CarryZombiesWithDolphin(") + walking + \
    block(abilities, "void PlaceReinforcement(") + \
    block(abilities, "bool Zombie::UpdateCataclysmFlight()") + \
    block(source, "void Zombie::UpdateZombieDolphinRider()") + pole_update + \
    block(abilities, "int Zombie::CataclysmDamageReductionPercent()") + \
    block(source, "bool Zombie::IsFlying()") + \
    block(source, "int Zombie::TakeFlyingDamage(") + \
    block(source, "void Zombie::TakeDamage(") + \
    block(source, "bool Zombie::EffectedByDamage(") + \
    block(source, "static int BitesThisTick(") + burn + r"""
    ++burns;
    TakeDamage(theDamage, 18U);
}
void Zombie::TestStats() {
    const bool aRegularAdventure = Cataclysm::HasZombieAbilities(mBoard);
    const auto* aVariant = Cataclysm::ActiveVariant(*this);
    switch (mZombieType) {
""" + stats + r"""
    default: break;
    }
    mBodyMaxHealth = mBodyHealth;
}
void Migrate(Zombie* aZombie, Board* theBoard) {
    switch (aZombie->mZombieType) {
""" + migration + r"""
    default: break;
    }
}
void Resume(Zombie* aZombie, Board* theBoard) {
""" + resume + r"""
    aZombie->UpdateAnimSpeed();
}
void Zombie::TestPoleLanding() {
    auto* aBodyReanim = &mApp->body;
    bool aJumpEnds = false;
    int aCrushCol = -1;
""" + pole_landing + r"""
}
void Zombie::TestPogoTallnutCollision() {
""" + "\n".join(line for line in pogo_update.splitlines()
    if "const bool aCataclysm =" in line or "const int aBounceTime =" in line) + "\n" + \
    block(pogo_update, "if (mZombiePhase == ZombiePhase::PHASE_POGO_FORWARD_BOUNCE_2 && mPhaseCounter == aBounceTime * 7 / 8)") + r"""
}
bool Zombie::TestPoleTallnutCollision() {
    auto* aBodyReanim = &mApp->body;
    bool aJumpEnds = false;
""" + next(line for line in pole_update.splitlines() if "const bool aCataclysm =" in line) + "\n" + \
    pole_update[pole_update.index("\t\tPlant* aBlocker"):pole_update.index("\n\t\tif (!aJumpEnds && aBodyReanim->mLoopCount > 0)")] + r"""
    return aJumpEnds;
}
float Zombie::TestJumpDraw() {
    struct { float mImageOffsetX = 0, mClipHeight = 0; } theDrawPos;
    if (false) {}
""" + jump_draw + r"""
    return theDrawPos.mImageOffsetX;
}
struct TransportReader {
    std::vector<float> values;
    size_t index = 0;
    bool AtEnd() { return index == values.size(); }
};
struct TransportContext {
    bool mReading;
    TransportReader* mReader;
    void SyncFloat(float& value) {
        if (mReading) value = mReader->values.at(mReader->index++);
        else mReader->values.push_back(value);
    }
    void SyncBool(bool& value) {
        float stored = value ? 1 : 0;
        SyncFloat(stored);
        value = stored != 0;
    }
};
void SyncTransport(TransportContext& theContext, Zombie& theZombie) {
""" + transport_tail + r"""
}
void SyncJumpInPlace(TransportContext& theContext, Zombie& theZombie) {
""" + jump_in_place_tail + r"""
}
struct LawnMower {
    Board* mBoard;
    int mRow = 3, mowed = 0;
    LawnMowerState mMowerState = MOWER_READY;
    Rect GetLawnMowerAttackRect() { return Rect(300,0,80,115); }
    void MowZombie(Zombie* zombie) {
        ++mowed; zombie->mDead = true; mMowerState = MOWER_TRIGGERED;
    }
    void TestCollision() {
""" + mower_collision + r"""
    }
};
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
int Flight(bool golden, int frames, int chillMode, bool opening, int col = 6, bool freeze = false,
           bool resume = false, bool lethalLanding = false, float takeoffOffset = 95) {
    LawnApp app; app.frames = frames;
    Board board{&app};
    Zombie z{&app, &board};
    Zombie passenger{&app, &board}, corpse{&app, &board}, ui{&app, &board};
    passenger.mZombieType = ZOMBIE_BALLOON; passenger.mRow = 0;
    passenger.frozen = true; passenger.mMindControlled = true;
    corpse.mDead = true; ui.mFromWave = Zombie::ZOMBIE_WAVE_UI;
    board.mZombies = {&z, &passenger, &corpse, &ui};
    const float passengerStart = passenger.mPosX;
    z.golden = golden; z.opening = opening; z.dieWhenCrushing = lethalLanding;
    z.target.mPlantCol = col; z.target.mX = 40 + 80 * col;
    z.mPosX = z.target.mX + takeoffOffset; z.mX = static_cast<int>(z.mPosX);
    z.chilled = chillMode == 1;
    z.UpdateZombieDolphinRider();
    assert(z.mZombiePhase == PHASE_DOLPHIN_IN_JUMP);
    const float start = z.mPosX;
    const float landing = start - 320;
    const float end = landing;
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
        const float passengerBefore = passenger.mPosX;
        Tick(z);
        ++ticks;
        assert(ticks < 2000);
        assert(std::abs(passenger.mPosX - passengerStart - (z.mPosX - start)) < 0.02f);
        if (z.mZombiePhase != PHASE_DOLPHIN_IN_JUMP)
            assert(passenger.mPosX == passengerBefore);
        assert(passenger.mRow == 0 && passenger.mY == 335 && passenger.mPosY == 335);
        assert(passenger.mX == static_cast<int>(passenger.mPosX));
        assert(corpse.mPosX == 615 && ui.mPosX == 615);
        if (z.mZombiePhase == PHASE_DOLPHIN_IN_JUMP)
            assert(z.mPosX >= end - 3 && z.mPosX <= start);
    }
    assert(z.mZombiePhase == PHASE_DOLPHIN_WALKING_IN_POOL);
    assert(std::abs(z.mPosX - landing) < 0.001f);
    assert(z.mCataclysmJumpStart == -1);
    const int landingCol = board.PixelToGridXKeepOnBoard(static_cast<int>(landing + 5),z.mY);
    assert(z.crushed.size() == (golden ? static_cast<size_t>(col - landingCol + 1) : 0));
    return ticks;
}
int main() {
    for (bool variant : {false,true}) for (int scenario = 0; scenario < 4; ++scenario) {
        LawnApp app; Board board{&app}; Zombie z{&app,&board};
        z.golden = variant; z.target.mSeedType = SEED_TALLNUT;
        if (scenario == 1) board.adventure = false;
        if (scenario == 2) z.mMindControlled = true;
        if (scenario == 3) z.mFromWave = -1;
        const bool passes = scenario == 0;
        z.mZombieType = ZOMBIE_POGO; z.mZombiePhase = PHASE_POGO_FORWARD_BOUNCE_2;
        z.mPhaseCounter = (passes ? CATACLYSM_POGO_BOUNCE_TIME : POGO_BOUNCE_TIME) * 7 / 8;
        z.TestPogoTallnutCollision();
        assert(z.pogoBreaks == (passes ? 0 : 1));
        assert(z.mZombiePhase == (passes ? PHASE_POGO_FORWARD_BOUNCE_2 : PHASE_ZOMBIE_NORMAL));
        z.mZombieType = ZOMBIE_POLEVAULTER; z.mZombiePhase = PHASE_POLEVAULTER_IN_VAULT;
        z.mPosX = 615; z.mZombieHeight = HEIGHT_ZOMBIE_NORMAL;
        z.mTargetCol = 2; board.mPlants = {&z.target};
        app.body.mAnimTime = 0.65f;
        assert(z.TestPoleTallnutCollision());
        assert(z.mZombieHeight == HEIGHT_FALLING);
        assert(z.mPosX == (passes ? 615 : z.target.mX));
    }
    for (bool giga : {false,true}) for (int col : {2,4,6}) for (int state = 0; state < 9; ++state) {
        LawnApp app; Board board{&app}; Zombie z{&app,&board};
        z.mZombieType = ZOMBIE_POLEVAULTER; z.golden = giga;
        z.mZombiePhase = PHASE_POLEVAULTER_PRE_VAULT;
        Plant nut; nut.mSeedType = SEED_TALLNUT;
        nut.mPlantCol = col; nut.mX = board.GridToPixelX(col,z.mRow);
        if (state == 1) nut.mDead = true;
        if (state == 2) nut.mPlantHealth = 0;
        if (state == 3) nut.mSquished = true;
        if (state == 4) nut.airborne = true;
        if (state == 5) nut.inPlay = false;
        if (state == 6) --nut.mRow;
        if (state == 7) { nut.mPlantCol = 0; nut.mX = board.GridToPixelX(0,z.mRow); }
        board.mPlants = {&nut,&z.target};
        Plant landing[3];
        for (int i = 0; i < 3; ++i) {
            landing[i].mPlantCol = 2; landing[i].mX = board.GridToPixelX(2,z.mRow);
            landing[i].mRow = z.mRow+i-1; board.mPlants.push_back(&landing[i]);
        }
        z.chilled = giga;
        z.UpdateZombiePolevaulter();
        assert(z.mZombiePhase == PHASE_POLEVAULTER_IN_VAULT && !z.mHasObject);
        if (state == 8) app.body.mLoopCount = 1; // A resumed final frame must not snap through a blocker.
        for (int tick = 0; tick < 1000 && z.mZombiePhase == PHASE_POLEVAULTER_IN_VAULT; ++tick) {
            z.UpdateZombieWalking();
            z.UpdateZombiePolevaulter();
            app.body.Advance();
        }
        const bool blocked = state == 0 || state == 8;
        assert(z.mZombiePhase == PHASE_POLEVAULTER_POST_VAULT);
        assert(z.mZombieHeight == (blocked ? HEIGHT_FALLING : HEIGHT_ZOMBIE_NORMAL));
        if (blocked) assert(!nut.mSquished);
        for (int i = 0; i < 3; ++i)
            assert(landing[i].mSquished == (!blocked && (giga || i == 1)));
        assert(z.target.mSquished == false);
        if (blocked) assert(z.mPosX >= nut.mX+25 && z.mPosX <= 615);
        else assert(z.mPosX == board.GridToPixelX(2,z.mRow)-20);
    }
    for (bool giga : {false,true}) {
        LawnApp app; Board board{&app}; Zombie z{&app,&board};
        z.mZombieType = ZOMBIE_POLEVAULTER; z.golden = giga;
        z.mZombiePhase = PHASE_POLEVAULTER_IN_VAULT; z.mTargetCol = 2;
        z.mPosX = 350; z.mX = 350;
        Plant nut; nut.mSeedType = SEED_TALLNUT; nut.mPlantCol = 3;
        nut.mX = board.GridToPixelX(3,z.mRow); board.mPlants = {&nut};
        // A newly planted nut blocks a fast airborne step as well as a saved landing.
        z.mVelX = 200; app.body.mAnimRate = z.mOriginalAnimRate;
        z.UpdateZombieWalking();
        assert(z.mPosX == nut.mX+25);
        app.body.mLoopCount = 1;
        z.UpdateZombiePolevaulter();
        assert(z.mPosX >= nut.mX+25 && !nut.mSquished);
        assert(z.mZombiePhase == PHASE_POLEVAULTER_POST_VAULT);
    }
    for (bool giga : {false,true}) {
        LawnApp app; Board board{&app}; Zombie dolphin{&app,&board}, pole{&app,&board};
        pole.mZombieType = ZOMBIE_POLEVAULTER; pole.golden = giga;
        pole.mZombiePhase = PHASE_POLEVAULTER_IN_VAULT; pole.mTargetCol = 2;
        dolphin.mZombiePhase = PHASE_DOLPHIN_IN_JUMP;
        Plant nut; nut.mSeedType = SEED_TALLNUT;
        nut.mX = board.GridToPixelX(4,pole.mRow); nut.mPlantCol = 4;
        board.mPlants = {&nut}; board.mZombies = {&dolphin,&pole};
        dolphin.CarryZombiesWithDolphin(-400);
        assert(pole.mPosX == nut.mX+25);
        app.body.mLoopCount = 1;
        pole.UpdateZombiePolevaulter();
        assert(pole.mPosX == nut.mX+25 && !nut.mSquished);
        assert(pole.mZombiePhase == PHASE_POLEVAULTER_POST_VAULT);
    }
    const unsigned damageFlags = (1U << DAMAGES_GROUND) | (1U << DAMAGES_OFF_GROUND);
    for (bool golden : {false,true}) for (bool inPool : {false,true}) {
        LawnApp app; Board board{&app};
        Zombie dolphin{&app,&board}, passenger{&app,&board};
        dolphin.golden=golden; dolphin.mInPool=inPool;
        dolphin.mZombiePhase=PHASE_ZOMBIE_NORMAL;
        dolphin.mCataclysmDolphinEnteredPool=true;
        board.mZombies={&dolphin,&passenger};
        for(int tick=0;tick<1000;++tick) {
            dolphin.UpdateZombieDolphinRider();
            dolphin.CarryZombiesWithDolphin(-10);
            app.body.Advance();
            assert(dolphin.mZombiePhase==PHASE_ZOMBIE_NORMAL);
            assert(passenger.mPosX==615);
            assert(dolphin.CataclysmDamageReductionPercent()==0);
        }
    }
    for (bool golden : {false,true}) {
        for (auto phase : {PHASE_DOLPHIN_WALKING,PHASE_DOLPHIN_INTO_POOL,PHASE_DOLPHIN_RIDING,
                           PHASE_DOLPHIN_WALKING_IN_POOL,PHASE_DOLPHIN_WALKING_WITHOUT_DOLPHIN}) {
            LawnApp app; Board board{&app};
            Zombie dolphin{&app,&board}, passenger{&app,&board};
            dolphin.golden = golden; dolphin.hasTarget = false;
            dolphin.mZombiePhase = phase;
            dolphin.mCataclysmDolphinEnteredPool = phase != PHASE_DOLPHIN_INTO_POOL;
            board.mZombies = {&dolphin,&passenger};
            for (int tick=0; tick<100; ++tick) {
                dolphin.UpdateZombieDolphinRider();
                dolphin.UpdateZombieWalking();
                dolphin.CarryZombiesWithDolphin(-10);
                app.body.Advance();
                assert(passenger.mPosX == 615 && passenger.mX == 615 && passenger.rendered == 0);
            }
        }
        LawnApp app; Board board{&app}; Zombie dolphin{&app,&board}, passenger{&app,&board};
        dolphin.mZombiePhase = PHASE_DOLPHIN_IN_JUMP;
        dolphin.mCataclysmJumpStart = 6; board.mZombies = {&dolphin,&passenger};
        dolphin.CarryZombiesWithDolphin(10);
        assert(passenger.mPosX == 615);
        for (float progress : {0.0f,0.25f,0.5f,0.75f,1.0f}) {
            app.body.mAnimTime = progress; dolphin.mAltitude = 10*progress;
            assert(std::abs(dolphin.TestJumpDraw() - (70 + 104*progress)) < 0.001f);
        }
    }
    for (bool enabled : {false,true}) for (auto state : {MOWER_READY,MOWER_TRIGGERED}) {
        for (auto type : {ZOMBIE_POLEVAULTER,ZOMBIE_DOLPHIN_RIDER,ZOMBIE_NORMAL}) {
            for (auto phase : {PHASE_POLEVAULTER_PRE_VAULT,PHASE_POLEVAULTER_IN_VAULT,
                               PHASE_POLEVAULTER_POST_VAULT,PHASE_DOLPHIN_RIDING,
                               PHASE_DOLPHIN_IN_JUMP,PHASE_DOLPHIN_WALKING_IN_POOL}) {
                LawnApp app; Board board{&app}; board.adventure = enabled;
                Zombie zombie{&app,&board}; zombie.mZombieType = type; zombie.mZombiePhase = phase;
                board.mZombies = {&zombie};
                LawnMower mower{&board}; mower.mMowerState = state;
                mower.TestCollision();
                const bool clearsMower = enabled &&
                    ((type == ZOMBIE_POLEVAULTER && phase == PHASE_POLEVAULTER_IN_VAULT) ||
                     (type == ZOMBIE_DOLPHIN_RIDER && phase == PHASE_DOLPHIN_IN_JUMP));
                assert(mower.mowed == (clearsMower ? 0 : 1));
                assert(zombie.mDead == !clearsMower);
                assert(mower.mMowerState == (clearsMower ? state : MOWER_TRIGGERED));
            }
        }
    }
    for (bool golden : {false, true}) {
        LawnApp app; Board board{&app}; Zombie z{&app, &board};
        z.golden = golden; z.TestStats();
        const int expectedHealth = golden ? 1000 : 800;
        assert(z.mBodyHealth == expectedHealth && z.mBodyMaxHealth == expectedHealth);
        z.mInPool = false;
        for (auto phase : {PHASE_DOLPHIN_WALKING, PHASE_DOLPHIN_INTO_POOL}) {
            z.mZombiePhase = phase;
            assert(z.CataclysmDamageReductionPercent() == 100);
            assert(!z.EffectedByDamage(damageFlags));
            z.TakeDamage(9000, 0U); z.ApplyBurn(9000);
            assert(z.mBodyHealth == expectedHealth && z.burns == 0);
        }
        for (auto phase : {PHASE_DOLPHIN_RIDING, PHASE_DOLPHIN_IN_JUMP, PHASE_DOLPHIN_WALKING_IN_POOL,
                           PHASE_DOLPHIN_WALKING_WITHOUT_DOLPHIN}) {
            z.mZombiePhase = phase;
            assert(z.CataclysmDamageReductionPercent() == 0 && z.EffectedByDamage(damageFlags));
            z.mBodyHealth = expectedHealth; z.TakeDamage(100, 0U);
            assert(z.mBodyHealth == expectedHealth - 100);
        }
        z.mZombiePhase = PHASE_DOLPHIN_INTO_POOL; app.body.mLoopCount = 1;
        z.UpdateZombieDolphinRider();
        assert(z.mInPool && z.mCataclysmDolphinEnteredPool);
        assert(z.CataclysmDamageReductionPercent() == 0);
        z.mZombiePhase = PHASE_DOLPHIN_WALKING; z.mInPool = false;
        assert(z.CataclysmDamageReductionPercent() == 0);
        z.UpdateZombieDolphinRider();
        assert(z.mZombiePhase == PHASE_DOLPHIN_WALKING);
        for (auto phase : {PHASE_DOLPHIN_WALKING, PHASE_DOLPHIN_INTO_POOL, PHASE_DOLPHIN_RIDING,
                           PHASE_DOLPHIN_WALKING_IN_POOL, PHASE_DOLPHIN_WALKING_WITHOUT_DOLPHIN}) {
            z.mZombiePhase = phase;
            assert(Cataclysm::WalkMultiplier(z) == 1.5f && Cataclysm::ChewSpeedPercent(z) == 120);
            for (bool opening : {false, true}) for (bool chilled : {false, true}) {
                z.opening = opening; z.chilled = chilled;
                z.mPosX = 600; z.mVelX = 0.5f;
                z.UpdateZombieWalking();
                const float expectedDistance = 0.75f * (opening ? 0.5f : 1.0f) / (chilled ? 2 : 1);
                assert(std::abs(600 - z.mPosX - expectedDistance) < 0.0001f);
                int bites = 0;
                for (z.mZombieAge = 1; z.mZombieAge <= 200; ++z.mZombieAge) bites += BitesThisTick(z);
                assert(bites == (opening ? 30 : 60) / (chilled ? 2 : 1));
                z.mIsEating = true;
                z.UpdateAnimSpeed();
                const float expectedRate = 36.0f * 1.2f * (opening ? 0.5f : 1.0f) / (chilled ? 2 : 1);
                assert(std::abs(app.body.mAnimRate - expectedRate) < 0.0001f);
                z.mIsEating = false;
            }
        }
        for (int oldMax : {500, 640, 750, 800, 900, 1000, 1500, 2500}) {
            z.mBodyMaxHealth = oldMax; z.mBodyHealth = oldMax / 2;
            Migrate(&z, &board);
            assert(z.mBodyMaxHealth == expectedHealth && z.mBodyHealth == expectedHealth / 2);
            z.mBodyHealth -= 100; Migrate(&z, &board);
            assert(z.mBodyHealth == expectedHealth / 2 - 100);
        }
        board.adventure = false; z.mZombiePhase = PHASE_DOLPHIN_RIDING;
        z.mBodyHealth = 500; z.TestStats();
        assert(z.mBodyHealth == 500 && z.CataclysmDamageReductionPercent() == 0);
        z.mZombiePhase = PHASE_DOLPHIN_WALKING_IN_POOL;
        assert(Cataclysm::WalkMultiplier(z) == 1 && Cataclysm::ChewSpeedPercent(z) == 100);
    }
    for (bool variant : {false,true}) {
        LawnApp app; Board board{&app}; Zombie balloon{&app,&board};
        balloon.mZombieType = ZOMBIE_BALLOON; balloon.golden = variant;
        const float multiplier = variant ? 8.5f : 6.5f;
        for (auto phase : {PHASE_BALLOON_FLYING, PHASE_BALLOON_POPPING, PHASE_BALLOON_WALKING}) {
            balloon.mZombiePhase = phase;
            assert(Cataclysm::WalkMultiplier(balloon) == multiplier * 0.75f);
            assert(Cataclysm::ChewSpeedPercent(balloon) == static_cast<int>(multiplier * 100));
            for (bool opening : {false,true}) for (bool chilled : {false,true}) {
                balloon.opening = opening; balloon.chilled = chilled;
                const float slow = (opening ? 0.5f : 1.0f) * (chilled ? 0.5f : 1.0f);
                balloon.mPosX = 600; balloon.mVelX = 0.5f;
                balloon.UpdateZombieWalking();
                assert(std::abs(600 - balloon.mPosX - 0.5f * multiplier * 0.75f * slow) < 0.0001f);
                int bites = 0;
                for (balloon.mZombieAge = 1; balloon.mZombieAge <= 4000; ++balloon.mZombieAge)
                    bites += BitesThisTick(balloon);
                assert(bites == static_cast<int>(1000 * multiplier * slow));
                balloon.mIsEating = true;
                balloon.UpdateAnimSpeed();
                assert(std::abs(app.body.mAnimRate - 20 * multiplier * slow) < 0.0001f);
                balloon.mIsEating = false;
            }
        }
        for (int excluded = 0; excluded < 3; ++excluded) {
            board.adventure = excluded != 0;
            balloon.mFromWave = excluded == 1 ? -1 : 1;
            balloon.mMindControlled = excluded == 2;
            assert(Cataclysm::ChewSpeedPercent(balloon) == 100);
        }
    }
    for (bool variant : {false,true}) for (bool opening : {false,true}) for (bool chilled : {false,true})
        for (auto type : {ZOMBIE_JACK_IN_THE_BOX, ZOMBIE_POGO}) {
        LawnApp app; Board board{&app}; Zombie jack{&app,&board};
        jack.mZombieType = type; jack.mZombiePhase = PHASE_ZOMBIE_NORMAL;
        jack.golden = variant; jack.opening = opening; jack.chilled = chilled;
        jack.mPosX = 600; jack.mVelX = 0.5f;
        const float slow = (opening ? 0.5f : 1.0f) * (chilled ? 0.5f : 1.0f);
        jack.UpdateZombieWalking();
        const float speed = type == ZOMBIE_POGO ? 4.5f * 0.7f : 5.625f * 0.75f;
        assert(std::abs(600 - jack.mPosX - 0.5f * speed * slow) < 0.0001f);
        assert(Cataclysm::ChewSpeedPercent(jack) == 100);
        jack.mFromWave = -1;
        assert(Cataclysm::WalkMultiplier(jack) == 1.0f);
        jack.mFromWave = 1; jack.mMindControlled = true;
        assert(Cataclysm::WalkMultiplier(jack) == 1.0f);
        jack.mMindControlled = false; board.adventure = false; jack.golden = false;
        assert(Cataclysm::WalkMultiplier(jack) == 1.0f);
    }
    for (bool bodyOnly : {false,true}) {
        LawnApp app; Board board{&app}; Zombie balloon{&app,&board};
        balloon.mZombieType = ZOMBIE_BALLOON;
        balloon.mZombiePhase = PHASE_BALLOON_FLYING;
        balloon.TakeDamage(15,bodyOnly ? 1U << DAMAGE_BYPASSES_BALLOON : 0U);
        assert(balloon.mFlyingHealth == (bodyOnly ? 20 : 5));
        assert(balloon.mBodyHealth == (bodyOnly ? 485 : 500));
        balloon.TakeDamage(15,bodyOnly ? 1U << DAMAGE_BYPASSES_BALLOON : 0U);
        assert(balloon.mFlyingHealth == (bodyOnly ? 20 : 0));
        assert(balloon.mZombiePhase == (bodyOnly ? PHASE_BALLOON_FLYING : PHASE_BALLOON_POPPING));
        assert(balloon.mBodyHealth == (bodyOnly ? 470 : 490));
    }
    for (ZombieType type : {ZOMBIE_NORMAL, ZOMBIE_SNORKEL, ZOMBIE_FLAG}) {
        for (bool opening : {false, true}) for (bool chilled : {false, true}) {
            LawnApp app; Board board{&app}; Zombie z{&app, &board};
            z.mZombieType = type; z.opening = opening; z.chilled = chilled;
            int bites = 0;
            for (z.mZombieAge = 1; z.mZombieAge <= 2000; ++z.mZombieAge)
                bites += BitesThisTick(z);
            const int expected = type == ZOMBIE_FLAG ? (opening ? 499 : 998) :
                type == ZOMBIE_SNORKEL ? (opening ? 1000 : 2000) : (opening ? 250 : 500);
            assert(bites == expected / (chilled ? 2 : 1));
        }
    }
    for (int frames : {23, 37}) for (bool golden : {false, true}) for (bool opening : {false, true}) {
        int normal = Flight(golden, frames, 0, opening);
        int chilled = Flight(golden, frames, 1, opening);
        assert(std::abs(chilled - normal * 2) <= 2);
        Flight(golden, frames, 2, opening);
        Flight(golden, frames, 3, opening);
        Flight(golden, frames, 2, opening, 1, true, true);
    }
    Flight(true, 23, 0, false, 6, false, false, true);
    for (bool golden : {false,true}) for (int col : {0,1,4,8}) for (float offset : {50.5f,95.0f,130.75f})
        Flight(golden,23,0,false,col,false,false,false,offset);
    {
        LawnApp app; Board board{&app}; Zombie source{&app, &board};
        std::vector<Zombie> passengers;
        for (auto type : {ZOMBIE_NORMAL, ZOMBIE_ZAMBONI, ZOMBIE_BALLOON, ZOMBIE_BOBSLED,
                          ZOMBIE_BOSS, ZOMBIE_BUNGEE, ZOMBIE_DIGGER, ZOMBIE_POGO}) {
            Zombie passenger{&app, &board};
            passenger.mZombieType = type; passenger.mRow = passengers.size() % 6;
            passenger.mMindControlled = true; passenger.frozen = true;
            passengers.push_back(passenger);
        }
        Zombie pole{&app, &board}, flight{&app, &board}, dying{&app, &board};
        pole.mZombieType = ZOMBIE_POLEVAULTER; pole.mZombiePhase = PHASE_POLEVAULTER_IN_VAULT;
        pole.mTargetCol = 4;
        flight.mZombieType = ZOMBIE_GARGANTUAR; flight.mCataclysmFlightDuration = 100;
        flight.mCataclysmFlightTime = 10;
        flight.mCataclysmFlightStartX = 1000; flight.mCataclysmFlightEndX = 400;
        flight.mPosX = 940;
        dying.mZombiePhase = PHASE_ZOMBIE_DYING;
        source.mZombiePhase = PHASE_DOLPHIN_IN_JUMP;
        board.mZombies = {&source, &pole, &flight, &dying};
        for (auto& passenger : passengers) board.mZombies.push_back(&passenger);
        passengers[0].mFromWave = Zombie::ZOMBIE_WAVE_DEBUG;
        source.CarryZombiesWithDolphin(-80.25f);
        for (size_t i = 0; i < passengers.size(); ++i) {
            assert(passengers[i].mPosX == 534.75f && passengers[i].mX == 534);
            assert(passengers[i].mRow == static_cast<int>(i % 6) && passengers[i].mPosY == 335);
            assert(passengers[i].rendered == 1);
        }
        assert(dying.mPosX == 615);
        app.body.mLoopCount = 1; pole.TestPoleLanding();
        assert(pole.mPosX == board.GridToPixelX(4, pole.mRow) - 20 - 80.25f);
        flight.UpdateCataclysmFlight();
        assert(std::abs(flight.mPosX - 853.75f) < 0.001f);
        assert(flight.mCataclysmFlightStartX == 919.75f && flight.mCataclysmFlightEndX == 319.75f);
        source.mDead = true; source.CarryZombiesWithDolphin(-20);
        assert(passengers[0].mPosX == 534.75f);
        source.mDead = false; board.adventure = false; source.CarryZombiesWithDolphin(-20);
        assert(passengers[0].mPosX == 534.75f);
    }
    for (bool golden : {false, true}) {
        LawnApp firstApp, secondApp;
        Board board{&firstApp};
        Zombie first{&firstApp, &board}, second{&secondApp, &board}, passenger{&firstApp, &board};
        first.golden = golden; second.golden = !golden; second.mRow = 2;
        board.mZombies = {&first, &second, &passenger};
        first.UpdateZombieDolphinRider(); second.UpdateZombieDolphinRider();
        float totalOwnMovement = 0;
        for (int tick = 0; first.mZombiePhase == PHASE_DOLPHIN_IN_JUMP ||
                           second.mZombiePhase == PHASE_DOLPHIN_IN_JUMP; ++tick) {
            assert(tick < 2000);
            if (tick == 10 || tick == 30) {
                first.frozen = tick == 10; first.UpdateAnimSpeed();
            }
            if (tick == 60) {
                first.mCataclysmDolphinEnteredPool = true;
                TransportReader saved;
                TransportContext writer{false, &saved};
                SyncTransport(writer, first);
                const float offset = first.mCataclysmJumpOffsetX;
                first.mCataclysmJumpOffsetX = 0; first.mCataclysmDolphinEnteredPool = false;
                TransportContext reader{true, &saved};
                SyncTransport(reader, first);
                assert(first.mCataclysmJumpOffsetX == offset && first.mCataclysmDolphinEnteredPool);
                Resume(&first, &board);
            }
            float oldFirst = first.mPosX, oldSecond = second.mPosX;
            const bool firstJumping = first.mZombiePhase == PHASE_DOLPHIN_IN_JUMP;
            if (firstJumping) Tick(first);
            const float firstMovement = first.mPosX - oldFirst;
            assert(std::abs(second.mPosX - oldSecond - firstMovement) < 0.001f);
            oldSecond = second.mPosX; oldFirst = first.mPosX;
            const bool secondJumping = second.mZombiePhase == PHASE_DOLPHIN_IN_JUMP;
            if (secondJumping) Tick(second);
            const float secondMovement = second.mPosX - oldSecond;
            assert(std::abs(first.mPosX - oldFirst - secondMovement) < 0.001f);
            totalOwnMovement += firstMovement + secondMovement;
            assert(std::abs(passenger.mPosX - 615 - totalOwnMovement) < 0.03f);
            assert(first.mRow == 3 && second.mRow == 2 && passenger.mRow == 3);
        }
        assert(std::abs(first.mPosX - 295) < 0.03f && std::abs(second.mPosX - 295) < 0.03f);
        assert(std::abs(passenger.mPosX - 295) < 0.03f);
        assert(std::abs(totalOwnMovement + 320) < 0.03f);
    }
    for (bool reverse : {false,true}) {
        LawnApp apps[8];
        Board board{&apps[0]};
        std::vector<Zombie> dolphins;
        dolphins.reserve(8);
        for (auto& app : apps) dolphins.push_back(Zombie{&app,&board});
        Zombie passenger{&apps[0],&board};
        int col = 1;
        for (auto& dolphin : dolphins) {
            dolphin.target.mPlantCol = col++;
            dolphin.target.mX = board.GridToPixelX(dolphin.target.mPlantCol,dolphin.mRow);
            dolphin.mPosX = dolphin.target.mX + 95;
            board.mZombies.push_back(&dolphin);
            dolphin.UpdateZombieDolphinRider();
        }
        board.mZombies.push_back(&passenger);
        for (int tick=0; tick<300; ++tick) {
            const float oldPassengerX = passenger.mPosX;
            for (int i=0; i<8; ++i) {
                auto& dolphin = dolphins[reverse ? 7-i : i];
                if (dolphin.mZombiePhase == PHASE_DOLPHIN_IN_JUMP) Tick(dolphin);
                const float landing = dolphin.target.mX + 95 - 320;
                assert(dolphin.mPosX >= landing);
            }
            assert(oldPassengerX - passenger.mPosX <= 320.0f/230.0f + 0.01f);
        }
        for (const auto& dolphin : dolphins) {
            assert(dolphin.mZombiePhase == PHASE_DOLPHIN_WALKING_IN_POOL);
            assert(dolphin.mPosX == dolphin.target.mX + 95 - 320);
        }
        assert(std::abs(passenger.mPosX - 295) < 0.02f);
    }
    for (auto phase : {PHASE_DOLPHIN_WALKING, PHASE_DOLPHIN_INTO_POOL, PHASE_DOLPHIN_RIDING,
                       PHASE_DOLPHIN_IN_JUMP, PHASE_DOLPHIN_WALKING_IN_POOL,
                       PHASE_DOLPHIN_WALKING_WITHOUT_DOLPHIN}) {
        LawnApp app; Board board{&app}; Zombie legacy{&app, &board};
        legacy.mInPool = false; legacy.mZombiePhase = phase;
        TransportReader oldSave; TransportContext reader{true, &oldSave};
        SyncTransport(reader, legacy);
        legacy.mCataclysmDolphinJumpInPlace=true;
        SyncJumpInPlace(reader,legacy);
        assert(!legacy.mCataclysmDolphinJumpInPlace);
        const bool beforeEntry = phase == PHASE_DOLPHIN_WALKING || phase == PHASE_DOLPHIN_INTO_POOL;
        assert(legacy.mCataclysmDolphinEnteredPool == !beforeEntry);
        assert(legacy.CataclysmDamageReductionPercent() == (beforeEntry ? 100 : 0));
    }
    {
        LawnApp app; Board board{&app}; Zombie carried{&app, &board};
        carried.mInPool = false; carried.mZombiePhase = PHASE_DOLPHIN_WALKING; carried.mPosX = 0;
        TransportReader oldSave; TransportContext reader{true, &oldSave};
        SyncTransport(reader, carried);
        assert(carried.mCataclysmDolphinEnteredPool && carried.CataclysmDamageReductionPercent() == 0);
        carried.mCataclysmDolphinEnteredPool = false;
        carried.mInPool = false; carried.mZombiePhase = PHASE_DOLPHIN_WALKING;
        carried.mX = 560; carried.mPosX = 560;
        carried.UpdateZombieDolphinRider();
        assert(carried.mZombiePhase == PHASE_DOLPHIN_INTO_POOL);
    }
    for (bool golden : {false,true}) for (int col : {2,3,4,5,6}) for (int scenario=0;scenario<4;++scenario) {
        LawnApp app; Board board{&app}; board.realTargeting = true;
        Zombie rider{&app,&board}, passenger{&app,&board};
        rider.golden = golden; rider.mPosX = 590; rider.mX = 590;
        rider.chilled = scenario==1;
        Plant tallnut;
        tallnut.mSeedType = SEED_TALLNUT; tallnut.mPlantCol = col;
        tallnut.mX = board.GridToPixelX(col,rider.mRow);
        board.mPlants = {&tallnut};
        if (col != 6) board.mPlants.push_back(&rider.target);
        board.mZombies = {&rider,&passenger};
        rider.UpdateZombieDolphinRider();
        assert(rider.mZombiePhase == PHASE_DOLPHIN_IN_JUMP && rider.mCataclysmDolphinJumpInPlace);
        assert(rider.mPosX == 590 && rider.mVelX == 0 && rider.animation=="anim_dolphinjump");
        assert(passenger.mPosX == 615 && passenger.rendered == 0 && rider.crushed.empty());
        int ticks=0;
        bool resumed=false;
        while(rider.mZombiePhase==PHASE_DOLPHIN_IN_JUMP) {
            assert(ticks<1000);
            if(scenario==2 && ticks==50) {
                rider.frozen=true; rider.UpdateAnimSpeed();
                const float progress=app.body.mAnimTime;
                for(int frozenTick=0;frozenTick<30;++frozenTick) Tick(rider);
                assert(app.body.mAnimTime==progress && rider.mPosX==590);
                rider.frozen=false; rider.UpdateAnimSpeed();
            }
            if(scenario==3 && !resumed && app.body.mAnimTime>=0.4f) {
                TransportReader saved; TransportContext writer{false,&saved};
                SyncJumpInPlace(writer,rider);
                rider.mCataclysmDolphinJumpInPlace=false; rider.mVelX=99;
                TransportContext reader{true,&saved}; SyncJumpInPlace(reader,rider);
                Resume(&rider,&board);
                assert(rider.mCataclysmDolphinJumpInPlace && rider.mVelX==0);
                resumed=true;
            }
            rider.CarryZombiesWithDolphin(-80);
            Tick(rider); ++ticks;
            assert(rider.mPosX==590 && passenger.mPosX==615 && passenger.rendered==0 && rider.crushed.empty());
            if(rider.mZombiePhase==PHASE_DOLPHIN_IN_JUMP)
                assert(rider.animation=="anim_dolphinjump" && rider.mCataclysmDolphinJumpInPlace);
        }
        assert(ticks>200 && (scenario!=1 || ticks>400));
        assert(rider.mZombiePhase==PHASE_DOLPHIN_WALKING_IN_POOL && !rider.mCataclysmDolphinJumpInPlace);
        assert(rider.mCataclysmJumpStart==-1 && rider.mVelX>0);
        const float blockX = tallnut.mX + 25;
        for (int tick=0; tick<1000; ++tick) {
            rider.UpdateZombieDolphinRider();
            rider.UpdateZombieWalking();
            assert(rider.mZombiePhase == PHASE_DOLPHIN_WALKING_IN_POOL && rider.mPosX >= blockX);
            assert(passenger.mPosX == 615 && rider.crushed.empty());
        }
        assert(rider.mPosX == blockX);
        assert(rider.FindPlantTarget(ATTACKTYPE_CHEW) == &tallnut);
    }
    for (bool golden : {false,true}) for (float start : {520.0f,540.0f,545.0f}) {
        LawnApp app; Board board{&app}; board.realTargeting = true;
        Zombie source{&app,&board}, rider{&app,&board};
        source.mZombiePhase = PHASE_DOLPHIN_IN_JUMP;
        rider.golden = golden; rider.mPosX = start; rider.mX = static_cast<int>(start);
        Plant tallnut; tallnut.mSeedType = SEED_TALLNUT;
        board.mPlants = {&tallnut}; board.mZombies = {&source,&rider};
        source.CarryZombiesWithDolphin(-320);
        assert(rider.mPosX == start);
        rider.UpdateZombieDolphinRider();
        assert(rider.mZombiePhase == PHASE_DOLPHIN_IN_JUMP && rider.mCataclysmDolphinJumpInPlace);
        assert(rider.mPosX == 545 && rider.crushed.empty());
        source.CarryZombiesWithDolphin(-320);
        assert(rider.mPosX==545);
        for(int tick=0;rider.mZombiePhase==PHASE_DOLPHIN_IN_JUMP;++tick) {
            assert(tick<1000); Tick(rider);
            assert(rider.mPosX==545 && rider.crushed.empty());
        }
        assert(rider.mZombiePhase==PHASE_DOLPHIN_WALKING_IN_POOL);
    }
    for (bool golden : {false,true}) for (int col : {1,8}) {
        LawnApp app; Board board{&app}; board.realTargeting = true;
        Zombie rider{&app,&board}; rider.golden = golden; rider.mPosX = 590; rider.mX = 590;
        Plant tallnut; tallnut.mSeedType = SEED_TALLNUT;
        tallnut.mPlantCol = col; tallnut.mX = board.GridToPixelX(col,rider.mRow);
        board.mPlants = {&tallnut,&rider.target};
        rider.UpdateZombieDolphinRider();
        assert(rider.mZombiePhase == PHASE_DOLPHIN_IN_JUMP);
    }
    for (bool golden : {false,true}) for (auto phase : {
            PHASE_DOLPHIN_WALKING,PHASE_DOLPHIN_INTO_POOL,PHASE_DOLPHIN_RIDING,
            PHASE_DOLPHIN_WALKING_IN_POOL,PHASE_DOLPHIN_WALKING_WITHOUT_DOLPHIN,
            PHASE_ZOMBIE_NORMAL}) {
        LawnApp sourceApp, carriedApp; Board board{&sourceApp}; board.realTargeting = true;
        Zombie source{&sourceApp,&board}, carried{&carriedApp,&board};
        source.mZombiePhase = PHASE_DOLPHIN_IN_JUMP;
        carried.golden = golden; carried.mZombiePhase = phase;
        carried.mRow = 2; carried.mPosX = 590; carried.mX = 590;
        Plant near, far, otherLane;
        near.mSeedType = far.mSeedType = otherLane.mSeedType = SEED_TALLNUT;
        near.mRow = far.mRow = 2;
        near.mX = 440; far.mX = 280; otherLane.mX = 520;
        board.mPlants = {&far,&otherLane,&near};
        board.mZombies = {&source,&carried};
        for (int push=0; push<8; ++push) {
            source.CarryZombiesWithDolphin(-320);
            assert(carried.mPosX == 465 && carried.mX == 465 && carried.mRow == 2);
        }
        if (phase == PHASE_DOLPHIN_WALKING || phase == PHASE_DOLPHIN_INTO_POOL) {
            carried.mCataclysmDolphinEnteredPool = false;
            if (phase == PHASE_DOLPHIN_WALKING) carried.UpdateZombieDolphinRider();
            carriedApp.body.mLoopCount = 1;
            carried.UpdateZombieDolphinRider();
            assert(carried.mZombiePhase == PHASE_DOLPHIN_RIDING && carried.mPosX == 465);
        }
        carried.UpdateZombieDolphinRider();
        carried.UpdateZombieWalking();
        assert(carried.mPosX == 465);
        const bool jumpsInPlace=phase==PHASE_DOLPHIN_WALKING || phase==PHASE_DOLPHIN_INTO_POOL ||
            phase==PHASE_DOLPHIN_RIDING;
        assert((carried.mZombiePhase==PHASE_DOLPHIN_IN_JUMP)==jumpsInPlace);
        assert(carried.mCataclysmDolphinJumpInPlace==jumpsInPlace);
    }
    for (bool golden : {false,true}) for (int col : {2,3,6}) {
        LawnApp app; Board board{&app}; board.realTargeting = true;
        Zombie rider{&app,&board}, passenger{&app,&board};
        rider.golden = golden; rider.mPosX = 590; rider.mX = 590;
        board.mPlants = {&rider.target}; board.mZombies = {&rider,&passenger};
        rider.UpdateZombieDolphinRider();
        Plant tallnut; tallnut.mSeedType = SEED_TALLNUT;
        tallnut.mPlantCol = col; tallnut.mX = board.GridToPixelX(col,rider.mRow);
        board.mPlants.push_back(&tallnut);
        app.body.mLoopCount = 1; app.body.mAnimTime = 1;
        rider.UpdateZombieDolphinRider();
        assert(rider.mZombiePhase == PHASE_DOLPHIN_WALKING_IN_POOL);
        assert(rider.mZombieHeight == HEIGHT_FALLING && rider.crushed.empty());
        assert(rider.mPosX == std::max(tallnut.mX+25.0f,270.0f));
        assert(passenger.mPosX == 615 && !tallnut.mDead && !tallnut.mSquished);
    }
    for (bool golden : {false,true}) for (int col : {3,4,5,6}) for (int scenario = 0; scenario < 6; ++scenario) {
        if (scenario == 5 && col != 3) continue;
        LawnApp app; Board board{&app}; board.realTargeting = true;
        Zombie z{&app,&board}, passenger{&app,&board};
        z.mPosX = 590; z.mX = 590;
        Plant tallnut, ignored;
        tallnut.mSeedType = SEED_TALLNUT;
        tallnut.mPlantCol = col; tallnut.mX = board.GridToPixelX(col,z.mRow);
        ignored = tallnut; ignored.mRow = z.mRow - 1; ignored.mX = 560;
        z.golden = golden;
        z.chilled = scenario == 1;
        board.mPlants = {&ignored,&z.target};
        board.mZombies = {&z,&passenger};
        z.UpdateZombieDolphinRider();
        assert(z.mZombiePhase == PHASE_DOLPHIN_IN_JUMP);
        if (scenario != 5) board.mPlants.push_back(&tallnut);
        const float start = z.mPosX;
        const float blockX = tallnut.mX + 25;
        if (scenario == 4) {
            app.body.mLastFrameTime = 0.94f; app.body.mAnimTime = 0.95f;
        }
        bool changed = false;
        for (int tick = 0; z.mZombiePhase == PHASE_DOLPHIN_IN_JUMP; ++tick) {
            assert(tick < 2000);
            if (!changed && app.body.mAnimTime >= 0.1f) {
                if (scenario == 2) {
                    z.frozen = true; z.UpdateAnimSpeed();
                    const float oldX = z.mPosX;
                    for (int i = 0; i < 30; ++i) Tick(z);
                    assert(z.mPosX == oldX);
                    z.frozen = false; z.UpdateAnimSpeed();
                }
                if (scenario == 3) Resume(&z,&board);
                changed = true;
            }
            if (scenario == 5 && board.mPlants.back() != &tallnut && app.body.mAnimTime > 0.5f)
                board.mPlants.push_back(&tallnut);
            const float passengerBefore = passenger.mPosX;
            Tick(z);
            assert(z.mPosX >= blockX);
            assert(passenger.mPosX <= passengerBefore);
            assert(std::abs(passenger.mPosX - 615 - (z.mPosX - start)) < 0.02f);
        }
        assert(z.mZombiePhase == PHASE_DOLPHIN_WALKING_IN_POOL);
        assert(z.mZombieHeight == HEIGHT_FALLING && z.crushed.empty());
        assert(z.mPosX == blockX && z.mCataclysmJumpStart == -1);
        assert(!tallnut.mDead && !tallnut.mSquished);
    }
    for (int ignoredState = 0; ignoredState < 6; ++ignoredState) {
        LawnApp app; Board board{&app}; board.realTargeting = true;
        Zombie z{&app,&board};
        z.mPosX = 590; z.mX = 590;
        Plant ignored; ignored.mSeedType = SEED_TALLNUT; ignored.mX = 440; ignored.mPlantCol = 5;
        ignored.mDead = ignoredState == 0; ignored.mSquished = ignoredState == 1;
        ignored.airborne = ignoredState == 2; ignored.mRow = ignoredState == 3 ? 2 : 3;
        ignored.mPlantHealth = ignoredState == 4 ? 0 : 12000;
        ignored.inPlay = ignoredState != 5;
        board.mPlants = {&ignored,&z.target};
        z.UpdateZombieDolphinRider();
        for (int tick=0; z.mZombiePhase == PHASE_DOLPHIN_IN_JUMP; ++tick) {
            assert(tick < 1000); Tick(z);
        }
        assert(z.mPosX == 270 && z.mZombieHeight != HEIGHT_FALLING);
    }
    {
        LawnApp app, carriedApp; Board board{&app}; board.realTargeting = true;
        Zombie source{&app,&board}, carried{&carriedApp,&board};
        carried.mPosX = 590; carried.mX = 590;
        carried.mRow = 2;
        Plant near, far;
        near.mSeedType = far.mSeedType = SEED_TALLNUT;
        near.mRow = far.mRow = 2;
        near.mPlantCol = 5; near.mX = 440; far.mPlantCol = 3; far.mX = 280;
        carried.target.mRow = 2;
        board.mPlants = {&carried.target};
        carried.UpdateZombieDolphinRider();
        assert(carried.mZombiePhase == PHASE_DOLPHIN_IN_JUMP);
        board.mPlants = {&far,&near,&carried.target};
        source.mZombiePhase = PHASE_DOLPHIN_IN_JUMP;
        board.mZombies = {&source,&carried};
        source.CarryZombiesWithDolphin(-320);
        assert(carried.mPosX == near.mX + 25);
        source.CarryZombiesWithDolphin(-320);
        assert(carried.mPosX == near.mX + 25);
        Tick(carried);
        assert(carried.mZombieHeight == HEIGHT_FALLING && carried.crushed.empty());
    }
    std::cout << "Passed: regular/Giga Pole Vaulters bonk on living grounded same-lane Tall-nuts throughout the path and landing tile, without any landing crush; late planting, fast steps, Dolphin carries and resumed final frames cannot bypass blockers; inactive/other-lane/out-of-path plants, unobstructed vaults, Giga landing crush and Pogo behavior preserved. Tall-nut-blocked regular and Golden Dolphins play their full jump animation in place without carrying or crushing, including chill, freeze and save/resume; riding, walking, entering and airborne Dolphins cannot be carried through blockers; pool entry and completed/resumed landings cannot bypass Tall-nuts; blocked riders can approach and chew; exactly 320-pixel unobstructed jumps and passenger travel, non-compounding overlaps, no walking/swimming transport, visual-only sprite correction, 800/1000 HP, pool-entry immunity cutoff, 1.5x movement and 1.2x bite rate, airborne mower clearance, proportional save migration, opening slowdown, chill/freeze and Golden crushing.\n";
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
