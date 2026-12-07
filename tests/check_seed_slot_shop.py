import argparse
from pathlib import Path
import subprocess
import tempfile


parser = argparse.ArgumentParser()
parser.add_argument("--compile-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
player = (root / "src/Lawn/System/PlayerInfo.cpp").read_text()
header = (root / "src/Lawn/System/PlayerInfo.h").read_text()
board = (root / "src/Lawn/Board.cpp").read_text()
store = (root / "src/Lawn/Widget/StoreScreen.cpp").read_text()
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


assert "SyncAdventureSeedSlotUpgrades();" in block(player, "void PlayerInfo::LoadDetails()")
harness = r"""
#include "ConstEnums.h"
#include <algorithm>
#include <cassert>
#include <charconv>
#include <cstdint>
#include <iostream>
#include <string>
#include <string_view>
#include <tuple>
constexpr int PURCHASE_COUNT_OFFSET = 1000, FINAL_LEVEL = 50;
constexpr int ADVENTURE_AREAS = 5, LEVELS_PER_AREA = 10;
class PlayerInfo {
public:
    int mLevel = 1, mCoins = 12345, mDidntPurchasePacketUpgrade = 2;
    uint32_t mPurchases[80]{};
    void SyncAdventureSeedSlotUpgrades(bool theReset = false);
""" + block(header, "static constexpr uint32_t AdventureSeedSlotUpgrades(") + "\n"
harness += block(header, "inline void         SetLevel(") + r"""
};
""" + block(player, "void PlayerInfo::SyncAdventureSeedSlotUpgrades(") + r"""
struct ZenGarden { bool IsZenGardenFull(bool) { return false; } };
struct App {
    PlayerInfo* mPlayerInfo;
    GameMode mGameMode = GAMEMODE_ADVENTURE;
    ZenGarden garden;
    ZenGarden* mZenGarden = &garden;
    int writes = 0, errors = 0, seedsAvailable = 48;
    bool special = false;
    bool IsAdventureMode() { return mGameMode == GAMEMODE_ADVENTURE; }
    bool IsScaryPotterLevel() { return special; }
    bool IsWhackAZombieLevel() { return false; }
    bool IsChallengeWithoutSeedBank() { return false; }
    bool IsSlotMachineLevel() { return false; }
    int GetSeedsAvailable() { return seedsAvailable; }
    int GetNowTime() { return 0; }
    void WriteCurrentUserConfig() { ++writes; }
    void DoDialog(Dialogs, bool, const char*, const char*, const char*, int) { ++errors; }
};
struct Dialog { static constexpr int BUTTONS_FOOTER = 1; };
int GetCurrentDaysSince2000(int) { return 0; }
void unreachable() { assert(false); }
struct StoreScreen {
    App* mApp;
    bool IsPottedPlant(StoreItem) { return false; }
    bool IsItemSoldOut(StoreItem);
};
struct Board {
    App* mApp;
    int mLevel = 1;
    bool conveyor = false;
    bool HasConveyorBeltSeedBank() { return conveyor; }
    int GetNumSeedsInBank();
};
struct EditWidget { std::string mString; };
struct CheatDialog {
    App* mApp;
    EditWidget* mLevelEditWidget;
    bool ApplyAdventureJump();
};
"""
harness += "\n".join((
    block(store, "bool StoreScreen::IsItemSoldOut("),
    block(board, "int Board::GetNumSeedsInBank()"),
    block(cheat, "bool CheatDialog::ApplyAdventureJump()"),
))
harness += r"""
int main() {
    PlayerInfo profile;
    App app{&profile};
    StoreScreen shop{&app};
    Board lawn{&app};
    EditWidget input;
    CheatDialog jump{&app, &input};
    for (const auto& [text, level, slots] : {
        std::tuple{"2-2", 12, 6}, {"2-3", 13, 7}, {"2-7", 17, 7},
        {"2-8", 18, 8}, {"3-5", 25, 8}, {"2-3", 13, 7}, {"1-1", 1, 6}
    }) {
        profile.mPurchases[STORE_ITEM_PACKET_UPGRADE] = 4;
        input.mString = text;
        assert(jump.ApplyAdventureJump());
        lawn.mLevel = level;
        assert(profile.mLevel == level);
        assert(profile.mPurchases[STORE_ITEM_PACKET_UPGRADE] == slots - 6);
        assert(lawn.GetNumSeedsInBank() == slots);
        assert(!shop.IsItemSoldOut(STORE_ITEM_PACKET_UPGRADE));
        assert(profile.mCoins == 12345);
    }
    // The actual shop sold-out predicate and bank getter must accept paid 9/10 slots.
    profile.SetLevel(25); lawn.mLevel = 25;
    assert(profile.mPurchases[STORE_ITEM_PACKET_UPGRADE] == 2);
    assert(profile.mDidntPurchasePacketUpgrade == 0);
    for (uint32_t upgrades : {3U, 4U}) {
        profile.mPurchases[STORE_ITEM_PACKET_UPGRADE] = upgrades;
        assert(lawn.GetNumSeedsInBank() == 6 + upgrades);
        assert(shop.IsItemSoldOut(STORE_ITEM_PACKET_UPGRADE) == (upgrades == 4));
        profile.SetLevel(26);
        profile.SyncAdventureSeedSlotUpgrades();
        assert(profile.mPurchases[STORE_ITEM_PACKET_UPGRADE] == upgrades);
    }
    // Repair a pre-patch profile through the same synchronization used on load.
    profile.mPurchases[STORE_ITEM_PACKET_UPGRADE] = 0;
    profile.SyncAdventureSeedSlotUpgrades();
    assert(profile.mPurchases[STORE_ITEM_PACKET_UPGRADE] == 2);
    profile.SetLevel(12);
    profile.SyncAdventureSeedSlotUpgrades(true);
    assert(profile.mPurchases[STORE_ITEM_PACKET_UPGRADE] == 0);
    profile.SetLevel(13);
    assert(profile.mPurchases[STORE_ITEM_PACKET_UPGRADE] == 1);
    profile.SetLevel(17);
    assert(profile.mPurchases[STORE_ITEM_PACKET_UPGRADE] == 1);
    profile.SetLevel(18);
    assert(profile.mPurchases[STORE_ITEM_PACKET_UPGRADE] == 2);
    lawn.mLevel = 18;
    lawn.conveyor = true;
    assert(lawn.GetNumSeedsInBank() == 10);
    lawn.conveyor = false;
    app.special = true;
    assert(lawn.GetNumSeedsInBank() == 1);
    app.special = false; app.seedsAvailable = 4;
    assert(lawn.GetNumSeedsInBank() == 4);
    app.seedsAvailable = 48; app.mGameMode = GAMEMODE_SURVIVAL_NORMAL_STAGE_1;
    profile.mPurchases[STORE_ITEM_PACKET_UPGRADE] = 3;
    assert(lawn.GetNumSeedsInBank() == 9);
    const int writes = app.writes;
    input.mString = "6-1";
    assert(!jump.ApplyAdventureJump());
    assert(app.errors == 1 && app.writes == writes);
    assert(profile.mPurchases[STORE_ITEM_PACKET_UPGRADE] == 3);
    std::cout << "Passed: free slots count as purchases, 3-5 offers the 9th slot, "
                 "paid upgrades survive progression/loading, jumps reset both "
                 "slots and purchase records, special banks remain unchanged.\n";
}
"""
with tempfile.TemporaryDirectory(prefix="seed-slot-shop-test-") as directory:
    executable = str(Path(directory) / "seed-slot-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness, text=True, check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
