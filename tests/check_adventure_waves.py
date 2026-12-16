import argparse
from pathlib import Path
import subprocess
import tempfile


parser = argparse.ArgumentParser()
parser.add_argument("--compile-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
source = (root / "src/Lawn/Board.cpp").read_text()
header = (root / "src/Lawn/Challenge.h").read_text()


def block(text, marker):
    start = text.index(marker)
    opening = text.index("{", start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    return text[start:end]


wave_table = block(header, "inline constexpr int gZombieWaves") + ";"
pick = source[source.index("void Board::PickZombieWaves()"):]
adventure_setup = pick[:pick.index("\n\telse\n\t{\n\t\tGameMode aGameMode")] + "\n}"
harness = r"""
#include "ConstEnums.h"
#include <algorithm>
#include <cassert>
#include <deque>
#include <iostream>
#include <vector>
constexpr int NUM_LEVELS = 50;
constexpr int MAX_ZOMBIE_WAVES = 100, MAX_ZOMBIE_FOLLOWERS = 4, FLAG_RAISE_TIME = 100;
#define PVZP_ASSERT(condition) assert(condition)
""" + wave_table + r"""
struct Zombie {
    ZombieType type = ZOMBIE_NORMAL;
    bool mDead = false;
    int animUpdates = 0;
    void UpdateAnimSpeed() { ++animUpdates; }
};
struct BungeeDropGrid {};
struct Challenge {
    int waves = 0, graves = 0;
    void SpawnZombieWave() { ++waves; }
    void GraveDangerSpawnRandomGrave() { ++graves; }
};
struct LawnApp {
    bool adventure = true, first = true, whack = false, miniboss = false;
    int world = 1;
    bool IsAdventureMode() { return adventure; }
    bool IsFirstTimeAdventureMode() { return adventure && first; }
    bool IsWhackAZombieLevel() { return whack; }
    bool IsMiniBossLevel() { return miniboss; }
    bool IsBungeeBlitzLevel() { return false; }
    bool IsContinuousChallenge() { return false; }
};
struct Board {
    LawnApp* mApp;
    int mLevel = 7, mNumWaves = 0, mSavedWavesPerFlag = 0;
    int mCurrentWave = 0, mTotalSpawnedWaves = 0;
    int mPendingZombieWave = -1, mPendingZombieIndex = 0, mPendingBobsledZombies = 0;
    int mRiseFromGraveCounter = 0, mFlagRaiseCounter = 0;
    int waveGraveCalls = 0, breachCalls = 0;
    Challenge challenge;
    Challenge* mChallenge = &challenge;
    std::vector<ZombieType> planned{ZOMBIE_NORMAL, ZOMBIE_TRAFFIC_CONE, ZOMBIE_PAIL};
    std::deque<Zombie> storage;
    std::vector<Zombie*> mZombies;
    void PickZombieWaves();
    int GetNumWavesPerFlag();
    bool IsFlagWave(int);
    void SpawnZombieWave();
    void SpawnAdventureWaveGrave() { ++waveGraveCalls; }
    void SetupBungeeDrop(BungeeDropGrid*) {}
    void BungeeDropZombie(BungeeDropGrid*, ZombieType type) { AddZombie(type, mCurrentWave); }
    ZombieType ZombieInWave(int, int index) {
        return index < static_cast<int>(planned.size()) ? planned[index] : ZOMBIE_INVALID;
    }
    void AddZombie(ZombieType type, int) {
        storage.push_back(Zombie{type});
        mZombies.push_back(&storage.back());
    }
    bool CanAddBobSled() { return false; }
    void SpawnPendingZombies() {
        for (ZombieType type : planned) AddZombie(type, mPendingZombieWave);
    }
    int GetGraveStonesCount() { return challenge.graves; }
    void TriggerBreachForWave(int) {
        ++breachCalls;
    }
};
namespace Cataclysm {
struct World { int number; };
World ForBoard(const Board* board) { return {board->mApp->world}; }
bool HasZombieAbilities(const Board* board) { return board->mApp->adventure; }
}
""" + adventure_setup + "\n" + block(source, "int Board::GetNumWavesPerFlag()") + "\n"
harness += block(source, "bool Board::IsFlagWave(int theWaveNumber)")
harness += "\n" + block(source, "void Board::SpawnZombieWave()")
harness += r"""
int main() {
    for (bool first : {false, true}) {
        LawnApp app;
        app.first = first;
        Board board{&app};
        board.PickZombieWaves();
        assert(board.mNumWaves == 8);
        int flags = 0;
        for (int wave = 0; wave < board.mNumWaves; ++wave) {
            flags += board.IsFlagWave(wave);
            assert(board.IsFlagWave(wave) == (wave == 7));
        }
        assert(flags == 1 && board.GetNumWavesPerFlag() == 8);
        // Loading reconstructs the cadence from the saved level and wave count.
        Board resumed{&app, board.mLevel, board.mNumWaves, 0};
        assert(resumed.GetNumWavesPerFlag() == 8 && resumed.IsFlagWave(7));
        Board oldFour{&app,7,4,0};
        assert(oldFour.GetNumWavesPerFlag() == 4 && oldFour.IsFlagWave(3));
        Board legacy{&app, 7, 20, 0};
        assert(legacy.GetNumWavesPerFlag() == 10);
        legacy.mNumWaves = 21;
        legacy.mSavedWavesPerFlag = 7;
        assert(legacy.GetNumWavesPerFlag() == 7 && legacy.IsFlagWave(6));

        for (int level = 1; level <= NUM_LEVELS; ++level) {
            if (level == 7) continue;
            app.whack = level == 15;
            app.miniboss = level % 10 == 0;
            Board other{&app, level};
            other.PickZombieWaves();
            int expected = gZombieWaves[level - 1];
            if (app.whack) expected = 8;
            else if (!first && !app.miniboss)
                expected = expected < 10 ? 20 : expected + 10;
            assert(other.mNumWaves == expected);
            assert(other.GetNumWavesPerFlag() ==
                   (first && expected < 10 ? expected : 10));
        }
    }
    LawnApp challenge;
    challenge.adventure = false;
    Board nonAdventure{&challenge, 7, 4};
    assert(nonAdventure.GetNumWavesPerFlag() == 10);

    for (int world = 0; world <= 5; ++world) {
        for (bool first : {false, true}) {
            LawnApp app;
            app.world = world;
            app.adventure = world > 0;
            app.first = first;
            Board waves{&app, world <= 1 ? 7 : world * 10 - 3, world == 1 ? 8 : 20};
            for (int wave = 0; wave < waves.mNumWaves; ++wave) {
                const int before = waves.mZombies.size();
                const bool flag = waves.IsFlagWave(wave);
                const int beforeGraves = waves.challenge.graves;
                waves.SpawnZombieWave();
                assert(waves.breachCalls == wave + 1);
                assert(waves.mZombies.size() == before + waves.planned.size());
                for (int i = 0; i < static_cast<int>(waves.planned.size()); ++i)
                    assert(waves.mZombies[before + i]->type == waves.planned[i]);
                assert(waves.mCurrentWave == wave + 1);
                assert(waves.mTotalSpawnedWaves == wave + 1);
                assert(waves.challenge.waves == wave + 1);
                assert(waves.waveGraveCalls == wave + 1);
                assert(waves.challenge.graves ==
                       beforeGraves + (flag && world == 2 ? 2 : 0));
                if (flag) assert(waves.mFlagRaiseCounter == FLAG_RAISE_TIME);
                if (flag && world >= 2) assert(waves.mRiseFromGraveCounter == 240);
            }
        }
    }
    std::cout << "Passed: Adventure 1-7 has eight waves with one final flag on "
                 "first play, replay and resume; other level counts and legacy "
                 "saved cadences are unchanged. Scheduled wave spawning, breach "
                 "dispatch, flag and grave hooks remain intact.\n";
}
"""

with tempfile.TemporaryDirectory(prefix="adventure-waves-test-") as directory:
    executable = str(Path(directory) / "waves-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++17", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness,
        text=True,
        check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
