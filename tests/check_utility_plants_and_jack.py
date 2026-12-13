from pathlib import Path
import subprocess
import tempfile


root = Path(__file__).resolve().parents[1]
plant = (root / "src/Lawn/Plant.cpp").read_text()
board = (root / "src/Lawn/Board.cpp").read_text()
zombie = (root / "src/Lawn/Zombie.cpp").read_text()
abilities = (root / "src/Lawn/CataclysmZombie.cpp").read_text()
save = (root / "src/Lawn/System/SaveGame.cpp").read_text()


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
struct Reanimation { float mAnimRate=0; int mLoopCount=0; };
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
    ReanimationID mBodyReanimID=REANIMATIONID_NULL;
    std::string animation;
    int mBodyHealth=270,mBodyMaxHealth=270,mPhaseCounter=1,mJustGotShotCounter=0;
    int mX=300,mY=200,mWidth=80,mHeight=80,mRow=2,mTargetCol=3,mChilledCounter=0;
    int hits=0,damage=0,animUpdates=0,loot=0;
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
    void StopZombieSound() {}
    void UpdateAnimSpeed() { ++animUpdates; }
    void UpdateReanim() {}
    void PlayZombieReanim(const char* name,ReanimLoopType,int,float) { animation=name; mApp->body.mLoopCount=0; }
    void StartWalkAnim(int) { animation="anim_walk"; mApp->body.mLoopCount=0; }
    Plant* FindPlantTarget(ZombieAttackType) { return contact?reinterpret_cast<Plant*>(this):nullptr; }
    bool HasCataclysmJackDeathBlast() const;
    bool TryCataclysmJackDeath();
    void StartCataclysmJackDeathAnimation(int);
    void ExplodeCataclysmJack(bool);
    bool UpdateCataclysmJackCountdown();
    void UpdateZombieJackInTheBox();
    void ApplyBloverGust();
    void UpdateDamageStates(unsigned);
    bool CanLoseBodyParts() { return true; }
    void DropArm(unsigned) { mHasArm=false; }
    void DropHead(unsigned) { mHasHead=false; }
    void DropLoot() { ++loot; }
    void DieNoLoot() { if(!TryCataclysmJackDeath()) mDead=true; }
    void DieWithLoot() { if(!TryCataclysmJackDeath()) { mDead=true; ++loot; } }
    void PlayDeathAnim(unsigned) { if(!TryCataclysmJackDeath()) mDead=true; }
    int GetBodyDamageIndex() { return 0; }
    void TakeBodyDamage(int,unsigned);
    void TakeDamage(int amount,unsigned flags) {
        if(mCataclysmJackExploding || mCataclysmJackDeathAnimation>0) return;
        ++hits; damage+=amount;
        if(mZombiePhase==PHASE_BALLOON_FLYING && !(flags&(1U<<DAMAGE_BYPASSES_BALLOON)))
            mZombiePhase=PHASE_BALLOON_POPPING;
        if(mZombieType==ZOMBIE_JACK_IN_THE_BOX) TakeBodyDamage(amount,flags);
    }
    void ApplyBurn(int amount=1800) { TakeDamage(amount,18U); }
    bool mBlowingAway=false;
    float VehicleSpeed();
};
struct Plant {
    Board* mBoard; App* mApp;
    SeedType mSeedType=SEED_PUMPKINSHELL;
    int mPlantHealth=4000,mPlantCol=3,mRow=2,mX=320,mY=200,mRenderOrder=0;
    bool mDead=false,mSquished=false,inPlay=true,onBoard=true;
    PlantOnBungeeState mOnBungeeState=NOT_ON_BUNGEE;
    ReanimationID mBodyReanimID=REANIMATIONID_NULL;
    explicit Plant(Board& b):mBoard(&b),mApp(b.mApp) {}
    bool IsInPlay() { return inPlay; }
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
    "bool Zombie::HasCataclysmJackDeathBlast()", "bool Zombie::TryCataclysmJackDeath()",
    "void Zombie::StartCataclysmJackDeathAnimation(",
    "void Zombie::ExplodeCataclysmJack(", "bool Zombie::UpdateCataclysmJackCountdown()",
))
harness += "\n" + block(zombie, "void Zombie::ApplyBloverGust()")
harness += "\n" + block(zombie, "void Zombie::UpdateZombieJackInTheBox()")
harness += "\n" + block(zombie, "void Zombie::UpdateDamageStates(")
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
harness += "\nvoid Plant::Crush() {\n" + block(block(plant, "void Plant::Squish()"),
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
int main() {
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
        balloon.mZombiePhase=PHASE_BALLOON_FLYING;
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
    for(bool crushed:{false,true}) {
        Board b; Plant pumpkin(b);
        Zombie left(b),right(b),outside(b),otherLane(b),immune(b);
        left.mX=220; right.mX=420; outside.mX=460; otherLane.mRow=3; immune.immune=true;
        b.mZombies={&left,&right,&outside,&otherLane,&immune};
        if(crushed) pumpkin.Crush(); else { pumpkin.mPlantHealth=0; pumpkin.Die(); }
        assert(pumpkin.mDead && left.damage==1800 && right.damage==1800);
        assert(outside.damage==0 && otherLane.damage==0 && immune.damage==0);
        pumpkin.Die(); assert(left.hits==1);
        Plant shoveled(b); shoveled.Die(); assert(left.hits==1);
    }
    for(bool variant:{false,true}) for(bool contact:{false,true}) {
        Board b; Zombie jack(b); jack.mZombieType=ZOMBIE_JACK_IN_THE_BOX;
        jack.mZombiePhase=PHASE_JACK_IN_THE_BOX_RUNNING;
        jack.variant=variant; jack.contact=contact; jack.mPhaseCounter=0;
        for(int tick=0;tick<10;++tick) jack.UpdateZombieJackInTheBox();
        assert(jack.mCataclysmJackDeaths==0 && b.smallBlasts==0);
        jack.TakeBodyDamage(200,0U);
        assert(jack.mHasHead && jack.mHasArm && jack.mBodyHealth==70);
        jack.TakeBodyDamage(70,0U);
        assert(!jack.mDead && jack.animation=="anim_death");
        assert(jack.mCataclysmJackDeathAnimation==1 && jack.mCataclysmJackCountdown==0);
        assert(b.smallBlasts==0 && jack.loot==0);
        Context pending; SyncJack(pending,jack);
        Zombie resumed(b); resumed.mZombieType=ZOMBIE_JACK_IN_THE_BOX; resumed.variant=variant;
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
        assert(b.smallBlasts==1 && b.lastRadius==(variant?155:90));
        assert(resumed.mCataclysmJackDeaths==4 && resumed.mCataclysmJackCountdown==0);
        assert(resumed.mCataclysmJackDeathAnimation==0 && !resumed.TryCataclysmJackDeath());
        for(int tick=0;tick<600;++tick) assert(!resumed.UpdateCataclysmJackCountdown());
        assert(b.smallBlasts==1 && resumed.loot==1);
        Context deadSave; SyncJack(deadSave,resumed); assert(!deadSave.mFailed);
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
    std::cout<<"Passed: instant Sea-shroom sun; boardwide Blover damage, push and slow; combat-only 1x3 Pumpkin blasts; Jack and Doom Box single-life collapse/blast/death, no contact/fuse blasts or revivals, pending-animation save/load, legacy remaining lives and armed bombs/defusing.\n";
}
"""
with tempfile.TemporaryDirectory(prefix="utility-plants-jack-") as directory:
    executable = str(Path(directory) / "test")
    subprocess.run(
        ["c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness, text=True, check=True,
    )
    subprocess.run([executable], check=True)
