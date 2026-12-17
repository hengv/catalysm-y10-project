import argparse
from pathlib import Path
import subprocess
import tempfile


parser = argparse.ArgumentParser()
parser.add_argument("--compile-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
source = (root / "src/Lawn/Zombie.cpp").read_text()
abilities = (root / "src/Lawn/CataclysmZombie.cpp").read_text()


def block(text, marker):
    start = text.index(marker)
    opening = text.index("{", start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    return text[start:end]


harness = r"""
#include "Lawn/Cataclysm.h"
#include <array>
#include <cassert>
#include <iostream>
#include <memory>
#include <string>
#include <vector>
constexpr int BOARD_WIDTH=800, BOARD_HEIGHT=600, NUM_BACKUP_DANCERS=4;
constexpr int ZOMBIE_BACKUP_DANCER_RISE_HEIGHT=-200, HIGH_GROUND_HEIGHT=30;
enum class FoleyType { FOLEY_GRAVESTONE_RUMBLE, FOLEY_DANCER };
#define PVZP_ASSERT(value) assert(value)
struct Rect {
    int mX, mY, mWidth, mHeight;
    bool Intersects(Rect other) const {
        return mX<other.mX+other.mWidth && mX+mWidth>other.mX &&
            mY<other.mY+other.mHeight && mY+mHeight>other.mY;
    }
};
struct Reanimation { int mLoopCount=0; float mAnimTime=0; };
struct LawnApp {
    Reanimation body;
    Reanimation* ReanimationTryToGet(int) { return &body; }
    void AddPvzpParticle(float,float,int,ParticleEffect) {}
    void PlayFoley(FoleyType) {}
};
struct Board {
    LawnApp app;
    bool abilities=true;
    std::vector<Zombie*> mZombies;
    std::vector<std::unique_ptr<Zombie>> spawned;
    int GridToPixelX(int col,int) { return 40+80*col; }
    bool HasLevelAwardDropped() { return false; }
    bool RowCanHaveZombieType(int row,ZombieType) { return row>=0 && row<5; }
    int CountZombiesOnScreen() { return 0; }
    static int MakeRenderOrder(RenderLayer,int,int) { return 0; }
    Zombie* AddZombieInRow(ZombieType,int,int,bool);
    ZombieID ZombieGetID(Zombie*);
    Zombie* ZombieTryToGet(ZombieID);
};
struct Zombie {
    Board* mBoard;
    LawnApp* mApp;
    ZombieType mZombieType=ZOMBIE_DANCER;
    ZombiePhase mZombiePhase=PHASE_DANCER_DANCING_LEFT;
    bool variant=false, mHasHead=true, mMindControlled=false, mIsEating=false, dead=false;
    int mFromWave=1, mRow=2, mX=600, mY=250, mRenderOrder=0, mBodyReanimID=0;
    int mBodyHealth=270, mShieldHealth=0, mHelmHealth=0, mFlyingHealth=0;
    int mCataclysmDoorGrantCounter=0, mCataclysmGrantedDoorHealth=0;
    int mSummonCounter=0, mPhaseCounter=0;
    float mPosX=600, mPosY=250, mAltitude=0, rate=0;
    ZombieID mCataclysmDoorProtectorID=ZombieID::ZOMBIEID_NULL;
    ZombieID mRelatedZombieID=ZombieID::ZOMBIEID_NULL;
    std::array<ZombieID,NUM_BACKUP_DANCERS> mFollowerZombieID{};
    std::string animation;
    explicit Zombie(Board& board):mBoard(&board),mApp(&board.app) {}
    bool IsDeadOrDying() { return dead; }
    bool HasCataclysmGrantedDoor() { return mCataclysmGrantedDoorHealth>0; }
    Rect GetZombieRect() { return {mX+36,mY,42,115}; }
    void GetGrantedDoorCenter(float& x,float& y) { x=mPosX; y=mPosY; }
    bool IsOnHighGround() { return false; }
    float GetPosYBasedOnRow(int row) { return 80+85*row; }
    void SetRow(int row) { mRow=row; }
    void SetAnimRate(float value) { rate=value; }
    void PickRandomSpeed() {}
    void PlayZombieReanim(const char* name,ReanimLoopType,int,float value) {
        animation=name; rate=value; mApp->body.mLoopCount=0;
    }
    int GetDancerFrame() { return 12; }
    ZombiePhase GetDancerPhase() { return mZombiePhase; }
    bool SummonsGatlingPeaZombies() const;
    bool CanSummonBackupDancers() const;
    ZombieID SummonBackupDancer(int,int);
    void SummonBackupDancers();
    bool NeedsMoreBackupDancers();
    void UpdateZombieDancer();
    void TryGrantCataclysmDoor();
};
ZombieID Board::ZombieGetID(Zombie* zombie) {
    for(size_t i=0;i<mZombies.size();++i)
        if(mZombies[i]==zombie) return static_cast<ZombieID>(i+1);
    assert(false); return ZombieID::ZOMBIEID_NULL;
}
Zombie* Board::ZombieTryToGet(ZombieID id) {
    const auto index=static_cast<size_t>(id);
    return index>0 && index<=mZombies.size() && !mZombies[index-1]->dead ? mZombies[index-1] : nullptr;
}
Zombie* Board::AddZombieInRow(ZombieType type,int row,int wave,bool variant) {
    auto zombie=std::make_unique<Zombie>(*this);
    zombie->mZombieType=type; zombie->mRow=row; zombie->mFromWave=wave; zombie->variant=variant;
    Zombie* result=zombie.get(); spawned.push_back(std::move(zombie)); mZombies.push_back(result);
    return result;
}
namespace Cataclysm {
bool HasZombieAbilities(const Board* board) { return board->abilities; }
const Variant* ActiveVariant(const Zombie& zombie) {
    static const Variant variant{ZOMBIE_DANCER,"Variant","",255,255,255};
    return zombie.variant ? &variant : nullptr;
}
}
""" + "\n".join(block(source, marker) for marker in (
    "bool Zombie::SummonsGatlingPeaZombies() const",
    "bool Zombie::CanSummonBackupDancers() const",
    "ZombieID Zombie::SummonBackupDancer(",
    "void Zombie::SummonBackupDancers()",
    "bool Zombie::NeedsMoreBackupDancers()",
    "void Zombie::UpdateZombieDancer()",
)) + block(abilities, "void Zombie::TryGrantCataclysmDoor()") + r"""
int main() {
    for(bool king:{false,true}) for(bool tie:{false,true}) {
        Board board; Zombie protector(board), stronger(board), dancer(board), excluded(board);
        protector.mZombieType=ZOMBIE_DOOR; protector.variant=true;
        stronger.mZombieType=ZOMBIE_NORMAL;
        stronger.mBodyHealth=300; stronger.mShieldHealth=200;
        stronger.mHelmHealth=400; stronger.mFlyingHealth=100;
        dancer.variant=king; dancer.mBodyHealth=tie?1000:900;
        excluded.mBodyHealth=10000; excluded.mMindControlled=true;
        board.mZombies={&protector,&stronger,&dancer,&excluded};
        protector.TryGrantCataclysmDoor();
        assert(stronger.mCataclysmGrantedDoorHealth==Cataclysm::GRANTED_DOOR_HEALTH);
        assert(dancer.mCataclysmGrantedDoorHealth==0 && excluded.mCataclysmGrantedDoorHealth==0);
        assert(stronger.mCataclysmDoorProtectorID==board.ZombieGetID(&protector));
        assert(protector.mCataclysmDoorGrantCounter==Cataclysm::PROTECTOR_GRANT_INTERVAL);
    }
    for(bool king:{false,true}) {
        Board board; Zombie leader(board); leader.variant=king;
        board.mZombies={&leader};
        for(float x:{900.0f,750.0f,700.0f,601.0f}) {
            leader.mPosX=x;
            leader.SummonBackupDancers();
            assert(board.spawned.empty());
            assert(leader.SummonBackupDancer(2,500)==ZombieID::ZOMBIEID_NULL);
        }
        leader.mPosX=600;
        leader.SummonBackupDancers();
        assert(board.spawned.size()==4);
        for(auto& follower:board.spawned) {
            assert(follower->mPosX>=500 && follower->mPosX<=700);
            assert(follower->GetZombieRect().mX+follower->GetZombieRect().mWidth<=BOARD_WIDTH);
            assert(follower->mZombieType==(king?ZOMBIE_DANCER:ZOMBIE_GATLING_HEAD));
        }
        leader.SummonBackupDancers(); assert(board.spawned.size()==4);
        if(king) {
            Zombie* right=board.ZombieTryToGet(leader.mFollowerZombieID[3]);
            assert(right->mPosX==700);
            right->SummonBackupDancers(); assert(board.spawned.size()==4);
            right->mPosX=600; right->SummonBackupDancers(); assert(board.spawned.size()==8);
            for(auto& follower:board.spawned) assert(follower->mPosX<=700);
        }
    }
    for(bool king:{false,true}) {
        Board board; Zombie leader(board); leader.variant=king; board.mZombies={&leader};
        leader.mPosX=601;
        for(int tick=0;tick<100;++tick) leader.UpdateZombieDancer();
        assert(leader.mSummonCounter==0 && leader.mZombiePhase==PHASE_DANCER_DANCING_LEFT);
        leader.mSummonCounter=1; leader.UpdateZombieDancer();
        assert(leader.mSummonCounter==1 && leader.mZombiePhase==PHASE_DANCER_DANCING_LEFT);
        leader.mPosX=600; leader.UpdateZombieDancer();
        assert(leader.mZombiePhase==PHASE_DANCER_SNAPPING_FINGERS_WITH_LIGHT);
        assert(leader.animation=="anim_point" && leader.rate==(king?24.0f:36.0f));
        board.app.body.mLoopCount=1; leader.UpdateZombieDancer();
        assert(board.spawned.size()==4 && leader.mZombiePhase==PHASE_DANCER_SNAPPING_FINGERS_HOLD);
        assert(leader.mPhaseCounter==(king?200:133));
    }
    for(bool king:{false,true}) {
        Board board; Zombie resumed(board); resumed.variant=king; board.mZombies={&resumed};
        resumed.mPosX=650; resumed.mZombiePhase=PHASE_DANCER_SNAPPING_FINGERS;
        board.app.body.mLoopCount=1; resumed.UpdateZombieDancer();
        assert(board.spawned.empty() && resumed.mZombiePhase==PHASE_DANCER_SNAPPING_FINGERS_HOLD);
        resumed.mPhaseCounter=0; resumed.UpdateZombieDancer();
        assert(resumed.mZombiePhase==PHASE_DANCER_DANCING_LEFT && resumed.mSummonCounter==0);
        resumed.mPosX=600; resumed.UpdateZombieDancer();
        assert(resumed.mSummonCounter==(king?35:23));
    }
    {
        Board board; board.abilities=false; Zombie vanilla(board); vanilla.mPosX=750;
        board.mZombies={&vanilla}; vanilla.SummonBackupDancers();
        assert(board.spawned.size()==4);
        for(auto& follower:board.spawned) assert(follower->mZombieType==ZOMBIE_BACKUP_DANCER);
    }
    std::cout<<"Passed: Protectors select maximum remaining total HP without Dancer/King priority; "
        "regular Dancers and Kings cannot summon before column 8, including pending first summons, "
        "replacement countdowns and recursive Kings; exact boundary, visible spawn positions, "
        "unchanged 1.5x Gatling timing and unsupported vanilla behavior.\n";
}
"""

with tempfile.TemporaryDirectory(prefix="dancer-rules-test-") as directory:
    executable = str(Path(directory) / "dancer-rules-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness,
        text=True,
        check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
