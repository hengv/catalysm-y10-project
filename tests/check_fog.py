import argparse
from pathlib import Path
import subprocess
import tempfile


parser = argparse.ArgumentParser()
parser.add_argument("--compile-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
source = (root / "src/Lawn/Board.cpp").read_text()


def block(text, marker):
    start = text.index(marker)
    opening = text.index("{", start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    return text[start:end]


registration = block(block(source, "void Board::DrawGameObjects("), "if (StageHasFog())")
harness = r"""
#include "Lawn/Cataclysm.h"
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <vector>
#define PVZP_ASSERT(condition) assert(condition)
constexpr int MAX_GRID_SIZE_X = 9, MAX_GRID_SIZE_Y = 6, BOARD_WIDTH = 800, BOARD_HEIGHT = 600;
constexpr float PI = 3.14159265358979323846f;
[[noreturn]] void unreachable() { std::abort(); }
struct Image { int mNumCols = 8; };
namespace Sexy {
Image fog, software;
Image* IMAGE_FOG = &fog;
Image* IMAGE_FOG_SOFTWARE = &software;
}
struct Color {
    int alpha;
    Color(int, int, int, int a) : alpha(a) {}
};
struct Draw { float x, y; int alpha, left, top, right, bottom; };
struct Graphics {
    bool colorized = false;
    int alpha = 255;
    int left = 0, top = 0, right = BOARD_WIDTH, bottom = BOARD_HEIGHT;
    std::vector<Draw> storage;
    std::vector<Draw>& draws;
    Graphics() : draws(storage) {}
    Graphics(const Graphics& other) : colorized(other.colorized), alpha(other.alpha),
        left(other.left), top(other.top), right(other.right), bottom(other.bottom), draws(other.draws) {}
    void ClipRect(int x, int y, int width, int height) {
        left = std::max(left,x); top = std::max(top,y);
        right = std::min(right,x+width); bottom = std::min(bottom,y+height);
    }
    void SetColorizeImages(bool value) { colorized = value; }
    void SetColor(Color color) { alpha = color.alpha; }
    void DrawImageCel(Image*, float x, float y, int, int) {
        draws.push_back({x,y,alpha,left,top,right,bottom});
    }
};
struct App {
    GameScenes mGameScene = SCENE_PLAYING;
    GameMode mGameMode = GAMEMODE_ADVENTURE;
    bool adventure = true, storm = false, accelerated = true;
    bool IsAdventureMode() { return adventure; }
    bool IsStormyNightLevel() { return storm; }
    bool Is3DAccelerated() { return accelerated; }
};
struct Plant {
    SeedType mSeedType = SEED_PEASHOOTER;
    int mPlantCol = 0, mRow = 0, mPlantHealth = 300, mRecentlyEatenCountdown = 0, deaths = 0;
    bool mDead = false, mSquished = false, onBoard = true, airborne = false;
    bool IsOnBoard() { return onBoard; }
    bool NotOnGround() { return airborne; }
    void TakeDamage(int damage) { mPlantHealth -= damage; }
    void Die() { mDead = true; ++deaths; }
};
struct RenderItem { RenderObjectType type; int order; };
struct Board {
    App app;
    App* mApp = &app;
    BackgroundType mBackground = BACKGROUND_4_FOG;
    int world = 4, mLevel = 32, mFogBlownCountDown = 0, mTimeStopCounter = 0;
    unsigned mMainCounter = 0;
    float mFogOffset = 0;
    bool mPaused = false, award = false;
    int mGridCelFog[MAX_GRID_SIZE_X][MAX_GRID_SIZE_Y + 1]{};
    int mGridCelLook[MAX_GRID_SIZE_X][MAX_GRID_SIZE_Y]{};
    std::vector<Plant*> mPlants;
    bool HasLevelAwardDropped() { return award; }
    bool StageHasFog();
    int LeftFogColumn();
    void ClearFogAroundPlant(Plant*, int);
    void UpdateFog();
    void UpdateFogDamage();
    void DrawFog(Graphics*);
    static int MakeRenderOrder(RenderLayer, int, int);
    void AddUIRenderItem(std::vector<RenderItem>& list, RenderObjectType type, int order) {
        list.push_back({type,order});
    }
    void RegisterFog(std::vector<RenderItem>& aRenderList) {
""" + registration + r"""
    }
    void FillFog() {
        for (auto& col : mGridCelFog) for (int& cell : col) cell = 255;
    }
};
namespace Cataclysm {
bool HasZombieAbilities(const Board* board) { return board->world == 4; }
const World& ForBoard(const Board* board) {
    static const World custom{4}, vanilla{0};
    return board->world == 4 ? custom : vanilla;
}
}
""" + "\n".join(block(source, marker) for marker in (
    "bool Board::StageHasFog()", "int Board::LeftFogColumn()",
    "void Board::ClearFogAroundPlant(", "void Board::UpdateFog()",
    "void Board::UpdateFogDamage()", "void Board::DrawFog(",
    "int Board::MakeRenderOrder(",
)) + r"""
int main() {
    for (int level : {31,32,36,37,40}) for (bool accelerated : {false,true}) {
        Board first; first.mLevel = level; first.app.accelerated = accelerated;
        Plant clear, edge, fogged;
        clear.mPlantCol = 5; edge.mPlantCol = 6; fogged.mPlantCol = 8;
        const int left=level==31?6:0;
        first.mPlants = {&clear,&edge,&fogged};
        first.FillFog();
        assert(first.LeftFogColumn() == left);
        first.UpdateFog();
        Graphics g;
        first.DrawFog(&g);
        assert(g.draws.size()==(level==31?28:70));
        for (auto draw : g.draws) {
            assert(draw.x >= left*80-15 && draw.x <= 715 && draw.y >= 20 && draw.y <= 533);
            assert(draw.left==0 && draw.top==0 && draw.right==BOARD_WIDTH && draw.bottom==BOARD_HEIGHT);
        }
        std::vector<RenderItem> render;
        first.RegisterFog(render);
        assert(render.size() == 1 && render[0].order == Board::MakeRenderOrder(RENDER_LAYER_FOG,0,0));
        first.mMainCounter = 100; first.UpdateFog();
        assert(clear.mPlantHealth == (level==31?300:200) && edge.mPlantHealth == 200 && fogged.mPlantHealth == 200);
        for (int row = 0; row <= MAX_GRID_SIZE_Y; ++row) {
            assert(first.mGridCelFog[left][row] == 200);
            for(int col=0;col<left;++col) assert(first.mGridCelFog[col][row]==0);
        }
        first.mFogOffset = 1065; first.mMainCounter = 200; first.UpdateFog();
        assert(edge.mPlantHealth == 200 && fogged.mPlantHealth == 200);
        first.app.adventure = false; first.app.mGameMode = GAMEMODE_CHALLENGE_BUNGEE_BLITZ;
        assert(first.LeftFogColumn() == 0);
    }
    Board fog;
    std::vector<Plant> plants(54);
    for (int col = 0; col < 9; ++col) for (int row = 0; row < 6; ++row) {
        auto& plant = plants[col*6+row];
        plant.mPlantCol = col; plant.mRow = row;
        fog.mPlants.push_back(&plant);
    }
    fog.FillFog();
    for (unsigned tick = 1; tick <= 300; ++tick) {
        fog.mMainCounter = tick; fog.UpdateFog();
        for (auto& plant : plants) {
            assert(plant.mPlantHealth == 300 - 100 * static_cast<int>(tick / 100));
            assert(plant.mDead == (tick == 300));
        }
    }
    fog.mMainCounter = 400; fog.UpdateFog();
    for (auto& plant : plants) assert(plant.deaths == 1);

    for (int seed : {SEED_PLANTERN, SEED_TORCHWOOD}) {
        Board cleared;
        Plant light, near, far;
        light.mSeedType = static_cast<SeedType>(seed);
        light.mPlantCol = near.mPlantCol = 4; light.mRow = near.mRow = 2;
        far.mPlantCol = 8; far.mRow = 5;
        cleared.mPlants = {&light,&near,&far};
        cleared.FillFog();
        for (unsigned tick = 1; tick <= 100; ++tick) {
            cleared.mMainCounter = tick; cleared.UpdateFog();
        }
        assert(light.mPlantHealth == 300 && near.mPlantHealth == 300);
        assert(far.mPlantHealth == 200);
        light.mDead = true;
        cleared.mMainCounter = 200; cleared.UpdateFog();
        assert(near.mPlantHealth == 200);
    }
    for (int level : {31,32}) for (bool accelerated : {false,true}) for (int inactive=0; inactive<5; ++inactive) {
        Board b; b.mLevel=level; b.app.accelerated=accelerated;
        Plant light, far;
        light.mSeedType=SEED_PLANTERN;
        light.mPlantCol=0; light.mRow=0; far.mPlantCol=2; far.mRow=5;
        light.mDead=inactive==1; light.mSquished=inactive==2;
        light.airborne=inactive==3; light.onBoard=inactive!=4;
        b.mPlants={&light,&far}; b.FillFog(); b.mMainCounter=100; b.UpdateFog();
        assert(far.mPlantHealth==(level==31 || inactive==0?300:200));
        if(inactive==0) {
            for(int col=0;col<9;++col) for(int cell:b.mGridCelFog[col])
                assert((cell==0)==(col<=2 || (level==31 && col<6)));
            Plant backup=light; backup.mPlantCol=4; backup.mRow=5;
            b.mPlants.push_back(&backup); light.mDead=true;
            b.mMainCounter=200; b.UpdateFog(); assert(far.mPlantHealth==300);
            backup.mDead=true; b.mMainCounter=300; b.UpdateFog();
            assert(far.mPlantHealth==(level==31?300:200));
        }
        for (int level : {31,32}) for (bool accelerated : {false,true})
            for (int lightCol=0;lightCol<9;++lightCol) for (int lightRow : {0,5})
                for (int offset : {0,40,41,80,160}) {
                    Board b; b.mLevel=level; b.app.accelerated=accelerated; b.mFogOffset=offset;
                    Plant light; light.mSeedType=SEED_PLANTERN;
                    light.mPlantCol=lightCol; light.mRow=lightRow;
                    b.mPlants={&light};
                    std::vector<Plant> targets(54);
                    for(int col=0;col<9;++col) for(int row=0;row<6;++row) {
                        auto& target=targets[col*6+row]; target.mPlantCol=col; target.mRow=row;
                        b.mPlants.push_back(&target);
                    }
                    b.FillFog(); b.mMainCounter=100; b.UpdateFog();
                    const int shift=(offset+40)/80;
                    const int left=level==31?6:0;
                    for(int col=0;col<9;++col) {
                        for(int cell:b.mGridCelFog[col])
                            assert((cell==0)==(col<left || std::abs(col+shift-lightCol)<=2));
                        for(int row=0;row<6;++row) {
                            const bool safe=col<left+shift || std::abs(col-lightCol)<=2;
                            assert(targets[col*6+row].mPlantHealth==(safe?300:200));
                        }
                    }
                }
        {
            Board b; Plant left, right;
            left.mSeedType=right.mSeedType=SEED_PLANTERN;
            left.mPlantCol=2; right.mPlantCol=6; right.mRow=5;
            b.mPlants={&left,&right}; b.FillFog(); b.UpdateFog();
            for(const auto& col:b.mGridCelFog) for(int cell:col) assert(cell==0);
            left.mDead=true; b.UpdateFog();
            for(int col=0;col<9;++col) for(int cell:b.mGridCelFog[col])
                assert((cell==0)==(col>=4));
            right.mDead=true; b.UpdateFog();
            for(const auto& col:b.mGridCelFog) for(int cell:col) assert(cell>0);
        }
        {
            Board vanilla; vanilla.world=0; Plant light;
            light.mSeedType=SEED_PLANTERN; light.mPlantCol=6; light.mRow=2;
            vanilla.mPlants={&light}; vanilla.FillFog();
            for(int tick=0;tick<100;++tick) vanilla.UpdateFog();
            assert(vanilla.mGridCelFog[6][2]==0 && vanilla.mGridCelFog[6][5]>0);
        }
    }
    {
        Board shifted;
        Plant light, neighbor;
        light.mSeedType = SEED_PLANTERN;
        light.mPlantCol = neighbor.mPlantCol = 6;
        light.mRow = neighbor.mRow = 2;
        shifted.mPlants = {&light,&neighbor};
        shifted.mFogOffset = 160;
        shifted.FillFog();
        for (unsigned tick = 1; tick <= 100; ++tick) {
            shifted.mMainCounter = tick; shifted.UpdateFog();
        }
        assert(neighbor.mPlantHealth == 300 && shifted.mGridCelFog[4][2] == 0);
    }
    {
        Board blow;
        Plant left, right;
        right.mPlantCol = 8;
        blow.mPlants = {&left,&right};
        blow.FillFog();
        blow.mMainCounter = 100; blow.mFogOffset = 1065;
        blow.UpdateFog();
        assert(left.mPlantHealth == 300 && right.mPlantHealth == 300);
        blow.mMainCounter = 200; blow.mFogOffset = 400;
        blow.UpdateFog();
        assert(left.mPlantHealth == 300 && right.mPlantHealth == 200);
        blow.mMainCounter = 300; blow.mFogOffset = 0;
        blow.UpdateFog();
        assert(left.mPlantHealth == 200 && right.mPlantHealth == 100);
    }
    {
        Board stacked;
        Plant lily, main, pumpkin, preview, dead, squished;
        lily.mSeedType = SEED_LILYPAD; pumpkin.mSeedType = SEED_PUMPKINSHELL;
        preview.onBoard = false; dead.mDead = true; squished.mSquished = true;
        main.airborne = true;
        stacked.mPlants = {&lily,&main,&pumpkin,&preview,&dead,&squished};
        stacked.FillFog(); stacked.mMainCounter = 100; stacked.UpdateFog();
        assert(lily.mPlantHealth == 200 && main.mPlantHealth == 200 && pumpkin.mPlantHealth == 200);
        assert(preview.mPlantHealth == 300 && dead.mPlantHealth == 300 && squished.mPlantHealth == 300);
    }
    for (int mode = 0; mode < 8; ++mode) {
        Board safe; Plant plant;
        safe.mPlants = {&plant}; safe.FillFog(); safe.mMainCounter = 100;
        if (mode == 0) safe.mPaused = true;
        if (mode == 1) safe.mTimeStopCounter = 1;
        if (mode == 2) safe.app.mGameScene = SCENE_LEVEL_INTRO;
        if (mode == 3) safe.award = true;
        if (mode == 4) safe.world = 0;
        if (mode == 5) safe.mBackground = BACKGROUND_1_DAY;
        if (mode == 6) safe.app.storm = true;
        if (mode == 7) safe.mMainCounter = 0;
        safe.UpdateFog();
        assert(plant.mPlantHealth == 300);
    }
    {
        Board resumed;
        Plant plant;
        resumed.mPlants = {&plant}; resumed.FillFog();
        resumed.mMainCounter = 199; resumed.UpdateFog();
        assert(plant.mPlantHealth == 300);
        ++resumed.mMainCounter; resumed.UpdateFog();
        assert(plant.mPlantHealth == 200);
    }
    for (bool accelerated : {false,true}) {
        Board screen; screen.FillFog(); screen.UpdateFog(); screen.app.accelerated = accelerated;
        Graphics g;
        screen.DrawFog(&g);
        assert(!g.colorized);
        assert(g.draws.size()==70);
        for (int col=0;col<9;++col) for (int row=0;row<7;++row) {
            const auto draw=g.draws[col<8?col*7+row:56+row*2];
            assert(draw.x==col*80-15+(accelerated?0:10));
            assert(draw.y==row*85+20+(accelerated?0:3));
            assert(draw.alpha==(col==0?200:255));
            assert(draw.left==0 && draw.top==0 && draw.right==BOARD_WIDTH && draw.bottom==BOARD_HEIGHT);
            if (col==8) {
                const auto extra=g.draws[57+row*2];
                assert(extra.x==draw.x+80 && extra.y==draw.y && extra.alpha==draw.alpha);
            }
        }
        assert(g.left==0 && g.top==0 && g.right==BOARD_WIDTH && g.bottom==BOARD_HEIGHT);
        Graphics clipped; clipped.ClipRect(100,100,100,100); screen.DrawFog(&clipped);
        for (auto draw:clipped.draws)
            assert(draw.left==100 && draw.top==100 && draw.right==200 && draw.bottom==200);
        std::vector<RenderItem> render;
        screen.RegisterFog(render);
        assert(render.size() == 1 && render[0].order == Board::MakeRenderOrder(RENDER_LAYER_FOG,0,0));
        screen.world = 0; screen.app.adventure = false;
        assert(screen.LeftFogColumn() == 5);
        screen.app.adventure=true;
        for (int level : {31,32,36,37,40}) {
            screen.mLevel=level; screen.FillFog(); screen.UpdateFog();
            const int left=level==31?6:level<=36?5:4;
            assert(screen.LeftFogColumn()==left);
            for (int col=0;col<left;++col) for (int row=0;row<7;++row)
                assert(screen.mGridCelFog[col][row]==0);
        }
        render.clear(); screen.RegisterFog(render);
        assert(render[0].order == Board::MakeRenderOrder(RENDER_LAYER_FOG,0,0));
    }
    std::cout << "Passed: original fog sprite grid, soft left-edge opacity, right-edge extension and UI layering in both renderers, with no rectangular crop or extra off-screen tiles; Adventure 4-1 fog and damage cover only columns 7-9, including existing saves; other supported fog stages include column 1; unsupported modes keep original coverage; "
                 "100 plant damage exactly every 100 active ticks, all columns/rows and stacked plants; "
                 "Plantern clears exactly five full columns with edge clipping, overlapping coverage, inactive guards and shifted fog; Torchwood retains local clearing; Blover retreat and return track exposure; "
                 "pause, intros, awards, non-fog/non-Adventure modes, deaths and saved-clock cadence.\n";
}
"""

with tempfile.TemporaryDirectory(prefix="fog-test-") as directory:
    executable = str(Path(directory) / "fog-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness, text=True, check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
