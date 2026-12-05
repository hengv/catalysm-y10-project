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
#include <algorithm>
#include <cassert>
#include <iostream>
constexpr int NUM_LEVELS = 50;
""" + wave_table + r"""
struct LawnApp {
    bool adventure = true, first = true, whack = false, miniboss = false;
    bool IsAdventureMode() { return adventure; }
    bool IsFirstTimeAdventureMode() { return adventure && first; }
    bool IsWhackAZombieLevel() { return whack; }
    bool IsMiniBossLevel() { return miniboss; }
};
struct Board {
    LawnApp* mApp;
    int mLevel = 7, mNumWaves = 0, mSavedWavesPerFlag = 0;
    void PickZombieWaves();
    int GetNumWavesPerFlag();
    bool IsFlagWave(int);
};
""" + adventure_setup + "\n" + block(source, "int Board::GetNumWavesPerFlag()") + "\n"
harness += block(source, "bool Board::IsFlagWave(int theWaveNumber)")
harness += r"""
int main() {
    for (bool first : {false, true}) {
        LawnApp app;
        app.first = first;
        Board board{&app};
        board.PickZombieWaves();
        assert(board.mNumWaves == 4);
        int flags = 0;
        for (int wave = 0; wave < board.mNumWaves; ++wave) {
            flags += board.IsFlagWave(wave);
            assert(board.IsFlagWave(wave) == (wave == 3));
        }
        assert(flags == 1 && board.GetNumWavesPerFlag() == 4);
        // Loading reconstructs the cadence from the saved level and wave count.
        Board resumed{&app, board.mLevel, board.mNumWaves, 0};
        assert(resumed.GetNumWavesPerFlag() == 4 && resumed.IsFlagWave(3));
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
    std::cout << "Passed: Adventure 1-7 has four waves with one final flag on "
                 "first play, replay and resume; other level counts and legacy "
                 "saved cadences are unchanged.\n";
}
"""

with tempfile.TemporaryDirectory(prefix="adventure-waves-test-") as directory:
    executable = str(Path(directory) / "waves-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++17", "-x", "c++", "-", "-o", executable],
        input=harness,
        text=True,
        check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
