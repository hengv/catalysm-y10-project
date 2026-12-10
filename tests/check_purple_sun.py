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
score_sun = block(score, "if (IsSun())")
harness = r"""
#include "ConstEnums.h"
#include <algorithm>
#include <cassert>
#include <cmath>
#include <iostream>
#include <vector>
constexpr int BOARD_WIDTH = 800, BOARD_HEIGHT = 600;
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
    int x = 400, hits = 0, armor = 1000, health = 1000;
    Rect GetZombieRect() { return {x, 200, 80, 100}; }
    bool IsDeadOrDying() { return dying || mDead; }
    bool IsOnBoard() { return onBoard; }
    void TakeDamage(int damage, unsigned flags) {
        assert(false);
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
        Die();
""" + score_sun + r"""
        ++scores;
    }
};
"""
harness += "\n".join(block(source, marker) for marker in (
    "bool Coin::IsSun()", "void Coin::Update()", "int Coin::GetSunValue()",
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
    assert(legacy.mType == COIN_RAINBOW_SUN && legacy.mCoinAge == 137 && !legacy.mDead);
    assert(legacy.mApp == &app && legacy.mBoard == &board);
    assert(!rainbow.mDead && rainbow.mIsBeingCollected && rainbow.mCoinAge == 250);
    legacy.Update();
    assert(legacy.collects == 1 && zombie.hits == 0);
    legacy.ScoreCoin();
    rainbow.ScoreCoin();
    assert(board.sun == 300);
    app.mGameMode = GAMEMODE_VASEBREAKER_VERSUS;
    for (int row = 0; row < 6; ++row) {
        Coin owned{&app, &board}; owned.mRow = row;
        const int before = board.challenge.sun[row / 3];
        const int otherBefore = board.challenge.sun[1 - row / 3];
        owned.ScoreCoin();
        assert(board.challenge.sun[row / 3] == before + 100);
        assert(board.challenge.sun[1 - row / 3] == otherBefore);
        assert(board.sun == 300);
    }
    std::cout << "Passed: rainbow suns auto-collect once, support clicks and end-level collection, "
                 "cycle colors, grant 100 sun without damaging zombies, credit the owning versus player, "
                 "and survive save restoration while replacing legacy purple suns.\n";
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
