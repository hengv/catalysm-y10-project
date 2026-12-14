import argparse
from pathlib import Path
import subprocess
import tempfile


parser = argparse.ArgumentParser()
parser.add_argument("--compile-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
coin_source = (root / "src/Lawn/Coin.cpp").read_text()
plant_source = (root / "src/Lawn/Plant.cpp").read_text()
coin_update = coin_source[
    coin_source.index("void Coin::Update()\n") :
    coin_source.index("\nColor Coin::GetColor()")
]
is_sun = coin_source[
    coin_source.index("bool Coin::IsSun()\n") :
    coin_source.index("\nbool Coin::IsPresentWithAdvice()")
]
kill_plants = plant_source[
    plant_source.index("void Plant::KillAllPlantsNearDoom()\n") :
    plant_source.index("\nvoid Plant::DoSpecial()")
]
special = plant_source[plant_source.index("void Plant::DoSpecial()") :]
cherry_case = special[
    special.index("\tcase SeedType::SEED_CHERRYBOMB:") :
    special.index("\tcase SeedType::SEED_DOOMSHROOM:")
]
doom_case = special[
    special.index("\tcase SeedType::SEED_DOOMSHROOM:") :
    special.index("\tcase SeedType::SEED_JALAPENO:")
]

harness = r"""
#include <cassert>
#include <iostream>
#include <optional>
#include <vector>

enum CoinType { COIN_SUN, COIN_SMALLSUN, COIN_LARGESUN, COIN_RAINBOW_SUN,
                COIN_SILVER, COIN_GOLD, COIN_DIAMOND, COIN_USABLE_SEED_PACKET, COIN_PURPLE_SUN, COIN_RED_DIAMOND };
enum class GameScenes { SCENE_PLAYING, SCENE_AWARD, SCENE_MENU };
enum class AttachmentID { ATTACHMENTID_NULL };
enum class SeedType { SEED_DOOMSHROOM, SEED_CHERRYBOMB };
enum class RenderLayer { RENDER_LAYER_TOP };
enum class ParticleEffect { PARTICLE_DOOM, PARTICLE_POWIE };
enum class FoleyType { FOLEY_CHERRYBOMB, FOLEY_JUICY };
constexpr int SOUND_DOOMSHROOM = 1;
constexpr int DAMAGE_SUPPRESSES_BUCKET_SPLIT = 6;
constexpr int DAMAGE_INSTANT_USE_PLANT = 8;

struct CutScene { bool ShouldRunUpsellBoard() { return false; } };
struct Plant;
struct GridItem { int mGridItemCounter = 0; };
struct Board {
    bool mPaused = false;
    bool HasLevelAwardDropped() { return false; }
    CutScene cutscene;
    CutScene* mCutScene = &cutscene;
    std::vector<Plant*> mPlants;
    int craters = 1, blasts = 0, shakes = 0;
    GridItem crater;
    GridItem* AddACrater(int, int) { ++craters; return &crater; }
    void ShakeBoard(int, int) { ++shakes; }
    int KillAllZombiesInRadius(int, int, int, std::optional<int> radius,
        int rows, bool burn, int, unsigned flags, int damage) {
        assert(burn && damage == 1800);
        assert(radius ? (*radius == 115 && rows == 1) : rows == 3);
        assert(flags == ((1U << DAMAGE_SUPPRESSES_BUCKET_SPLIT) | (1U << DAMAGE_INSTANT_USE_PLANT)));
        ++blasts;
        return 1;
    }
};
struct LawnApp {
    GameScenes mGameScene = GameScenes::SCENE_PLAYING;
    int sounds = 0, particles = 0;
    void PlaySample(int) { ++sounds; }
    void PlayFoley(FoleyType) { ++sounds; }
    void AddPvzpParticle(int, int, int, ParticleEffect) { ++particles; }
};
constexpr int Explodonator = 0;
struct ReportAchievement { static void GiveAchievement(LawnApp*, int, bool) {} };
namespace Cataclysm { const void* PlantTuningFor(Board*, SeedType) { return nullptr; } }
void AttachmentUpdateAndMove(AttachmentID, float, float) {}
void AttachmentOverrideColor(AttachmentID, int) {}
void AttachmentOverrideScale(AttachmentID, float) {}
int Color(int, int, int, int) { return 0; }

struct Coin {
    LawnApp* mApp;
    Board* mBoard;
    CoinType mType;
    bool mDead = false, mIsBeingCollected = false, mHitGround = false;
    int mCoinAge = 0, mFadeCount = 0;
    int collects = 0, sounds = 0, falls = 0, fades = 0, flights = 0;
    float mPosX = 0, mPosY = 0, mScale = 1;
    AttachmentID mAttachmentID = AttachmentID::ATTACHMENTID_NULL;
    bool IsSun();
    bool IsTimedEffect() const;
    void UpdateTimedEffect() { assert(false); }
    void Update();
    int GetColor() { return 0; }
    void PlayCollectSound() { ++sounds; }
    void Collect() { ++collects; mIsBeingCollected = true; mFadeCount = 0; }
    void UpdateFall() { ++falls; }
    void UpdateFade() { ++fades; }
    void UpdateCollected() { ++flights; }
};
struct Plant {
    LawnApp* mApp;
    Board* mBoard;
    SeedType mSeedType = SeedType::SEED_DOOMSHROOM;
    int mRow = 0, mPlantCol = 0;
    bool mDead = false;
    void Die() { mDead = true; }
    int DamageWithScaredyPulse(int damage) { return damage; }
    void KillAllPlantsNearDoom();
    void Detonate();
};
""" + is_sun + coin_update + kill_plants + r"""
void Plant::Detonate() {
    int aPosX = 300, aPosY = 200, aDamageRangeFlags = 0;
    switch (mSeedType) {
""" + cherry_case + doom_case + r"""
    }
}

int main() {
    LawnApp app;
    Board board;
    for (CoinType type : {COIN_SMALLSUN, COIN_SUN, COIN_LARGESUN, COIN_RAINBOW_SUN}) {
        Coin sun{&app, &board, type};
        sun.Update();
        assert(sun.collects == 1 && sun.sounds == 1 && sun.flights == 1);
        assert(sun.falls == 0 && sun.fades == 0);
        sun.Update();
        assert(sun.collects == 1 && sun.sounds == 1 && sun.flights == 2);

        Coin fading{&app, &board, type};
        fading.mFadeCount = 10;
        fading.Update();
        assert(fading.collects == 1 && fading.fades == 0);
    }
    for (CoinType type : {COIN_SILVER, COIN_GOLD, COIN_DIAMOND,
                          COIN_USABLE_SEED_PACKET}) {
        Coin other{&app, &board, type};
        other.Update();
        assert(other.collects == 0 && other.sounds == 0 && other.falls == 1);
    }
    Coin paused{&app, &board, COIN_SUN};
    board.mPaused = true;
    paused.Update();
    assert(paused.collects == 0);
    board.mPaused = false;
    paused.Update();
    assert(paused.collects == 1);

    for (GameScenes scene : {GameScenes::SCENE_MENU, GameScenes::SCENE_AWARD}) {
        app.mGameScene = scene;
        Coin inactive{&app, &board, COIN_SUN};
        inactive.Update();
        assert(inactive.collects == 0);
    }
    app.mGameScene = GameScenes::SCENE_PLAYING;
    Coin dead{&app, &board, COIN_SUN};
    dead.mDead = true;
    dead.Update();
    assert(dead.collects == 0);
    Coin unbound{&app, nullptr, COIN_SUN};
    unbound.Update();
    assert(unbound.collects == 0);

    Plant doom{&app, &board}, shared{&app, &board}, neighbor{&app, &board};
    neighbor.mPlantCol = 1;
    board.mPlants = {&doom, &shared, &neighbor};
    doom.Detonate();
    assert(board.craters == 1 && board.blasts == 1 && board.shakes == 1);
    assert(app.sounds == 1 && app.particles == 1);
    assert(doom.mDead && shared.mDead && !neighbor.mDead);
    Plant cherry{&app, &board};
    cherry.mSeedType = SeedType::SEED_CHERRYBOMB;
    cherry.Detonate();
    assert(cherry.mDead && board.blasts == 2 && board.shakes == 2);
    assert(app.sounds == 3 && app.particles == 2);
    std::cout << "Passed: sun auto-collection, duplicate/pause/pickup guards, "
                 "and Jalapeno-style burn dispatch for Cherry Bomb and crater-free Doom.\n";
}
"""

with tempfile.TemporaryDirectory(prefix="sun-doom-test-") as directory:
    executable = str(Path(directory) / "gameplay-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++17", "-x", "c++", "-", "-o", executable],
        input=harness,
        text=True,
        check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
