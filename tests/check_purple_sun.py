import argparse
from pathlib import Path
import subprocess
import tempfile


parser = argparse.ArgumentParser()
parser.add_argument("--compile-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
source = (root / "src/Lawn/Coin.cpp").read_text()
save = (root / "src/Lawn/System/SaveGame.cpp").read_text()
tuning = (root / "src/Lawn/Cataclysm.cpp").read_text()
plant = (root / "src/Lawn/Plant.cpp").read_text()
zombie = (root / "src/Lawn/Zombie.cpp").read_text()


def block(text, marker):
    start = text.index(marker)
    opening = text.index("{", start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    return text[start:end]


collect = block(source, "void Coin::Collect()")
collect_guard = collect[collect.index("\tif ("):collect.index("\tmCollectX =")]
score = block(source, "void Coin::ScoreCoin()")
score_guard = score[score.index("\tif (IsTimedEffect())"):score.index("\tDie();")]
score_sun = block(score, "if (IsSun())")
harness = r"""
#include "ConstEnums.h"
#include <algorithm>
#include <cassert>
#include <cmath>
#include <iostream>
#include <limits>
#include <vector>
constexpr int BOARD_WIDTH = 800, BOARD_HEIGHT = 600;
bool TestBit(unsigned flags, int bit) { return flags & (1U << bit); }
struct Rect {
    int mX, mY, mWidth, mHeight;
    bool Intersects(Rect other) const {
        return mX < other.mX + other.mWidth && mX + mWidth > other.mX &&
               mY < other.mY + other.mHeight && mY + mHeight > other.mY;
    }
};
struct Color {
    int mRed, mGreen, mBlue, mAlpha;
    Color(int r, int g, int b, int a = 255) : mRed(r), mGreen(g), mBlue(b), mAlpha(a) {}
    static const Color White;
};
const Color Color::White{255, 255, 255};
struct PvzpParticleSystem {};
void AttachParticle(AttachmentID&, PvzpParticleSystem*, float, float) {}
void AttachmentUpdateAndMove(AttachmentID, float, float) {}
void AttachmentOverrideColor(AttachmentID, Color) {}
void AttachmentOverrideScale(AttachmentID, float) {}
int FloatRoundToInt(float value) { return std::lround(value); }
float RandRangeFloat(float low, float) { return low; }
int PvzpAnimateCurve(int, int, int, int, int high, PvzpCurves) { return high; }
struct Zombie {
    bool mDead = false, mMindControlled = false, dying = false, onBoard = true;
    ZombieType type = ZOMBIE_NORMAL;
    ZombiePhase mZombiePhase = PHASE_ZOMBIE_NORMAL;
    int mFlyingHealth = 100, mJustGotShotCounter = 0, pops = 0;
    int x = 400, hits = 0, armor = 1000, health = 1000;
    Rect GetZombieRect() { return {x, 200, 80, 100}; }
    bool IsDeadOrDying() { return dying || mDead; }
    bool IsOnBoard() { return onBoard; }
    int TakeFlyingDamage(int,unsigned);
    void LandFlyer(unsigned) {
        if(mZombiePhase==PHASE_BALLOON_FLYING) {
            ++pops; mZombiePhase=PHASE_BALLOON_POPPING;
        }
    }
    void TakeDamage(int damage, unsigned flags) {
        assert(flags == 0U);
        ++hits;
        if(mZombiePhase==PHASE_BALLOON_FLYING || mZombiePhase==PHASE_BALLOON_POPPING)
            damage=TakeFlyingDamage(damage,flags);
        const int absorbed = std::min(armor, damage);
        armor -= absorbed;
        health -= damage - absorbed;
    }
};
struct CutScene { bool ShouldRunUpsellBoard() { return false; } };
struct Challenge {
    ChallengeState mChallengeState = STATECHALLENGE_NORMAL;
    int sun[2]{};
    void VersusAddSun(int player, int value) { sun[player] += value; }
};
struct Cursor { CursorType mCursorType = CURSOR_TYPE_NORMAL; };
struct App;
struct Coin;
struct Board {
    App* mApp = nullptr;
    CutScene cutscene; CutScene* mCutScene = &cutscene;
    Challenge challenge; Challenge* mChallenge = &challenge;
    Cursor cursor; Cursor* mCursorObject = &cursor;
    bool mPaused = false, award = false;
    int mLevel = 25;
    int sun = 0;
    std::vector<Coin*> mCoins;
    std::vector<Zombie*> mZombies;
    void AddSunMoney(int value) { sun += value; }
    bool HasLevelAwardDropped() { return award; }
    void DisplayAdvice(const char*, MessageStyle, AdviceType) { assert(false); }
};
struct App {
    GameScenes mGameScene = SCENE_PLAYING;
    GameMode mGameMode = GAMEMODE_ADVENTURE;
    bool IsWhackAZombieLevel() { return false; }
    bool IsFirstTimeAdventureMode() { return false; }
    bool IsScaryPotterLevel() { return false; }
    bool IsSlotMachineLevel() { return false; }
    PvzpParticleSystem* AddPvzpParticle(float, float, int, ParticleEffect) { return nullptr; }
};
namespace Cataclysm {
    struct World { int number = 1; };
    World ForBoard(Board*) { return {}; }
    int PlantDamage(const Board*, int);
}
struct HitResult {
    void* mObject = nullptr;
    GameObjectType mObjectType = OBJECT_TYPE_NONE;
};
struct Coin {
    App* mApp; Board* mBoard;
    CoinType mType = COIN_RAINBOW_SUN;
    CoinMotion mCoinMotion = COIN_MOTION_FROM_PLANT;
    int mCoinAge = 0, mFadeCount = 0, mDisappearCounter = 0, mGroundY = 250;
    int mWidth = 60, mHeight = 60, collects = 0, scores = 0, sounds = 0, flights = 0, mRow = 0;
    bool mDead = false, mIsBeingCollected = false, mHitGround = false;
    bool mNeedsBouncyArrow = false, mHasBouncyArrow = false;
    float mPosX = 400, mPosY = 200, mVelX = 0, mVelY = -2, mScale = 1, mCollectionDistance = 0;
    AttachmentID mAttachmentID = ATTACHMENTID_NULL;
    bool IsSun();
    bool IsTimedEffect() const;
    void UpdateTimedEffect();
    bool IsMoney() { return mType == COIN_SILVER || mType == COIN_GOLD || mType == COIN_DIAMOND; }
    bool IsLevelAward() { return false; }
    bool IsPresentWithAdvice() { return false; }
    void Update();
    void UpdateFall();
    void UpdateFade() { assert(false); }
    void UpdateCollected() { ++flights; }
    void Die() { mDead = true; }
    void StartFade() { mFadeCount = 15; }
    void PlayCollectSound() { ++sounds; }
    void PlayGroundSound() {}
    float GetSunScale() { return 1; }
    int GetDisappearTime();
    int GetSunValue();
    Color GetColor();
    void MouseDown(int, int, int);
    bool MouseHitTest(int, int, HitResult*);
    void TryAutoCollectAfterLevelAward();
    void Collect() {
""" + collect_guard + r"""
        ++collects; mIsBeingCollected = true; mFadeCount = 0;
    }
    void ScoreCoin() {
""" + score_guard + r"""
        Die();
""" + score_sun + r"""
        ++scores;
    }
};
struct Plant {
    Board* mBoard;
    uint32_t mScaredyPulseStacks = 0;
    int DamageWithScaredyPulse(int) const;
};
""" + block(zombie, "int Zombie::TakeFlyingDamage(")
harness += "\nnamespace Cataclysm {\n" + block(tuning, "int PlantDamage(") + \
    block(tuning, "int ScaredyPulseDamage(") + "\n}\n" + block(plant, "int Plant::DamageWithScaredyPulse(")
harness += "\n".join(block(source, marker) for marker in (
    "bool Coin::IsSun()", "bool Coin::IsTimedEffect() const", "void Coin::UpdateTimedEffect()",
    "void Coin::Update()", "int Coin::GetSunValue()",
    "void Coin::UpdateFall()", "int Coin::GetDisappearTime()", "Color Coin::GetColor()",
    "void Coin::TryAutoCollectAfterLevelAward()", "void Coin::MouseDown(",
    "bool Coin::MouseHitTest(",
))
harness += "\nvoid RestoreCoins(Board* theBoard) {\n" + block(save, "for (Coin* aCoin : theBoard->mCoins)") + "\n}\n"
harness += r"""
int main() {
    App app; Board board;
    board.mApp = &app;
    Zombie zombie;
    board.mZombies.push_back(&zombie);
    Coin sun{&app, &board};
    HitResult hit;
    assert(sun.MouseHitTest(420, 220, &hit) && hit.mObject == &sun);
    Color first = sun.GetColor();
    sun.Update();
    assert(sun.collects == 1 && sun.sounds == 1 && sun.flights == 1);
    assert(sun.GetSunValue() == 100 && !sun.mDead);
    for (int tick = 0; tick < 99; ++tick) sun.Update();
    assert(sun.collects == 1 && sun.sounds == 1 && sun.flights == 100);
    assert(zombie.hits == 0 && zombie.armor == 1000 && zombie.health == 1000);
    Color later = sun.GetColor();
    assert(first.mRed != later.mRed || first.mGreen != later.mGreen || first.mBlue != later.mBlue);
    sun.ScoreCoin();
    assert(sun.mDead && sun.scores == 1 && board.sun == 100);
    assert(!sun.MouseHitTest(420, 220, &hit));
    Coin clicked{&app, &board};
    clicked.MouseDown(400, 200, 1);
    clicked.Update();
    assert(clicked.collects == 1 && clicked.sounds == 1);
    Coin award{&app, &board};
    award.TryAutoCollectAfterLevelAward();
    assert(award.collects == 1 && award.sounds == 1);
    Coin paused{&app, &board};
    board.mPaused = true;
    paused.Update();
    assert(paused.collects == 0);
    board.mPaused = false;
    for (GameScenes scene : {SCENE_AWARD, SCENE_MENU}) {
        app.mGameScene = scene;
        paused.Update();
        assert(paused.collects == 0);
    }
    app.mGameScene = SCENE_PLAYING;
    Coin legacy{nullptr, nullptr}, rainbow{nullptr, nullptr};
    legacy.mType = COIN_PURPLE_SUN; legacy.mCoinAge = 137;
    rainbow.mIsBeingCollected = true; rainbow.mCoinAge = 250;
    board.mCoins = {&legacy, &rainbow};
    RestoreCoins(&board);
    assert(legacy.mType == COIN_PURPLE_SUN && legacy.mCoinAge == 137 && !legacy.mDead);
    assert(legacy.mApp == &app && legacy.mBoard == &board);
    assert(!rainbow.mDead && rainbow.mIsBeingCollected && rainbow.mCoinAge == 250);
    legacy.Update();
    assert(legacy.collects == 0 && zombie.hits == 0);
    legacy.ScoreCoin();
    rainbow.ScoreCoin();
    assert(board.sun == 200 && !legacy.mDead);
    board.mCoins.clear();

    for (bool boosted : {false,true}) {
        Zombie normal, flying, submerged, underground, dead, dying, friendly, outside, cutscene;
        dead.mDead = true; dying.dying = true; friendly.mMindControlled = true;
        outside.x = 900; cutscene.onBoard = false;
        flying.type = ZOMBIE_BALLOON; flying.mZombiePhase = PHASE_BALLOON_FLYING;
        submerged.type = ZOMBIE_SNORKEL; underground.type = ZOMBIE_DIGGER;
        board.mZombies = {&normal,&flying,&submerged,&underground,&dead,&dying,&friendly,&outside,&cutscene};
        Coin purple{&app,&board}, diamond{&app,&board};
        purple.mType = COIN_PURPLE_SUN; diamond.mType = COIN_RED_DIAMOND;
        board.mCoins = boosted ? std::vector<Coin*>{&diamond,&purple} : std::vector<Coin*>{&purple};
        assert(purple.GetSunValue() == 0 && !purple.MouseHitTest(420,220,&hit));
        purple.MouseDown(400,200,1); purple.Collect(); purple.ScoreCoin(); purple.TryAutoCollectAfterLevelAward();
        assert(!purple.mDead && purple.collects == 0 && purple.scores == 0);
        const auto color = purple.GetColor();
        assert(color.mBlue > color.mRed && color.mRed > color.mGreen);
        for (int tick = 1; tick <= 1000; ++tick) {
            purple.Update();
            const int pulses = tick / 100;
            for (Zombie* target : {&normal,&flying,&submerged,&underground}) {
                const int damage = pulses * (boosted ? 30 : 15);
                const int bodyDamage = target==&flying ? std::max(0,damage-100) : damage;
                assert(target->hits == pulses && target->armor == 1000 - bodyDamage);
                assert(target->health == 1000);
            }
            assert(flying.mFlyingHealth==std::max(0,100-pulses*(boosted?30:15)));
            assert(flying.pops==(pulses*(boosted?30:15)>=100?1:0));
            assert(purple.mDead == (tick == 1000) && purple.collects == 0);
        }
        purple.Update();
        assert(purple.mCoinAge == 1000 && normal.hits == 10);
        for (Zombie* excluded : {&dead,&dying,&friendly,&outside,&cutscene}) assert(excluded->hits == 0);
    }

    Coin diamond{&app,&board}, overlap{&app,&board};
    diamond.mType = overlap.mType = COIN_RED_DIAMOND;
    board.mCoins = {&diamond,&overlap};
    Plant attacker{&board};
    assert(attacker.DamageWithScaredyPulse(1800) == 3600);
    assert(attacker.DamageWithScaredyPulse(30) == 60);
    assert(Cataclysm::PlantDamage(&board,0) == 0 && Cataclysm::PlantDamage(&board,-1) == -1);
    assert(Cataclysm::PlantDamage(nullptr,30) == 30);
    assert(Cataclysm::PlantDamage(&board,std::numeric_limits<int>::max()) == std::numeric_limits<int>::max());
    diamond.MouseDown(400,200,1); diamond.Collect(); diamond.ScoreCoin(); diamond.TryAutoCollectAfterLevelAward();
    assert(!diamond.mDead && diamond.collects == 0 && diamond.scores == 0 && diamond.GetSunValue() == 0);
    assert(!diamond.IsMoney() && !diamond.IsSun() && !diamond.MouseHitTest(420,220,&hit));
    const Color red = diamond.GetColor(); assert(red.mRed == 255 && red.mGreen < 100 && red.mBlue < 100);
    for (Coin* effect : {&diamond,&legacy}) {
        const int age = effect->mCoinAge;
        board.mPaused = true; effect->Update(); board.mPaused = false;
        board.award = true; effect->Update(); board.award = false;
        for (GameScenes scene : {SCENE_AWARD, SCENE_MENU}) {
            app.mGameScene = scene; effect->Update();
        }
        app.mGameScene = SCENE_PLAYING;
        assert(effect->mCoinAge == age && !effect->mDead);
    }
    // Both restored effects keep their remaining duration instead of restarting.
    diamond.mCoinAge = 600; legacy.mCoinAge = 999;
    board.mCoins = {&diamond,&legacy}; RestoreCoins(&board);
    assert(diamond.mCoinAge == 600 && legacy.mCoinAge == 999);
    board.mZombies.clear();
    legacy.Update(); assert(legacy.mDead && legacy.mCoinAge == 1000);
    for (int tick = 601; tick < 1200; ++tick) {
        diamond.Update();
        assert(!diamond.mDead && diamond.mCoinAge == tick);
        assert(Cataclysm::PlantDamage(&board,30) == 60);
    }
    diamond.Update();
    assert(diamond.mDead && diamond.mCoinAge == 1200 && Cataclysm::PlantDamage(&board,30) == 30);
    diamond.Update(); assert(diamond.mCoinAge == 1200);
    overlap.mCoinAge = 1199; board.mCoins.push_back(&overlap);
    assert(Cataclysm::PlantDamage(&board,30) == 60);
    overlap.mCoinAge = 1200; assert(Cataclysm::PlantDamage(&board,30) == 30);
    board.mCoins.clear();
    app.mGameMode = GAMEMODE_VASEBREAKER_VERSUS;
    for (int row = 0; row < 6; ++row) {
        Coin owned{&app, &board}; owned.mRow = row;
        const int before = board.challenge.sun[row / 3];
        const int otherBefore = board.challenge.sun[1 - row / 3];
        owned.ScoreCoin();
        assert(board.challenge.sun[row / 3] == before + 100);
        assert(board.challenge.sun[1 - row / 3] == otherBefore);
        assert(board.sun == 200);
    }
    std::cout << "Passed: rainbow suns auto-collect once, support clicks and end-level collection, "
                 "cycle colors, grant 100 sun without damaging zombies, credit the owning versus player, "
                 "and survive save restoration; purple suns pulse for 15 damage once/second for 10 seconds, pop 100-HP balloons in seven normal or four boosted pulses with overflow and subsequent pulses reaching body armor, honor target eligibility; uncollectable red diamonds double plant damage without stacking for exactly 12 active seconds, pause and resume correctly.\n";
}
"""
with tempfile.TemporaryDirectory(prefix="purple-sun-test-") as directory:
    executable = str(Path(directory) / "purple-sun-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness, text=True, check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
