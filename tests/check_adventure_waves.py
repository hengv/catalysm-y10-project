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
tuning = (root / "src/Lawn/Cataclysm.h").read_text()
save = (root / "src/Lawn/System/SaveGame.cpp").read_text()
zombie = (root / "src/Lawn/Zombie.cpp").read_text()
bungee_cap = next(line for line in tuning.splitlines() if "inline constexpr int MAX_BUNGEES_PER_WAVE =" in line)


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
#include <cstring>
#include <iostream>
#include <vector>
constexpr int NUM_LEVELS = 50;
constexpr int MAX_ZOMBIE_WAVES = 100, MAX_ZOMBIE_FOLLOWERS = 4, FLAG_RAISE_TIME = 100;
constexpr int ZOMBIE_COUNTDOWN_BEFORE_REPICK=100, ZOMBIE_COUNTDOWN_BEFORE_FLAG=500;
constexpr int ZOMBIE_COUNTDOWN=1000, ZOMBIE_COUNTDOWN_RANGE=100;
int Rand(int) { return 0; }
float RandRangeFloat(float low,float) { return low; }
#define PVZP_ASSERT(condition) assert(condition)
""" + wave_table + r"""
struct Zombie {
    ZombieType type = ZOMBIE_NORMAL;
    bool mDead = false;
    int animUpdates = 0;
    void UpdateAnimSpeed() { ++animUpdates; }
};
struct BungeeDropGrid {};
struct ZombiePicker {
    int mZombieCount=0, mZombiePoints=0;
    int mZombieTypeCount[NUM_ZOMBIE_TYPES]{}, mAllWavesZombieTypeCount[NUM_ZOMBIE_TYPES]{};
};
struct ZombieDefinition { int mFirstAllowedWave=1, mPickWeight=1000; };
const ZombieDefinition& GetZombieDefinition(ZombieType type) {
    static ZombieDefinition normal, bungee{10,1000};
    return type==ZOMBIE_BUNGEE?bungee:normal;
}
struct PvzpWeightedArray { int mItem, mWeight; };
int PvzpPickFromWeightedArray(PvzpWeightedArray* choices,int count) {
    assert(count>0);
    for(int i=0;i<count;++i) if(choices[i].mItem==ZOMBIE_BUNGEE) return ZOMBIE_BUNGEE;
    return choices[0].mItem;
}
int PvzpAnimateCurve(int,int,int,int start,int,int) { return start; }
struct Challenge {
    int waves = 0, graves = 0;
    void SpawnZombieWave() { ++waves; }
    void GraveDangerSpawnRandomGrave() { ++graves; }
};
struct LawnApp {
    GameMode mGameMode=GAMEMODE_ADVENTURE;
    bool adventure = true, first = true, whack = false, miniboss = false;
    bool bungee=false, minigame=false;
    int world = 1;
    bool IsAdventureMode() { return adventure; }
    bool IsFirstTimeAdventureMode() { return adventure && first; }
    bool IsWhackAZombieLevel() { return whack; }
    bool IsMiniBossLevel() { return miniboss; }
    bool IsBungeeBlitzLevel() { return bungee; }
    bool IsSurvivalEndless(GameMode) { return false; }
    bool IsSurvivalMode() { return false; }
    bool IsContinuousChallenge() { return false; }
    bool IsWallnutBowlingLevel() { return false; }
    bool IsLittleTroubleLevel() { return false; }
};
struct Board {
    LawnApp* mApp;
    int mLevel = 7, mNumWaves = 0, mSavedWavesPerFlag = 0;
    int mCurrentWave = 0, mTotalSpawnedWaves = 0;
    int mPendingZombieWave = -1, mPendingZombieIndex = 0, mPendingBobsledZombies = 0;
    int mRiseFromGraveCounter = 0, mFlagRaiseCounter = 0;
    int mZombieHealthToNextWave=0,mZombieHealthWaveStart=100;
    int mZombieCountDown=0,mZombieCountDownStart=0;
    int waveGraveCalls = 0, breachCalls = 0;
    int graveAmbushes = 0;
    Challenge challenge;
    Challenge* mChallenge = &challenge;
    std::vector<ZombieType> planned{ZOMBIE_NORMAL, ZOMBIE_TRAFFIC_CONE, ZOMBIE_PAIL};
    bool mZombieAllowed[NUM_ZOMBIE_TYPES]{};
    std::deque<Zombie> storage;
    std::vector<Zombie*> mZombies;
    ZombieType mZombiesInWave[MAX_ZOMBIE_WAVES][4]{};
    void PickZombieWaves();
    ZombieType PickZombieType(int,int,ZombiePicker*);
    int TestBungeeFlag(bool);
    void PutZombieInWave(ZombieType type,int,ZombiePicker* picker) {
        ++picker->mZombieCount; ++picker->mZombieTypeCount[type];
    }
    int GetSurvivalFlagsCompleted() { return 0; }
    int GetNumWavesPerFlag();
    bool IsFlagWave(int);
    void SpawnZombieWave();
    int TestProgressWidth();
    bool TestSpawningStopped();
    void TestNextCountdown();
    void TestGraveTimer();
    void SpawnZombiesFromGraves() { ++graveAmbushes; }
    bool TestAwardBlocked(bool);
    bool IsFinalSurvivalStage() { return false; }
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
bool HasZombieAbilities(const Board* board) { return board->mApp->adventure || board->mApp->minigame; }
int ZombieWaveCost(const Board&,ZombieType type,int,int) { return type==ZOMBIE_BUNGEE?3:1; }
""" + bungee_cap + r"""
}
""" + adventure_setup + "\n" + block(source, "int Board::GetNumWavesPerFlag()") + "\n"
harness += block(source, "bool Board::IsFlagWave(int theWaveNumber)")
harness += "\n" + block(source, "void Board::SpawnZombieWave()")
harness += "\n" + block(source, "ZombieType Board::PickZombieType(")
harness += "\n" + block(source, "void ZombiePickerInitForWave(")
harness += "\n" + block(save, "static int GetSavedWavesPerFlag(")
progress = block(source, "void Board::UpdateProgressMeter()")
progress = progress[progress.index("\t\tint aTotalWidth = 150;"):
                    progress.index("\n\t\tint aWaveLength")]
harness += "\nint Board::TestProgressWidth() { bool aHasFlags = true;\n"
harness += progress.replace("bool aHasFlags = ProgressMeterHasFlags();",
                           "aHasFlags = true;") + "\nreturn aTotalWidth;\n}\n"
spawning = block(source, "void Board::UpdateZombieSpawning()")
grave_timer = spawning[spawning.index("\n\tif (mApp->IsAdventureMode() && mLevel == 7"):
                       spawning.index("\n\tif (mHugeWaveCountDown > 0)")]
harness += "\nvoid Board::TestGraveTimer() {\n" + grave_timer + "\n}\n"
stop = block(spawning, "if (mCurrentWave == mNumWaves)")
harness += "\nbool Board::TestSpawningStopped() {\n"
harness += stop.replace("return;", "return true;") + "\nreturn false;\n}\n"
countdown = spawning[spawning.index("\t\tif (mCurrentWave == mNumWaves && mApp->IsSurvivalMode())"):
                     spawning.index("\n\t\tmZombieCountDownStart =")]
harness += "\nvoid Board::TestNextCountdown() {\n" + countdown + "\n}\n"
award = block(zombie, "bool Zombie::TrySpawnLevelAward()")
award = block(award, "else if (mApp->IsContinuousChallenge()")
harness += "\nbool Board::TestAwardBlocked(bool enemies) {\n"
harness += award.replace("else if", "if").replace("mBoard->", "").replace(
    "AreEnemyZombiesOnScreen()", "enemies").replace("return false;", "return true;")
harness += "\nreturn false;\n}\n"
harness += r"""
int Board::TestBungeeFlag(bool aIsFinalWave) {
    bool aIsFlagWave=true; int aWave=9; ZombiePicker aZombiePicker;
    for(int iteration=0;iteration<1;++iteration) {
""" + block(source, "if (mApp->IsBungeeBlitzLevel() && aIsFlagWave)") + r"""
    }
    return aZombiePicker.mZombieTypeCount[ZOMBIE_BUNGEE];
}
"""
harness += r"""
int main() {
    for(int world=0;world<=5;++world) for(bool minigame:{false,true}) {
        LawnApp app; app.adventure=world>0; app.world=world; app.minigame=minigame;
        Board lawn{&app}; lawn.mZombieAllowed[ZOMBIE_BUNGEE]=true;
        lawn.mZombieAllowed[ZOMBIE_NORMAL]=true;
        ZombiePicker picker;
        const bool capped=app.adventure || minigame;
        for(int wave:{0,8,9,10,19,29}) {
            ZombiePickerInitForWave(&picker);
            for(int i=0;i<30;++i) {
                const auto type=lawn.PickZombieType(1000,wave,&picker);
                const bool wantBungee=wave>=9 && (!capped || i<3);
                assert(type==(wantBungee?ZOMBIE_BUNGEE:ZOMBIE_NORMAL));
                lawn.PutZombieInWave(type,wave,&picker);
            }
            assert(picker.mZombieTypeCount[ZOMBIE_BUNGEE]==(wave<9?0:capped?3:30));
            if(wave>=9 && capped) {
                ZombiePickerInitForWave(&picker);
                picker.mZombieTypeCount[ZOMBIE_BUNGEE]=1;
                for(int i=0;i<5;++i) {
                    const auto type=lawn.PickZombieType(1000,wave,&picker);
                    assert(type==(i<2?ZOMBIE_BUNGEE:ZOMBIE_NORMAL));
                    lawn.PutZombieInWave(type,wave,&picker);
                }
                assert(picker.mZombieTypeCount[ZOMBIE_BUNGEE]==3);
                picker.mZombieTypeCount[ZOMBIE_BUNGEE]=7;
                assert(lawn.PickZombieType(1000,wave,&picker)==ZOMBIE_NORMAL);
            }
        }
        ZombiePickerInitForWave(&picker);
        assert(lawn.PickZombieType(2,19,&picker)==ZOMBIE_NORMAL);
        app.bungee=true;
        for(bool final:{false,true}) assert(lawn.TestBungeeFlag(final)==(capped?3:5));
    }
    for (bool first : {false, true}) {
        LawnApp app;
        app.first = first;
        Board board{&app};
        board.PickZombieWaves();
        assert(board.mNumWaves == 16);
        int flags = 0;
        for (int wave = 0; wave < board.mNumWaves; ++wave) {
            flags += board.IsFlagWave(wave);
            assert(board.IsFlagWave(wave) == (wave == 9));
        }
        assert(flags == 1 && board.GetNumWavesPerFlag() == 10);
        assert(board.TestProgressWidth() == 138);
        for (int current=0;current<=16;++current) {
            board.mCurrentWave=current;
            assert(board.TestSpawningStopped() == (current==16));
            assert(board.TestAwardBlocked(false) == (current<16));
            assert(board.TestAwardBlocked(true));
            board.TestNextCountdown();
            assert(board.mZombieCountDown ==
                   (current==9 ? ZOMBIE_COUNTDOWN_BEFORE_FLAG : ZOMBIE_COUNTDOWN));
        }
        // Loading reconstructs the cadence from the saved level and wave count.
        Board resumed{&app, board.mLevel, board.mNumWaves, 0};
        resumed.mZombiesInWave[9][0] = ZOMBIE_FLAG;
        // Fresh saves reconstruct the ten-wave cadence without changing the plan.
        resumed.mSavedWavesPerFlag = GetSavedWavesPerFlag(resumed);
        assert(resumed.GetNumWavesPerFlag() == 10 && resumed.IsFlagWave(9));
        assert(!resumed.IsFlagWave(15));
        Board oldEighteen{&app,7,18,0};
        oldEighteen.mZombiesInWave[9][0] = ZOMBIE_FLAG;
        oldEighteen.mSavedWavesPerFlag = GetSavedWavesPerFlag(oldEighteen);
        assert(oldEighteen.mNumWaves==18 && oldEighteen.GetNumWavesPerFlag()==10);
        assert(oldEighteen.IsFlagWave(9) && !oldEighteen.IsFlagWave(17));
        oldEighteen.mCurrentWave=16;
        assert(!oldEighteen.TestSpawningStopped() && oldEighteen.TestAwardBlocked(false));
        oldEighteen.mCurrentWave=18;
        assert(oldEighteen.TestSpawningStopped() && !oldEighteen.TestAwardBlocked(false));
        Board oldFour{&app,7,4,0};
        oldFour.mZombiesInWave[3][0] = ZOMBIE_FLAG;
        oldFour.mSavedWavesPerFlag = GetSavedWavesPerFlag(oldFour);
        assert(oldFour.GetNumWavesPerFlag() == 4 && oldFour.IsFlagWave(3));
        Board oldEight{&app,7,8,0};
        oldEight.mZombiesInWave[7][0] = ZOMBIE_FLAG;
        oldEight.mSavedWavesPerFlag = GetSavedWavesPerFlag(oldEight);
        assert(oldEight.GetNumWavesPerFlag() == 8 && oldEight.IsFlagWave(7));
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
    for(bool adventure:{false,true}) for(bool first:{false,true})
        for(int level:{7,8,17}) for(int count:{4,8,16,18,20})
            for(int timer:{1,50,200}) {
        LawnApp app; app.adventure=adventure; app.first=first;
        Board pending{&app,level,count};
        pending.mCurrentWave=count;
        pending.mRiseFromGraveCounter=timer;
        const bool suppressed=adventure && level==7;
        for(int tick=0;tick<timer;++tick) pending.TestGraveTimer();
        assert(pending.graveAmbushes==(suppressed?0:1));
        assert(pending.mRiseFromGraveCounter==0);
        // Non-final timers and existing scheduled zombies/grave sources are untouched.
        pending.mCurrentWave=count-1;
        pending.mRiseFromGraveCounter=1;
        pending.TestGraveTimer();
        assert(pending.graveAmbushes==(suppressed?1:2));
        pending.mCurrentWave=count-1;
        pending.mRiseFromGraveCounter=50;
        pending.SpawnZombieWave();
        assert(pending.mRiseFromGraveCounter==(suppressed?0:
               (pending.IsFlagWave(count-1) && app.world>=2?240:200)));
        assert(pending.mZombies.size()==pending.planned.size());
        assert(pending.breachCalls==1 && pending.waveGraveCalls==1);
    }

    for (int world = 0; world <= 5; ++world) {
        for (bool first : {false, true}) {
            LawnApp app;
            app.world = world;
            app.adventure = world > 0;
            app.first = first;
            Board waves{&app, world <= 1 ? 7 : world * 10 - 3, world == 1 ? 16 : 20};
            for (int wave = 0; wave < waves.mNumWaves; ++wave) {
                const int before = waves.mZombies.size();
                const bool flag = waves.IsFlagWave(wave);
                const int beforeGraves = waves.challenge.graves;
                const int beforeFlag = waves.mFlagRaiseCounter;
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
                else assert(waves.mFlagRaiseCounter == beforeFlag);
                if (flag && world >= 2) assert(waves.mRiseFromGraveCounter == 240);
                if (world==1 && wave==waves.mNumWaves-1)
                    assert(waves.mRiseFromGraveCounter==0);
                for (int i=0;i<static_cast<int>(waves.mZombies.size());++i)
                    assert(waves.mZombies[i]->animUpdates ==
                           (world > 0 && wave >= waves.GetNumWavesPerFlag()-1 &&
                            i < waves.GetNumWavesPerFlag()*static_cast<int>(waves.planned.size()) ? 1 : 0));
            }
        }
    }
    std::cout << "Passed: at most three scheduled Bungees per Adventure/minigame wave, "
                 "including flag and fixed Bungee Blitz groups; prior intro spawns count, "
                 "caps reset per wave, other types fill remaining picks, and vanilla rules remain unchanged. "
                 "Adventure 1-7 has sixteen waves with its sole flag on wave ten, "
                 "six regular waves afterward and a correctly sized progress meter on "
                 "first play, replay and resume; other level counts and legacy "
                 "saved cadences are unchanged. Scheduled wave spawning, breach "
                 "dispatch, flag and grave hooks remain intact; 1-7 final grave timers "
                 "are neither scheduled nor dispatched from saved pending timers, "
                 "without changing non-final timers or other levels/modes.\n";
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
