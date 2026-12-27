from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
board = (root / "src/Lawn/Board.cpp").read_text()
challenge = (root / "src/Lawn/Challenge.cpp").read_text()
app = (root / "src/LawnApp.cpp").read_text()
save = (root / "src/Lawn/System/SaveGame.cpp").read_text()
header = (root / "src/Lawn/Board.h").read_text()


def block(text, marker):
    start = text.index(marker)
    opening = text.index("{", start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    return text[start:end]


assert "mAdventureWhackFunMode = false;" in header
assert header.index("mAdventureWhackFunMode") < header.index("mPaused;")
pre = block(app, "void LawnApp::PreNewGame(")
assert pre.index("TryLoadGame()") < pre.index("NewGame();")
assert "ChooseAdventureWhackFunMode" not in block(app, "bool LawnApp::TryLoadGame()")
assert "PreNewGame(mGameMode, false);" in block(app, "void LawnApp::FinishCheatDialog(")
assert "NewGame();" in block(app, "void LawnApp::PreNewGame(")
new = block(app, "void LawnApp::NewGame()")
assert new.index("ChooseAdventureWhackFunMode()") < new.index("MakeNewBoard();")
assert new.index("mAdventureWhackFunMode =") < new.index("mBoard->InitLevel();")
ids = save[save.index("enum BoardBaseFieldId"):save.index("struct BoardBaseFieldEntry")]
assert ids.index("BOARD_FIELD_ROOF_AMBUSH") < ids.index("BOARD_FIELD_ADVENTURE_WHACK_FUN_MODE")
entry = block(save, "{ BOARD_FIELD_ADVENTURE_WHACK_FUN_MODE,")

harness = r"""
#include "ConstEnums.h"
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <deque>
#include <iostream>
#include <tuple>
#include <vector>
constexpr int MAX_GRAVE_STONES=12;
int Rand(int) { return 99; }
int RandRangeInt(int low,int) { return low; }
float RandRangeFloat(float low,float) { return low; }
int PvzpAnimateCurve(int,int,int,int start,int,int) { return start; }
struct PvzpWeightedArray { intptr_t mItem; int mWeight; };
PvzpWeightedArray* PvzpPickArrayItemFromWeightedArray(PvzpWeightedArray* picks,int count) {
    assert(count>0);
    for(int i=0;i<count;++i) if(picks[i].mWeight) return picks+i;
    assert(false); return nullptr;
}
struct Dialog { enum { BUTTONS_YES_NO=2, ID_YES=1,ID_NO=0 }; };
struct PlayerInfo { int level=15,mId=1; int GetLevel() { return level; } };
struct Board;
struct LawnApp {
    PlayerInfo profile;
    PlayerInfo* mPlayerInfo=&profile;
    bool adventure=true,first=true,saved=false;
    int answer=Dialog::ID_NO,prompts=0,boards=0,erases=0;
    GameMode mGameMode=GAMEMODE_ADVENTURE;
    bool mFirstTimeGameSelector=true;
    BoardResult mBoardResult=BOARDRESULT_NONE;
    GameScenes mGameScene=SCENE_MENU;
    Board* mBoard=nullptr;
    bool IsAdventureMode() { return adventure && mGameMode==GAMEMODE_ADVENTURE; }
    bool ChooseAdventureWhackFunMode();
    void NewGame();
    void PreNewGame(GameMode,bool);
    void MakeNewBoard();
    void ShowSeedChooserScreen() {}
    bool TryLoadGame() { return saved; }
    void EraseFile(const std::string&) { ++erases; }
    int LawnMessageBox(Dialogs,const char*,const char*,const char*,const char*,int mode) {
        assert(mode==Dialog::BUTTONS_YES_NO); ++prompts; return answer;
    }
};
std::string GetSavedGameName(GameMode,int) { return "test"; }
std::string GetLegacySavedGameName(GameMode,int) { return "legacy-test"; }
struct Zombie {
    bool mDead=false;
    ZombiePhase mZombiePhase=PHASE_RISING_FROM_GRAVE;
    int mPhaseCounter=0,updates=0;
    float mVelX=0;
    void UpdateAnimSpeed() { ++updates; }
};
struct Plant { SeedType mSeedType=SEED_PEASHOOTER; };
struct GridItem {
    bool mDead=false;
    GridItemType mGridItemType=GRIDITEM_GRAVESTONE;
    int mGridX=3,mGridY=1;
};
struct CutScene { void StartLevelIntro() {} };
struct Board {
    LawnApp* mApp;
    bool mAdventureWhackFunMode=false;
    int mLevel=15,mNumWaves=8,mCurrentWave=0;
    int mZombieCountDown=200,mZombieCountDownStart=200;
    int frame=0,gravesAdded=0,warnings=0,failAt=-1;
    CutScene cut;
    CutScene* mCutScene=&cut;
    GridItem graveA,graveB;
    std::vector<GridItem*> mGridItems{&graveA,&graveB};
    std::deque<Zombie> storage;
    std::vector<Zombie*> mZombies;
    std::vector<std::tuple<int,int,int>> releases;
    explicit Board(LawnApp* app):mApp(app) { graveB.mGridX=5; }
    bool IsAdventureWhackFunMode() const;
    void InitLevel() { mLevel=mApp->profile.level; }
    int GetGraveStonesCount() { return mGridItems.size(); }
    int GetNumWavesPerFlag() { return 8; }
    void NextWaveComing() { ++warnings; }
    void SpawnAdventureWaveGrave() { ++gravesAdded; }
    Plant* GetTopPlantAt(int,int,int) { return nullptr; }
    Zombie* SpawnZombieFromGrave(int x,int y,int) {
        if(static_cast<int>(releases.size())==failAt) return nullptr;
        releases.emplace_back(frame,x,y);
        storage.emplace_back(); mZombies.push_back(&storage.back()); return mZombies.back();
    }
};
void LawnApp::MakeNewBoard() { delete mBoard; mBoard=new Board(this); ++boards; }
namespace Cataclysm {
constexpr int ADVENTURE_SPAWN_MULTIPLIER=8;
bool HasZombieAbilities(const Board*) { return true; }
}
struct Challenge {
    LawnApp* mApp;
    Board* mBoard;
    int mChallengeStateCounter=1;
    void WhackAZombieSpawning();
    void WhackAZombieSpawningTick();
    void WhackAZombiePlaceGraves(int) {}
};
struct PortableSaveContext {
    bool mReading=false;
    uint8_t value=0;
    void SyncBool(bool& flag) { if(mReading) flag=value!=0; else value=flag; }
};
constexpr int BOARD_FIELD_ADVENTURE_WHACK_FUN_MODE=1;
struct BoardBaseFieldEntry { int id; void (*sync)(PortableSaveContext&,Board*); };
const BoardBaseFieldEntry field=
""" + entry + ";\n"
for text, marker in [
    (board, "bool Board::IsAdventureWhackFunMode() const"),
    (challenge, "void Challenge::WhackAZombieSpawning()"),
    (challenge, "void Challenge::WhackAZombieSpawningTick()"),
    (app, "bool LawnApp::ChooseAdventureWhackFunMode()"),
    (app, "void LawnApp::NewGame()"),
    (app, "void LawnApp::PreNewGame("),
]:
    harness += block(text, marker) + "\n"
harness += r"""
void run(Board& board,Challenge& c) {
    for(int i=1;i<=20000;++i) {
        board.frame=i;
        c.WhackAZombieSpawning();
        if(board.mCurrentWave==board.mNumWaves && board.mZombieCountDown==0) return;
    }
    assert(false);
}
int main() {
    for(bool first:{false,true}) for(bool saved:{false,true}) for(int answer:{0,1}) {
        LawnApp app; app.first=first;app.saved=saved;app.answer=answer;
        app.PreNewGame(GAMEMODE_ADVENTURE,true);
        assert(app.prompts==(saved?0:1) && app.boards==(saved?0:1));
        if(!saved) {
            assert(app.mBoard->mAdventureWhackFunMode==(answer==1));
            assert(app.mGameScene==SCENE_LEVEL_INTRO);
            // Restart is a new attempt and prompts again.
            app.answer=1-answer;
            app.PreNewGame(GAMEMODE_ADVENTURE,false);
            assert(app.prompts==2 && app.mBoard->mAdventureWhackFunMode==(answer==0));
        }
        delete app.mBoard;
    }
    for(bool adventure:{false,true}) for(int level:{1,14,15,16,50}) {
        LawnApp app;app.adventure=adventure;app.profile.level=level;app.answer=1;
        app.NewGame();
        const bool eligible=adventure && level==15;
        assert(app.prompts==(eligible?1:0) && app.mBoard->IsAdventureWhackFunMode()==eligible);
        app.mBoard->mAdventureWhackFunMode=true;
        assert(app.mBoard->IsAdventureWhackFunMode()==eligible);
        delete app.mBoard;
    }
    {
        LawnApp app;app.mPlayerInfo=nullptr;
        assert(!app.ChooseAdventureWhackFunMode() && app.prompts==0);
    }
    LawnApp normalApp,funApp;
    Board normal{&normalApp},fun{&funApp};fun.mAdventureWhackFunMode=true;
    Challenge normalC{&normalApp,&normal},funC{&funApp,&fun};
    run(normal,normalC);run(fun,funC);
    assert(fun.frame==(normal.frame+4)/5);
    assert(fun.releases.size()==normal.releases.size()*2);
    assert(fun.mCurrentWave==normal.mCurrentWave && fun.gravesAdded==normal.gravesAdded);
    assert(fun.warnings==normal.warnings);
    for(size_t i=0;i<normal.releases.size();++i) {
        const auto [tick,x,y]=normal.releases[i];
        for(size_t j=0;j<2;++j)
            assert(fun.releases[i*2+j]==std::make_tuple((tick+4)/5,x,y));
    }
    for(const Zombie& z:fun.storage) {
        assert(z.mPhaseCounter==50 && z.mVelX==0.5f);
        assert(z.updates>=1);
    }
    for(bool mode:{false,true}) {
        LawnApp app;Board b{&app};b.mAdventureWhackFunMode=mode;
        b.mCurrentWave=b.mNumWaves; b.mZombieCountDown=301;
        Challenge c{&app,&b};c.mChallengeStateCounter=1;
        c.WhackAZombieSpawning();
        assert(b.releases.size()==(mode?32:16) && b.mZombieCountDown==0);
        const auto count=b.releases.size();
        c.WhackAZombieSpawning();assert(b.releases.size()==count);
    }
    // The per-attempt flag and scheduler remainder resume without another prompt.
    for(bool mode:{false,true}) {
        LawnApp app;Board pending{&app};pending.mAdventureWhackFunMode=mode;
        pending.mCurrentWave=2;pending.mZombieCountDown=1000;
        Challenge c{&app,&pending};c.mChallengeStateCounter=17;
        for(int i=0;i<11;++i)c.WhackAZombieSpawning();
        PortableSaveContext out;field.sync(out,&pending);
        Board resumed{&app};
        assert(!resumed.mAdventureWhackFunMode); // Missing legacy TLV field remains normal.
        PortableSaveContext in;in.mReading=true;in.value=out.value;field.sync(in,&resumed);
        resumed.mCurrentWave=pending.mCurrentWave;
        resumed.mZombieCountDown=pending.mZombieCountDown;
        resumed.mZombieCountDownStart=pending.mZombieCountDownStart;
        Challenge resumeC{&app,&resumed};resumeC.mChallengeStateCounter=c.mChallengeStateCounter;
        pending.releases.clear();resumed.releases.clear();
        run(pending,c);run(resumed,resumeC);
        assert(pending.releases==resumed.releases && app.prompts==0);
    }
    LawnApp app;Board limited{&app};limited.mAdventureWhackFunMode=true;limited.failAt=1;
    limited.mZombieCountDown=1000;Challenge limitedC{&app,&limited};
    limitedC.WhackAZombieSpawning();assert(limited.releases.size()==1);
    Board empty{&app};empty.mAdventureWhackFunMode=true;empty.mGridItems.clear();
    empty.mZombieCountDown=1000;Challenge emptyC{&app,&empty};
    emptyC.WhackAZombieSpawning();assert(empty.releases.empty());
    std::cout<<"Passed: Yes/No prompt on fresh/restarted2-5 only, resume without prompt, exact fivefold scheduler and two releases per original grave including final groups, movement/waves/other modes unchanged, flag and counter save/resume, legacy normal default and allocation-failure guard.\n";
}
"""
with tempfile.TemporaryDirectory(prefix="whack-fun-mode-") as directory:
    executable = str(Path(directory) / "test")
    subprocess.run(["/usr/bin/c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
                   input=harness, text=True, check=True)
    subprocess.run([executable], check=True)
