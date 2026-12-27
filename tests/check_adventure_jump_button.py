from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
source = (root / "src/Lawn/Widget/GameSelector.cpp").read_text()
cheat = (root / "src/Lawn/Widget/CheatDialog.cpp").read_text()


def block(text, marker):
    start = text.index(marker)
    opening = text.index("{", start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    return text[start:end]


key = block(source, "void GameSelector::KeyChar(")
key = key[:key.index("\n\tif ((gIsPartnerBuild")] + "\n}"
button = block(source, "void GameSelector::ButtonDepress(")
button = button[:button.index("\n\tif (mSlideCounter")] + "\n}"
constructor = block(source, "GameSelector::GameSelector(")
assert 'MakeButton(GameSelector_AdventureJump, this, "Jump to Level")' in constructor
assert "mAdventureJumpButton->Resize(30, 180, 220, 46);" in constructor
assert "AddWidget(mAdventureJumpButton);" in constructor
assert "SyncAdventureJumpButton();" in block(source, "void GameSelector::Update()")
assert "SyncAdventureJumpButton();" in block(source, "void GameSelector::ClickedAdventure()")
assert "SyncAdventureJumpButton();" in block(source, "void GameSelector::SlideTo(")
assert "RemoveAllWidgets(true);" in block(source, "GameSelector::~GameSelector()")
assert "SetFocus(mLevelEditWidget.get());" in block(cheat, "void CheatDialog::AddedToManager(")

harness = r"""
#include <cassert>
#include <iostream>
enum SelectorAnimState { SELECTOR_OPEN,SELECTOR_NEW_USER,SELECTOR_SHOW_SIGN,SELECTOR_IDLE };
struct PlayerInfo {};
struct LawnApp {
    PlayerInfo profile;
    PlayerInfo* mPlayerInfo=&profile;
    int dialogs=0, opens=0;
    bool adventureJump=false;
    int GetDialogCount() { return dialogs; }
    void DoCheatDialog(bool jump) { ++opens; ++dialogs; adventureJump=jump; }
};
struct LawnStoneButton {
    bool visible=false, disabled=true;
    void SetVisible(bool value) { visible=value; }
    void SetDisabled(bool value) { disabled=value; }
};
struct GameSelector {
    static constexpr int GameSelector_AdventureJump=113;
    LawnApp* mApp;
    LawnStoneButton button;
    LawnStoneButton* mAdventureJumpButton=&button;
    bool mStartingGame=false,mLoading=false;
    int mSlideCounter=0,mX=0,mY=0;
    SelectorAnimState mSelectorState=SELECTOR_IDLE;
    bool CanOpenAdventureJump() const;
    void SyncAdventureJumpButton();
    void OpenAdventureJump();
    void KeyChar(char);
    void ButtonDepress(int);
};
"""
for marker in [
    "bool GameSelector::CanOpenAdventureJump()",
    "void GameSelector::SyncAdventureJumpButton()",
    "void GameSelector::OpenAdventureJump()",
]:
    harness += block(source, marker) + "\n"
harness += key + "\n" + button
harness += r"""
int main() {
    for(int route=0;route<3;++route) for(int gate=0;gate<10;++gate) {
        LawnApp app;
        GameSelector selector{&app};
        switch(gate) {
        case 1: selector.mStartingGame=true; break;
        case 2: selector.mLoading=true; break;
        case 3: selector.mSlideCounter=1; break;
        case 4: selector.mX=1; break;
        case 5: selector.mY=-1; break;
        case 6: app.mPlayerInfo=nullptr; break;
        case 7: app.dialogs=1; break;
        case 8: selector.mSelectorState=SELECTOR_OPEN; break;
        case 9: selector.mSelectorState=SELECTOR_NEW_USER; break;
        }
        selector.SyncAdventureJumpButton();
        assert(selector.button.visible==(gate==0));
        assert(selector.button.disabled==(gate!=0));
        if(route==0) selector.ButtonDepress(GameSelector::GameSelector_AdventureJump);
        else selector.KeyChar(route==1?'s':'S');
        assert(app.opens==(gate==0?1:0));
        if(gate==0) {
            assert(app.adventureJump);
            assert(selector.button.disabled && !selector.button.visible);
            selector.ButtonDepress(GameSelector::GameSelector_AdventureJump);
            selector.KeyChar('S');
            assert(app.opens==1);
            app.dialogs=0;
            selector.SyncAdventureJumpButton();
            assert(selector.button.visible && !selector.button.disabled);
        }
    }
    LawnApp app;
    GameSelector selector{&app};
    selector.KeyChar('p');
    selector.ButtonDepress(-1);
    assert(app.opens==0);
    selector.mSelectorState=SELECTOR_SHOW_SIGN;
    assert(!selector.CanOpenAdventureJump());
    std::cout<<"Passed: touch button and lower/uppercase S share the existing Adventure picker action; all idle/profile/dialog/transition gates, duplicate prevention and return from dialog work; picker text focus and widget lifecycle preserved.\n";
}
"""
with tempfile.TemporaryDirectory(prefix="adventure-jump-button-") as directory:
    executable = str(Path(directory) / "test")
    subprocess.run(["/usr/bin/c++", "-std=c++17", "-x", "c++", "-", "-o", executable],
                   input=harness, text=True, check=True)
    subprocess.run([executable], check=True)
