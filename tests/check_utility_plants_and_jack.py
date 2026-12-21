from pathlib import Path
import subprocess
import tempfile


root = Path(__file__).resolve().parents[1]
plant = (root / "src/Lawn/Plant.cpp").read_text()
board = (root / "src/Lawn/Board.cpp").read_text()
zombie = (root / "src/Lawn/Zombie.cpp").read_text()
abilities = (root / "src/Lawn/CataclysmZombie.cpp").read_text()
save = (root / "src/Lawn/System/SaveGame.cpp").read_text()
header = (root / "src/Lawn/Plant.h").read_text()


def block(text, marker):
    start = text.index(marker)
    opening = text.index("{", start)
    depth, end = 1, opening + 1
    while depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    return text[start:end]


planting = block(board, "Plant* Board::AddPlant(")
planting = planting[planting.index("\tconst SeedType aPlantedSeed"):planting.index("\n\treturn aPlant;")]
body_damage = block(zombie, "void Zombie::TakeBodyDamage(")
body_damage = body_damage[body_damage.index("\tint aBodyHealthOrigin"):body_damage.index("\tint aDamageIndexAfterDamage")]
radius_damage = block(board, "int Board::KillAllZombiesInRadius(")
radius_damage = radius_damage[radius_damage.index("\t\tif (theBurn)"):radius_damage.index("\n\t\t++aKilledZombies;")]
jack_save_start = save.rfind("\tif (!theContext.mReading", 0, save.index("theContext.SyncInt32(theZombie.mCataclysmJackDeaths)"))
jack_save = block(save[jack_save_start:], "if (!theContext.mReading")
jack_animation_start = save.index("\n\tif (!theContext.mReading", jack_save_start + len(jack_save))
jack_save += "\n" + block(save[jack_animation_start:], "if (!theContext.mReading")
harness = r"""
#include "Lawn/Cataclysm.h"
#include <algorithm>
#include <cassert>
#include <deque>
#include <cmath>
#include <iostream>
#include <string>
#include <vector>
constexpr int MAX_GRID_SIZE_X=9, BOARD_WIDTH=800;
constexpr float CHILLED_SPEED_FACTOR=0.5f;
constexpr int SOUND_BLOVER=1, SOUND_BOING=2;
constexpr int JACK_IN_THE_BOX_ZOMBIE_RADIUS=115, JACK_IN_THE_BOX_PLANT_RADIUS=90;
enum FoleyType { FOLEY_EXPLOSION, FOLEY_JACK_SURPRISE, FOLEY_CHERRYBOMB };
enum ZombieAttackType { ATTACKTYPE_CHEW };
enum PlantOnBungeeState { NOT_ON_BUNGEE };
struct Rect { int mX=0,mY=0,mWidth=40,mHeight=80; };
struct Plant;
struct Zombie;
struct Board;
""" + block(header, "class PlantHazard") + r""";
struct Reanimation { float mAnimRate=0; int mLoopCount=0; };
constexpr float PI=3.14159265358979323846f;
constexpr int IMAGE_REANIM_ZOMBIE_JACKBOX_BOX=1;
struct Graphics {};
std::vector<std::pair<float,float>> boxes;
void PvzpDrawImageCenterScaledF(Graphics*,int,float x,float y,float,float) { boxes.emplace_back(x,y); }
struct GridItem { void GridItemDie() {} };
struct Challenge { void ScaryPotterJackExplode(int,int) {} };
struct App {
    GameScenes mGameScene=SCENE_PLAYING;
    GameMode mGameMode=GAMEMODE_ADVENTURE;
    void PlayFoley(FoleyType) {}
    void PlaySample(int) {}
    void AddPvzpParticle(float,float,int,ParticleEffect) {}
    bool IsScaryPotterLevel() { return false; }
    bool IsWallnutBowlingLevel() { return false; }
    Reanimation body;
    Reanimation* ReanimationGet(ReanimationID) { return &body; }
    Reanimation* ReanimationTryToGet(ReanimationID) { return &body; }
};
int RandRangeFloat(float low,float) { return static_cast<int>(low); }
void AttachmentUpdateAndMove(AttachmentID,float,float) {}
struct Board {
    App app; App* mApp=&app;
    Challenge challenge; Challenge* mChallenge=&challenge;
    bool award=false;
    int sun=50, mPlantsEaten=0, mFogBlownCountDown=0, smallBlasts=0, lastRadius=0, mMainCounter=0;
    std::vector<Zombie*> mZombies;
    std::vector<Plant*> mPlants;
    bool HasLevelAwardDropped() const { return award; }
    void AddSunMoney(int amount) { sun+=amount; }
    void GrantPlantSun(Plant*,SeedType,SeedType=SEED_NONE);
    int GridToPixelX(int col,int) { return 80+80*col; }
    int PixelToGridXKeepOnBoard(int x,int) { return std::clamp((x-80)/80,0,8); }
    static int MakeRenderOrder(RenderLayer,int,int) { return 0; }
    void ShakeBoard(int,int) {}
    GridItem* GetLadderAt(int,int) { return nullptr; }
    Plant* GetFlowerPotAt(int,int) { return nullptr; }
    Plant* GetTopPlantAt(int,int,PlantPriority) { return nullptr; }
    void KillAllZombiesInRadius(int,int,int,int,int,bool,int) { ++smallBlasts; }
    void KillAllPlantsInRadius(int,int,int radius) { lastRadius=radius; }
};
struct Zombie {
    Board* mBoard; App* mApp;
    ZombieType mZombieType=ZOMBIE_NORMAL;
    ZombiePhase mZombiePhase=PHASE_ZOMBIE_NORMAL;
    ZombieHeight mZombieHeight=HEIGHT_ZOMBIE_NORMAL;
    bool mDead=false, dying=false, mMindControlled=false, mHasHead=true, mHasArm=true;
    bool mCataclysmJackExploding=false, onBoard=true, variant=false, contact=false, immune=false;
    int mFromWave=1, mCataclysmJackDeaths=0, mCataclysmJackCountdown=0;
    int mCataclysmJackDeathAnimation=0;
    int mCataclysmFlightDuration=0;
    ReanimationID mBodyReanimID=REANIMATIONID_NULL;
    std::string animation;
    int mBodyHealth=270,mBodyMaxHealth=270,mPhaseCounter=1,mJustGotShotCounter=0;
    int mX=300,mY=200,mWidth=80,mHeight=80,mRow=2,mTargetCol=3,mChilledCounter=0;
    int hits=0,damage=0,animUpdates=0,loot=0;
    int mButteredCounter=0,mIceTrapCounter=0,stunRemovals=0;
    bool propeller=true,soundStopped=false;
    ReanimationID mSpecialHeadReanimID=REANIMATIONID_NULL;
    float mPosX=300,mPosY=200,mCataclysmFlightStartX=100,mCataclysmFlightEndX=200;
    float mCataclysmJumpOffsetX=15;
    AttachmentID mAttachmentID=ATTACHMENTID_NULL;
    explicit Zombie(Board& b):mBoard(&b),mApp(b.mApp) {}
    bool IsDeadOrDying() { return mDead||dying; }
    bool IsOnBoard() { return onBoard; }
    bool EffectedByDamage(int) { return !immune; }
    Rect GetZombieRect() { return {mX,mY,40,80}; }
    bool IsChilled() { return mChilledCounter>0; }
    bool IsBobsledTeamWithSled() { return mZombieType==ZOMBIE_BOBSLED; }
    void StopEating() {}
    void StopZombieSound() { soundStopped=true; }
    void UpdateAnimSpeed() { ++animUpdates; }
    void UpdateReanim() {}
    void PlayZombieReanim(const char* name,ReanimLoopType,int,float) { animation=name; mApp->body.mLoopCount=0; }
    void StartWalkAnim(int) { animation="anim_walk"; mApp->body.mLoopCount=0; }
    Plant* FindPlantTarget(ZombieAttackType) { return contact?reinterpret_cast<Plant*>(this):nullptr; }
    bool HasCataclysmJackDeathBlast() const;
    bool TryCataclysmJackDeath(unsigned=0,bool=false);
    void StartCataclysmJackDeathAnimation(int);
    void ExplodeCataclysmJack(bool);
    bool UpdateCataclysmJackCountdown();
    void DrawCataclysmJackLives(Graphics*);
    void UpdateZombieJackInTheBox();
    void ApplyBloverGust();
    void ApplyStun(int);
    bool IsImmobilizied();
    static bool IsZombotany(ZombieType type) { return type==ZOMBIE_PEA_HEAD || type==ZOMBIE_GATLING_HEAD; }
    void BalloonPropellerHatSpin(bool spinning) { propeller=spinning; }
    void RemoveButter() { ++stunRemovals; propeller=true; soundStopped=false; }
    void TickStun() {
""" + block(block(zombie, "void Zombie::UpdatePlaying()"), "if (mButteredCounter > 0)") + r"""
    }
    void UpdateDamageStates(unsigned);
    bool CanLoseBodyParts() { return true; }
    void DropArm(unsigned) { mHasArm=false; }
    void DropHead(unsigned) { mHasHead=false; }
    void DropLoot() { ++loot; }
    void DieNoLoot() { if(!TryCataclysmJackDeath()) mDead=true; }
    void DieWithLoot(unsigned flags=0) { if(!TryCataclysmJackDeath(flags)) { mDead=true; ++loot; } }
    void PlayDeathAnim(unsigned flags) { if(!TryCataclysmJackDeath(flags)) mDead=true; }
    int GetBodyDamageIndex() { return 0; }
    void TakeBodyDamage(int,unsigned);
    void TakeDamage(int amount,unsigned flags) {
        if(mCataclysmJackExploding || mCataclysmJackDeathAnimation>0) return;
        ++hits; damage+=amount;
        if(mZombiePhase==PHASE_BALLOON_FLYING && !(flags&(1U<<DAMAGE_BYPASSES_BALLOON)))
            mZombiePhase=PHASE_BALLOON_POPPING;
        if(mZombieType==ZOMBIE_JACK_IN_THE_BOX) TakeBodyDamage(amount,flags);
    }
    void ApplyBurn(int amount=1800,unsigned flags=18U);
    bool mBlowingAway=false;
    void TickBlowAway() {
        mX=static_cast<int>(mPosX);
""" + block(block(zombie, "void Zombie::UpdateZombiePosition()"), "if (mBlowingAway)") + r"""
    }
    float VehicleSpeed();
};
struct Plant {
    Board* mBoard; App* mApp;
    SeedType mSeedType=SEED_PUMPKINSHELL;
    SeedType mImitaterType=SEED_NONE;
    int mRecentlyEatenCountdown=0,mEatenFlashCountdown=0;
    int mPlantHealth=4000,mPlantCol=3,mRow=2,mX=320,mY=200,mRenderOrder=0;
    bool mDead=false,mSquished=false,inPlay=true,onBoard=true;
    PlantOnBungeeState mOnBungeeState=NOT_ON_BUNGEE;
    ReanimationID mBodyReanimID=REANIMATIONID_NULL;
    explicit Plant(Board& b):mBoard(&b),mApp(b.mApp) {}
    bool IsInPlay() { return inPlay; }
    bool IsPumpkinShell() const;
    bool NotOnGround() { return mDead||mSquished; }
    bool IsOnBoard() { return onBoard; }
    static bool IsFlying(SeedType) { return false; }
    int DamageWithScaredyPulse(int damage) const { return damage; }
    void KillTangleKelpTargets() {}
    void RemoveEffects() {}
    void RollDestroyedWallnut() { assert(false); }
    void ExplodePumpkin();
    void BlowAwayFliers();
    void Die();
    void Crush();
};
namespace Cataclysm {
bool HasZombieAbilities(const Board* b) { return b->app.mGameMode==GAMEMODE_ADVENTURE; }
bool IsDay(const Board*) { return false; }
const Variant* ActiveVariant(const Zombie& z) { static Variant variant{}; return z.variant?&variant:nullptr; }
}
void Board::GrantPlantSun(Plant* aPlant,SeedType theSeedType,SeedType theImitaterType) {
""" + planting + "\n}\n"
harness += "\n".join(block(abilities, marker) for marker in (
    "bool Zombie::HasCataclysmJackDeathBlast()", "bool Zombie::TryCataclysmJackDeath(",
    "void Zombie::StartCataclysmJackDeathAnimation(",
    "void Zombie::ExplodeCataclysmJack(", "bool Zombie::UpdateCataclysmJackCountdown()",
    "void Zombie::DrawCataclysmJackLives(",
))
harness += "\n".join(block(plant, marker) for marker in (
    "bool Plant::IsPumpkinShell()", "bool PlantHazard::Protect(Plant*", "bool PlantHazard::Protect(int",
))
harness += "\n" + block(zombie, "void Zombie::ApplyBloverGust()")
harness += "\n" + block(zombie, "void Zombie::ApplyStun(")
harness += "\n" + block(zombie, "bool Zombie::IsImmobilizied()")
harness += "\n" + block(zombie, "void Zombie::UpdateZombieJackInTheBox()")
harness += "\n" + block(zombie, "void Zombie::UpdateDamageStates(")
harness += "\nvoid Zombie::ApplyBurn(int theDamage,unsigned theDamageFlags) {\n" + block(
    block(zombie, "void Zombie::ApplyBurn("), "if (HasCataclysmJackDeathBlast())") + "\nTakeDamage(theDamage,18U);\n}\n"
harness += "\nvoid RadiusDamage(Zombie* aZombie,bool theBurn,int theDamage,unsigned theDamageFlags) {\n" + radius_damage + "\n}\n"
harness += "\nvoid Zombie::TakeBodyDamage(int theDamage,unsigned theDamageFlags) {\n" + body_damage + r"""
    UpdateDamageStates(theDamageFlags);
    if(mBodyHealth<=0) PlayDeathAnim(theDamageFlags);
}
"""
movement = block(zombie, "else if (mZombieType == ZombieType::ZOMBIE_ZAMBONI || mZombiePhase == ZombiePhase::PHASE_DIGGER_TUNNELING")
harness += "\nfloat Zombie::VehicleSpeed() { float aSpeed=0,aMultiplier=1; float mVelX=2;\n" + movement.replace("else if", "if", 1) + "\nreturn aSpeed;\n}\n"
harness += "\n".join(block(plant, marker) for marker in (
    "void Plant::BlowAwayFliers()", "void Plant::ExplodePumpkin()", "void Plant::Die()",
))
harness += "\nvoid Plant::Crush() {\nif(PlantHazard(mBoard).Protect(this)) return;\n" + block(block(plant, "void Plant::Squish()"),
    "if (mSeedType == SEED_PUMPKINSHELL") + "\n}\n"
harness += r"""
struct Reader { std::vector<int> data; size_t pos=0; bool AtEnd() { return pos==data.size(); } };
struct Context {
    bool mReading=false,mFailed=false; Reader reader; Reader* mReader=&reader;
    void SyncInt32(int& value) {
        if(mReading) { assert(!reader.AtEnd()); value=reader.data[reader.pos++]; }
        else reader.data.push_back(value);
    }
};
void SyncJack(Context& theContext,Zombie& theZombie) {
""" + jack_save + r"""
}
void SyncStun(Context& theContext,Zombie& theZombie) {
""" + next(line for line in save.splitlines() if "SyncInt32(theZombie.mButteredCounter)" in line) + r"""
}
int main() {
    {
        Board b; Plant p(b); Zombie z(b); b.mZombies={&z};
        b.GrantPlantSun(&p,SEED_PLANTERN);
        for(int tick=0;tick<75;++tick) z.TickStun();
        Context saved; SyncStun(saved,z);
        Zombie resumed(b); Context loaded; loaded.mReading=true; loaded.reader.data=saved.reader.data;
        SyncStun(loaded,resumed);
        assert(resumed.mButteredCounter==125);
        for(int tick=0;tick<124;++tick) { resumed.TickStun(); assert(resumed.IsImmobilizied()); }
        resumed.TickStun(); assert(!resumed.IsImmobilizied() && resumed.damage==0);
    }
    for(bool copy:{false,true}) {
        Board b; Plant plantern(b); plantern.mSeedType=copy?SEED_IMITATER:SEED_PLANTERN;
        std::vector<Zombie> targets;
        targets.reserve(NUM_ZOMBIE_TYPES);
        for(int type=ZOMBIE_NORMAL;type<NUM_ZOMBIE_TYPES;++type) {
            targets.emplace_back(b); targets.back().mZombieType=static_cast<ZombieType>(type);
            b.mZombies.push_back(&targets.back());
        }
        Zombie offRight(b),offLeft(b),friendly(b),dead(b),dying(b),preview(b),cargo(b),longer(b);
        offRight.mX=800; offLeft.mX=-40; friendly.mMindControlled=true;
        dead.mDead=true; dying.dying=true; preview.onBoard=false;
        cargo.mZombieHeight=HEIGHT_GETTING_BUNGEE_DROPPED; longer.mButteredCounter=350;
        for(auto* z:{&offRight,&offLeft,&friendly,&dead,&dying,&preview,&cargo,&longer}) b.mZombies.push_back(z);
        b.GrantPlantSun(&plantern,plantern.mSeedType,copy?SEED_PLANTERN:SEED_NONE);
        for(auto& z:targets) {
            assert(z.mButteredCounter==200 && z.IsImmobilizied());
            assert(z.damage==0 && z.mChilledCounter==0 && z.soundStopped);
            if(z.mZombieType==ZOMBIE_BALLOON) assert(!z.propeller);
            for(int tick=0;tick<199;++tick) { z.TickStun(); assert(z.IsImmobilizied()); }
            z.TickStun(); assert(!z.IsImmobilizied() && z.stunRemovals==1);
        }
        for(auto* z:{&offRight,&offLeft,&friendly,&dead,&dying,&preview,&cargo})
            assert(z->mButteredCounter==0);
        assert(longer.mButteredCounter==350 && b.sun==50);
    }
    for(int invalid=0;invalid<4;++invalid) {
        Board b; Plant p(b); Zombie z(b); b.mZombies={&z};
        if(invalid==0) b.app.mGameScene=SCENE_LEVEL_INTRO;
        if(invalid==1) b.app.mGameMode=GAMEMODE_CHALLENGE_ZEN_GARDEN;
        if(invalid==2) p.mDead=true;
        if(invalid==3) p.inPlay=false;
        b.GrantPlantSun(&p,SEED_PLANTERN);
        assert(z.mButteredCounter==0);
    }
    for(bool copy:{false,true}) {
        Board b; Plant sea(b); sea.mSeedType=copy?SEED_IMITATER:SEED_SEASHROOM;
        b.GrantPlantSun(&sea,sea.mSeedType,copy?SEED_SEASHROOM:SEED_NONE);
        assert(b.sun==400);
        b.app.mGameScene=SCENE_LEVEL_INTRO;
        b.GrantPlantSun(&sea,sea.mSeedType,SEED_SEASHROOM); assert(b.sun==400);
        b.app.mGameScene=SCENE_PLAYING; b.app.mGameMode=GAMEMODE_CHALLENGE_ZEN_GARDEN;
        b.GrantPlantSun(&sea,sea.mSeedType,SEED_SEASHROOM); assert(b.sun==400);
    }
    {
        Board b; Plant blover(b); Zombie normal(b),vehicle(b),jumper(b),offscreen(b),friendly(b),dead(b),balloon(b),cargo(b);
        vehicle.mZombieType=ZOMBIE_ZAMBONI;
        jumper.mZombiePhase=PHASE_DOLPHIN_IN_JUMP; jumper.mChilledCounter=800;
        offscreen.mX=850; friendly.mMindControlled=true; dead.mDead=true;
        balloon.mZombieType=ZOMBIE_BALLOON; balloon.mZombiePhase=PHASE_BALLOON_FLYING;
        cargo.mZombieHeight=HEIGHT_GETTING_BUNGEE_DROPPED;
        b.mZombies={&normal,&vehicle,&jumper,&offscreen,&friendly,&dead,&balloon,&cargo};
        blover.BlowAwayFliers();
        for(auto* z:{&normal,&vehicle,&jumper,&balloon}) {
            assert(z->mPosX==380 && z->mX==380 && z->damage==80);
            assert(z->mChilledCounter>=500 && z->animUpdates==1);
            assert(z->mCataclysmFlightStartX==180 && z->mCataclysmFlightEndX==280);
        }
        assert(jumper.mCataclysmJumpOffsetX==95 && jumper.mChilledCounter==800);
        assert(vehicle.VehicleSpeed()==1);
        for(auto* z:{&offscreen,&friendly,&dead,&cargo}) assert(z->damage==0 && z->mPosX==300);
        assert(balloon.mBlowingAway && balloon.mZombiePhase==PHASE_BALLOON_FLYING && b.mFogBlownCountDown==4000);
    }
    for(auto phase:{PHASE_BALLOON_FLYING,PHASE_BALLOON_POPPING,PHASE_BALLOON_WALKING}) {
        for(bool variant:{false,true}) {
            Board b; Plant blover(b); Zombie balloon(b);
            balloon.mZombieType=ZOMBIE_BALLOON; balloon.mZombiePhase=phase; balloon.variant=variant;
            b.mZombies={&balloon};
            blover.BlowAwayFliers();
            assert(balloon.mBlowingAway==(phase==PHASE_BALLOON_FLYING) && balloon.mZombiePhase==phase);
            assert(balloon.damage==80 && balloon.mPosX==380 && balloon.mChilledCounter==500);
            if(phase==PHASE_BALLOON_FLYING) {
                for(int tick=0;!balloon.mDead;++tick) {
                    assert(tick<100); balloon.TickBlowAway();
                }
                assert(balloon.loot==1 && balloon.mZombiePhase==PHASE_BALLOON_FLYING);
            }
        }
        Board b; b.app.mGameMode=GAMEMODE_SURVIVAL_NORMAL_STAGE_1;
        Plant blover(b); Zombie balloon(b);
        balloon.mZombieType=ZOMBIE_BALLOON; balloon.mZombiePhase=phase; b.mZombies={&balloon};
        blover.BlowAwayFliers();
        assert(balloon.mBlowingAway==(phase==PHASE_BALLOON_FLYING));
        assert(balloon.damage==0 && balloon.mPosX==300 && b.mFogBlownCountDown==4000);
    }
    for(bool variant:{false,true}) for(int state=0;state<6;++state) {
        Board b; Plant blover(b); Zombie balloon(b);
        balloon.mZombieType=ZOMBIE_BALLOON; balloon.mZombiePhase=PHASE_BALLOON_FLYING;
        balloon.variant=variant;
        if(state==0) { balloon.mX=900; balloon.mPosX=900; }
        balloon.mMindControlled=state==1;
        balloon.mDead=state==2;
        balloon.dying=state==3;
        balloon.onBoard=state!=4;
        if(state==5) balloon.mZombieHeight=HEIGHT_GETTING_BUNGEE_DROPPED;
        b.mZombies={&balloon}; blover.BlowAwayFliers();
        assert(balloon.mBlowingAway==(state==0));
        assert(balloon.damage==0);
        if(state==0) {
            balloon.TickBlowAway(); assert(balloon.mDead && balloon.loot==1);
        }
    }
    for(bool crushed:{false,true}) {
        Board b; Plant pumpkin(b);
        Zombie left(b),right(b),outside(b),otherLane(b),immune(b);
        left.mX=220; right.mX=420; outside.mX=460; otherLane.mRow=3; immune.immune=true;
        b.mZombies={&left,&right,&outside,&otherLane,&immune};
        b.mPlants={&pumpkin}; pumpkin.mPlantHealth=5000;
        if(crushed) {
            pumpkin.Crush();
            assert(!pumpkin.mDead && pumpkin.mPlantHealth==2500 && left.damage==0);
            pumpkin.Crush();
        } else { pumpkin.mPlantHealth=0; pumpkin.Die(); }
        assert(pumpkin.mDead && left.damage==1800 && right.damage==1800);
        assert(outside.damage==0 && otherLane.damage==0 && immune.damage==0);
        pumpkin.Die(); assert(left.hits==1);
        Plant shoveled(b); shoveled.Die(); assert(left.hits==1);
    }
    for(bool contact:{false,true}) {
        Board b; Zombie jack(b); jack.mZombieType=ZOMBIE_JACK_IN_THE_BOX;
        jack.mZombiePhase=PHASE_JACK_IN_THE_BOX_RUNNING;
        jack.contact=contact; jack.mPhaseCounter=0;
        Graphics graphics; boxes.clear(); jack.DrawCataclysmJackLives(&graphics); assert(boxes.empty());
        for(int tick=0;tick<10;++tick) jack.UpdateZombieJackInTheBox();
        assert(jack.mCataclysmJackDeaths==0 && b.smallBlasts==0);
        jack.TakeBodyDamage(200,0U);
        assert(jack.mHasHead && jack.mHasArm && jack.mBodyHealth==70);
        jack.TakeBodyDamage(70,0U);
        assert(!jack.mDead && jack.animation=="anim_death");
        assert(jack.mCataclysmJackDeathAnimation==1 && jack.mCataclysmJackCountdown==0);
        assert(b.smallBlasts==0 && jack.loot==0);
        Context pending; SyncJack(pending,jack);
        Zombie resumed(b); resumed.mZombieType=ZOMBIE_JACK_IN_THE_BOX;
        resumed.mZombiePhase=PHASE_JACK_IN_THE_BOX_POPPING;
        Context load; load.mReading=true; load.reader.data=pending.reader.data;
        SyncJack(load,resumed);
        assert(!load.mFailed && resumed.mCataclysmJackDeathAnimation==1);
        resumed.TakeDamage(9999,0U); resumed.DieWithLoot();
        assert(resumed.hits==0 && resumed.loot==0 && !resumed.mDead);
        for(int tick=0;tick<200;++tick) assert(!resumed.UpdateCataclysmJackCountdown());
        assert(b.smallBlasts==0 && !resumed.mDead);
        b.app.body.mLoopCount=1; b.app.mGameScene=SCENE_LEVEL_INTRO;
        assert(!resumed.UpdateCataclysmJackCountdown() && b.smallBlasts==0);
        b.app.mGameScene=SCENE_PLAYING;
        assert(resumed.UpdateCataclysmJackCountdown() && resumed.mDead && resumed.loot==1);
        assert(b.smallBlasts==1 && b.lastRadius==90);
        assert(resumed.mCataclysmJackDeaths==4 && resumed.mCataclysmJackCountdown==0);
        assert(resumed.mCataclysmJackDeathAnimation==0 && !resumed.TryCataclysmJackDeath());
        for(int tick=0;tick<600;++tick) assert(!resumed.UpdateCataclysmJackCountdown());
        assert(b.smallBlasts==1 && resumed.loot==1);
        Context deadSave; SyncJack(deadSave,resumed); assert(!deadSave.mFailed);
    }
    {
        Board b; Zombie doom(b); doom.mZombieType=ZOMBIE_JACK_IN_THE_BOX; doom.variant=true;
        doom.mZombiePhase=PHASE_JACK_IN_THE_BOX_RUNNING; doom.contact=true;
        doom.mBodyHealth=100; doom.mBodyMaxHealth=351;
        doom.UpdateZombieJackInTheBox();
        assert(b.smallBlasts==1 && b.lastRadius==155 && doom.mCataclysmJackDeaths==1);
        assert(doom.mBodyHealth==351 && !doom.mDead && doom.loot==0);
        assert(doom.mCataclysmJackDeathAnimation==0 && doom.animation=="anim_walk");
        doom.contact=false;
        for(int tick=0;tick<20;++tick) doom.UpdateZombieJackInTheBox();
        assert(b.smallBlasts==1 && doom.mCataclysmJackDeaths==1);
        Context saved; SyncJack(saved,doom);
        Zombie restored=doom;
        Context load; load.mReading=true; load.reader.data=saved.reader.data; SyncJack(load,restored);
        assert(!load.mFailed && restored.mCataclysmJackDeaths==1);
        restored.TakeBodyDamage(351,0U);
        assert(restored.mCataclysmJackDeaths==2 && restored.mCataclysmJackDeathAnimation==1);
        b.app.body.mLoopCount=1; restored.UpdateCataclysmJackCountdown();
        assert(b.smallBlasts==2 && restored.mCataclysmJackDeathAnimation==0);
        restored.contact=true; restored.UpdateZombieJackInTheBox();
        assert(restored.mCataclysmJackDeaths==3 && restored.mCataclysmJackCountdown==500);
        assert(b.smallBlasts==2 && restored.animation=="anim_idle");
        for(int tick=0;tick<20;++tick) restored.UpdateZombieJackInTheBox();
        assert(restored.mCataclysmJackCountdown==500 && b.smallBlasts==2);
    }
    for(int excluded=0;excluded<6;++excluded) {
        Board b; Zombie doom(b); doom.mZombieType=ZOMBIE_JACK_IN_THE_BOX; doom.variant=true;
        doom.mZombiePhase=PHASE_JACK_IN_THE_BOX_RUNNING; doom.contact=true;
        if(excluded==0) doom.mButteredCounter=200;
        if(excluded==1) doom.mZombieHeight=HEIGHT_GETTING_BUNGEE_DROPPED;
        if(excluded==2) doom.mCataclysmFlightDuration=50;
        if(excluded==3) b.app.mGameScene=SCENE_LEVEL_INTRO;
        if(excluded==4) doom.mMindControlled=true;
        if(excluded==5) doom.mFromWave=-1;
        doom.UpdateZombieJackInTheBox();
        assert(doom.mCataclysmJackDeaths==0 && b.smallBlasts==0);
    }
    for(int row:{0,2,5}) for(int col:{0,3,8}) {
        Board b; Zombie doom(b); doom.mZombieType=ZOMBIE_JACK_IN_THE_BOX; doom.variant=true;
        doom.mZombiePhase=PHASE_JACK_IN_THE_BOX_RUNNING;
        doom.mRow=row; doom.mX=b.GridToPixelX(col,row)-20;
        doom.mBodyHealth=doom.mBodyMaxHealth=351;
        Graphics graphics;
        boxes.clear(); doom.DrawCataclysmJackLives(&graphics); assert(boxes.size()==3);
        const auto firstBox=boxes.front(); b.mMainCounter=90;
        boxes.clear(); doom.DrawCataclysmJackLives(&graphics);
        assert(boxes.size()==3 && boxes.front()!=firstBox);
        for(int life=1;life<=3;++life) {
            doom.mPhaseCounter=0; doom.contact=false;
            doom.UpdateZombieJackInTheBox();
            assert(b.smallBlasts==life-1 && doom.mCataclysmJackCountdown==0);
            doom.TakeBodyDamage(351,0U);
            assert(!doom.mDead && doom.mBodyHealth==351 && doom.mHasHead && doom.loot==0);
            assert(doom.mCataclysmJackDeaths==life);
            boxes.clear(); doom.DrawCataclysmJackLives(&graphics); assert(boxes.size()==3-life);
            if(life==3) break;
            assert(doom.mCataclysmJackDeathAnimation==1 && doom.animation=="anim_death");
            Context save; SyncJack(save,doom);
            Zombie restored=doom;
            Context load; load.mReading=true; load.reader.data=save.reader.data;
            SyncJack(load,restored); assert(!load.mFailed);
            doom=restored;
            doom.TakeDamage(9999,0U); doom.DieWithLoot();
            assert(doom.mCataclysmJackDeaths==life && !doom.mDead && doom.loot==0);
            for(int tick=0;tick<200;++tick) assert(!doom.UpdateCataclysmJackCountdown());
            assert(b.smallBlasts==life-1);
            b.app.body.mLoopCount=1;
            assert(!doom.UpdateCataclysmJackCountdown());
            assert(b.smallBlasts==life && b.lastRadius==155 && !doom.mDead && doom.loot==0);
            assert(doom.mZombiePhase==PHASE_JACK_IN_THE_BOX_RUNNING && doom.animation=="anim_walk");
            Context walkSave; SyncJack(walkSave,doom);
            Context walkLoad; walkLoad.mReading=true; walkLoad.reader.data=walkSave.reader.data;
            SyncJack(walkLoad,doom); assert(!walkLoad.mFailed && doom.mCataclysmJackDeaths==life);
        }
        assert(doom.mCataclysmJackCountdown==500 && doom.mCataclysmJackDeathAnimation==0);
        assert(doom.animation=="anim_idle" && b.smallBlasts==2);
        doom.mChilledCounter=900;
        for(int tick=0;tick<123;++tick) assert(!doom.UpdateCataclysmJackCountdown());
        Context bombSave; SyncJack(bombSave,doom);
        Context bombLoad; bombLoad.mReading=true; bombLoad.reader.data=bombSave.reader.data;
        SyncJack(bombLoad,doom);
        assert(!bombLoad.mFailed && doom.mCataclysmJackCountdown==377);
        Zombie defused=doom;
        defused.TakeBodyDamage(351,0U);
        assert(defused.mCataclysmJackCountdown==0 && defused.mCataclysmJackDeathAnimation==3);
        Context defuseSave; SyncJack(defuseSave,defused);
        Context defuseLoad; defuseLoad.mReading=true; defuseLoad.reader.data=defuseSave.reader.data;
        SyncJack(defuseLoad,defused); assert(!defuseLoad.mFailed);
        b.app.body.mLoopCount=1;
        assert(defused.UpdateCataclysmJackCountdown() && defused.mDead && b.smallBlasts==2);
        std::deque<Plant> plants;
        for(int r=0;r<6;++r) for(int c=0;c<9;++c) {
            plants.emplace_back(b); auto& p=plants.back(); p.mSeedType=SEED_PEASHOOTER;
            p.mRow=r; p.mPlantCol=c; b.mPlants.push_back(&p);
        }
        std::deque<Zombie> targets;
        for(int r=0;r<6;++r) for(int c=0;c<9;++c) {
            targets.emplace_back(b); auto& z=targets.back();
            z.mRow=r; z.mX=b.GridToPixelX(c,r); b.mZombies.push_back(&z);
        }
        b.mZombies.push_back(&doom);
        for(int tick=0;tick<376;++tick) assert(!doom.UpdateCataclysmJackCountdown());
        assert(doom.mCataclysmJackCountdown==1 && b.mPlantsEaten==0);
        assert(!doom.UpdateCataclysmJackCountdown());
        assert(doom.mCataclysmJackDeathAnimation==2 && !doom.mDead && b.mPlantsEaten==0);
        Context finalSave; SyncJack(finalSave,doom);
        Context finalLoad; finalLoad.mReading=true; finalLoad.reader.data=finalSave.reader.data;
        SyncJack(finalLoad,doom); assert(!finalLoad.mFailed);
        b.app.body.mLoopCount=1;
        assert(doom.UpdateCataclysmJackCountdown() && doom.mDead && doom.loot==1);
        int killed=0;
        for(auto& p:plants) {
            assert(p.mDead==(std::abs(p.mRow-row)<=2 && std::abs(p.mPlantCol-col)<=2));
            killed+=p.mDead;
        }
        assert(b.mPlantsEaten==killed && killed==(row==2?5:3)*(col==3?5:3));
        for(auto& z:targets)
            assert(z.damage==((std::abs(z.mRow-row)<=2 && std::abs(b.PixelToGridXKeepOnBoard(z.mX,z.mY)-col)<=2)?1800:0));
        assert(b.smallBlasts==2 && doom.mCataclysmJackCountdown==0);
    }
    constexpr unsigned instant=1U<<DAMAGE_INSTANT_USE_PLANT;
    for(int deaths:{0,1,2,3}) for(int path:{0,1,2}) {
        Board b; Zombie doom(b); doom.mZombieType=ZOMBIE_JACK_IN_THE_BOX; doom.variant=true;
        doom.mZombiePhase=PHASE_JACK_IN_THE_BOX_RUNNING;
        doom.mCataclysmJackDeaths=deaths; doom.mCataclysmJackCountdown=deaths==3?500:0;
        if(path==0) doom.TakeBodyDamage(1800,18U|instant);
        else if(path==1) RadiusDamage(&doom,true,1800,instant);
        else doom.DieWithLoot(instant);
        assert(doom.mDead && doom.mCataclysmJackDeaths==4 && doom.mCataclysmJackCountdown==0);
        assert(doom.mCataclysmJackDeathAnimation==0 && b.smallBlasts==0 && b.mPlantsEaten==0);
        for(int tick=0;tick<600;++tick) assert(!doom.UpdateCataclysmJackCountdown());
    }
    for(int deaths:{0,1,2,3}) {
        Board b; Zombie doom(b); doom.mZombieType=ZOMBIE_JACK_IN_THE_BOX; doom.variant=true;
        doom.mZombiePhase=PHASE_JACK_IN_THE_BOX_RUNNING;
        doom.mCataclysmJackDeaths=deaths; doom.mCataclysmJackCountdown=deaths==3?500:0;
        doom.TakeBodyDamage(20,instant);
        assert(!doom.mDead && doom.mCataclysmJackDeaths==deaths);
        doom.TakeBodyDamage(250,0U);
        assert(!doom.mDead);
        assert(doom.mCataclysmJackDeathAnimation==(deaths<2?1:(deaths==3?3:0)));
        assert(doom.mCataclysmJackCountdown==(deaths==2?500:0));
    }
    for(unsigned flags:{18U,1U<<DAMAGE_INSTANT_USE_PLANT}) {
        Board b; Zombie ordinary(b); ordinary.mZombieType=ZOMBIE_JACK_IN_THE_BOX;
        ordinary.mZombiePhase=PHASE_JACK_IN_THE_BOX_RUNNING;
        ordinary.ApplyBurn(1800,flags);
        assert(!ordinary.mDead && ordinary.mCataclysmJackDeathAnimation==1);
        b.app.body.mLoopCount=1;
        assert(ordinary.UpdateCataclysmJackCountdown() && ordinary.mDead && b.smallBlasts==1);
    }
    for(int deaths:{0,1,2}) for(int deathPath:{0,1,2}) {
        Board b; Zombie jack(b); jack.mZombieType=ZOMBIE_JACK_IN_THE_BOX;
        jack.mZombiePhase=PHASE_JACK_IN_THE_BOX_RUNNING;
        Context load; load.mReading=true; load.reader.data={deaths,0};
        SyncJack(load,jack); assert(!load.mFailed);
        if(deathPath==0) jack.DieNoLoot();
        else if(deathPath==1) jack.DieWithLoot();
        else jack.PlayDeathAnim(0U);
        assert(!jack.mDead && jack.mCataclysmJackDeathAnimation==1);
        b.app.body.mLoopCount=1;
        assert(jack.UpdateCataclysmJackCountdown() && jack.mDead && jack.loot==1);
        assert(b.smallBlasts==1 && jack.mCataclysmJackCountdown==0);
    }
    for(int deaths:{1,2}) {
        Board b; Zombie jack(b); jack.mZombieType=ZOMBIE_JACK_IN_THE_BOX;
        jack.mZombiePhase=PHASE_JACK_IN_THE_BOX_POPPING;
        Context load; load.mReading=true; load.reader.data={deaths,0,1};
        SyncJack(load,jack); assert(!load.mFailed);
        b.app.body.mLoopCount=1;
        assert(jack.UpdateCataclysmJackCountdown() && jack.mDead && b.smallBlasts==1);
        assert(jack.mCataclysmJackDeaths==4 && jack.mCataclysmJackCountdown==0);
    }
    {
        Board b; Zombie jack(b); jack.mZombieType=ZOMBIE_JACK_IN_THE_BOX;
        jack.mZombiePhase=PHASE_JACK_IN_THE_BOX_RUNNING;
        Context reader; reader.mReading=true; reader.reader.data={3,500,0};
        SyncJack(reader,jack); assert(!reader.mFailed && jack.mCataclysmJackCountdown==500);
        Zombie restored=jack;
        restored.TakeBodyDamage(270,0U);
        assert(!restored.mDead && restored.mBodyHealth>0 && restored.mCataclysmJackCountdown==0 && restored.animation=="anim_death");
        b.app.body.mLoopCount=1;
        assert(restored.UpdateCataclysmJackCountdown() && restored.mDead);
        assert(b.smallBlasts==0);
        for(int tick=0;tick<600;++tick) assert(!restored.UpdateCataclysmJackCountdown());
        b.app.mGameScene=SCENE_LEVEL_INTRO;
        assert(!jack.UpdateCataclysmJackCountdown() && jack.mCataclysmJackCountdown==500);
        b.app.mGameScene=SCENE_PLAYING;
        std::deque<Plant> plants;
        for(int row=0;row<6;++row) for(int col=0;col<9;++col) {
            plants.emplace_back(b); auto& p=plants.back(); p.mSeedType=SEED_PEASHOOTER;
            p.mRow=row; p.mPlantCol=col; b.mPlants.push_back(&p);
        }
        for(int tick=0;tick<499;++tick) assert(!jack.UpdateCataclysmJackCountdown());
        assert(b.mPlantsEaten==0 && jack.mCataclysmJackCountdown==1);
        assert(!jack.UpdateCataclysmJackCountdown() && !jack.mDead && jack.loot==0);
        assert(jack.animation=="anim_death" && jack.mCataclysmJackDeathAnimation==2 && b.mPlantsEaten==0);
        for(int tick=0;tick<200;++tick) assert(!jack.UpdateCataclysmJackCountdown());
        assert(!jack.mDead && b.mPlantsEaten==0);
        Context finalSave; SyncJack(finalSave,jack);
        Zombie finalRestored(b); finalRestored.mZombieType=ZOMBIE_JACK_IN_THE_BOX;
        finalRestored.mZombiePhase=PHASE_JACK_IN_THE_BOX_POPPING;
        Context finalLoad; finalLoad.mReading=true; finalLoad.reader.data=finalSave.reader.data;
        SyncJack(finalLoad,finalRestored);
        assert(!finalLoad.mFailed && finalRestored.mCataclysmJackDeathAnimation==2);
        b.app.body.mLoopCount=1; b.app.mGameScene=SCENE_LEVEL_INTRO;
        assert(!jack.UpdateCataclysmJackCountdown() && b.mPlantsEaten==0);
        b.app.mGameScene=SCENE_PLAYING;
        assert(jack.UpdateCataclysmJackCountdown() && jack.mDead && jack.loot==1);
        const int center=b.PixelToGridXKeepOnBoard(jack.mX+60,jack.mY);
        int killed=0;
        for(auto& p:plants) {
            assert(p.mDead==(std::abs(p.mRow-jack.mRow)<=2 && std::abs(p.mPlantCol-center)<=2));
            killed+=p.mDead;
        }
        assert(killed==25 && b.mPlantsEaten==25);
    }
    {
        Board b; Zombie jack(b); jack.mZombieType=ZOMBIE_JACK_IN_THE_BOX;
        jack.mZombiePhase=PHASE_JACK_IN_THE_BOX_RUNNING;
        jack.mZombiePhase=PHASE_ZOMBIE_NORMAL;
        assert(!jack.TryCataclysmJackDeath());
        jack.TakeBodyDamage(270,0U);
        assert(jack.mDead && b.smallBlasts==0 && jack.mCataclysmJackDeathAnimation==0);
        Zombie vanilla(b); vanilla.mZombieType=ZOMBIE_JACK_IN_THE_BOX;
        vanilla.mZombiePhase=PHASE_JACK_IN_THE_BOX_RUNNING;
        b.app.mGameMode=GAMEMODE_CHALLENGE_ZEN_GARDEN;
        assert(!vanilla.TryCataclysmJackDeath());
        b.app.mGameMode=GAMEMODE_ADVENTURE;
        Zombie popping(b); popping.mZombieType=ZOMBIE_JACK_IN_THE_BOX;
        popping.mZombiePhase=PHASE_JACK_IN_THE_BOX_POPPING;
        popping.UpdateZombieJackInTheBox();
        assert(popping.mCataclysmJackDeaths==0 && popping.mZombiePhase==PHASE_JACK_IN_THE_BOX_RUNNING);
        Context legacy; legacy.mReading=true; Zombie old(b); SyncJack(legacy,old);
        assert(!legacy.mFailed && old.mCataclysmJackDeaths==0);
        Context invalid; invalid.mReading=true; invalid.reader.data={3,501};
        SyncJack(invalid,old); assert(invalid.mFailed);
        for(auto data:{std::vector<int>{1,0,4},std::vector<int>{0,0,1},std::vector<int>{4,0,1}}) {
            Zombie corrupt(b); corrupt.mZombiePhase=PHASE_JACK_IN_THE_BOX_POPPING;
            Context bad; bad.mReading=true; bad.reader.data=data;
            SyncJack(bad,corrupt); assert(bad.mFailed);
        }
        Zombie oldPair(b); Context pair; pair.mReading=true; pair.reader.data={2,0};
        SyncJack(pair,oldPair); assert(!pair.mFailed && oldPair.mCataclysmJackDeathAnimation==0);
    }
    std::cout<<"Passed: Plantern/Imitater placement stuns every on-field hostile type for exactly 200 ticks without damage/slow, preserves longer stuns and excludes inactive/off-field targets; saved stun time resumes without a new pulse; instant Sea-shroom sun; boardwide Blover damage, push and slow; combat-only 1x3 Pumpkin blasts; regular Jack single-life; Doom Box two revivals, rotating life boxes, 500-tick defusable final bomb, clipped 5x5 plant/zombie blasts and save/resume; lethal instant-use damage/burn/execution bypass lives without sticky nonlethal attribution; legacy ordinary lives and armed bombs preserved.\n";
}
"""
with tempfile.TemporaryDirectory(prefix="utility-plants-jack-") as directory:
    executable = str(Path(directory) / "test")
    subprocess.run(
        ["c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness, text=True, check=True,
    )
    subprocess.run([executable], check=True)
