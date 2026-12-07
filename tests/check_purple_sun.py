import argparse
from pathlib import Path
import subprocess
import tempfile


parser = argparse.ArgumentParser()
parser.add_argument("--compile-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
source = (root / "src/Lawn/Coin.cpp").read_text()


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
score_guard = score[score.index("\tif ("):score.index("\tDie();")]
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
        assert(damage == 20 && flags == 0);
        ++hits;
        if (armor > 0) armor -= damage; else health -= damage;
    }
};
struct CutScene { bool ShouldRunUpsellBoard() { return false; } };
struct Challenge { ChallengeState mChallengeState = STATECHALLENGE_NORMAL; };
struct Cursor { CursorType mCursorType = CURSOR_TYPE_NORMAL; };
struct Board {
    CutScene cutscene; CutScene* mCutScene = &cutscene;
    Challenge challenge; Challenge* mChallenge = &challenge;
    Cursor cursor; Cursor* mCursorObject = &cursor;
    bool mPaused = false, award = false;
    int mLevel = 25;
    std::vector<Zombie*> mZombies;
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
struct HitResult {
    void* mObject = nullptr;
    GameObjectType mObjectType = OBJECT_TYPE_NONE;
};
struct Coin {
    App* mApp; Board* mBoard;
    CoinType mType = COIN_PURPLE_SUN;
    CoinMotion mCoinMotion = COIN_MOTION_FROM_PLANT;
    int mCoinAge = 0, mFadeCount = 0, mDisappearCounter = 0, mGroundY = 250;
    int mWidth = 60, mHeight = 60, collects = 0, scores = 0, sounds = 0;
    bool mDead = false, mIsBeingCollected = false, mHitGround = false;
    bool mNeedsBouncyArrow = false, mHasBouncyArrow = false;
    float mPosX = 400, mPosY = 200, mVelX = 0, mVelY = -2, mScale = 1, mCollectionDistance = 0;
    AttachmentID mAttachmentID = ATTACHMENTID_NULL;
    bool IsSun();
    bool IsMoney() { return mType == COIN_SILVER || mType == COIN_GOLD || mType == COIN_DIAMOND; }
    bool IsLevelAward() { return false; }
    bool IsPresentWithAdvice() { return false; }
    void Update();
    void UpdatePurpleSun();
    void UpdateFall();
    void UpdateFade() { assert(false); }
    void UpdateCollected() { assert(mType != COIN_PURPLE_SUN); }
    void Die() { mDead = true; }
    void StartFade() { mFadeCount = 15; }
    void PlayCollectSound() { ++sounds; }
    void PlayGroundSound() {}
    float GetSunScale() { return 1; }
    int GetDisappearTime();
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
        ++scores;
    }
};
"""
harness += "\n".join(block(source, marker) for marker in (
    "bool Coin::IsSun()", "void Coin::UpdatePurpleSun()", "void Coin::Update()",
    "void Coin::UpdateFall()", "int Coin::GetDisappearTime()", "Color Coin::GetColor()",
    "void Coin::TryAutoCollectAfterLevelAward()", "void Coin::MouseDown(",
    "bool Coin::MouseHitTest(",
))
harness += r"""
int main() {
    App app; Board board;
    std::vector<Zombie> zombies(9);
    zombies[1].type = ZOMBIE_BALLOON;
    zombies[2].type = ZOMBIE_SNORKEL;
    zombies[3].type = ZOMBIE_DIGGER;
    zombies[4].mMindControlled = true;
    zombies[5].mDead = true;
    zombies[6].dying = true;
    zombies[7].x = 900;
    zombies[8].onBoard = false;
    for (Zombie& zombie : zombies) board.mZombies.push_back(&zombie);
    Coin sun{&app, &board};
    HitResult hit;
    sun.Collect(); sun.MouseDown(400, 200, 1); sun.TryAutoCollectAfterLevelAward(); sun.ScoreCoin();
    assert(!sun.MouseHitTest(420, 220, &hit));
    assert(!hit.mObject && sun.collects == 0 && sun.scores == 0 && sun.sounds == 0);
    Color tint = sun.GetColor();
    assert(tint.mBlue > tint.mRed && tint.mRed > tint.mGreen);
    for (int tick = 1; tick <= 999; ++tick) {
        sun.Update();
        assert(!sun.mDead && sun.mFadeCount == 0 && !sun.mIsBeingCollected);
        assert(zombies[0].hits == tick / 100);
    }
    sun.Update();
    assert(sun.mDead && sun.mCoinAge == 1000);
    for (int i = 0; i < 4; ++i) {
        assert(zombies[i].hits == 10 && zombies[i].armor == 800 && zombies[i].health == 1000);
    }
    for (int i = 4; i < 9; ++i) assert(zombies[i].hits == 0);
    sun.Update(); assert(zombies[0].hits == 10);
    Coin first{&app, &board}, second{&app, &board};
    for (int tick = 0; tick < 100; ++tick) { first.Update(); second.Update(); }
    assert(zombies[0].hits == 12);
    for (int tick = 0; tick < 37; ++tick) first.Update();
    assert(zombies[0].hits == 12);
    board.mPaused = true; first.Update(); assert(first.mCoinAge == 137);
    board.mPaused = false; board.award = true; first.Update(); assert(first.mCoinAge == 137);
    board.award = false;
    for (GameScenes scene : {SCENE_AWARD, SCENE_MENU}) {
        app.mGameScene = scene; first.Update(); assert(first.mCoinAge == 137);
    }
    app.mGameScene = SCENE_PLAYING;
    // Both age and type are existing serialized Coin fields: copied state resumes mid-pulse.
    Coin resumed = first;
    for (int tick = 0; tick < 62; ++tick) resumed.Update();
    assert(zombies[0].hits == 12);
    resumed.Update(); assert(zombies[0].hits == 13);
    resumed.mCoinAge = 999; resumed.Update();
    assert(resumed.mDead && zombies[0].hits == 14);
    Coin unbound{&app, nullptr}; unbound.Update(); assert(unbound.mCoinAge == 0);
    Coin normal{&app, &board}; normal.mType = COIN_SUN; normal.Update();
    assert(normal.collects == 1 && normal.sounds == 1);
    std::cout << "Passed: purple suns cannot be collected or clicked, tint purple, "
                 "deal 20 damage only once every 100 ticks for exactly 10 seconds, stack independently, "
                 "hit hostile flying/submerged/underground targets with normal armor, "
                 "and stop during pause, menus, awards and after expiry.\n";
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
