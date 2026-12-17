import argparse
import re
from pathlib import Path
import subprocess
import tempfile


parser = argparse.ArgumentParser()
parser.add_argument("--compile-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
source = (root / "src/Lawn/VasebreakerVersus.cpp").read_text()
challenge = (root / "src/Lawn/Challenge.cpp").read_text()
header = (root / "src/Lawn/Challenge.h").read_text()
save = (root / "src/Lawn/System/SaveGame.cpp").read_text()
tuning = (root / "src/Lawn/Cataclysm.cpp").read_text()
board = (root / "src/Lawn/Board.cpp").read_text()
plant = (root / "src/Lawn/Plant.cpp").read_text()
grid = (root / "src/Lawn/GridItem.cpp").read_text()


def block(text, marker):
    start = text.index(marker)
    opening = text.index("{", start)
    depth, end = 1, opening + 1
    while depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    return text[start:end]


harness = r"""
#include "Lawn/Cataclysm.h"
#include "GameConstants.h"
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <deque>
#include <iostream>
#include <optional>
#include <set>
#include <string>
#include <vector>
#define PVZP_ASSERT(condition) assert(condition)
constexpr int MAX_GRID_SIZE_X = 9, MAX_GRID_SIZE_Y = 6, NUM_BEGHOULED_UPGRADES = 3;
constexpr int RENDER_GROUP_HIDDEN = 1;
constexpr int FOLEY_VASE_BREAKING = 1, FOLEY_ART_CHALLENGE = 2;
uint32_t randomState = 17;
std::vector<int> randomBounds;
int Rand(int count) {
    assert(count > 0);
    randomBounds.push_back(count);
    randomState = randomState * 1664525u + 1013904223u;
    return static_cast<int>((randomState >> 8) % count);
}
struct Image {
    float width = 90, height = 100;
    float GetCelWidth() { return width; }
    float GetCelHeight() { return height; }
};
namespace Sexy { constexpr int SOUND_BUZZER = 1, SOUND_BONK = 2; Image image; Image* IMAGE_BLANK = &image; }
Image potImage, shadowImage;
Image* IMAGE_SCARY_POT = &potImage;
Image* IMAGE_PLANTSHADOW2 = &shadowImage;
struct Color {
    Color() = default;
    Color(int,int,int,int=255) {}
    static Color White;
};
Color Color::White;
struct Draw { float x,y,width,height; };
struct Graphics {
    enum { DRAWMODE_ADDITIVE, DRAWMODE_NORMAL };
    std::vector<Draw> draws;
    void SetDrawMode(int) {}
    void SetColorizeImages(bool) {}
    void SetColor(Color) {}
};
void PvzpDrawImageCelScaledF(Graphics* g, Image* image, float x, float y, int, int, float sx, float sy) {
    g->draws.push_back({x,y,image->width*sx,image->height*sy});
}
struct AttachEffect { int mOffset = 0; };
struct Track { Image* mImageOverride = nullptr; int mAttachmentID = 0; Color mTrackColor; };
using ReanimatorTrackInstance = Track;
struct Reanimation {
    Track track;
    bool playing = false;
    Track* GetTrackInstanceByName(const char*) { return &track; }
    void PlayReanim(const char*, ReanimLoopType, int, float) { playing = true; }
};
AttachEffect attachment;
AttachEffect* AttachReanim(int&, Reanimation*, int, int) { return &attachment; }
void PvzpScaleRotateTransformMatrix(int&, float, float, float, float, float) {}
class Board;
class Zombie;
class Plant;
class GridItem;
struct ZenGarden {
    int GridToPixelX(int,int) { return 0; }
    int GridToPixelY(int,int) { return 0; }
    int PixelToGridY(int,int) { return 0; }
};
class LawnApp {
public:
    Board* mBoard = nullptr;
    ZenGarden garden;
    ZenGarden* mZenGarden = &garden;
    GameMode mGameMode = GAMEMODE_VASEBREAKER_VERSUS;
    GameScenes mGameScene = SCENE_PLAYING;
    Reanimation body, head;
    int buzzes = 0;
    bool IsAdventureMode() { return mGameMode == GAMEMODE_ADVENTURE; }
    bool IsScaryPotterLevel() { return mGameMode == GAMEMODE_VASEBREAKER_VERSUS || mGameMode == GAMEMODE_SCARY_POTTER_1; }
    bool IsWhackAZombieLevel() { return mGameMode == GAMEMODE_CHALLENGE_WHACK_A_ZOMBIE; }
    bool IsArtChallenge() { return false; }
    void PlaySample(int sound) { buzzes += sound == Sexy::SOUND_BUZZER; }
    void PlayFoley(int) {}
    void AddPvzpParticle(float, float, int, ParticleEffect) {}
    Reanimation* ReanimationGet(ReanimationID) { return &body; }
    Reanimation* AddReanimation(int, int, int, ReanimationType type) {
        assert(type == REANIM_BOSS_DRIVER); return &head;
    }
    ReanimationID ReanimationGetID(Reanimation*) { return static_cast<ReanimationID>(7); }
};
LawnApp* gLawnApp = nullptr;
template<class T> struct Items : std::vector<T*> {
    std::deque<T> storage;
    T* DataArrayAlloc() { storage.emplace_back(); T* p = &storage.back(); this->push_back(p); return p; }
    uint32_t DataArrayGetID(T* p) { return 1+std::find(this->begin(),this->end(),p)-this->begin(); }
};
class GridItem {
public:
    LawnApp* mApp = nullptr;
    Board* mBoard = nullptr;
    bool mHighlighted = false;
    bool mDead = false;
    int mGridX = 0, mGridY = 0, mRenderOrder = 0;
    GridItemType mGridItemType = GRIDITEM_SCARY_POT;
    GridItemState mGridItemState = GRIDITEM_STATE_SCARY_POT_QUESTION;
    ScaryPotType mScaryPotType = SCARYPOT_ZOMBIE;
    ZombieType mZombieType = ZOMBIE_NORMAL;
    SeedType mSeedType = SEED_NONE;
    float mPosY = 0;
    void GridItemDie() { mDead = true; }
    void DrawVersus(Graphics*);
};
enum PlantState { STATE_NOTREADY, STATE_COBCANNON_READY, STATE_COBCANNON_FIRING };
class Plant {
public:
    LawnApp* mApp = nullptr;
    Board* mBoard = nullptr;
    PlantState mState = STATE_NOTREADY;
    ReanimationID mBodyReanimID = ReanimationID::REANIMATIONID_NULL;
    int mShootingCounter = 0;
    float mTargetX = 0, mTargetY = 0;
    bool mDead = false, sleeping = true, onBoard = true;
    int mRow = 0, mPlantCol = 0, mPlantHealth = 300, mRecentlyEatenCountdown = 0, mX = 0, mY = 0;
    SeedType mSeedType = SEED_PEASHOOTER;
    bool IsOnBoard() { return onBoard; }
    void TakeDamage(int damage) { mPlantHealth -= damage; }
    void SetSleeping(bool value) { sleeping = value; }
    void Die() { mDead = true; }
    static int GetCost(SeedType, SeedType = SEED_NONE);
    void MouseDown(int,int,int);
    void CobCannonFire(int,int);
    void PlayBodyReanim(const char*, ReanimLoopType, int, float) {}
};
class Zombie {
public:
    bool mDead = false, dying = false, mMindControlled = false, mHasHead = true, frozen = false;
    int mRow = 0, mX = 800, mY = 100, mTargetCol = -1, mBodyHealth = 270, mBodyMaxHealth = 270, mZombieAge = 0;
    float mPosX = 800, mPosY = 100, mScaleZombie = 1, mVelX = 0.3f;
    ZombieID mRelatedZombieID = ZombieID::ZOMBIEID_NULL;
    ReanimationID mBodyReanimID = ReanimationID::REANIMATIONID_NULL, mSpecialHeadReanimID = ReanimationID::REANIMATIONID_NULL;
    CataclysmZombieRole mCataclysmRole = CataclysmZombieRole::NONE;
    ZombieType mZombieType = ZOMBIE_NORMAL;
    bool IsDeadOrDying() { return dying || mDead; }
    bool IsImmobilizied() { return frozen; }
    void DieNoLoot() { mDead = true; }
    void ReanimShowPrefix(const char*, int) {}
};
struct Projectile { int mY=0,mRow=0; float mPosY=0,mShadowY=0; };
struct Coin {
    bool mDead=false;
    CoinType mType=COIN_SUN;
    bool IsSun() { return mType==COIN_SUN || mType==COIN_RAINBOW_SUN; }
    void Die() { mDead=true; }
};
struct Cursor {
    SeedType mType=SEED_NONE;
    CursorType mCursorType=CURSOR_TYPE_NORMAL;
    int mSeedBankIndex=-1;
    CoinID mCoinID=CoinID::COINID_NULL;
    PlantID mCobCannonPlantID=PlantID::PLANTID_NULL;
};
struct Packet {
    SeedType mPacketType = SEED_NONE;
    bool mActive = false, mRefreshing = true;
    int mRefreshCounter = 50;
    void SetPacketType(SeedType type) { mPacketType = type; }
};
struct Bank {
    int mNumPackets = 0, mY = 0;
    Packet mSeedPackets[10];
    void UpdateWidth() { mNumPackets=6; }
};
class Challenge {
public:
"""
harness += header[header.index("\tLawnApp*"):header.index("\npublic:\n\tChallenge();")]
harness += header[header.index("\n\tvoid                    VersusInit();"):header.index("\n\tvoid                    StartLevel();")]
harness += r"""
    int awards = 0;
    void SpawnLevelAward(int, int);
    void PlantAdded(Plant*);
    SeedType GetArtChallengeSeed(int, int) { return SEED_NONE; }
    void CheckForCompleteArtChallenge(int, int) {}
};
class Board {
public:
    int mLevel = 42, mSunMoney = 0, mTimeStopCounter = 0, advice = 0, cursorClears = 0;
    int mOutOfMoneyCounter=0,mCobCannonCursorDelayCounter=0,mCobCannonMouseX=0,mCobCannonMouseY=0;
    BackgroundType mBackground=BACKGROUND_3_POOL;
    bool mPaused = false, award = false, room = true, spawnFails = false;
    LawnApp* mApp = nullptr;
    Challenge* mChallenge = nullptr;
    Cursor cursor;
    Cursor* mCursorObject=&cursor;
    Bank bank;
    Bank* mSeedBank = &bank;
    Items<GridItem> mGridItems;
    Items<Plant> mPlants;
    Items<Zombie> mZombies;
    Items<Projectile> mProjectiles;
    Items<Coin> mCoins;
    PlantRowType mPlantRow[6]{};
    GridSquareType mGridSquareType[9][6]{};
    bool HasLevelAwardDropped() { return award; }
    bool HasRoomForZombies(int) { return room; }
    void ClearCursor() { ++cursorClears; cursor.mCursorType=CURSOR_TYPE_NORMAL; }
    void RefreshSeedPacketFromCursor() { ClearCursor(); }
    int GridToPixelX(int,int);
    int GridToPixelY(int,int);
    int PixelToGridX(int x,int) { return x<LAWN_XMIN?-1:std::clamp((x-LAWN_XMIN)/80,0,8); }
    int PixelToGridY(int,int);
    bool StageHasRoof() { return false; }
    bool StageHasPool();
    int GetCurrentPlantCost(SeedType seed, SeedType imitater) { return Plant::GetCost(seed,imitater); }
    bool TakeSunMoney(int);
    bool CanTakeSunMoney(int);
    int CountSunBeingCollected() { return 1000; }
    void AddSunMoney(int amount) { mChallenge->VersusAddSun(mChallenge->mVersusPlayer,amount); }
    static int MakeRenderOrder(RenderLayer, int row, int) { return row * 100; }
    void DisplayAdvice(const char*, MessageStyle, AdviceType) { ++advice; }
    GridItem* GetGridItemAt(GridItemType type, int col, int row) {
        for (auto* p : mGridItems)
            if (!p->mDead && p->mGridItemType == type && p->mGridX == col && p->mGridY == row) return p;
        return nullptr;
    }
    GridItem* GetGraveStoneAt(int col, int row) { return GetGridItemAt(GRIDITEM_GRAVESTONE,col,row); }
    GridItem* GetCraterAt(int col, int row) { return GetGridItemAt(GRIDITEM_CRATER,col,row); }
    ZombieID ZombieGetID(Zombie* z) { return static_cast<ZombieID>(1 + std::find(mZombies.begin(),mZombies.end(),z)-mZombies.begin()); }
    Zombie* AddZombieInRow(ZombieType type, int row, int, std::optional<bool>) {
        if (spawnFails) return nullptr;
        Zombie* z = mZombies.DataArrayAlloc(); z->mRow = row; z->mZombieType = type;
        if (type == ZOMBIE_BOBSLED)
            for (int i=0;i<3;++i) {
                Zombie* f = mZombies.DataArrayAlloc(); f->mRelatedZombieID = ZombieGetID(z); f->mRow = row;
                f->mPosX = z->mPosX + 50*(i+1);
            }
        return z;
    }
    void RemoveAllZombies() { for (auto* z : mZombies) z->DieNoLoot(); }
};
void Challenge::SpawnLevelAward(int,int) { ++awards; mBoard->award = true; }
struct World {
    LawnApp app; Board board; Challenge challenge{};
    LawnApp* previous;
    World() {
        previous=gLawnApp; gLawnApp=&app; app.mBoard=&board;
        board.mApp = &app; board.mChallenge=&challenge; challenge.mApp = &app; challenge.mBoard = &board;
    }
    ~World() { gLawnApp=previous; }
};
struct Reader {
    std::vector<int32_t> data;
    size_t position = 0;
    bool AtEnd() { return position == data.size(); }
};
struct PortableSaveContext {
    bool mReading = false, mFailed = false;
    Reader reader;
    Reader* mReader = &reader;
    void SyncInt32(int32_t& value) {
        if (!mReading) reader.data.push_back(value);
        else if (reader.AtEnd()) mFailed = true;
        else value = reader.data[reader.position++];
    }
};
void SyncInt32Array(PortableSaveContext& c, int32_t* p, int n) { for (int i=0;i<n;++i) c.SyncInt32(p[i]); }
template<class E> void SyncEnum32(PortableSaveContext& c, E& e) { int32_t v=static_cast<int32_t>(e); c.SyncInt32(v); if(c.mReading)e=static_cast<E>(v); }
template<class E> void SyncEnumU32(PortableSaveContext& c, E& e) { SyncEnum32(c,e); }
template<class E> void SyncEnumU32Array(PortableSaveContext& c, E* e, int n) { for (int i=0;i<n;++i)SyncEnum32(c,e[i]); }
"""
harness += source[source.index("namespace\n{"):source.index("void Challenge::VersusDraw")]
harness += block(challenge, "void Challenge::PlantAdded(")
harness += block(save, "static void SyncChallengeTailPortable(")
for marker in ("bool Board::StageHasPool()", "int Board::GridToPixelX(", "int Board::GridToPixelY(",
               "int Board::PixelToGridY(", "bool Board::TakeSunMoney(", "bool Board::CanTakeSunMoney("):
    harness += block(board, marker)
harness += "\nvoid GridItem::DrawVersus(Graphics* g) {\n" + block(
    block(grid, "void GridItem::DrawScaryPot("), "if (mApp->mGameMode == GAMEMODE_VASEBREAKER_VERSUS)") + "\n}\n"
harness += block(plant, "void Plant::MouseDown(")
harness += block(plant, "void Plant::CobCannonFire(")
harness += "\nnamespace Cataclysm {\n"
harness += tuning[tuning.index("constexpr World VANILLA"):tuning.index("// Add a seed")]
harness += tuning[tuning.index("constexpr std::array ACTIVE_PLANT_MODS"):tuning.index("constexpr Variant VARIANTS")]
harness += block(tuning, "constexpr Variant VARIANTS[]") + ";"
harness += block(tuning, "const World& ForBoard(")
harness += block(tuning, "bool IsDay(")
harness += block(tuning, "bool HasZombieAbilities(")
harness += block(tuning, "const PlantTuning* FindPlantTuning(")
harness += block(tuning, "const PlantTuning* PlantTuningFor(")
harness += block(tuning, "const Variant* FindVariant(")
harness += block(tuning, "bool VariantAllowed(")
harness += "\n}\n"
harness += "\nstruct PlantDefinition { int mSeedCost=0; };\n"
harness += "const std::array<PlantDefinition,NUM_SEED_TYPES> plantDefs=[] { std::array<PlantDefinition,NUM_SEED_TYPES> result{};\n"
for seed, price in re.findall(r"\.mSeedType = SeedType::(SEED_\w+).*?\.mSeedCost = (\d+)", plant):
    harness += f"result[{seed}].mSeedCost={price};\n"
harness += "return result; }();\nconst PlantDefinition& GetPlantDefinition(SeedType seed) { return plantDefs.at(seed); }\n"
harness += block(plant, "int Plant::GetCost(")
harness += r"""
std::array<SeedType,6> hand(Board& b) {
    std::array<SeedType,6> result;
    for (int i=0;i<6;++i) result[i]=b.bank.mSeedPackets[i].mPacketType;
    return result;
}
int main() {
    World w; auto& c=w.challenge; auto& b=w.board;
    c.VersusInit();
    assert(b.mGridItems.size()==36 && c.VersusPotsRemaining(0)==18 && c.VersusPotsRemaining(1)==18);
    for (int i=0;i<36;++i) assert(randomBounds[i]==NUM_ZOMBIE_TYPES);
    std::set<std::pair<int,int>> cells;
    for (auto* p:b.mGridItems) {
        assert(p->mScaryPotType==SCARYPOT_ZOMBIE && p->mSeedType==SEED_NONE);
        assert(p->mGridX>=3 && p->mGridX<=8 && p->mGridY>=0 && p->mGridY<=5);
        cells.emplace(p->mGridX,p->mGridY);
    }
    assert(cells.size()==36);
    for(int row=0;row<6;++row) for(int col=0;col<9;++col)
        assert(b.mPlantRow[row]==PLANTROW_NORMAL && b.mGridSquareType[col][row]==GRIDSQUARE_GRASS);
    auto oldHand=hand(b); assert(std::set<SeedType>(oldHand.begin(),oldHand.end()).size()==6);
    assert(b.bank.mNumPackets==6 && b.mSunMoney==250 && c.mVersusSun[0]==250 && c.mVersusSun[1]==250);
    for (int i=0;i<6;++i) {
        auto& p=b.bank.mSeedPackets[i]; assert(p.mActive && !p.mRefreshing && p.mRefreshCounter==0);
    }
    for(int i=6;i<10;++i) assert(b.bank.mSeedPackets[i].mPacketType==SEED_NONE);
    assert(c.VersusCanPlant(0,0,oldHand[0]) && !c.VersusCanPlant(0,3,oldHand[0]));
    assert(!c.VersusCanPlant(3,0,oldHand[0]) && !c.VersusCanPlant(0,0,SEED_SUNFLOWER));
    b.bank.mSeedPackets[0].mPacketType=SEED_GATLINGPEA;
    assert(c.VersusCanPlant(0,0,SEED_GATLINGPEA));
    b.bank.mSeedPackets[0].mPacketType=SEED_COBCANNON;
    assert(c.VersusCanPlant(0,0,SEED_COBCANNON) && !c.VersusCanPlant(8,0,SEED_COBCANNON));
    Plant* occupied=b.mPlants.DataArrayAlloc(); occupied->mPlantCol=1;
    assert(!c.VersusCanPlant(0,0,SEED_COBCANNON)); occupied->mDead=true;
    Plant* planted=b.mPlants.DataArrayAlloc(); planted->mPlantCol=0;
    c.PlantAdded(planted); assert(!planted->sleeping && c.mVersusPhase==Challenge::VERSUS_SMASH);
    assert(!c.VersusCanPlant(1,0,oldHand[1]));
    GridItem* top=b.GetGridItemAt(GRIDITEM_SCARY_POT,3,0);
    GridItem* bottom=b.GetGridItemAt(GRIDITEM_SCARY_POT,3,3);
    assert(c.VersusCanSmash(top) && !c.VersusCanSmash(bottom));
    b.room=false; assert(!c.VersusOpenPot(top) && !top->mDead && b.advice==1);
    b.room=true; b.spawnFails=true; assert(!c.VersusOpenPot(top) && !top->mDead && b.advice==2);
    b.spawnFails=false; top->mZombieType=ZOMBIE_BOBSLED; assert(c.VersusOpenPot(top));
    assert(c.mVersusPhase==Challenge::VERSUS_FIGHT && !c.VersusOpenPot(bottom));
    assert(b.mZombies.size()==4);
    for(int i=0;i<4;++i) assert(b.mZombies[i]->mPosX==280+50*i);
    c.VersusUpdate(); assert(c.mVersusPlayer==0);
    for(int i=0;i<3;++i)b.mZombies[i]->mDead=true;
    c.VersusUpdate(); assert(c.mVersusPlayer==0);
    b.mPaused=true; b.mZombies[3]->mDead=true; c.VersusUpdate(); assert(c.mVersusPlayer==0);
    b.mPaused=false; b.mTimeStopCounter=1; c.VersusUpdate(); assert(c.mVersusPlayer==0);
    b.mTimeStopCounter=0; w.app.mGameScene=SCENE_LEVEL_INTRO; c.VersusUpdate(); assert(c.mVersusPlayer==0);
    w.app.mGameScene=SCENE_PLAYING; c.VersusUpdate();
    assert(c.mVersusPlayer==1 && c.mVersusPhase==Challenge::VERSUS_PLANT && hand(b)!=oldHand && !planted->mDead);
    for(int type=0;type<NUM_ZOMBIE_TYPES;++type) {
        World each; each.challenge.VersusInit();
        GridItem* p=each.board.GetGridItemAt(GRIDITEM_SCARY_POT,4,0);
        p->mZombieType=static_cast<ZombieType>(type);
        each.challenge.mVersusPhase=Challenge::VERSUS_SMASH;
        assert(each.challenge.VersusOpenPot(p));
        Zombie* z=each.board.mZombies[0];
        assert(z->mRow==0 && z->mPosX==360);
        if(type!=ZOMBIE_BOSS) assert(z->mZombieType==type);
        else {
            assert(z->mCataclysmRole==CataclysmZombieRole::VASE_BOSS && z->mBodyHealth==6000 && each.app.head.playing);
            Plant* target=each.board.mPlants.DataArrayAlloc();
            Plant* across=each.board.mPlants.DataArrayAlloc(); across->mRow=3;
            z->mZombieAge=200; z->frozen=true; each.challenge.VersusUpdate(); assert(target->mPlantHealth==300);
            z->frozen=false; each.challenge.VersusUpdate(); assert(target->mPlantHealth==260 && across->mPlantHealth==300);
            z->mZombieAge=400; target->mPlantHealth=40; each.challenge.VersusUpdate(); assert(target->mDead);
        }
        if(type==ZOMBIE_BUNGEE) assert(z->mTargetCol==4);
    }
    World loss; loss.challenge.VersusInit();
    Zombie* friendly=loss.board.mZombies.DataArrayAlloc(); friendly->mMindControlled=true;
    for (int i=0;i<3;++i) {
        Zombie* breach=loss.board.mZombies.DataArrayAlloc(); breach->mRow=4;
        Zombie* extra=loss.board.mZombies.DataArrayAlloc();
        loss.challenge.VersusBreach(breach);
        assert(loss.challenge.mVersusLives[1]==2-i && loss.challenge.mVersusLives[0]==3);
        assert(extra->mDead && (i==2 || !friendly->mDead));
    }
    assert(loss.challenge.mVersusPhase==Challenge::VERSUS_FINISHED && loss.challenge.mVersusWinner==0 && loss.challenge.awards==1);
    loss.challenge.VersusBreach(friendly); loss.challenge.VersusUpdate(); assert(loss.challenge.awards==1);
    for(int winner=-1;winner<2;++winner) {
        World finish; finish.challenge.VersusInit();
        for(auto* p:finish.board.mGridItems)p->mDead=true;
        finish.challenge.mVersusLives[0]=winner==1?1:3;
        finish.challenge.mVersusLives[1]=winner==0?1:3;
        finish.challenge.VersusEndTurn();
        assert(finish.challenge.mVersusPhase==Challenge::VERSUS_FINISHED && finish.challenge.mVersusWinner==winner && finish.challenge.awards==1);
    }
    World skip; skip.challenge.VersusInit();
    for(auto* p:skip.board.mGridItems)if(p->mGridY>=3)p->mDead=true;
    skip.challenge.VersusEndTurn(); assert(skip.challenge.mVersusPlayer==0);
    World controlled; controlled.challenge.VersusInit();
    auto* ally=controlled.board.mZombies.DataArrayAlloc(); ally->mMindControlled=true;
    controlled.challenge.mVersusPhase=Challenge::VERSUS_FIGHT; controlled.challenge.VersusUpdate();
    assert(controlled.challenge.mVersusPlayer==1 && !ally->mDead);
    World split; split.challenge.VersusInit();
    GridItem* pending=split.board.mGridItems.DataArrayAlloc(); pending->mGridItemType=GRIDITEM_BUCKET_BOI;
    split.challenge.mVersusPhase=Challenge::VERSUS_FIGHT; split.challenge.VersusUpdate();
    assert(split.challenge.mVersusPlayer==0);
    pending->GridItemDie(); split.challenge.VersusUpdate(); assert(split.challenge.mVersusPlayer==1);
    pending->mDead=false; Zombie* failed=split.board.mZombies.DataArrayAlloc();
    split.challenge.VersusBreach(failed); assert(pending->mDead);
    World economy; auto& ec=economy.challenge; auto& eb=economy.board; ec.VersusInit();
    assert(eb.TakeSunMoney(100) && eb.mSunMoney==150 && ec.mVersusSun[0]==150);
    assert(!eb.TakeSunMoney(200) && eb.mSunMoney==150 && ec.mVersusSun[0]==150);
    ec.VersusAddSun(1,100); assert(ec.mVersusSun[1]==350 && eb.mSunMoney==150);
    ec.VersusEndTurn(); assert(eb.mSunMoney==350 && ec.mVersusSun[0]==150);
    assert(eb.TakeSunMoney(325) && ec.mVersusSun[1]==25);
    ec.VersusAddSun(1,-25);
    for(int trial=0;trial<100;++trial) {
        ec.VersusRollPlants(); auto choices=hand(eb);
        assert(std::set<SeedType>(choices.begin(),choices.end()).size()==6);
        assert(std::any_of(choices.begin(),choices.end(),[](SeedType seed) { return seed!=SEED_COBCANNON && Plant::GetCost(seed)==0; }));
    }
    for(auto [upgrade,base]:std::array{
        std::pair{SEED_TWINSUNFLOWER,SEED_SUNFLOWER},
        std::pair{SEED_GATLINGPEA,SEED_REPEATER},std::pair{SEED_GLOOMSHROOM,SEED_FUMESHROOM},
        std::pair{SEED_CATTAIL,SEED_LILYPAD},
        std::pair{SEED_WINTERMELON,SEED_MELONPULT},std::pair{SEED_SPIKEROCK,SEED_SPIKEWEED},
        std::pair{SEED_GOLD_MAGNET,SEED_MAGNETSHROOM}}) {
        assert(Plant::GetCost(upgrade)==GetPlantDefinition(upgrade).mSeedCost+Plant::GetCost(base));
    }
    assert(Plant::GetCost(SEED_GATLINGPEA)==525);
    assert(Plant::GetCost(SEED_DOOMSHROOM)==125);
    assert(Plant::GetCost(SEED_IMITATER,SEED_DOOMSHROOM)==125);
    assert(Plant::GetCost(SEED_TWINSUNFLOWER)==325);
    assert(Plant::GetCost(SEED_IMITATER,SEED_TWINSUNFLOWER)==325);
    assert(Plant::GetCost(SEED_COBCANNON)==GetPlantDefinition(SEED_COBCANNON).mSeedCost+2*Plant::GetCost(SEED_KERNELPULT));
    economy.app.mGameMode=GAMEMODE_ADVENTURE;
    assert(Plant::GetCost(SEED_DOOMSHROOM)==125);
    assert(Plant::GetCost(SEED_IMITATER,SEED_DOOMSHROOM)==125);
    assert(Plant::GetCost(SEED_TWINSUNFLOWER)==275);
    assert(Plant::GetCost(SEED_IMITATER,SEED_TWINSUNFLOWER)==275);
    assert(Plant::GetCost(SEED_GATLINGPEA)==325 && Plant::GetCost(SEED_COBCANNON)==GetPlantDefinition(SEED_COBCANNON).mSeedCost);
    economy.app.mGameMode=GAMEMODE_VASEBREAKER_VERSUS;
    World visual; visual.challenge.VersusInit(); assert(visual.board.StageHasPool());
    for(int row=0;row<6;++row) {
        const int y=visual.board.GridToPixelY(0,row);
        assert(y==80+85*row && visual.board.PixelToGridY(100,y+42)==row);
    }
    for(float size: {80.0f,150.0f,300.0f}) {
        potImage.width=size; potImage.height=size*1.4f;
        for(auto* p:visual.board.mGridItems) {
            p->mApp=&visual.app; p->mBoard=&visual.board;
            Graphics graphics; p->DrawVersus(&graphics); assert(graphics.draws.size()==2);
            for(auto rect:graphics.draws) {
                assert(rect.x>=visual.board.GridToPixelX(p->mGridX,p->mGridY));
                assert(rect.x+rect.width<=visual.board.GridToPixelX(p->mGridX,p->mGridY)+80.01f);
                assert(rect.y>=88 && rect.y+rect.height<=574.01f);
            }
        }
    }
    Plant* cannon=visual.board.mPlants.DataArrayAlloc();
    cannon->mApp=&visual.app; cannon->mBoard=&visual.board; cannon->mState=STATE_COBCANNON_READY; cannon->mRow=4;
    cannon->MouseDown(100,400,1); assert(visual.board.cursor.mCursorType==CURSOR_TYPE_NORMAL && cannon->mState==STATE_COBCANNON_READY);
    cannon->CobCannonFire(300,100); assert(cannon->mState==STATE_COBCANNON_READY);
    visual.challenge.mVersusPlayer=1;
    cannon->MouseDown(100,400,1); assert(visual.board.cursor.mCursorType==CURSOR_TYPE_COBCANNON_TARGET);
    visual.challenge.mVersusPlayer=0;
    cannon->CobCannonFire(300,100); assert(cannon->mState==STATE_COBCANNON_READY && visual.board.cursor.mCursorType==CURSOR_TYPE_NORMAL);
    visual.challenge.mVersusPlayer=1;
    cannon->MouseDown(100,400,1); cannon->CobCannonFire(300,100);
    assert(cannon->mState==STATE_COBCANNON_FIRING && cannon->mShootingCounter==206);
    World migrated; migrated.challenge.VersusInit(); migrated.board.bank.mNumPackets=10;
    migrated.board.mGridItems[0]->mDead=true;
    auto* oldPlant=migrated.board.mPlants.DataArrayAlloc(); oldPlant->mRow=5; oldPlant->mY=580;
    auto* oldZombie=migrated.board.mZombies.DataArrayAlloc(); oldZombie->mRow=4; oldZombie->mY=480; oldZombie->mPosY=480;
    auto* oldShot=migrated.board.mProjectiles.DataArrayAlloc(); oldShot->mRow=3; oldShot->mY=380; oldShot->mPosY=380; oldShot->mShadowY=380;
    auto* oldSun=migrated.board.mCoins.DataArrayAlloc();
    migrated.challenge.VersusFixAfterLoad();
    assert(migrated.board.bank.mNumPackets==6 && migrated.board.mSunMoney==350 && migrated.challenge.mVersusSun[1]==250);
    assert(oldPlant->mY==505 && oldZombie->mPosY==420 && oldShot->mPosY==335 && oldShot->mShadowY==335 && oldSun->mDead);
    auto migratedHand=hand(migrated.board); migrated.challenge.VersusFixAfterLoad();
    assert(oldPlant->mY==505 && hand(migrated.board)==migratedHand && migrated.board.mSunMoney==350);
    for(int phase=0;phase<=3;++phase) for(int player=0;player<2;++player) {
        Challenge original{}; original.mVersusPhase=phase; original.mVersusPlayer=player;
        original.mVersusLives[0]=1; original.mVersusLives[1]=2; original.mVersusWinner=phase==3?player:-1;
        original.mVersusSun[0]=75; original.mVersusSun[1]=675;
        original.mChallengeState=STATECHALLENGE_SCARY_POTTER_MALLETING;
        original.mChallengeGridX=7; original.mChallengeGridY=player*3+1;
        original.mReanimChallenge=static_cast<ReanimationID>(19);
        PortableSaveContext out; SyncChallengeTailPortable(out,original);
        PortableSaveContext in; in.mReading=true; in.reader.data=out.reader.data;
        Challenge loaded{}; SyncChallengeTailPortable(in,loaded); assert(!in.mFailed && in.reader.AtEnd());
        assert(loaded.mVersusPhase==phase && loaded.mVersusPlayer==player && loaded.mVersusLives[0]==1 && loaded.mVersusLives[1]==2 && loaded.mVersusWinner==original.mVersusWinner);
        assert(loaded.mChallengeGridX==7 && loaded.mChallengeGridY==player*3+1 && loaded.mReanimChallenge==original.mReanimChallenge && loaded.mChallengeState==original.mChallengeState);
        assert(loaded.mVersusSun[0]==75 && loaded.mVersusSun[1]==675);
        auto legacy=out.reader.data; legacy.resize(legacy.size()-7);
        PortableSaveContext old; old.mReading=true; old.reader.data=legacy;
        Challenge defaults{}; SyncChallengeTailPortable(old,defaults);
        assert(!old.mFailed && defaults.mVersusLives[0]==3 && defaults.mVersusLives[1]==3 && defaults.mVersusWinner==-1);
        PortableSaveContext oldVersus; oldVersus.mReading=true; oldVersus.reader.data=out.reader.data;
        oldVersus.reader.data.resize(oldVersus.reader.data.size()-2);
        Challenge oldTurn{}; SyncChallengeTailPortable(oldVersus,oldTurn);
        assert(!oldVersus.mFailed && oldTurn.mVersusPhase==phase && oldTurn.mVersusSun[0]==250);
        for(int index=0;index<7;++index) {
            PortableSaveContext bad; bad.mReading=true; bad.reader.data=out.reader.data;
            bad.reader.data[bad.reader.data.size()-7+index]=10000;
            Challenge invalid{}; SyncChallengeTailPortable(bad,invalid); assert(bad.mFailed);
        }
    }
    assert(Cataclysm::HasZombieAbilities(&b) && Cataclysm::IsDay(&b));
    assert(Cataclysm::VariantAllowed(&b,ZOMBIE_NORMAL) && Cataclysm::VariantAllowed(&b,ZOMBIE_TRAFFIC_CONE));
    assert(Cataclysm::PlantTuningFor(&b,SEED_SNOWPEA)->cost==250);
    assert(Cataclysm::PlantTuningFor(&b,SEED_CHOMPER)->cost==375);
    assert(Cataclysm::PlantTuningFor(&b,SEED_REPEATER)->cost==200);
    assert(!Cataclysm::PlantTuningFor(&b,SEED_GATLINGPEA));
    assert(Cataclysm::ForBoard(&b).health==100);
    w.app.mGameMode=GAMEMODE_SCARY_POTTER_1; assert(!Cataclysm::HasZombieAbilities(&b) && Cataclysm::ForBoard(&b).number==0);
    w.app.mGameMode=GAMEMODE_ADVENTURE; b.mLevel=21; assert(Cataclysm::HasZombieAbilities(&b) && Cataclysm::ForBoard(&b).number==3);
    std::cout << "Passed: real six-row pool geometry and click mapping; every vase/shadow fits above the footer; six unique cards with affordable choices; personal sun, vase rewards, combined upgrade costs, Cob ownership and stale targeting; migration, saved sun/turn/mallet state; all zombie types, summons and shared Adventure mechanics.\n";
}
"""

board = (root / "src/Lawn/Board.cpp").read_text()
packets = (root / "src/Lawn/SeedPacket.cpp").read_text()
app = (root / "src/LawnApp.cpp").read_text()
screen = (root / "src/Lawn/Widget/ChallengeScreen.cpp").read_text()
for marker in ("bool Board::ChooseSeedsOnCurrentLevel()", "bool Board::PlantingRequirementsMet(",
               "bool Board::CanTakeSunMoney(", "bool Board::TakeSunMoney(", "void Board::ZombiesWon("):
    assert "GAMEMODE_VASEBREAKER_VERSUS" in block(board, marker), marker
assert "VersusCanPlant" in block(board, "PlantingReason Board::CanPlantAt(")
assert "VersusUpdate" in block(challenge, "void Challenge::Update()")
assert "GAMEMODE_VASEBREAKER_VERSUS" in block(challenge, "int Challenge::ScaryPotterIsCompleted()")
assert "GAMEMODE_VASEBREAKER_VERSUS" in block(challenge, "void Challenge::ScaryPotterJackExplode(")
assert "mVersusPhase" in block(packets, "bool SeedPacket::CanPickUp()")
assert "GAMEMODE_VASEBREAKER_VERSUS" in block(app, "bool LawnApp::IsScaryPotterLevel()")
assert "GAMEMODE_VASEBREAKER_VERSUS" in block(app, "bool LawnApp::IsChallengeWithoutSeedBank()")
assert "GAMEMODE_VASEBREAKER_VERSUS" in block(screen, "int ChallengeScreen::MoreTrophiesNeeded(")
assert "mMinigamesLocked = false;" in block(
    (root / "src/Lawn/Widget/GameSelector.cpp").read_text(), "void GameSelector::SyncProfile(")
assert "Cataclysm::HasZombieAbilities" in block(
    (root / "src/Lawn/Plant.cpp").read_text(), "void Plant::ApplyInstantPotatoMineArming()")
assert "PoolEffectDraw" in block(board, "void Board::DrawBackdrop(")
coin = (root / "src/Lawn/Coin.cpp").read_text()
assert "mRow = mBoard->PixelToGridYKeepOnBoard" in block(coin, "void Coin::CoinInitialize(")
assert "VersusAddSun(std::clamp(mRow / 3" in block(coin, "void Coin::ScoreCoin()")
assert "theObject.mRow" in block(save, "static void SyncGameObjectPortable(")

with tempfile.TemporaryDirectory(prefix="versus-test-") as directory:
    executable = str(Path(directory) / "versus-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness, text=True, check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
