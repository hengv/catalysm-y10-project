import argparse
from pathlib import Path
import subprocess
import tempfile


parser = argparse.ArgumentParser()
parser.add_argument("--compile-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
tuning = (root / "src/Lawn/Cataclysm.cpp").read_text()
zombie = (root / "src/Lawn/Zombie.cpp").read_text()
board = (root / "src/Lawn/Board.cpp").read_text()
coin = (root / "src/Lawn/Coin.cpp").read_text()
challenge = (root / "src/Lawn/Challenge.cpp").read_text()


def block(text, marker):
    start = text.index(marker)
    opening = text.index("{", start)
    depth, end = 1, opening + 1
    while depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    return text[start:end]


harness = r"""
#include "Lawn/Cataclysm.h"
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <iostream>
#include <ranges>
constexpr int MAX_GRID_SIZE_X = 9, MAX_GRID_SIZE_Y = 6;
int nextRoll = 99;
int Rand(int count) { assert(nextRoll < count); return nextRoll; }
namespace Sexy { int Rand(int count) { return ::Rand(count); } }
struct LawnApp {
    GameMode mGameMode = GAMEMODE_ADVENTURE;
    bool IsAdventureMode() { return mGameMode == GAMEMODE_ADVENTURE; }
    bool IsWhackAZombieLevel() { return mGameMode == GAMEMODE_CHALLENGE_WHACK_A_ZOMBIE; }
    bool IsScaryPotterLevel() { return mGameMode == GAMEMODE_VASEBREAKER_VERSUS; }
    bool IsWallnutBowlingLevel() { return mGameMode == GAMEMODE_CHALLENGE_WALLNUT_BOWLING; }
    bool IsLittleTroubleLevel() { return mGameMode == GAMEMODE_CHALLENGE_LITTLE_TROUBLE; }
    bool IsBungeeBlitzLevel() { return mGameMode == GAMEMODE_CHALLENGE_BUNGEE_BLITZ; }
    bool IsFinalBossLevel() { return mGameMode == GAMEMODE_CHALLENGE_FINAL_BOSS; }
};
struct Board {
    LawnApp* mApp;
    BackgroundType mBackground = BACKGROUND_1_DAY;
    int mLevel = 0, mCurrentWave = 0, mNumWaves = 20, mBoardRandSeed = 41;
    int graves = 0;
    int mSunMoney = 50;
    bool conveyor = false;
    bool mLevelComplete = false, award = false;
    GridSquareType mGridSquareType[9][6]{};
    bool mZombieAllowed[NUM_ZOMBIE_TYPES]{};
    Board(LawnApp* app) : mApp(app) {
        for (auto& column : mGridSquareType) std::fill(std::begin(column), std::end(column), GRIDSQUARE_GRASS);
        std::fill(std::begin(mZombieAllowed), std::end(mZombieAllowed), true);
    }
    int GetNumWavesPerFlag() { return 10; }
    bool IsFlagWave(int wave) { return wave % 10 == 9; }
    bool HasLevelAwardDropped() { return award; }
    bool SpawnRandomGrave() { ++graves; return true; }
    bool RowCanHaveZombies(int row) { return row >= 0 && row < 5; }
    bool RowCanHaveZombieType(int row, ZombieType) { return RowCanHaveZombies(row); }
    bool IsPoolSquare(int col, int row) { return mGridSquareType[col][row] == GRIDSQUARE_POOL; }
    void SpawnAdventureWaveGrave();
    bool HasConveyorBeltSeedBank() { return conveyor; }
    void ApplyStartingSun();
    void AddSunMoney(int);
};
struct Zombie {
    static constexpr int ZOMBIE_WAVE_UI = -1;
    LawnApp* mApp;
    Board* mBoard;
    ZombieType mZombieType = ZOMBIE_NORMAL;
    CataclysmZombieRole mCataclysmRole = CataclysmZombieRole::NONE;
    ZombiePhase mZombiePhase = PHASE_ZOMBIE_NORMAL;
    bool mVariant = false, mMindControlled = false, mCataclysmFootballGiga = false;
    int mFromWave = 0, mZombieAge = 0, mBodyHealth = 270, mHelmHealth = 0, mShieldHealth = 0;
    int mCataclysmBucketDepth = -1, mPhaseCounter = 100;
    bool HasOpeningSlow() const;
    float OpeningWalkMultiplier() const;
    void ApplyCataclysmStats(bool);
    void EquipScreenDoor() { mShieldHealth = 1100; }
    void SetCataclysmTotalHealth(int health) { mBodyHealth = health; mHelmHealth = mShieldHealth = 0; }
    static bool ZombieTypeCanGoInPool(ZombieType) { return true; }
};
struct Coin {
    Board* mBoard;
    CoinType mType;
    int GetSunValue();
};
namespace Cataclysm {
"""
harness += tuning[tuning.index("constexpr World VANILLA"):tuning.index("// Add a seed")]
harness += tuning[tuning.index("constexpr std::array ACTIVE_PLANT_MODS"):tuning.index("constexpr Variant VARIANTS")]
harness += block(tuning, "constexpr Variant VARIANTS[]") + ";"
harness += "\n".join(block(tuning, marker) for marker in (
    "const World& ForBoard(", "bool IsDay(", "bool HasZombieAbilities(", "bool IsDayFinale(",
    "const PlantTuning* FindPlantTuning(", "const PlantTuning* PlantTuningFor(",
    "const Variant* FindVariant(", "bool VariantAllowed(", "const Variant& ConeThrowerVariant(",
    "const Variant* ActiveVariant(", "ZombieVariantRoll RollVariant(", "int VariantChance(",
    "int WaveBudget(", "int FlagSpeedPercent(", "static float BaseWalkMultiplier(",
    "float WalkMultiplier(", "bool IsRoadrunner(", "int ChewSpeedPercent(",
    "Breach BreachForWave(",
))
harness += "\n}\n" + block(zombie, "bool Zombie::HasOpeningSlow() const")
harness += block(zombie, "float Zombie::OpeningWalkMultiplier() const")
harness += block(zombie, "void Zombie::ApplyCataclysmStats(")
harness += block(board, "void Board::SpawnAdventureWaveGrave()")
harness += block(coin, "int Coin::GetSunValue()")
sun_floor = block(block(board, "void Board::InitLevel()"), "if (!HasConveyorBeltSeedBank() && mSunMoney > 0)")
harness += "\nvoid Board::ApplyStartingSun() {\n" + sun_floor + "\n}\n"
sun_add = block(board, "void Board::AddSunMoney(")
sun_add = sun_add[sun_add.index("\tmSunMoney += theAmount;"):sun_add.index("\tif (mSunMoney >= 8000)")]
harness += "\nvoid Board::AddSunMoney(int theAmount) {\n" + sun_add + "\n}\n"
whack = block(challenge, "void Challenge::WhackAZombieSpawningTick()")
start = whack.index("\t\tif (Cataclysm::HasZombieAbilities(mBoard))\n\t\t\taZombieCount *=")
end = whack.index("\n\n\t\tfor (int i = 0;", start)
harness += "\nint WhackGroupSize(Board* mBoard, int aZombieCount) {\n" + whack[start:end] + "\nreturn aZombieCount;\n}\n"
harness += r"""
int main() {
    for (int mode = GAMEMODE_CHALLENGE_WAR_AND_PEAS; mode <= GAMEMODE_CHALLENGE_SQUIRREL; ++mode) {
        if (mode == GAMEMODE_CHALLENGE_ZEN_GARDEN) continue;
        LawnApp app; app.mGameMode = static_cast<GameMode>(mode);
        Board board{&app};
        assert(Cataclysm::HasZombieAbilities(&board));
        assert(Cataclysm::IsDay(&board));
        assert(Cataclysm::WaveBudget(Cataclysm::ForBoard(&board), 7) == 56);
        assert(WhackGroupSize(&board, 0) == 0);
        assert(WhackGroupSize(&board, 1) == 8);
        assert(WhackGroupSize(&board, 20) == 160);
        assert(Cataclysm::PlantTuningFor(&board, SEED_SNOWPEA)->cost == 250);
        assert(Cataclysm::PlantTuningFor(&board, SEED_CHOMPER)->cost == 375);
        assert(Cataclysm::PlantTuningFor(&board, SEED_REPEATER)->cost == 200);
        for (ZombieType type : {ZOMBIE_NORMAL, ZOMBIE_TRAFFIC_CONE, ZOMBIE_POLEVAULTER,
                               ZOMBIE_PAIL, ZOMBIE_NEWSPAPER, ZOMBIE_DOOR, ZOMBIE_FOOTBALL,
                               ZOMBIE_DANCER, ZOMBIE_ZAMBONI, ZOMBIE_BOBSLED, ZOMBIE_DOLPHIN_RIDER,
                               ZOMBIE_JACK_IN_THE_BOX, ZOMBIE_BALLOON, ZOMBIE_LADDER, ZOMBIE_GARGANTUAR, ZOMBIE_IMP}) {
            assert(Cataclysm::VariantAllowed(&board, type));
            nextRoll = 0;
            assert(Cataclysm::RollVariant(board, type).variant);
            nextRoll = 99;
            assert(!Cataclysm::RollVariant(board, type).variant);
        }
        for(int roll=0;roll<100;++roll) {
            nextRoll=roll;
            assert(Cataclysm::RollVariant(board,ZOMBIE_JACK_IN_THE_BOX).variant==(roll<15));
            assert(!Cataclysm::RollVariant(board,ZOMBIE_BUNGEE).variant);
            assert(!Cataclysm::FindVariant(ZOMBIE_BUNGEE));
        }
        nextRoll = 20;
        assert(Cataclysm::RollVariant(board, ZOMBIE_TRAFFIC_CONE).role == CataclysmZombieRole::CONE_THROWER);
        nextRoll = 99;
        Zombie basic{&app, &board};
        assert(basic.HasOpeningSlow());
        assert(basic.OpeningWalkMultiplier() == 0.5f);
        board.mCurrentWave = 10;
        assert(!basic.HasOpeningSlow());
        assert(basic.OpeningWalkMultiplier() == 1.0f);
        board.mCurrentWave = 0;
        basic.mFromWave = -1;
        assert(!basic.HasOpeningSlow());
        basic.mFromWave = 0; board.mNumWaves = 0;
        assert(!basic.HasOpeningSlow());
        board.mNumWaves = 20;
        Zombie bucket{&app, &board}; bucket.mZombieType = ZOMBIE_PAIL; bucket.mHelmHealth = 1100;
        bucket.ApplyCataclysmStats(false);
        assert(bucket.mBodyHealth + bucket.mHelmHealth == 2700);
        Zombie newspaper{&app, &board}; newspaper.mZombieType = ZOMBIE_NEWSPAPER;
        newspaper.ApplyCataclysmStats(true);
        assert(newspaper.mBodyHealth == 1200 && newspaper.mShieldHealth == 600);
        newspaper.mZombiePhase = PHASE_NEWSPAPER_MAD;
        assert(Cataclysm::WalkMultiplier(newspaper) == 14.0f);
        assert(Cataclysm::ChewSpeedPercent(newspaper) == 1250);
        Zombie roadrunner{&app, &board}; roadrunner.mVariant = true;
        assert(Cataclysm::WalkMultiplier(roadrunner) == 6.0f);
        assert(Cataclysm::WalkMultiplier(roadrunner) * roadrunner.OpeningWalkMultiplier() == 3.0f);
        assert(Cataclysm::ChewSpeedPercent(roadrunner) == 300);
        for (bool variant : {false, true}) {
            Zombie dolphin{&app, &board}; dolphin.mZombieType = ZOMBIE_DOLPHIN_RIDER;
            dolphin.ApplyCataclysmStats(variant);
            assert(dolphin.mBodyHealth == (variant ? 1000 : 800) && Cataclysm::WalkMultiplier(dolphin) == 1.5f);
            assert(Cataclysm::ChewSpeedPercent(dolphin) == 120);
        }
        Zombie ice{&app, &board}; ice.mZombieType = ZOMBIE_ZAMBONI;
        for (bool variant : {false,true}) {
            Zombie balloon{&app, &board}; balloon.mZombieType = ZOMBIE_BALLOON;
            balloon.mVariant = variant;
            for (auto phase : {PHASE_BALLOON_FLYING, PHASE_BALLOON_POPPING, PHASE_BALLOON_WALKING}) {
                balloon.mZombiePhase = phase;
                assert(Cataclysm::WalkMultiplier(balloon) == (variant ? 8.5f : 6.5f) * 0.75f);
                assert(Cataclysm::ChewSpeedPercent(balloon) == (variant ? 850 : 650));
            }
            Zombie jack{&app, &board}; jack.mZombieType = ZOMBIE_JACK_IN_THE_BOX;
            jack.mVariant = variant;
            assert(Cataclysm::WalkMultiplier(jack) == 5.625f * 0.75f);
            assert(Cataclysm::ChewSpeedPercent(jack) == 100);
            Zombie pogo{&app, &board}; pogo.mZombieType = ZOMBIE_POGO;
            pogo.mVariant = variant;
            assert(Cataclysm::WalkMultiplier(pogo) == 4.5f * 0.7f);
            assert(Cataclysm::ChewSpeedPercent(pogo) == 100);
        }
        ice.ApplyCataclysmStats(true);
        assert(ice.mBodyHealth == 2000 && Cataclysm::WalkMultiplier(ice) == 8.0f);
        assert(Cataclysm::WalkMultiplier(ice) * ice.OpeningWalkMultiplier() == 4.0f);
        for (auto [type, value] : {std::pair{COIN_SMALLSUN, 25}, {COIN_SUN, 50}, {COIN_LARGESUN, 100}}) {
            Coin sun{&board, type};
            assert(sun.GetSunValue() == value);
        }
        board.SpawnAdventureWaveGrave();
        assert(board.graves == 1);
        board.award = true; board.SpawnAdventureWaveGrave(); assert(board.graves == 1);
        board.award = false; board.mNumWaves = 0;
        board.SpawnAdventureWaveGrave(); assert(board.graves == 1);
        board.mNumWaves = 20;
        if (!app.IsWallnutBowlingLevel() && !app.IsLittleTroubleLevel() &&
            !app.IsBungeeBlitzLevel() && !app.IsFinalBossLevel())
            assert(Cataclysm::BreachForWave(board, 1));
        board.mLevel = 10;
        assert(!Cataclysm::IsDayFinale(&board));
        for (int background = BACKGROUND_1_DAY; background <= BACKGROUND_6_BOSS; ++background) {
            board.mBackground = static_cast<BackgroundType>(background);
            assert(Cataclysm::ForBoard(&board).number == std::min(background + 1, 5));
            if (!app.IsWallnutBowlingLevel() && !app.IsLittleTroubleLevel() &&
                !app.IsBungeeBlitzLevel() && !app.IsFinalBossLevel()) {
                for (int seed = 0; seed < 64; ++seed) {
                    board.mBoardRandSeed = seed;
                    const auto breach = Cataclysm::BreachForWave(board, 1);
                    const bool roof = background >= BACKGROUND_5_ROOF;
                    assert(breach && breach.col >= (roof ? 5 : 4) &&
                           breach.col <= (roof ? 7 : 8));
                }
            }
            const int startingSun[] = {150, 375, 475, 600, 750, 750};
            assert(Cataclysm::ForBoard(&board).startingSun == startingSun[background]);
            board.mSunMoney = 50; board.ApplyStartingSun();
            assert(board.mSunMoney == startingSun[background]);
            board.mSunMoney = 0; board.ApplyStartingSun(); assert(board.mSunMoney == 0);
            board.mSunMoney = 5000; board.ApplyStartingSun(); assert(board.mSunMoney == 5000);
            board.mSunMoney = 50; board.conveyor = true; board.ApplyStartingSun();
            assert(board.mSunMoney == 50); board.conveyor = false;
            assert(Cataclysm::IsDay(&board));
        }
        board.mBackground = BACKGROUND_ZOMBIQUARIUM;
        assert(Cataclysm::ForBoard(&board).number == 3);
    }
    for (GameMode mode : {GAMEMODE_SURVIVAL_NORMAL_STAGE_1, GAMEMODE_SURVIVAL_ENDLESS_STAGE_5,
                          GAMEMODE_SCARY_POTTER_1, GAMEMODE_PUZZLE_I_ZOMBIE_1,
                          GAMEMODE_CHALLENGE_ZEN_GARDEN, GAMEMODE_TREE_OF_WISDOM, GAMEMODE_INTRO}) {
        LawnApp app; app.mGameMode = mode; Board board{&app};
        assert(!Cataclysm::HasZombieAbilities(&board) && Cataclysm::ForBoard(&board).number == 0);
    }
    LawnApp app; Board board{&app}; board.mLevel = 1;
    for (int level : {28, 29, 30}) {
        board.mLevel = level; board.mSunMoney = 50;
        board.ApplyStartingSun();
        assert(board.mSunMoney == (level == 29 ? 2000 : 475));
    }
    for (int level : {40,41,42}) {
        board.mLevel=level; board.mSunMoney=50; board.ApplyStartingSun();
        assert(board.mSunMoney==(level==40?600:level==41?999999:750));
        if(level==41) {
            board.AddSunMoney(50); assert(board.mSunMoney==999999);
            board.mSunMoney-=275; board.AddSunMoney(50);
            assert(board.mSunMoney==999774);
        } else {
            board.mSunMoney=9900; board.AddSunMoney(150); assert(board.mSunMoney==9990);
        }
    }
    app.mGameMode=GAMEMODE_CHALLENGE_WAR_AND_PEAS;
    board.mLevel=41; board.mBackground=BACKGROUND_5_ROOF; board.mSunMoney=50;
    board.ApplyStartingSun(); assert(board.mSunMoney==750);
    board.mSunMoney=9900; board.AddSunMoney(150); assert(board.mSunMoney==9990);
    app.mGameMode = GAMEMODE_CHALLENGE_WAR_AND_PEAS;
    board.mLevel = 29; board.mBackground = BACKGROUND_3_POOL; board.mSunMoney = 50;
    board.ApplyStartingSun();
    assert(board.mSunMoney == 475);
    app.mGameMode = GAMEMODE_ADVENTURE; board.mLevel = 1;
    assert(!Cataclysm::VariantAllowed(&board, ZOMBIE_NORMAL));
    assert(!Cataclysm::VariantAllowed(&board, ZOMBIE_JACK_IN_THE_BOX));
    board.mLevel = 2; assert(!Cataclysm::VariantAllowed(&board, ZOMBIE_JACK_IN_THE_BOX));
    board.mLevel = 3; assert(Cataclysm::VariantAllowed(&board, ZOMBIE_TRAFFIC_CONE));
    assert(Cataclysm::VariantAllowed(&board, ZOMBIE_JACK_IN_THE_BOX));
    for(int roll=0;roll<100;++roll) {
        nextRoll=roll;
        assert(Cataclysm::RollVariant(board,ZOMBIE_JACK_IN_THE_BOX).variant==(roll<15));
    }
    assert(!Cataclysm::VariantAllowed(&board, ZOMBIE_NORMAL));
    board.mLevel = 24; assert(!Cataclysm::VariantAllowed(&board, ZOMBIE_PAIL));
    app.mGameMode = GAMEMODE_VASEBREAKER_VERSUS;
    Zombie versus{&app, &board};
    assert(!versus.HasOpeningSlow() && Cataclysm::ForBoard(&board).number == 1);
    assert(Cataclysm::VariantAllowed(&board, ZOMBIE_PAIL));
    assert(Cataclysm::VariantAllowed(&board, ZOMBIE_JACK_IN_THE_BOX));
    std::cout << "Passed: all minigame IDs activate Adventure plant tuning, variants, health, speeds, "
                 "sun values, 8x wave budgets, opening slow and wave graves/breaches at level zero; "
                 "terrain worlds selected correctly; progression and non-minigame modes preserved.\n";
}
"""
with tempfile.TemporaryDirectory(prefix="minigame-rules-") as directory:
    executable = str(Path(directory) / "minigame-rules")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness, text=True, check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
