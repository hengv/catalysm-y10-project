from pathlib import Path
import signal
import subprocess
import tempfile


root = Path(__file__).resolve().parents[1]
board_source = (root / "src/Lawn/Board.cpp").read_text()
start = board_source.index("\t\t// Certain levels multiply the zombie points")
end = board_source.index("\t\t// Newly introduced zombies", start)
budget_block = board_source[start:end]

app_source = (root / "src/LawnApp.cpp").read_text()
start = app_source.index("bool LawnApp::IsMiniBossLevel()")
end = app_source.index("\nbool LawnApp::IsFinalBossLevel()", start)
miniboss_function = app_source[start:end]

harness = r"""
#include <cassert>
#include <iostream>

enum class GameMode {
    GAMEMODE_ADVENTURE,
    GAMEMODE_CHALLENGE_COLUMN,
    GAMEMODE_CHALLENGE_PORTAL_COMBAT,
    GAMEMODE_CHALLENGE_INVISIGHOUL,
    OTHER
};

struct Board { int mLevel; };
struct LawnApp {
    Board* mBoard;
    GameMode mGameMode;
    bool IsAdventureMode() {
        return mGameMode == GameMode::GAMEMODE_ADVENTURE;
    }
    bool IsMiniBossLevel();
    bool IsLittleTroubleLevel() { return false; }
    bool IsWallnutBowlingLevel() { return false; }
    bool IsStormyNightLevel() { return false; }
    bool IsShovelLevel() { return false; }
    bool IsBungeeBlitzLevel() { return false; }
};
""" + miniboss_function + r"""

int AdjustBudget(int mLevel, int aZombiePoints,
                 GameMode mode = GameMode::GAMEMODE_ADVENTURE) {
    Board board{mLevel};
    LawnApp app{&board, mode};
    LawnApp* mApp = &app;
""" + budget_block + r"""
    return aZombiePoints;
}

int main() {
    for (bool replay : {false, true}) {
        for (int wave = 0; wave < 30; ++wave) {
            int points = 8 * (replay ? wave * 2 / 5 + 1 : wave / 3 + 1);
            if (wave % 10 == 9) points = static_cast<int>(points * 2.5f);
            assert(AdjustBudget(20, points) == AdjustBudget(19, points));
            assert(AdjustBudget(20, points) == points);
            assert(AdjustBudget(10, points) == points * 3);
            assert(AdjustBudget(30, points) == points * 3);
            assert(AdjustBudget(20, points, GameMode::OTHER) == points);
            assert(AdjustBudget(20, points,
                GameMode::GAMEMODE_CHALLENGE_COLUMN) == points * 6);
            assert(AdjustBudget(20, points,
                GameMode::GAMEMODE_CHALLENGE_PORTAL_COMBAT) == points * 2);
            assert(AdjustBudget(20, points,
                GameMode::GAMEMODE_CHALLENGE_INVISIGHOUL) == points * 2);
        }
    }
    std::cout << "Passed: 2-10 matches regular budgets, including flags and replay; "
                 "other miniboss and challenge multipliers are unchanged.\n";
}
"""

with tempfile.TemporaryDirectory(prefix="night-finale-budget-") as directory:
    executable = str(Path(directory) / "budget-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++17", "-x", "c++", "-", "-o", executable],
        input=harness,
        text=True,
        check=True,
    )
    subprocess.run([executable], check=True)
    original = harness.replace(
        "mApp->IsMiniBossLevel() && mLevel != 20", "mApp->IsMiniBossLevel()"
    )
    assert original != harness
    subprocess.run(
        ["/usr/bin/c++", "-std=c++17", "-x", "c++", "-", "-o", executable],
        input=original,
        text=True,
        check=True,
    )
    result = subprocess.run([executable], capture_output=True, text=True)
    assert result.returncode == -signal.SIGABRT and "Assertion" in result.stderr, (
        "Expected an assertion failure with the old budget",
        result.returncode,
        result.stderr,
    )
    print("Confirmed the pre-patch 2-10 multiplier fails this regression test.")
