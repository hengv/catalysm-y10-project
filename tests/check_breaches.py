import argparse
from pathlib import Path
import subprocess
import tempfile


parser = argparse.ArgumentParser()
parser.add_argument("--compile-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
board = (root / "src/Lawn/Board.cpp").read_text()
tuning = (root / "src/Lawn/Cataclysm.cpp").read_text()


def block(text, marker):
    start = text.index(marker)
    opening = text.index("{", start)
    depth = 1
    end = opening + 1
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
#include <deque>
#include <iostream>
#include <vector>
constexpr int MAX_GRID_SIZE_X = 9, MAX_GRID_SIZE_Y = 6;
enum class FoleyType { FOLEY_EXPLOSION };
struct PlantHazard {
    explicit PlantHazard(void*) {}
    bool Protect(void*) { return false; }
};
struct Color { Color(int, int, int, int = 255) {} };
struct Image { int GetWidth() { return 80; } int GetHeight() { return 80; } };
struct Graphics {
    int draws = 0, warningX = -1, warningY = -1;
    void SetColor(Color) {}
    void SetColorizeImages(bool) {}
    void FillRect(int x, int y, int, int) { ++draws; warningX = x; warningY = y; }
    void DrawRect(int, int, int, int) {}
    void DrawImage(Image*, int, int) {}
};
namespace Sexy {
Image* IMAGE_BUNGEETARGET = nullptr;
constexpr int FONT_DWARVENTODCRAFT18GREENINSET = 0;
}
int drawnWarningX = -1, drawnWarningY = -1;
void PvzpDrawString(Graphics* g, const char*, int, int, int, Color, int) {
    drawnWarningX = g->warningX; drawnWarningY = g->warningY;
}
struct Plant {
    int mPlantCol, mRow;
    bool mDead = false;
    int squishes = 0;
    void Squish() { ++squishes; }
};
struct Rect { int mX = 0, mWidth = 40; };
struct Zombie {
    ZombieType type = ZOMBIE_NORMAL;
    int row = 0, wave = -1, mX = 0, mY = 0;
    float mPosX = 0, mPosY = 0, mAltitude = 0;
    bool mInPool = false;
    Rect mZombieRect;
    float GetPosYBasedOnRow(int row) { return row * 100 + 30; }
    void StartWalkAnim(int) {}
    static bool ZombieTypeCanGoInPool(ZombieType type) {
        return type == ZOMBIE_NORMAL || type == ZOMBIE_TRAFFIC_CONE || type == ZOMBIE_PAIL;
    }
};
struct LawnApp {
    int world = 1;
    bool bowling = false, little = false, bungee = false, boss = false;
    GameScenes mGameScene = SCENE_PLAYING;
    int particles = 0, explosions = 0, firstParticleX = -1;
    bool IsWallnutBowlingLevel() { return bowling; }
    bool IsLittleTroubleLevel() { return little; }
    bool IsBungeeBlitzLevel() { return bungee; }
    bool IsFinalBossLevel() { return boss; }
    bool IsAdventureMode() { return true; }
    void AddPvzpParticle(float x, float, int, ParticleEffect) {
        if (particles++ == 0) firstParticleX = static_cast<int>(x);
    }
    void PlayFoley(FoleyType) { ++explosions; }
};
struct GridItem { int mGridItemCounter = 777; };
struct Board {
    LawnApp app;
    LawnApp* mApp = &app;
    int mLevel = 2, mCurrentWave = 1, mNumWaves = 20, mBoardRandSeed = 0;
    int mHugeWaveCountDown = 270, mZombieCountDown = 270;
    bool award = false, existingCrater = false;
    int cratersCreated = 0, shakes = 0, zombieCapacity = 100;
    GridItem crater;
    struct { int mSize = 0, mMaxSize = 64; } mGridItems;
    GridSquareType mGridSquareType[MAX_GRID_SIZE_X][MAX_GRID_SIZE_Y];
    bool mZombieAllowed[NUM_ZOMBIE_TYPES];
    std::array<bool, MAX_GRID_SIZE_Y> active{true, true, true, true, true, false};
    std::vector<Plant*> mPlants;
    std::deque<Zombie> spawned;
    Board() {
        for (auto& column : mGridSquareType) std::fill(std::begin(column), std::end(column), GRIDSQUARE_GRASS);
        std::fill(std::begin(mZombieAllowed), std::end(mZombieAllowed), true);
    }
    bool IsFlagWave(int wave) { return wave % 10 == 9; }
    bool RowCanHaveZombies(int row) { return active[row]; }
    bool RowCanHaveZombieType(int row, ZombieType type) {
        return active[row] && (!IsPoolSquare(4, row) || Zombie::ZombieTypeCanGoInPool(type));
    }
    bool IsPoolSquare(int col, int row) { return mGridSquareType[col][row] == GRIDSQUARE_POOL; }
    int GridToPixelX(int col, int) { return 40 + col * 80; }
    int GridToPixelY(int, int row) { return row * 100; }
    bool HasLevelAwardDropped() { return award; }
    static int MakeRenderOrder(RenderLayer layer, int row, int offset) {
        return static_cast<int>(layer) + row * 10000 + offset;
    }
    GridItem* GetCraterAt(int, int) { return existingCrater ? &crater : nullptr; }
    GridItem* AddACrater(int, int) { ++cratersCreated; return &crater; }
    void ShakeBoard(int, int) { ++shakes; }
    Zombie* AddZombieInRow(ZombieType type, int row, int wave) {
        if (static_cast<int>(spawned.size()) >= zombieCapacity) return nullptr;
        spawned.emplace_back();
        Zombie& zombie = spawned.back();
        zombie.type = type; zombie.row = row; zombie.wave = wave;
        return &zombie;
    }
    void TriggerBreachForWave(int);
    void DrawBreachWarning(Graphics*);
};
namespace Cataclysm {
const World& ForBoard(const Board* board) {
    static World world{};
    world.number = board->app.world;
    return world;
}
""" + block(tuning, "Breach BreachForWave(") + "\n}\n"
harness += block(board, "void Board::TriggerBreachForWave(") + "\n"
harness += block(board, "void Board::DrawBreachWarning(")
harness += r"""
int main() {
    for (int world = 1; world <= 5; ++world) {
        Board board;
        board.app.world = world;
        board.mLevel = world * 10 - 3;
        const int firstColumn = world == 5 ? 5 : 4;
        const int lastColumn = world == 5 ? 7 : 8;
        std::array<bool, 9> seen{};
        for (int seed = 0; seed < 1000; ++seed) {
            board.mBoardRandSeed = seed;
            const auto selected = Cataclysm::BreachForWave(board, 1);
            assert(selected && selected.col >= firstColumn && selected.col <= lastColumn);
            assert(selected.row >= 0 && selected.row < 5);
            assert(selected.squad == 3 + world);
            assert(selected.leader != ZOMBIE_FOOTBALL);
            seen[selected.col] = true;
            const auto repeated = Cataclysm::BreachForWave(board, 1);
            assert(repeated.col == selected.col && repeated.row == selected.row);
            Graphics graphics;
            board.DrawBreachWarning(&graphics);
            assert(drawnWarningX == board.GridToPixelX(selected.col, selected.row));
            assert(drawnWarningY == board.GridToPixelY(selected.col, selected.row) + 10);
        }
        for (int col = firstColumn; col <= lastColumn; ++col) assert(seen[col]);
        for (int wave = 0; wave < board.mNumWaves; ++wave) {
            const int cycle = world <= 2 ? 3 : 2;
            assert(static_cast<bool>(Cataclysm::BreachForWave(board, wave)) ==
                   (wave > 0 && (board.IsFlagWave(wave) || wave % cycle == 1)));
        }
    }

    for (int col = 0; col < MAX_GRID_SIZE_X; ++col) {
        Board roof;
        roof.app.world = 5;
        roof.mLevel = 41;
        for (auto& column : roof.mGridSquareType)
            std::fill(std::begin(column), std::end(column), GRIDSQUARE_NONE);
        roof.mGridSquareType[col][2] = GRIDSQUARE_HIGH_GROUND;
        const auto selected = Cataclysm::BreachForWave(roof, 1);
        if (col >= 5 && col <= 7) {
            assert(selected && selected.col == col && selected.row == 2);
            roof.TriggerBreachForWave(1);
            assert(roof.spawned.size() == 8);
            assert(roof.app.firstParticleX == roof.GridToPixelX(col, 2) + 40);
        } else {
            assert(!selected);
            roof.TriggerBreachForWave(1);
            assert(roof.spawned.empty() && roof.app.particles == 0);
        }
    }

    for (bool pool : {false, true}) {
        for (bool oldCrater : {false, true}) {
            Board impact;
            for (auto& column : impact.mGridSquareType)
                std::fill(std::begin(column), std::end(column), GRIDSQUARE_NONE);
            impact.mGridSquareType[8][2] = pool ? GRIDSQUARE_POOL : GRIDSQUARE_HIGH_GROUND;
            impact.existingCrater = oldCrater;
            Plant main{8, 2}, support{8, 2}, dead{8, 2, true}, neighbor{7, 2};
            impact.mPlants = {&main, &support, &dead, &neighbor};
            const auto selected = Cataclysm::BreachForWave(impact, 1);
            assert(selected && selected.col == 8 && selected.row == 2);
            impact.TriggerBreachForWave(1);
            assert(main.squishes == 1 && support.squishes == 1);
            assert(dead.squishes == 0 && neighbor.squishes == 0);
            assert(impact.cratersCreated == 0 && impact.crater.mGridItemCounter == 777);
            assert(impact.spawned.size() == 4 && impact.app.particles == 2);
            assert(impact.app.explosions == 1 && impact.shakes == 1);
            assert(impact.app.firstParticleX == impact.GridToPixelX(8, 2) + 40);
            int index = 0;
            for (const Zombie& zombie : impact.spawned) {
                assert(zombie.type == (index++ == 0 ? selected.leader : ZOMBIE_NORMAL));
                assert(zombie.row == 2 && zombie.wave == 1 && zombie.mInPool == pool);
                assert(zombie.mY == 230);
            }
        }
    }
    Board full;
    full.zombieCapacity = 2;
    full.TriggerBreachForWave(1);
    assert(full.spawned.size() == 2 && full.cratersCreated == 0);

    Board unavailable;
    for (int col = 4; col <= 8; ++col)
        std::fill(std::begin(unavailable.mGridSquareType[col]),
                  std::end(unavailable.mGridSquareType[col]), GRIDSQUARE_DIRT);
    assert(!Cataclysm::BreachForWave(unavailable, 1));
    unavailable.TriggerBreachForWave(1);
    assert(unavailable.spawned.empty() && unavailable.app.particles == 0);
    for (int guard = 0; guard < 7; ++guard) {
        Board excluded;
        if (guard == 0) excluded.mLevel = 1;
        if (guard == 1) excluded.app.world = 0;
        if (guard == 2) excluded.app.bowling = true;
        if (guard == 3) excluded.app.little = true;
        if (guard == 4) excluded.app.bungee = true;
        if (guard == 5) excluded.app.boss = true;
        if (guard == 6) excluded.active.fill(false);
        assert(!Cataclysm::BreachForWave(excluded, 1));
    }
    std::cout << "Passed: breaches select only columns 6-8 on Roof and 5-9 elsewhere, "
                 "warnings match strikes, column 9 and water are supported, "
                 "plants and original squads behave normally, and no crater "
                 "is created or extended. Timing and exclusions are preserved.\n";
}
"""

with tempfile.TemporaryDirectory(prefix="breaches-test-") as directory:
    executable = str(Path(directory) / "breaches-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness,
        text=True,
        check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
