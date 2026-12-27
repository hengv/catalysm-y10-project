from pathlib import Path
import subprocess
import tempfile


root = Path(__file__).resolve().parents[1]
board = (root / "src/Lawn/Board.cpp").read_text()
zombie = (root / "src/Lawn/Zombie.cpp").read_text()
tuning = (root / "src/Lawn/Cataclysm.cpp").read_text()
save = (root / "src/Lawn/System/SaveGame.cpp").read_text()


def block(text, marker):
    start = text.index(marker)
    opening = text.index("{", start)
    depth, end = 1, opening + 1
    while depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    return text[start:end]


spawning = block(board, "void Board::UpdateZombieSpawning()")
timers = spawning[spawning.index("\tUpdateRoofAmbush();"):spawning.index("\n\tif (mHugeWaveCountDown")]
flag = block(block(board, "void Board::SpawnZombieWave()"), "if (IsFlagWave(mCurrentWave))")
release = block(block(zombie, "void Zombie::BungeeLanding()"), "if (aZombie)  // carrying")
update = block(zombie, "void Zombie::Update()")
guard = update[update.index("\tPVZP_ASSERT"):update.index("\n\tif ((mCataclysmDoorProtectorID")]

harness = r"""
#include "Lawn/Cataclysm.h"
#include <algorithm>
#include <cassert>
#include <iostream>
#include <memory>
#include <optional>
#include <vector>
#define PVZP_ASSERT assert
constexpr int MAX_GRID_SIZE_X = 9, MAX_ZOMBIE_WAVES = 100, FLAG_RAISE_TIME = 100, WIDE_BOARD_WIDTH = 800;
struct Rect {
    int mX;
    Rect(int x,int,int,int) : mX(x) {}
};
bool TestBit(unsigned flags, int bit) { return flags & (1U << bit); }
struct Reanimation { float mAnimTime = 0; };
struct BungeeDropGrid {
    struct Cell { int mX, mY, mWeight; } mGridArray[25];
    int mGridArrayCount = 0;
};
auto* PvzpPickFromWeightedGridArray(BungeeDropGrid::Cell* cells, int count) {
    assert(count > 0);
    return std::max_element(cells,cells+count,[](auto a,auto b){return a.mWeight<b.mWeight;});
}
namespace Sexy {
int nextRoll = 0;
int Rand(int count) { assert(count == NUM_ZOMBIE_TYPES-1); return nextRoll++ % count; }
}
struct LawnApp {
    GameMode mGameMode = GAMEMODE_ADVENTURE;
    Reanimation body;
    Reanimation* ReanimationGet(int) { return &body; }
    bool IsAdventureMode() { return mGameMode == GAMEMODE_ADVENTURE; }
};
struct Challenge { void GraveDangerSpawnRandomGrave() { assert(false); } };
struct Board;
struct Zombie {
    Board* mBoard;
    LawnApp app; LawnApp* mApp = &app;
    ZombieType mZombieType = ZOMBIE_NORMAL;
    ZombiePhase mZombiePhase = PHASE_ZOMBIE_NORMAL;
    ZombieHeight mZombieHeight = HEIGHT_ZOMBIE_NORMAL;
    ZombieID mRelatedZombieID = ZOMBIEID_NULL, mFollowerZombieID[3]{};
    int mRow = 0, mTargetCol = -1, mRenderOrder = 0, mX = 880, mY = 0, age = 0;
    float mPosX = 880, mPosY = 0;
    float mAltitude = 0;
    int mFlyingHealth = 0, mBodyReanimID = 0, walkAnims = 0;
    Rect mZombieAttackRect{0,0,0,0}, mZombieRect{0,0,0,0};
    bool mInPool = false, mDead = false, hasVariant = false, mHasHead = true, mMindControlled = false, mIsEating = false;
    bool mCataclysmDolphinEnteredPool = false;
    bool IsDeadOrDying() { return mDead; }
    bool UpdateCataclysmJackCountdown() { return false; }
    void SetRow(int row) { mRow = row; }
    float GetPosYBasedOnRow(int row) { return 100+80*row; }
    void PlayZombieReanim(const char* name, ReanimLoopType, int, float) {
        assert(mZombieType != ZOMBIE_ZAMBONI || std::string(name) != "anim_idle");
    }
    void StartWalkAnim(int) { ++walkAnims; }
    bool IsFlying();
    bool EffectedByDamage(unsigned int);
    int CataclysmDamageReductionPercent() { return 0; }
    int GetBobsledPosition() { return 0; }
    Rect GetZombieRect() { return Rect(static_cast<int>(mPosX),0,42,115); }
    void DieNoLoot() { mDead = true; }
    void BungeeDropZombie(Zombie*,int,int);
    void Release();
    void Tick();
};
struct Board {
    LawnApp app; LawnApp* mApp = &app;
    Challenge challenge; Challenge* mChallenge = &challenge;
    bool roof = true, flag = true, water = false;
    int mLevel = 41, mCurrentWave = 10, mNumWaves = 20, mRiseFromGraveCounter = 0, mFlagRaiseCounter = 0;
    int mIceTrapCounter = 0, mRoofAmbushCounter = 0, mRoofAmbushDropsRemaining = 0;
    int mPendingZombieWave = -1;
    unsigned capacity = 1000;
    std::vector<ZombieType> mRoofAmbushPayloads;
    std::vector<std::unique_ptr<Zombie>> zombies;
    std::vector<Zombie*> mZombies;
    struct GridItem { bool mDead = false; GridItemType mGridItemType = GRIDITEM_GRAVESTONE; };
    std::vector<GridItem*> mGridItems;
    int deliveries = 0, graveEvents = 0;
    bool StageHasRoof() { return roof; }
    bool IsPoolSquare(int,int) { return water; }
    int GridToPixelX(int col,int) { return 40+80*col; }
    int GetGraveStonesCount() { return 0; }
    bool IsFlagWave(int) { return flag; }
    bool HasRoomForZombies(unsigned count) { return zombies.size()+count <= capacity; }
    ZombieID ZombieGetID(Zombie* z) {
        for (size_t i=0;i<zombies.size();++i) if(zombies[i].get()==z) return static_cast<ZombieID>(i+1);
        assert(false); return ZOMBIEID_NULL;
    }
    Zombie* ZombieTryToGet(ZombieID id) {
        auto i=static_cast<unsigned>(id); return i && i<=zombies.size()?zombies[i-1].get():nullptr;
    }
    Zombie* AddZombieInRow(ZombieType type,int row,int,std::optional<bool> variant,int col) {
        unsigned count=type==ZOMBIE_BOBSLED?4:1;
        if(!HasRoomForZombies(count)) return nullptr;
        auto z=std::make_unique<Zombie>(); auto* leader=z.get();
        z->mBoard=this; z->mZombieType=type; z->mRow=row; z->mTargetCol=col;
        z->mPosY=z->GetPosYBasedOnRow(row); z->hasVariant=variant.value_or(true);
        if(type==ZOMBIE_BALLOON) {
            z->mZombiePhase=PHASE_BALLOON_FLYING;
            z->mAltitude=25; z->mFlyingHealth=100;
        }
        zombies.push_back(std::move(z));
        mZombies.push_back(leader);
        for(unsigned i=1;i<count;++i) {
            auto follower=std::make_unique<Zombie>();
            follower->mBoard=this; follower->mZombieType=type; follower->mRow=row;
            follower->mPosX=leader->mPosX+50*i;
            follower->mRelatedZombieID=ZombieGetID(leader);
            zombies.push_back(std::move(follower));
            mZombies.push_back(zombies.back().get());
            leader->mFollowerZombieID[i-1]=ZombieGetID(zombies.back().get());
        }
        ++deliveries;
        return leader;
    }
    ZombieType PickGraveRisingZombieType() { return ZOMBIE_NORMAL; }
    int PickRowForNewZombie(ZombieType) { return 0; }
    Zombie* AddZombie(ZombieType type,int wave) { return AddZombieInRow(type,0,wave,std::nullopt,-1); }
    struct Definition { int mZombieValue = 1; };
    Definition GetZombieDefinition(ZombieType) { return {}; }
    void SetupBungeeDrop(BungeeDropGrid*);
    bool BungeeDropZombie(BungeeDropGrid*,ZombieType,int=-1);
    void SpawnZombiesFromSky();
    void UpdateRoofAmbush();
    bool AreEnemyZombiesOnScreen();
    void SpawnZombiesFromGraves() { ++graveEvents; if(roof) SpawnZombiesFromSky(); }
    void Schedule();
    void Tick();
};
namespace Cataclysm {
const World& ForBoard(const Board* board) {
    static const World roof{5}, day{1}; return board->roof?roof:day;
}
""" + block(tuning, "bool HasZombieAbilities(") + \
block(tuning, "ZombieType RollRoofAmbushZombie()") + "\n}\n"
harness += "\n".join(block(board, marker) for marker in (
    "void Board::SetupBungeeDrop(", "bool Board::BungeeDropZombie(",
    "void Board::SpawnZombiesFromSky()", "void Board::UpdateRoofAmbush()",
    "bool Board::AreEnemyZombiesOnScreen()",
))
harness += block(zombie, "void Zombie::BungeeDropZombie(")
harness += block(zombie, "bool Zombie::IsFlying()")
harness += block(zombie, "bool Zombie::EffectedByDamage(")
harness += "\nvoid Zombie::Release() { auto* aZombie=mBoard->ZombieTryToGet(mRelatedZombieID);\n" + release + "\n}\n"
harness += "\nvoid Zombie::Tick() {\n" + guard + "\n++age;\n}\n"
harness += "\nvoid Board::Schedule() {\n" + flag + "\n}\n"
harness += "\nvoid Board::Tick() {\n" + timers + "\n}\n"
harness += r"""
struct PortableSaveContext {
    bool mReading = false, mFailed = false;
    std::vector<int> data;
    size_t pos = 0;
    void SyncInt32(int32_t& v) { if(mReading) { assert(pos<data.size()); v=data[pos++]; } else data.push_back(v); }
    void SyncUInt32(uint32_t& v) { int32_t n=static_cast<int32_t>(v); SyncInt32(n); v=static_cast<uint32_t>(n); }
};
void SyncEnum32(PortableSaveContext& c,ZombieType& type) {
    int32_t n=type; c.SyncInt32(n); type=static_cast<ZombieType>(n);
}
constexpr int BOARD_FIELD_ROOF_AMBUSH=1;
struct Entry { int id; void (*sync)(PortableSaveContext&,Board*); };
const Entry saved =
""" + block(save, "{ BOARD_FIELD_ROOF_AMBUSH,") + r""";
void RoundTrip(Board& board) {
    PortableSaveContext writer; saved.sync(writer,&board); assert(!writer.mFailed);
    board.mRoofAmbushCounter=0; board.mRoofAmbushDropsRemaining=0; board.mRoofAmbushPayloads.clear();
    PortableSaveContext reader{true,false,writer.data}; saved.sync(reader,&board);
    assert(!reader.mFailed);
}
int main() {
    for (int level : {41,42,43,45,46,50}) {
        Board b; b.mLevel=level; b.Schedule();
        for(int tick=1;tick<=840;++tick) {
            b.Tick();
            int count=(level<=42?12:18);
            assert(b.deliveries == (tick<240?0:tick<540?count*2:tick<840?count*4:count*6));
            if(tick==400 || tick==700) RoundTrip(b);
        }
        for(int tick=0;tick<600;++tick) b.Tick();
        assert(b.mRoofAmbushCounter==0 && b.mRoofAmbushDropsRemaining==0 && b.graveEvents==1);
        b.Schedule(); for(int tick=0;tick<840;++tick) b.Tick();
        assert(b.deliveries==(level<=42?144:216));
    }
    Board nonflag; nonflag.flag=false; nonflag.Schedule();
    for(int tick=0;tick<600;++tick) nonflag.Tick();
    assert(nonflag.deliveries==0);
    Board ending; ending.Schedule(); assert(ending.AreEnemyZombiesOnScreen());
    for(int tick=0;tick<240;++tick) ending.Tick();
    for(auto& z:ending.zombies) z->mDead=true;
    assert(ending.AreEnemyZombiesOnScreen());
    for(int tick=0;tick<300;++tick) ending.Tick();
    for(auto& z:ending.zombies) z->mDead=true;
    assert(ending.AreEnemyZombiesOnScreen());
    for(int tick=0;tick<300;++tick) ending.Tick();
    for(auto& z:ending.zombies) z->mDead=true;
    assert(!ending.AreEnemyZombiesOnScreen());
    Sexy::nextRoll=0;
    Board full; full.capacity=2; full.SpawnZombiesFromSky();
    assert(full.mRoofAmbushPayloads.size()==11 && full.mRoofAmbushDropsRemaining==3);
    const auto pending=full.mRoofAmbushPayloads; int rolls=Sexy::nextRoll;
    full.Tick(); assert(full.mRoofAmbushPayloads==pending && Sexy::nextRoll==rolls);
    RoundTrip(full); full.capacity=1000; full.Tick();
    assert(full.deliveries==24 && full.mRoofAmbushCounter==300);
    for(int tick=0;tick<300;++tick) full.Tick();
    assert(full.deliveries==48);
    for(int tick=0;tick<300;++tick) full.Tick();
    assert(full.deliveries==72 && full.mRoofAmbushDropsRemaining==0);
    Board large; large.mLevel=43; large.capacity=0; large.SpawnZombiesFromSky();
    assert(large.mRoofAmbushPayloads.size()==18);
    RoundTrip(large); large.capacity=1000; large.Tick();
    assert(large.deliveries==36 && large.mRoofAmbushDropsRemaining==2);
    Board ice; ice.mIceTrapCounter=10; ice.SpawnZombiesFromSky(); ice.Tick();
    assert(ice.deliveries==0 && ice.mRoofAmbushDropsRemaining==3);
    ice.mIceTrapCounter=0; ice.Tick(); assert(ice.deliveries==24);
    Board vanilla; vanilla.app.mGameMode=GAMEMODE_SURVIVAL_NORMAL_STAGE_1;
    vanilla.SpawnZombiesFromSky();
    assert(vanilla.deliveries==4 && vanilla.mRoofAmbushDropsRemaining==0);
    Board minigame; minigame.app.mGameMode=GAMEMODE_CHALLENGE_BUNGEE_BLITZ;
    minigame.mLevel=0; minigame.SpawnZombiesFromSky(); assert(minigame.deliveries==36);
    for(int t=0;t<300;++t) minigame.Tick(); assert(minigame.deliveries==72);
    for(int t=0;t<300;++t) minigame.Tick(); assert(minigame.deliveries==108);
    for(int type=ZOMBIE_NORMAL;type<NUM_ZOMBIE_TYPES;++type) {
        if(type==ZOMBIE_BOSS) continue;
        Board b; BungeeDropGrid grid; b.SetupBungeeDrop(&grid);
        assert(b.BungeeDropZombie(&grid,static_cast<ZombieType>(type)));
        auto* carrier=b.zombies[0].get(); auto* passenger=b.zombies[1].get();
        assert(!carrier->hasVariant);
        assert(passenger->hasVariant==(type!=ZOMBIE_JACK_IN_THE_BOX && type!=ZOMBIE_DANCER));
        assert(passenger->mRow==carrier->mRow && passenger->mTargetCol==carrier->mTargetCol);
        for(size_t i=1;i<b.zombies.size();++i) {
            b.zombies[i]->Tick(); assert(b.zombies[i]->age==0);
        }
        carrier->Release(); assert(passenger->mZombieHeight==HEIGHT_ZOMBIE_NORMAL);
        if(type==ZOMBIE_DOLPHIN_RIDER) {
            assert(passenger->mZombiePhase==PHASE_ZOMBIE_NORMAL && !passenger->mInPool);
            assert(passenger->mCataclysmDolphinEnteredPool);
        }
        if(type==ZOMBIE_SNORKEL) assert(passenger->mZombiePhase==PHASE_ZOMBIE_NORMAL && !passenger->mInPool);
        for(size_t i=1;i<b.zombies.size();++i) {
            b.zombies[i]->Tick(); assert(b.zombies[i]->age==1);
        }
    }
    for(bool water:{false,true}) {
        Board b; b.water=water;
        BungeeDropGrid grid; b.SetupBungeeDrop(&grid);
        assert(b.BungeeDropZombie(&grid,ZOMBIE_DOLPHIN_RIDER));
        b.zombies[0]->Release();
        const auto* dolphin=b.zombies[1].get();
        assert(dolphin->mInPool==water && dolphin->mCataclysmDolphinEnteredPool);
        assert(dolphin->mZombiePhase==PHASE_ZOMBIE_NORMAL);
    }
    for(auto mode:{GAMEMODE_ADVENTURE,GAMEMODE_CHALLENGE_BUNGEE_BLITZ,GAMEMODE_SURVIVAL_NORMAL_STAGE_1})
        for(bool roof:{false,true}) for(bool variant:{false,true}) {
            Board b; b.roof=roof; b.app.mGameMode=mode;
            BungeeDropGrid grid; b.SetupBungeeDrop(&grid);
            assert(b.BungeeDropZombie(&grid,ZOMBIE_BALLOON));
            auto* balloon=b.zombies[1].get(); balloon->hasVariant=variant;
            const auto ground=1U << DAMAGES_GROUND;
            assert(balloon->mZombieHeight==HEIGHT_GETTING_BUNGEE_DROPPED);
            assert(balloon->IsFlying() && balloon->mFlyingHealth==100);
            assert(!balloon->EffectedByDamage(ground));
            b.zombies[0]->Release();
            const bool grounded=roof && mode!=GAMEMODE_SURVIVAL_NORMAL_STAGE_1;
            assert(balloon->mZombieHeight==HEIGHT_ZOMBIE_NORMAL && balloon->walkAnims==1);
            assert(balloon->hasVariant==variant);
            assert(balloon->mZombiePhase==(grounded?PHASE_BALLOON_WALKING:PHASE_BALLOON_FLYING));
            assert(balloon->mFlyingHealth==(grounded?0:100));
            assert(balloon->mAltitude==(grounded?0:25));
            assert(balloon->IsFlying()==!grounded);
            assert(balloon->EffectedByDamage(ground)==grounded);
        }
    for(auto mode:{GAMEMODE_ADVENTURE,GAMEMODE_CHALLENGE_BUNGEE_BLITZ,GAMEMODE_SURVIVAL_NORMAL_STAGE_1})
        for(bool roof:{false,true}) for(auto type:{ZOMBIE_JACK_IN_THE_BOX,ZOMBIE_DANCER,ZOMBIE_DOOR}) {
            Board b; b.roof=roof; b.app.mGameMode=mode;
            BungeeDropGrid grid; b.SetupBungeeDrop(&grid);
            assert(b.BungeeDropZombie(&grid,type));
            const bool regularOnly=mode!=GAMEMODE_SURVIVAL_NORMAL_STAGE_1 && type!=ZOMBIE_DOOR;
            assert(b.zombies[1]->mZombieType==type && b.zombies[1]->hasVariant==!regularOnly);
        }
    {
        Board pending;
        pending.mRoofAmbushCounter=1; pending.mRoofAmbushDropsRemaining=1;
        pending.mRoofAmbushPayloads={ZOMBIE_JACK_IN_THE_BOX,ZOMBIE_DANCER,ZOMBIE_DOOR};
        RoundTrip(pending); pending.Tick();
        assert(pending.deliveries==6 && pending.mRoofAmbushPayloads.empty());
        for(const auto& zombie:pending.zombies)
            if(zombie->mZombieType!=ZOMBIE_BUNGEE)
                assert(zombie->hasVariant==(zombie->mZombieType==ZOMBIE_DOOR));
    }
    Board invalid; PortableSaveContext corrupt{true,false,{1,2,1,ZOMBIE_BOSS}};
    saved.sync(corrupt,&invalid); assert(corrupt.mFailed);
    std::cout << "Passed: three 6x Roof drops per flag at 240/540/840 ticks, every non-boss payload and Jalapeno; all Adventure/minigame Bungee drops use regular Jacks/Dancers instead of Doom Boxes/Kings, including saved pending payloads, with other variants unchanged; type-safe carrying/release, frozen/capacity deferral without rerolls, 18-payload and delay save/reload; vanilla and nonflag behavior preserved.\n";
}
"""

with tempfile.TemporaryDirectory(prefix="roof-ambush-test-") as directory:
    executable = str(Path(directory) / "roof-test")
    subprocess.run(
        ["c++", "-std=c++20", "-x", "c++", "-I", str(root / "src"), "-", "-o", executable],
        input=harness, text=True, check=True,
    )
    subprocess.run([executable], check=True)
