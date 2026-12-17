import argparse
from pathlib import Path
import subprocess
import tempfile


parser = argparse.ArgumentParser()
parser.add_argument("--compile-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
chooser = (root / "src/Lawn/Widget/SeedChooserScreen.cpp").read_text()
header = (root / "src/Lawn/Widget/SeedChooserScreen.h").read_text()
player = (root / "src/Lawn/System/PlayerInfo.cpp").read_text()


def block(text, marker):
    start = text.index(marker)
    opening = text.index("{", start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    return text[start:end]


button_start = chooser.index("\tmLoadSlotsButton = ")
button_end = chooser.index("\tmImitaterButton = ", button_start)
upgrade_check_start = chooser.index("\tif (!CheckSeedUpgrade(SEED_GATLINGPEA")
upgrade_checks = chooser[upgrade_check_start:chooser.index("\n\tCloseSeedChooser();", upgrade_check_start)]
harness = r"""
#include "GameConstants.h"
#include "Lawn/System/PlayerInfo.h"
#include "Lawn/System/DataSync.h"
#include <cassert>
#include <iostream>
#include <memory>
using namespace Sexy;
#define PVZP_ASSERT assert
#define DBG_ASSERT assert
int logs = 0;
void PvzpLogLn(const char*) { ++logs; }
static int gUserVersion = 12;
""" + "\n".join(block(player, marker) for marker in (
    "static inline void PottedPlantFromLE(", "static inline void PottedPlantToLE(",
    "PlayerInfo::PlayerInfo()", "void PlayerInfo::Reset()", "void PlayerInfo::SyncDetails(",
    "void PlayerInfo::SyncSeedLoadout(")) + r"""
struct Color {
    int r,g,b;
    Color(int r,int g,int b):r(r),g(g),b(b) {}
    bool operator==(const Color&) const = default;
};
struct Image {};
namespace Sexy { int FONT_BRIANNETOD12=1, SOUND_TAP=1; }
struct GameButton {
    bool mDisabled=false;
    int mX=464,mY=515,mWidth=0,mHeight=0,mTextOffsetY=0,font=0;
    Image *mButtonImage=nullptr,*mOverImage=nullptr,*mDownImage=nullptr;
    void* mParentWidget=nullptr;
    Color color{0,0,0};
    std::string label;
    GameButton(int=0) {}
    void SetDisabled(bool disabled) { mDisabled=disabled; }
    void SetLabel(const char* text) { label=text; }
    void SetFont(int f) { font=f; }
    void SetLabelColor(Color c) { color=c; }
    void SetLabelHiliteColor(Color) {}
    void Resize(int x,int y,int w,int h) { mX=x;mY=y;mWidth=w;mHeight=h; }
};
struct Dialog { static constexpr int BUTTONS_FOOTER=1; };
struct SeedPacket {
    SeedType mPacketType=SEED_NONE,mImitaterType=SEED_NONE;
    bool mRefreshing=false,mActive=true;
    int mRefreshCounter=0,mRefreshTime=0;
    void SetPacketType(SeedType t,SeedType i) { mPacketType=t;mImitaterType=i; }
};
struct SeedBank { int mNumPackets=4; SeedPacket mSeedPackets[SEEDBANK_MAX]; };
struct Cutscene { int closed=0; void EndSeedChooser() { ++closed; } };
struct Board {
    SeedBank bank; SeedBank* mSeedBank=&bank;
    Cutscene scene; Cutscene* mCutScene=&scene;
    int GetNumSeedsInBank() { return bank.mNumPackets; }
};
struct App {
    PlayerInfo* mPlayerInfo;
    GameMode mGameMode=GAMEMODE_ADVENTURE;
    SeedType locked=SEED_NONE;
    bool trial=false;
    int dialogs=0,writes=0;
    std::vector<uint8_t> disk;
    bool HasSeedType(SeedType seed) { return seed!=locked; }
    bool IsTrialStageLocked() { return trial; }
    void PlaySample(int) {}
    void DoDialog(Dialogs,bool,const char*,const char*,const char*,int) { ++dialogs; }
    void WriteCurrentUserConfig() {
        DataWriter writer; writer.OpenMemory(); DataSync sync(writer);
        mPlayerInfo->SyncDetails(sync);
        auto* bytes=static_cast<uint8_t*>(writer.GetDataPtr());
        disk.assign(bytes,bytes+writer.GetDataLen()); ++writes;
    }
};
struct Plant { static int GetRefreshTime(SeedType,SeedType) { return 100; } };
""" + block(header, "class ChosenSeed") + r""";
struct SeedChooserScreen {
""" + block(header, "\tenum\n") + r""";
    App* mApp; Board* mBoard;
    ChosenSeed mChosenSeeds[NUM_SEED_TYPES]{};
    int mSeedsInBank=0,mSeedsInFlight=0,mSeedChooserAge=100;
    bool startEnabled=false;
    bool upgradeChecksPassed=false;
    std::unique_ptr<GameButton> mLoadSlotsButton,mRandomButton=std::make_unique<GameButton>();
    std::unique_ptr<GameButton> mImitaterButton=std::make_unique<GameButton>();
    SeedChooserScreen(App* app,Board* board):mApp(app),mBoard(board) {
        for(int i=0;i<NUM_SEEDS_IN_CHOOSER;++i) {
            auto& seed=mChosenSeeds[i];
            seed.mSeedType=static_cast<SeedType>(i); seed.mImitaterType=SEED_NONE;
            seed.mSeedState=i==SEED_IMITATER?SEED_PACKET_HIDDEN:SEED_IN_CHOOSER;
        }
    }
    void GetSeedPositionInChooser(int i,int& x,int& y) { x=22+53*(i%8);y=123+70*(i/8); }
    void GetSeedPositionInBank(int i,int& x,int& y) { x=80+50*i;y=8; }
    void RemoveToolTip() {}
    void UpdateImitaterButton() { mImitaterButton->mDisabled=mChosenSeeds[SEED_IMITATER].mSeedState!=SEED_PACKET_HIDDEN; }
    void EnableStartButton(bool enabled) { startEnabled=enabled; }
    bool SeedNotAllowedToPick(SeedType);
    bool SeedNotAllowedDuringTrial(SeedType);
    void ClickedSeedInChooser(ChosenSeed&);
    void LandFlyingSeed(ChosenSeed&);
    SeedType FindSeedInBank(int);
    void LoadSeedSlots();
    void CloseSeedChooser();
    bool CheckSeedUpgrade(SeedType upgrade,SeedType base) {
        return mChosenSeeds[upgrade].mSeedState!=SEED_IN_BANK || mChosenSeeds[base].mSeedState==SEED_IN_BANK;
    }
    void CheckUpgradeWarnings() {
""" + upgrade_checks + r"""
        upgradeChecksPassed=true;
    }
    void Finish() { for(int i=0;i<NUM_SEEDS_IN_CHOOSER;++i) LandFlyingSeed(mChosenSeeds[i]); }
    void InitButton(Image* aBtnImage,Image* aOverImage,int aImageWidth,int aImageHeight) {
        Color aBtnColor(42,42,90);
""" + chooser[button_start:button_end] + r"""
    }
};
""" + "\n".join(block(chooser, marker) for marker in (
    "bool SeedChooserScreen::SeedNotAllowedToPick(", "bool SeedChooserScreen::SeedNotAllowedDuringTrial(",
    "void SeedChooserScreen::ClickedSeedInChooser(", "void SeedChooserScreen::LandFlyingSeed(",
    "SeedType SeedChooserScreen::FindSeedInBank(", "void SeedChooserScreen::LoadSeedSlots()",
    "void SeedChooserScreen::CloseSeedChooser()")) + r"""
void ReadProfile(PlayerInfo& profile,const std::vector<uint8_t>& bytes) {
    DataReader reader; reader.OpenMemory(bytes.data(),static_cast<uint32_t>(bytes.size()),false);
    DataSync sync(reader); profile.SyncDetails(sync);
}
int main() {
    PlayerInfo profile; profile.mCoins=54321; profile.mLevel=29;
    App app{&profile}; Board board;
    const std::vector<std::pair<SeedType,SeedType>> saved={
        {SEED_SUNFLOWER,SEED_NONE},{SEED_PEASHOOTER,SEED_NONE},
        {SEED_WALLNUT,SEED_NONE},{SEED_IMITATER,SEED_CACTUS}};
    Image normal,glow;
    {
        SeedChooserScreen upgrade(&app,&board);
        upgrade.ClickedSeedInChooser(upgrade.mChosenSeeds[SEED_TWINSUNFLOWER]);
        upgrade.Finish(); upgrade.CheckUpgradeWarnings();
        assert(!upgrade.upgradeChecksPassed);
        upgrade.ClickedSeedInChooser(upgrade.mChosenSeeds[SEED_SUNFLOWER]);
        upgrade.Finish(); upgrade.CheckUpgradeWarnings();
        assert(upgrade.upgradeChecksPassed);
    }
    {
        SeedChooserScreen empty(&app,&board); empty.InitButton(&normal,&glow,114,26);
        assert(empty.mLoadSlotsButton->mDisabled);
        empty.LoadSeedSlots(); assert(app.dialogs==1 && empty.mSeedsInBank==0);
    }
    profile.mLastSeedLoadout=saved;
    SeedChooserScreen chooser(&app,&board);
    chooser.InitButton(&normal,&glow,114,26);
    auto& button=*chooser.mLoadSlotsButton;
    assert(!button.mDisabled && button.label=="Load slots");
    assert(button.mButtonImage==&normal && button.mOverImage==&glow && button.font==Sexy::FONT_BRIANNETOD12);
    assert(button.color==Color(42,42,90) && button.mParentWidget==&chooser);
    assert(button.mX>=154+156 && button.mY>=545 && button.mY+button.mHeight<=545+42);
    assert(button.mX+button.mWidth<=464 && button.mY+button.mHeight<=chooser.mRandomButton->mY);
    chooser.mChosenSeeds[SEED_CHERRYBOMB].mSeedState=SEED_IN_BANK;
    chooser.mSeedsInBank=1;
    chooser.mChosenSeeds[SEED_SUNFLOWER].mRefreshing=true;
    chooser.mChosenSeeds[SEED_SUNFLOWER].mRefreshCounter=37;
    chooser.LoadSeedSlots();
    assert(board.scene.closed==0 && app.writes==0 && chooser.mSeedsInFlight==4 && chooser.startEnabled);
    chooser.Finish(); assert(chooser.mSeedsInFlight==0);
    for(int i=0;i<4;++i) assert(chooser.FindSeedInBank(i)==saved[i].first);
    assert(chooser.mChosenSeeds[SEED_CHERRYBOMB].mSeedState==SEED_IN_CHOOSER);
    assert(chooser.mChosenSeeds[SEED_IMITATER].mImitaterType==SEED_CACTUS);
    assert(chooser.mImitaterButton->mDisabled);
    profile.mLastSeedLoadout={{SEED_CHERRYBOMB,SEED_NONE}};
    chooser.CloseSeedChooser();
    assert(app.writes==1 && board.scene.closed==1 && profile.mLastSeedLoadout==saved);
    assert(board.bank.mSeedPackets[0].mRefreshCounter==37 && board.bank.mSeedPackets[0].mRefreshing);
    PlayerInfo reopened; ReadProfile(reopened,app.disk);
    assert(reopened.mLastSeedLoadout==saved && reopened.mCoins==54321 && reopened.mLevel==29);
    const auto full=app.disk;
    auto legacy=full; legacy.resize(legacy.size()-4-8*saved.size());
    ReadProfile(reopened,legacy);
    assert(reopened.mLastSeedLoadout.empty() && reopened.mCoins==54321 && reopened.mLevel==29);
    for(int corruption=0;corruption<5;++corruption) {
        auto bytes=full;
        if(corruption==0) bytes.pop_back();
        if(corruption==1) bytes[legacy.size()]=255;
        if(corruption==2) bytes[legacy.size()+4]=255;
        if(corruption==3) bytes[legacy.size()+12]=SEED_SUNFLOWER;
        if(corruption==4) bytes[legacy.size()+4+3*8+4]=SEED_GATLINGPEA;
        const int before=logs; ReadProfile(reopened,bytes);
        assert(logs==before+1 && reopened.mLastSeedLoadout.empty());
        assert(reopened.mCoins==54321 && reopened.mLevel==29);
    }
    for(int capacity:{2,6}) {
        Board other; other.bank.mNumPackets=capacity; SeedChooserScreen screen(&app,&other);
        const int before=app.dialogs; screen.LoadSeedSlots(); screen.Finish();
        assert(screen.mSeedsInBank==std::min(capacity,4));
        assert(screen.startEnabled==(capacity==2) && app.dialogs==before+(capacity==2));
        assert(screen.FindSeedInBank(0)==SEED_SUNFLOWER && screen.FindSeedInBank(1)==SEED_PEASHOOTER);
    }
    {
        Board other; SeedChooserScreen screen(&app,&other);
        auto& forced=screen.mChosenSeeds[SEED_WALLNUT];
        forced.mCrazyDavePicked=true; forced.mSeedState=SEED_IN_BANK; forced.mSeedIndexInBank=0;
        screen.mSeedsInBank=1;
        const int before=app.dialogs; screen.LoadSeedSlots(); screen.Finish();
        assert(forced.mCrazyDavePicked && screen.FindSeedInBank(0)==SEED_WALLNUT);
        assert(screen.FindSeedInBank(1)==SEED_SUNFLOWER && screen.FindSeedInBank(3)==SEED_IMITATER);
        assert(app.dialogs==before && screen.startEnabled);
    }
    for(int restriction=0;restriction<3;++restriction) {
        Board other; SeedChooserScreen screen(&app,&other);
        profile.mLastSeedLoadout={{SEED_SUNFLOWER,SEED_NONE},{SEED_PEASHOOTER,SEED_NONE},{SEED_IMITATER,SEED_SUNFLOWER}};
        app.locked=restriction==0?SEED_SUNFLOWER:SEED_NONE;
        app.mGameMode=restriction==1?GAMEMODE_CHALLENGE_LAST_STAND:GAMEMODE_ADVENTURE;
        app.trial=restriction==2;
        if(app.trial) profile.mLastSeedLoadout={{SEED_THREEPEATER,SEED_NONE},{SEED_IMITATER,SEED_THREEPEATER},{SEED_PEASHOOTER,SEED_NONE}};
        const int before=app.dialogs; screen.LoadSeedSlots(); screen.Finish();
        assert(screen.mSeedsInBank==1 && screen.FindSeedInBank(0)==SEED_PEASHOOTER);
        assert(!screen.startEnabled && app.dialogs==before+1 && other.scene.closed==0);
    }
    profile.Reset(); assert(profile.mLastSeedLoadout.empty());
    std::cout<<"Passed: matching Load slots button, replacement and ordered animated restore, Imitater, fixed picks, cooldowns, capacity/unlock/mode/trial restrictions, no automatic start, confirmed loadout capture, profile roundtrip, legacy profiles and corrupt-tail isolation.\n";
}
"""

with tempfile.TemporaryDirectory(prefix="seed-loadout-test-") as directory:
    executable = str(Path(directory) / "loadout-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++20", "-I", str(root / "src"),
         "-x", "c++", "-", str(root / "src/Lawn/System/DataSync.cpp"), "-o", executable],
        input=harness, text=True, check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
