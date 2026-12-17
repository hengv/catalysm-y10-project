import argparse
from pathlib import Path
import subprocess
import tempfile


parser = argparse.ArgumentParser()
parser.add_argument("--compile-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
plant = (root / "src/Lawn/Plant.cpp").read_text()
header = (root / "src/Lawn/Plant.h").read_text()
projectile = (root / "src/Lawn/Projectile.cpp").read_text()
projectile_header = (root / "src/Lawn/Projectile.h").read_text()
save = (root / "src/Lawn/System/SaveGame.cpp").read_text()
tuning = (root / "src/Lawn/Cataclysm.cpp").read_text()
zombie_source = (root / "src/Lawn/Zombie.cpp").read_text()


def block(text, marker):
    start = text.index(marker)
    opening = text.index("{", start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    return text[start:end]


shooting = block(plant, "void Plant::UpdateShooting()")
volley = block(shooting, "else if (mSeedType == SeedType::SEED_GATLINGPEA)")
ordinary_shot = block(shooting, "else if (mShootingCounter == 1)")
ordinary_shot = block(ordinary_shot[ordinary_shot.rindex("\n\t\telse\n"):], "else")[len("else"):]
fire = block(plant, "void Plant::Fire(")
marking = fire[fire.index("\taProjectile->mDamageRangeFlags = GetDamageRangeFlags"):
               fire.index("\n\tif (mSeedType == SeedType::SEED_CABBAGEPULT")]
repeater_tuning = next(line.split("=", 1)[1].strip() for line in tuning.splitlines()
                       if "aPlants[SEED_REPEATER]" in line)
snow_tuning = next(line.split("=", 1)[1].strip() for line in tuning.splitlines()
                  if "aPlants[SEED_SNOWPEA]" in line)
impact = block(projectile, "void Projectile::DoImpact(")
impact_body = impact[impact.index("\tif ((mDamageRangeFlags & CATACLYSM_THREEPEATER)"):
                     impact.index("\n\tfloat aLastPosX")]
star_impact = block(impact, "if (theZombie && (IsCataclysmPiercingStar()")
save_tail = block(save, "static void SyncPlantTailPortable(")
gatling_save = save_tail[save_tail.rfind("\tif (!theContext.mReading", 0,
                                      save_tail.index("thePlant.mGatlingFireTicks")):-1]
projectile_save = block(save, "static void SyncProjectileTailPortable(")
projectile_save = projectile_save[projectile_save.index("\tif (!theContext.mReading"):-1]
balloon_save_start = save.rfind("\tif (!theContext.mReading", 0, save.index("theZombie.mCataclysmCactusBalloonHits"))
balloon_save = block(save[balloon_save_start:], "if (!theContext.mReading")
balloon_init = next(line.strip() for line in zombie_source.splitlines() if "mFlyingHealth = Cataclysm::HasZombieAbilities" in line)
balloon_balance = block(save, "if (aZombie->mZombieType == ZOMBIE_BALLOON && aZombie->mZombiePhase == PHASE_BALLOON_FLYING")
assert "DrawGatlingSpeedMeter(g, aOffsetY);" in block(plant, "void Plant::Draw(")
definition = next(line for line in plant.splitlines() if ".mSeedType = SeedType::SEED_GATLINGPEA," in line)
assert ".mSeedCost = 325," in definition and ".mRefreshTime = 5000," in definition
assert "SEED_GATLINGPEA" not in block(tuning, "const PlantTuning* FindPlantTuning(")
assert "SEED_GATLINGPEA" in block(plant, "bool Plant::IsUpgradableTo(")
cleanup = block(projectile, "void Projectile::Update()")
assert "(mDamageRangeFlags & CATACLYSM_GATLING) == 0" in cleanup[:cleanup.index("mProjectileAge++;")]

harness = r"""
#include "Lawn/Cataclysm.h"
#include <algorithm>
#include <cassert>
#include <cmath>
#include <deque>
#include <format>
#include <iostream>
#include <limits>
#include <string>
#include <vector>
#define PVZP_ASSERT(condition) assert(condition)
constexpr int MAX_GRID_SIZE_Y = 6;
constexpr int DATA_ARRAY_MAX_SIZE = 65536, WIDE_BOARD_WIDTH = 1200;
enum FoleyType { FOLEY_SQUISH, FOLEY_SPLAT };
""" + block(header, "enum PlantOnBungeeState :") + ";\n" + block(header, "enum PlantState :") + ";\n" + block(header, "enum PlantWeapon :") + r""";
struct Rect { int mX, mY, mWidth, mHeight; };
int GetRectOverlap(Rect a, Rect b) {
    return std::min(a.mX+a.mWidth,b.mX+b.mWidth) - std::max(a.mX,b.mX);
}
void SetBit(unsigned& flags, int bit, bool enabled) {
    if (enabled) flags |= 1U << bit;
    else flags &= ~(1U << bit);
}
bool TestBit(unsigned flags, int bit) { return (flags & (1U << bit)) != 0; }
struct Color {
    Color(int = 0, int = 0, int = 0, int = 255) {}
    static const Color White;
};
const Color Color::White{};
struct Graphics {
    std::vector<Rect>* draws;
    void SetColor(Color) {}
    void FillRect(int x, int y, int w, int h) { draws->push_back({x,y,w,h}); }
};
std::string meterText;
constexpr int FONT_TINYBOLD = 0;
void PvzpDrawString(Graphics*, std::string text, int, int, int, Color, int) { meterText = text; }
struct Plant;
struct Projectile;
struct Coin {
    CoinType mType = COIN_RED_DIAMOND;
    bool mDead = false, mIsBeingCollected = false;
    int mCoinAge = 0;
};
struct Zombie {
    Board* mBoard = nullptr;
    bool mDead = false, eligible = true, cold = true, fireResistant = false;
    bool mOnHighGround = false, immuneAfterHit = false;
    int mX = 0, mY = 0, mRow = 2, health = 1000, hits = 0, generation = 1;
    int mFlyingHealth = 20, mFlyingMaxHealth=20, mJustGotShotCounter = 0, mCataclysmCactusBalloonHits = 0;
    void InitBalloon();
    int TakeFlyingDamage(int,unsigned);
    void LandFlyer(unsigned) { mZombiePhase=PHASE_BALLOON_POPPING; }
    std::vector<int> damage;
    std::vector<unsigned> flags;
    ZombieType mZombieType = ZOMBIE_NORMAL;
    ZombiePhase mZombiePhase = PHASE_ZOMBIE_NORMAL;
    bool EffectedByDamage(unsigned) { return eligible; }
    Rect GetZombieRect() { return {mX,0,20,20}; }
    unsigned lastDamageFlags = 0;
    void TakeDamage(int amount, unsigned flags) {
        lastDamageFlags = flags; ++hits;
        damage.push_back(amount); this->flags.push_back(flags);
        if(mZombiePhase==PHASE_BALLOON_FLYING && !TestBit(flags,DAMAGE_BYPASSES_BALLOON))
            amount=TakeFlyingDamage(amount,flags);
        health-=amount;
        if (immuneAfterHit) eligible = false;
    }
    bool IsDeadOrDying() { return mDead || health <= 0; }
    bool IsFireResistant() { return fireResistant; }
    void RemoveColdEffects() { cold = false; }
};
struct Board {
    int world = 1;
    bool target = true;
    std::vector<Plant*> mPlants;
    std::vector<Zombie*> mZombies;
    std::vector<Coin*> mCoins;
    std::vector<Projectile> sidePeas;
    bool pool = false, roof = false;
    int rowHeight = 100;
    float GetPosYBasedOnRow(float x, int row) {
        return 80 + row * rowHeight + (roof && x < 440 ? (440 - x) * 0.25f : 0);
    }
    bool RowCanHaveZombies(int row) { return row >= 0 && row < (pool ? 6 : 5); }
    Projectile* AddProjectile(int, int, int, int, ProjectileType);
    int ZombieGetID(Zombie* zombie) {
        return (zombie->generation << 16) |
            (static_cast<int>(std::find(mZombies.begin(), mZombies.end(), zombie) - mZombies.begin()) + 1);
    }
    Zombie* ZombieTryToGet(int id) {
        for (auto* zombie : mZombies)
            if (ZombieGetID(zombie) == id) return zombie;
        return nullptr;
    }
    Zombie* ZombieTryToGet(ZombieID id) { return ZombieTryToGet(static_cast<int>(id)); }
};
constexpr int RENDER_GROUP_NORMAL = 0, RENDER_GROUP_HIDDEN = -1;
struct Reanimation {
    float mAnimRate = 0;
    ReanimLoopType mLoopType = REANIM_LOOP;
    int starts = 0;
    bool TrackExists(const char*) { return true; }
    void StartBlend(int) {}
    void SetFramesForLayer(const char*) { ++starts; }
    void AssignRenderGroupToPrefix(const char*, int) {}
};
struct App {
    Reanimation head;
    bool hasReanim = true;
    Reanimation* ReanimationTryToGet(int) { return hasReanim ? &head : nullptr; }
    Reanimation* ReanimationGet(int) { return &head; }
    void AddPvzpParticle(float, float, int, ParticleEffect) {}
    void PlayFoley(FoleyType) {}
};
namespace Sexy {
int randomOffset = 0;
int Rand(int count) { return std::min(randomOffset, count - 1); }
}
int Rand(int count) { return Sexy::Rand(count); }
namespace Cataclysm {
bool HasZombieAbilities(const Board* board) { return board && board->world!=0; }
const World& ForBoard(const Board* board) {
    static World world{};
    world.number = board->world;
    return world;
}
const PlantTuning* PlantTuningFor(const Board* board, SeedType seed) {
    static const PlantTuning repeater = """ + repeater_tuning + r"""
    static const PlantTuning snow = """ + snow_tuning + r"""
    if (board->world == 0) return nullptr;
    if (seed == SEED_REPEATER) return &repeater;
    return seed == SEED_SNOWPEA ? &snow : nullptr;
}
bool IsDay(const Board*) { return false; }
""" + block(tuning, "int ScaredyPulseDamage(") + block(tuning, "int PlantDamage(") + r"""
}
""" + block(zombie_source, "int Zombie::TakeFlyingDamage(") + r"""
""" + block(projectile_header, "class ProjectileDefinition") + ";\n" + block(projectile, "constinit const ProjectileDefinition gProjectileDefinition[]") + r""";
struct Projectile {
""" + "\n".join(line for line in projectile_header.splitlines() if "static constexpr int CATACLYSM_" in line) + r"""
    Board* mBoard;
    App* mApp;
    int mDamageRangeFlags = 0, mTargetZombieID = 0, mFirstPiercedZombieID = 0, mRow = 2, mRenderOrder = 0, mProjectileAge = 0;
    float mPosX = 0, mPosY = 0, mPosZ = 0, mVelX = 1, mVelY = 0, mShadowY = 0;
    uint32_t mScaredyPulseStacks = 0;
    std::vector<uint32_t> mStarHitZombieIDs;
    ProjectileType mProjectileType = PROJECTILE_PEA;
    ProjectileMotion mMotionType = MOTION_STRAIGHT;
    bool mDead = false;
    bool mOnHighGround = false;
    int mWidth = 40;
    void Die() { mDead = true; }
    void StepSidePea() {
        if (false) {}
""" + block(block(projectile, "void Projectile::UpdateNormalMotion()"),
            "else if ((mDamageRangeFlags & CATACLYSM_GATLING_SIDE)") + r"""
    }
    bool PeaAboutToHitTorchwood() { return false; }
    Rect GetProjectileRect() { return {static_cast<int>(mPosX),0,100,20}; }
    Zombie* FindCollisionTarget();
    bool IsCataclysmPiercingStar() const;
    bool IsCataclysmPiercingCactus() const;
    void CheckForCollision();
    bool CantHitHighGround();
    Plant* FindCollisionTargetPlant() { return nullptr; }
    void PlayImpactSound(Zombie*) {}
    void DoImpact(Zombie* zombie) { Hit(zombie); }
    bool IsSplashDamage(Zombie*);
    unsigned GetDamageFlags(Zombie*);
    const ProjectileDefinition& GetProjectileDef();
    void DoThreepeaterDamage(Zombie*) { assert(false); }
    bool IsZombieHitBySplash(Zombie*);
    void DoSplashDamage(Zombie*);
    void Hit(Zombie* theZombie) {
        assert(!mDead);
""" + star_impact + "\n" + impact_body + r"""
        mDead = true;
    }
};
Projectile* Board::AddProjectile(int x, int y, int order, int row, ProjectileType type) {
    sidePeas.push_back(Projectile{this, nullptr});
    auto& pea = sidePeas.back();
    pea.mPosX = x; pea.mPosY = y; pea.mRow = row;
    pea.mShadowY = GetPosYBasedOnRow(x, row) + 67;
    pea.mRenderOrder = order; pea.mProjectileType = type;
    return &pea;
}
""" + "\n".join(block(projectile, marker) for marker in (
    "bool Projectile::IsCataclysmPiercingStar() const", "bool Projectile::IsCataclysmPiercingCactus() const",
    "bool Projectile::CantHitHighGround()",
    "Zombie* Projectile::FindCollisionTarget()", "bool Projectile::IsSplashDamage(",
    "unsigned int Projectile::GetDamageFlags(", "bool Projectile::IsZombieHitBySplash(",
    "const ProjectileDefinition& Projectile::GetProjectileDef()", "void Projectile::DoSplashDamage(")) + r"""
struct Plant {
    static constexpr uint32_t ATTACK_RATE_SCALE = 200;
    static constexpr uint32_t GATLING_ACCELERATION_TICKS = 1500, GATLING_IDLE_RESET_TICKS = 500;
    Board* mBoard;
    App* mApp;
    SeedType mSeedType = SEED_GATLINGPEA;
    PlantState mState = STATE_NOTREADY;
    int mRow = 2, mShootingCounter = 0, mLaunchCounter = 0, mLaunchRate = 150;
    int mLaunches = 0, realTicks = 0;
    uint32_t mScaredyPulseStacks = 0, mGatlingFireTicks = 0, mGatlingIdleTicks = 500, remainder = 0;
    uint32_t mRepeaterFollowupCounter = 0;
    uint32_t mAttackAnimationRate = ATTACK_RATE_SCALE;
    float lastBodyAnimRate = 0;
    int mBodyReanimID = 0, mHeadReanimID = 1, mHeadReanimID2 = 2;
    bool mDead = false, mSquished = false, onBoard = true, paused = false;
    bool mIsOnBoard = true;
    int mPlantHealth = 300;
    int mPlantCol = 0, mEatenFlashCountdown = 0;
    void TakeDamage(int damage) { mPlantHealth -= damage; }
    void Die() { mDead = true; }
    PlantOnBungeeState mOnBungeeState = NOT_ON_BUNGEE;
    std::vector<Projectile> shots;
    std::vector<int> shotTicks;
    bool MakesSun() const { return false; }
    bool IsOnBoard() { return onBoard; }
    bool NotOnGround() { return false; }
    void LaunchThreepeater() { assert(false); }
    void LaunchStarFruit() { assert(false); }
    Zombie* FindTargetZombie(int, PlantWeapon) {
        static Zombie zombie;
        return mBoard->target ? &zombie : nullptr;
    }
    bool FindTargetAndFire(int, PlantWeapon, bool = true);
    float AttackAnimationSpeedMultiplier() const;
    void EndBlink() {}
    void PlayBodyReanim(const char*, ReanimLoopType, int, float rate) { lastBodyAnimRate=rate; }
    unsigned GetDamageRangeFlags(PlantWeapon) { return 1; }
    void FireGatlingSidePeas(const Projectile&);
    void Fire(Zombie*, int, PlantWeapon thePlantWeapon) {
        shots.push_back(Projectile{mBoard, mApp});
        shotTicks.push_back(realTicks);
        auto* aProjectile = &shots.back();
""" + marking + r"""
    }
    uint32_t AttackSpeedUnits() const;
    void UpdateShooter();
    void DrawGatlingSpeedMeter(Graphics*, float);
    void UpdateShooting() {
""" + shooting[shooting.index("\tif (NotOnGround()"):shooting.index("\tif (mSeedType ==")] + r"""
        if (false) {}
""" + block(shooting, "else if (aTuning && aTuning->shots > 0)") + "\n" + volley + \
    "\nelse if (mShootingCounter == 1)" + ordinary_shot + r"""
    }
    void Tick() {
        if (paused) return;
        ++realTicks;
        mAttackAnimationRate=AttackSpeedUnits();
        remainder += AttackSpeedUnits();
        const int ticks = remainder / ATTACK_RATE_SCALE;
        remainder %= ATTACK_RATE_SCALE;
        for (int i=0; i<ticks; ++i) UpdateShooting();
        for (int i=0; i<ticks; ++i) UpdateShooter();
    }
};
""" + block(plant, "void Plant::FireGatlingSidePeas(") + block(plant, "bool Plant::FindTargetAndFire(").replace(
    "\treturn true;", "\t++mLaunches;\n\treturn true;") + \
    "\n".join(block(plant, marker) for marker in (
    "uint32_t Plant::AttackSpeedUnits() const",
    "float Plant::AttackAnimationSpeedMultiplier() const",
    "void Plant::UpdateShooter()", "void Plant::DrawGatlingSpeedMeter(")) + r"""
""" + block(projectile, "void Projectile::CheckForCollision()") + r"""
struct Reader {
    std::deque<uint32_t> values;
    bool AtEnd() { return values.empty(); }
};
struct PortableSaveContext {
    bool mReading = true, mFailed = false;
    Reader reader; Reader* mReader = &reader;
    std::deque<uint32_t> output;
    void SyncUInt32(uint32_t& value) {
        if (!mReading) { output.push_back(value); return; }
        assert(!reader.AtEnd()); value = reader.values.front(); reader.values.pop_front();
    }
    void SyncInt32(int& value) {
        uint32_t bits=static_cast<uint32_t>(value); SyncUInt32(bits); value=static_cast<int>(bits);
    }
};
void SyncGatling(PortableSaveContext& theContext, Plant& thePlant) {
""" + gatling_save + r"""
}
void SyncEnumU32(PortableSaveContext& context, int& id) {
    uint32_t value = id;
    context.SyncUInt32(value);
    id = value;
}
void SyncProjectileExtras(PortableSaveContext& theContext, Projectile& theProjectile) {
""" + projectile_save + r"""
}
void SyncBalloonHits(PortableSaveContext& theContext, Zombie& theZombie) {
""" + balloon_save + r"""
}
void Zombie::InitBalloon() {
""" + balloon_init + r"""
    mFlyingMaxHealth=mFlyingHealth;
}
void ApplySavedBalloonBalance(Board* theBoard,Zombie* aZombie) {
""" + balloon_balance + r"""
}
void SyncBalloonHealth(PortableSaveContext& theContext,Zombie& theZombie) {
    theContext.SyncInt32(theZombie.mFlyingHealth);
    theContext.SyncInt32(theZombie.mFlyingMaxHealth);
    SyncBalloonHits(theContext,theZombie);
    if(theContext.mReading) ApplySavedBalloonBalance(theZombie.mBoard,&theZombie);
}
int main() {
    for(int world=0;world<=5;++world) {
        Board lawn; lawn.world=world; App localApp; Plant cactus{&lawn,&localApp};
        cactus.mSeedType=SEED_CACTUS;
        for(auto state:{STATE_CACTUS_LOW,STATE_CACTUS_RISING,STATE_CACTUS_HIGH,STATE_CACTUS_LOWERING}) {
            cactus.mState=state;
            assert(cactus.AttackSpeedUnits()==(world>0 && state==STATE_CACTUS_HIGH?600:200));
        }
        cactus.mSeedType=SEED_PEASHOOTER; cactus.mState=STATE_CACTUS_HIGH;
        assert(cactus.AttackSpeedUnits()==200);
    }
    for(int offset:{0,7,14}) {
        Sexy::randomOffset=offset;
        Board normalBoard,fastBoard; normalBoard.world=0; fastBoard.world=1;
        App normalApp,fastApp; normalApp.hasReanim=false; fastApp.hasReanim=false;
        Plant normal{&normalBoard,&normalApp},fast{&fastBoard,&fastApp};
        for(auto* cactus:{&normal,&fast}) {
            cactus->mSeedType=SEED_CACTUS; cactus->mState=STATE_CACTUS_HIGH;
            cactus->mLaunchCounter=150;
            for(int tick=0;tick<4000 && cactus->shots.size()<20;++tick) cactus->Tick();
            assert(cactus->shots.size()==20);
        }
        assert(normal.lastBodyAnimRate==35 && fast.lastBodyAnimRate==105);
        const int phaseOffset=fast.shotTicks.front()*3-normal.shotTicks.front();
        assert(phaseOffset>=0 && phaseOffset<=4);
        for(int i=0;i<20;++i) {
            assert(std::abs(fast.shotTicks[i]*3-normal.shotTicks[i]-phaseOffset)<=2);
            if(i>2) assert(fast.shotTicks[i]-fast.shotTicks[i-3]==150-offset);
        }
    }
    Sexy::randomOffset=0;
    {
        Board lawn; App localApp; Plant cactus{&lawn,&localApp};
        cactus.mSeedType=SEED_CACTUS; cactus.mState=STATE_CACTUS_HIGH;
        cactus.mLaunchCounter=100; cactus.mShootingCounter=20; cactus.Tick();
        assert(cactus.mLaunchCounter==97 && cactus.mShootingCounter==17);
        cactus.mState=STATE_CACTUS_LOW; cactus.Tick();
        assert(cactus.mLaunchCounter==96 && cactus.mShootingCounter==16);
        cactus.mState=STATE_CACTUS_RISING; cactus.Tick();
        assert(cactus.mLaunchCounter==95 && cactus.mShootingCounter==15);
        cactus.mState=STATE_CACTUS_HIGH;
        Plant resumed=cactus; resumed.Tick();
        assert(resumed.mLaunchCounter==92 && resumed.mShootingCounter==12 && resumed.AttackSpeedUnits()==600);
        resumed.paused=true; resumed.Tick();
        assert(resumed.mLaunchCounter==92 && resumed.mShootingCounter==12);
    }
    Board board; App app; Plant gun{&board, &app};
    gun.mShootingCounter = 100;
    for (int i=0; i<100; ++i) gun.UpdateShooting();
    assert(gun.shots.size() == 6);
    assert(board.sidePeas.size() == 6);
    for (int i = 0; i < 6; ++i) {
        const auto& side = board.sidePeas[i];
        assert(side.mVelY == (i % 2 == 0 ? -0.5f : 0.5f));
        assert(side.mDamageRangeFlags & Projectile::CATACLYSM_GATLING_SIDE);
        assert(side.mDamageRangeFlags & Projectile::CATACLYSM_GATLING);
    }
    assert(gun.mShootingCounter == 0);
    assert(gun.mGatlingIdleTicks == 500);
    for (const auto& shot : gun.shots) {
        assert(shot.mDamageRangeFlags & Projectile::CATACLYSM_GATLING);
        assert((shot.mDamageRangeFlags & Projectile::CATACLYSM_PIERCE) == 0);
    }

    Plant twin{&board,&app}; twin.mSeedType = SEED_TWINSUNFLOWER;
    for (int withAura : {0,1}) {
        board.mPlants = withAura ? std::vector<Plant*>{&twin} : std::vector<Plant*>{};
        Plant sustained{&board,&app};
        const uint32_t expectedRate = 200;
        assert(sustained.AttackSpeedUnits() == expectedRate);
        for (int tick=1; tick<=2000; ++tick) {
            sustained.Tick();
            assert(sustained.AttackSpeedUnits() == expectedRate);
        }
        assert(!sustained.shots.empty());
        const int attackTicks = 2000 * expectedRate / Plant::ATTACK_RATE_SCALE;
        assert(sustained.mLaunches == (attackTicks - 1) / sustained.mLaunchRate + 1);
        sustained.paused = true;
        const auto shotsBeforePause = sustained.shots.size();
        for (int tick=0; tick<600; ++tick) sustained.Tick();
        assert(sustained.shots.size() == shotsBeforePause && sustained.AttackSpeedUnits() == expectedRate);
        sustained.paused = false;
        board.target = false;
        for (int tick=0; tick<600; ++tick) sustained.Tick();
        assert(sustained.AttackSpeedUnits() == expectedRate);
        board.target = true;
    }
    board.mPlants.clear();
    for (uint32_t oldRamp : {0, 700, 1500}) for (uint32_t oldIdle : {0, 100, 500}) {
        Plant legacyRate{&board,&app};
        legacyRate.mGatlingFireTicks = oldRamp; legacyRate.mGatlingIdleTicks = oldIdle;
        assert(legacyRate.AttackSpeedUnits() == 200);
    }

    Zombie first, second, third, fourth, immune;
    second.mX = 10; third.mX = 20; fourth.mX = 30; immune.mX = -1; immune.eligible = false;
    board.mZombies = {&immune,&first,&second,&third,&fourth};
    for (int world : {0,1}) for (bool fireball : {false,true}) for (uint32_t stacks : {0,1,20,40,41,120,121}) {
        board.world = world;
        for (auto* zombie : board.mZombies) { zombie->health = 1000; zombie->hits = 0; zombie->cold = true; }
        Projectile pea = gun.shots.front();
        pea.mScaredyPulseStacks = stacks;
        if (fireball) pea.mProjectileType = PROJECTILE_FIREBALL;
        assert(pea.IsSplashDamage(&first) == fireball);
        assert(pea.FindCollisionTarget() == &first);
        PortableSaveContext savedPea; savedPea.mReading = false;
        SyncProjectileExtras(savedPea, pea);
        Projectile loadedPea = pea; loadedPea.mFirstPiercedZombieID = 0;
        PortableSaveContext loadPea; loadPea.reader.values = savedPea.output;
        SyncProjectileExtras(loadPea, loadedPea);
        assert(!loadedPea.mDead && loadedPea.FindCollisionTarget() == &first);
        loadedPea.Hit(&first);
        assert(loadedPea.mDead);
        const int expected = fireball ? 60 : 30;
        const int splash = fireball ? 20 : 0;
        assert(first.health == 1000 - expected && second.health == 1000 - splash && third.health == 1000 - splash);
        assert(fourth.health == 1000 - splash);
        assert(first.hits == 1 && second.hits == (fireball ? 1 : 0) &&
               third.hits == (fireball ? 1 : 0) && fourth.hits == (fireball ? 1 : 0) && immune.hits == 0);
        if (fireball) assert(!first.cold && second.cold && third.cold);
    }
    first.health = second.health = third.health = fourth.health = 1000;
    Projectile ordinary{&board,&app};
    ordinary.Hit(&third); assert(ordinary.mDead && third.health == 980);
    board.world = 1;
    Plant snow{&board,&app}; snow.mSeedType = SEED_SNOWPEA;
    snow.Fire(nullptr, 2, WEAPON_PRIMARY);
    assert((snow.shots.front().mDamageRangeFlags & Projectile::CATACLYSM_PIERCE) != 0);
    Projectile snowPea = snow.shots.front();
    snowPea.mProjectileType = PROJECTILE_SNOWPEA;
    snowPea.Hit(&first); assert(!snowPea.mDead);
    snowPea.Hit(&second); assert(snowPea.mDead);
    for (int world : {0,1,2,3,4,5}) for (int roll : {0,1}) for (bool saveAfterHit : {false,true}) {
        board.world = world; Sexy::randomOffset = roll; snow.shots.clear();
        snow.Fire(nullptr,2,WEAPON_PRIMARY);
        Projectile shot = snow.shots.front(); shot.mProjectileType = PROJECTILE_SNOWPEA;
        first.health = second.health = third.health = 1000;
        first.hits = second.hits = third.hits = 0;
        if (saveAfterHit) shot.Hit(&first);
        PortableSaveContext saved; saved.mReading=false; SyncProjectileExtras(saved,shot);
        Projectile restored = shot;
        PortableSaveContext loaded; loaded.reader.values=saved.output;
        SyncProjectileExtras(loaded,restored);
        assert(restored.mDead == (world==0 && saveAfterHit));
        if (world==0 && saveAfterHit) continue;
        if (!saveAfterHit) restored.Hit(&first);
        if (world==0) {
            assert(restored.mDead && first.health==980 && second.health==1000);
            continue;
        }
        assert(!restored.mDead && first.health==980 && first.hits==1);
        assert(restored.FindCollisionTarget()==&second);
        restored.Hit(&second);
        assert(restored.mDead && second.health==980 && second.hits==1 && third.health==1000);
    }
    board.world=1; Sexy::randomOffset=0;
    Projectile ordinaryPiercing{&board,&app};
    ordinaryPiercing.mDamageRangeFlags = Projectile::CATACLYSM_PIERCE;
    ordinaryPiercing.Hit(&first); assert(!ordinaryPiercing.mDead);
    ordinaryPiercing.Hit(&second); assert(ordinaryPiercing.mDead);

    for (bool hasReanim : {false,true}) for (int initialCounter : {0,1,24,25,26,75,150}) {
        app.hasReanim = hasReanim;
        Plant interrupted{&board,&app}; interrupted.mSeedType = SEED_REPEATER;
        interrupted.mLaunchCounter = initialCounter;
        const int animationsBefore = app.head.starts;
        for (int tick=0; interrupted.mLaunches == 0; ++tick) {
            assert(tick < 200);
            interrupted.Tick();
        }
        board.target = false;
        for (int tick=0; tick<75; ++tick) interrupted.Tick();
        assert(interrupted.mLaunches == 2 && interrupted.shotTicks.size() == 2);
        assert(interrupted.shotTicks[1] - interrupted.shotTicks[0] == 25);
        assert(app.head.starts - animationsBefore == (hasReanim ? 2 : 0));
        board.target = true;
    }
    app.hasReanim = true;
    for (int offset : {0,14}) {
        Sexy::randomOffset = offset;
        Plant steady{&board,&app}; steady.mSeedType = SEED_REPEATER;
        for (int tick=0; tick<550; ++tick) steady.Tick();
        assert(steady.shotTicks.size() >= 8);
        for (size_t shot=0; shot+1<steady.shotTicks.size(); shot+=2) {
            assert(steady.shotTicks[shot+1] - steady.shotTicks[shot] == 25);
            if (shot > 0) assert(steady.shotTicks[shot] - steady.shotTicks[shot-2] == 150-offset);
        }
    }
    Sexy::randomOffset = 0;
    board.target = false;
    Plant idleRepeater{&board,&app}; idleRepeater.mSeedType = SEED_REPEATER;
    for (int tick=0; tick<500; ++tick) idleRepeater.Tick();
    assert(idleRepeater.shots.empty() && idleRepeater.mRepeaterFollowupCounter == 0);
    board.target = true;
    {
        Plant pending{&board,&app}; pending.mSeedType = SEED_REPEATER;
        for (int tick=0; tick<10; ++tick) pending.Tick();
        assert(pending.mRepeaterFollowupCounter == 16);
        PortableSaveContext saved; saved.mReading = false; SyncGatling(saved,pending);
        Plant resumed = pending; resumed.mRepeaterFollowupCounter = 0;
        PortableSaveContext restore; restore.reader.values = saved.output; SyncGatling(restore,resumed);
        assert(!restore.mFailed && resumed.mRepeaterFollowupCounter == 16);
        board.target = false;
        for (int tick=0; tick<60; ++tick) resumed.Tick();
        assert((resumed.shotTicks == std::vector<int>{26,51}));
        board.target = true;
        PortableSaveContext legacySave; legacySave.reader.values = {0,500};
        Plant legacyPair{&board,&app}; SyncGatling(legacySave,legacyPair);
        assert(!legacySave.mFailed && legacyPair.mRepeaterFollowupCounter == 0);
        PortableSaveContext invalidPair; invalidPair.reader.values = {0,500,26};
        SyncGatling(invalidPair,legacyPair);
        assert(invalidPair.mFailed);
    }
    Plant repeater{&board,&app}; repeater.mSeedType = SEED_REPEATER;
    for (int tick=0; tick<550; ++tick) repeater.Tick();
    assert(repeater.mLaunches == 8 && repeater.shots.size() == 8);
    assert((repeater.shotTicks == std::vector<int>{26,51,176,201,326,351,476,501}));
    board.world = 0;
    Plant vanillaRepeater{&board,&app}; vanillaRepeater.mSeedType = SEED_REPEATER;
    for (int tick=0; tick<500; ++tick) vanillaRepeater.Tick();
    assert((vanillaRepeater.shotTicks == std::vector<int>{26,151,176,301,326,451,476}));
    board.world = 1;
    for (const auto& shot : repeater.shots) {
        assert(shot.mDamageRangeFlags & Projectile::CATACLYSM_REPEATER);
        assert((shot.mDamageRangeFlags & Projectile::CATACLYSM_PIERCE) == 0);
        assert(shot.mProjectileType == PROJECTILE_PEA);
    }
    for (uint32_t stacks : {0,20}) {
        first.health = second.health = third.health = 1000;
        Projectile pea = repeater.shots.front();
        pea.mScaredyPulseStacks = stacks;
        assert(pea.GetProjectileDef().mDamage == 30);
        assert(pea.FindCollisionTarget() == &first);
        Projectile resumedPea = pea;
        PortableSaveContext writeRepeater; writeRepeater.mReading = false;
        SyncProjectileExtras(writeRepeater, pea);
        PortableSaveContext readRepeater; readRepeater.reader.values = writeRepeater.output;
        SyncProjectileExtras(readRepeater, resumedPea);
        assert(!resumedPea.mDead && resumedPea.FindCollisionTarget() == &first);
        resumedPea.Hit(&first);
        const int expected = 30;
        assert(resumedPea.mDead && first.health == 1000-expected && second.health == 1000);
        assert(third.health == 1000 && fourth.health == 1000);
    }
    first.health = second.health = third.health = fourth.health = 1000;
    first.cold = true;
    board.mZombies = {&first,&second,&third,&fourth};
    Projectile firePea = repeater.shots.front();
    firePea.mProjectileType = PROJECTILE_FIREBALL;
    assert(firePea.GetProjectileDef().mDamage == 60 && firePea.IsSplashDamage(&first));
    firePea.Hit(&first);
    assert(firePea.mDead && first.health == 940 && second.health == 980 && third.health == 980 && fourth.health == 980 && !first.cold);
    for (int marker : {Projectile::CATACLYSM_THREEPEATER,Projectile::CATACLYSM_GATLING,Projectile::CATACLYSM_REPEATER,
                       Projectile::CATACLYSM_GATLING | Projectile::CATACLYSM_GATLING_SIDE}) {
        const int damage = (marker & Projectile::CATACLYSM_GATLING_SIDE) ? 30 : 60;
        Zombie direct, edge, outside, differentLane, resistant, dead;
        edge.mX = 100; outside.mX = 101; differentLane.mRow = 1;
        resistant.fireResistant = true; dead.mDead = true;
        board.mZombies = {&direct,&edge,&outside,&differentLane,&resistant,&dead};
        Projectile fire{&board,&app}; fire.mProjectileType = PROJECTILE_FIREBALL;
        fire.mDamageRangeFlags = marker;
        assert(fire.GetProjectileDef().mDamage == damage && fire.IsSplashDamage(&direct));
        fire.Hit(&direct);
        assert(fire.mDead && direct.health == 1000 - damage && edge.health == 1000 - damage / 3);
        assert(outside.health == 1000 && differentLane.health == 1000 && resistant.health == 1000 && dead.health == 1000);
        const unsigned normalFireFlags = 1U << static_cast<int>(DamageFlags::DAMAGE_HITS_SHIELD_AND_BODY);
        assert(direct.lastDamageFlags == normalFireFlags && edge.lastDamageFlags == normalFireFlags);
        assert(!direct.cold && edge.cold);
        Projectile againstResistant{&board,&app};
        againstResistant.mProjectileType = PROJECTILE_FIREBALL; againstResistant.mDamageRangeFlags = marker;
        assert(!againstResistant.IsSplashDamage(&resistant));
        againstResistant.Hit(&resistant);
        assert(resistant.health == 1000 - damage && resistant.lastDamageFlags == 0);
        assert(direct.health == 1000 - damage && edge.health == 1000 - damage / 3);
        std::vector<Zombie> crowd(100);
        board.mZombies.clear();
        for (auto& zombie : crowd) board.mZombies.push_back(&zombie);
        Projectile crowdedFire{&board,&app};
        crowdedFire.mProjectileType = PROJECTILE_FIREBALL; crowdedFire.mDamageRangeFlags = marker;
        crowdedFire.Hit(&crowd[0]);
        assert(crowd[0].health == 1000 - damage);
        for (size_t i=1; i<crowd.size(); ++i) assert(crowd[i].health == 999);
    }
    board.mZombies = {&first,&second,&third,&fourth};
    snowPea = snow.shots.front(); snowPea.mProjectileType = PROJECTILE_SNOWPEA;
    for (const Projectile& templatePea : {repeater.shots.front(),gun.shots.front()}) for (int previousHits : {0, 1, 2}) {
        Projectile olderRepeater = templatePea;
        olderRepeater.mDamageRangeFlags |= Projectile::CATACLYSM_PIERCE;
        if (previousHits > 0) olderRepeater.mDamageRangeFlags |= Projectile::CATACLYSM_PIERCED;
        olderRepeater.mFirstPiercedZombieID = board.ZombieGetID(&first);
        olderRepeater.mTargetZombieID = board.ZombieGetID(previousHits == 1 ? &first : &second);
        PortableSaveContext olderWrite; olderWrite.mReading = false;
        SyncProjectileExtras(olderWrite, olderRepeater);
        PortableSaveContext olderRead; olderRead.reader.values = olderWrite.output;
        SyncProjectileExtras(olderRead, olderRepeater);
        assert((olderRepeater.mDamageRangeFlags & Projectile::CATACLYSM_PIERCE) == 0);
        assert(olderRepeater.mDead == (previousHits > 0));
    }
    Projectile legacyPea{&board,&app};
    assert(legacyPea.GetProjectileDef().mDamage == 20);
    legacyPea.mProjectileType = PROJECTILE_FIREBALL;
    assert(legacyPea.GetProjectileDef().mDamage == 40);

    for (int height : {85, 100}) for (bool roof : {false, true}) {
        board.rowHeight = height; board.roof = roof; board.pool = height == 85 && !roof;
        for (int row = 0; row < (board.pool ? 6 : 5); ++row) for (int direction : {-1, 1}) {
            Projectile diagonal{&board, &app};
            diagonal.mDamageRangeFlags = Projectile::CATACLYSM_GATLING | Projectile::CATACLYSM_GATLING_SIDE | 1;
            diagonal.mRow = row; diagonal.mPosX = 440; diagonal.mPosY = 80 + row * height;
            diagonal.mShadowY = board.GetPosYBasedOnRow(440, row) + 67;
            diagonal.mVelY = direction * 0.5f;
            for (int tick = 0; tick < height * 2; ++tick) diagonal.StepSidePea();
            const int expectedRow = row + direction;
            if (expectedRow < 0 || !board.RowCanHaveZombies(expectedRow)) {
                assert(diagonal.mDead); continue;
            }
            assert(!diagonal.mDead && diagonal.mRow == expectedRow);
            assert(std::abs(diagonal.mPosY - (80 + row * height + direction * height)) < 0.01f);
            Zombie crossed, missed;
            crossed.mRow = expectedRow; crossed.mX = diagonal.mPosX;
            missed.mRow = row; missed.mX = diagonal.mPosX;
            board.mZombies = {&missed, &crossed};
            assert(diagonal.FindCollisionTarget() == &crossed);
            diagonal.Hit(&crossed);
            assert(crossed.health == 985 && missed.health == 1000);
            diagonal.mDead = false; diagonal.mProjectileType = PROJECTILE_FIREBALL;
            crossed.health = 1000; diagonal.Hit(&crossed);
            assert(crossed.health == 970 && missed.health == 1000);
        }
    }
    board.roof = false; board.pool = false; board.rowHeight = 100;
    Coin diamond;
    board.mCoins = {&diamond};
    Zombie boosted, splash;
    boosted.mX = 0; splash.mX = 10;
    board.mZombies = {&boosted, &splash};
    Projectile amplified = gun.shots.front();
    amplified.Hit(&boosted); assert(boosted.health == 940 && splash.health == 1000);
    amplified = gun.shots.front(); amplified.mProjectileType = PROJECTILE_FIREBALL;
    amplified.Hit(&boosted); assert(boosted.health == 820 && splash.health == 960);
    amplified = gun.shots.front();
    amplified.mDamageRangeFlags |= Projectile::CATACLYSM_GATLING_SIDE;
    amplified.Hit(&boosted); assert(boosted.health == 790 && splash.health == 960);
    amplified.mDead = false; amplified.mProjectileType = PROJECTILE_FIREBALL;
    amplified.Hit(&boosted); assert(boosted.health == 730 && splash.health == 940);
    board.mCoins.clear();

    for (bool boosted : {false,true}) for (auto weapon : {WEAPON_PRIMARY,WEAPON_SECONDARY}) {
        board.mCoins=boosted?std::vector<Coin*>{&diamond}:std::vector<Coin*>{};
        Plant cactus{&board,&app}; cactus.mSeedType=SEED_CACTUS;
        cactus.Fire(nullptr,2,weapon);
        Projectile shot=cactus.shots.front(); shot.mProjectileType=PROJECTILE_SPIKE;
        assert(shot.IsCataclysmPiercingCactus() && shot.GetProjectileDef().mDamage==14);
        Zombie first, second, third, fourth;
        board.mZombies={&first}; shot.Hit(&first);
        shot.Hit(&first); assert(first.hits==1 && !shot.mDead);
        PortableSaveContext saved; saved.mReading=false; SyncProjectileExtras(saved,shot);
        Projectile resumed{&board,&app}; resumed.mProjectileType=PROJECTILE_SPIKE;
        resumed.mDamageRangeFlags=shot.mDamageRangeFlags;
        PortableSaveContext loaded; loaded.reader.values=saved.output; SyncProjectileExtras(loaded,resumed);
        assert(!loaded.mFailed && !resumed.mDead && resumed.FindCollisionTarget()==nullptr);
        board.mZombies={&first,&second,&third,&fourth};
        resumed.mPosY=200; resumed.mShadowY=220;
        resumed.CheckForCollision();
        assert(resumed.mDead && resumed.mStarHitZombieIDs.size()==3);
        PortableSaveContext exhausted; exhausted.mReading=false; SyncProjectileExtras(exhausted,resumed);
        Projectile exhaustedReload{&board,&app}; exhaustedReload.mProjectileType=PROJECTILE_SPIKE;
        exhaustedReload.mDamageRangeFlags=resumed.mDamageRangeFlags;
        PortableSaveContext reload; reload.reader.values=exhausted.output;
        SyncProjectileExtras(reload,exhaustedReload);
        assert(!reload.mFailed && exhaustedReload.mDead);
        for(auto* z:{&first,&second,&third})
            assert(z->hits==1 && z->health==1000-(boosted?28:14));
        assert(fourth.hits==0);
        Projectile cactusTerrain=cactus.shots.front(); cactusTerrain.mProjectileType=PROJECTILE_SPIKE;
        cactusTerrain.Hit(nullptr); assert(cactusTerrain.mDead);
        Zombie balloon; balloon.mBoard=&board; balloon.mZombieType=ZOMBIE_BALLOON;
        balloon.InitBalloon();
        balloon.mZombiePhase=PHASE_BALLOON_FLYING; board.mZombies={&balloon};
        const int balloonShots=boosted?4:8;
        for(int hit=1;hit<=balloonShots;++hit) {
            Projectile needle=cactus.shots.front(); needle.mProjectileType=PROJECTILE_SPIKE;
            needle.Hit(&balloon); needle.Hit(&balloon);
            const int damage=hit*(boosted?28:14);
            assert(balloon.mCataclysmCactusBalloonHits==0 && balloon.health==1000-std::max(0,damage-100));
            assert(balloon.mFlyingHealth==std::max(0,100-damage));
            assert(balloon.mZombiePhase==(hit<balloonShots?PHASE_BALLOON_FLYING:PHASE_BALLOON_POPPING));
            if(hit==2) {
                const int remaining=balloon.mFlyingHealth;
                PortableSaveContext saveHits; saveHits.mReading=false; SyncBalloonHealth(saveHits,balloon);
                balloon.mFlyingHealth=20; balloon.mFlyingMaxHealth=20;
                PortableSaveContext loadHits; loadHits.reader.values=saveHits.output;
                SyncBalloonHealth(loadHits,balloon);
                assert(!loadHits.mFailed && balloon.mFlyingHealth==remaining && balloon.mFlyingMaxHealth==100);
            }
        }
        Zombie cattailTarget; cattailTarget.mBoard=&board;
        cattailTarget.mZombieType=ZOMBIE_BALLOON; cattailTarget.mZombiePhase=PHASE_BALLOON_FLYING;
        cattailTarget.InitBalloon();
        board.mZombies={&cattailTarget};
        const int cattailShots=boosted?3:5;
        for(int hit=1;hit<=cattailShots;++hit) {
            Projectile cattail{&board,&app}; cattail.mProjectileType=PROJECTILE_SPIKE;
            cattail.Hit(&cattailTarget);
            assert(cattail.mDead && cattail.GetProjectileDef().mDamage==20);
            assert(cattailTarget.mFlyingHealth==std::max(0,100-hit*(boosted?40:20)));
            assert(cattailTarget.mZombiePhase==(hit<cattailShots?PHASE_BALLOON_FLYING:PHASE_BALLOON_POPPING));
        }
        assert(cattailTarget.health==(boosted?980:1000) && cattailTarget.mCataclysmCactusBalloonHits==0);
    }
    board.mCoins.clear();
    for(int hits=0;hits<5;++hits) for(int health:{10,20}) {
        Zombie legacy; legacy.mBoard=&board; legacy.mZombieType=ZOMBIE_BALLOON;
        legacy.mZombiePhase=PHASE_BALLOON_FLYING;
        legacy.mFlyingHealth=health; legacy.mFlyingMaxHealth=20; legacy.mCataclysmCactusBalloonHits=hits;
        ApplySavedBalloonBalance(&board,&legacy);
        const int expected=std::max(1,health*(100-hits*14)/20);
        assert(legacy.mFlyingHealth==expected && legacy.mFlyingMaxHealth==100 && legacy.mCataclysmCactusBalloonHits==0);
        ApplySavedBalloonBalance(&board,&legacy);
        assert(legacy.mFlyingHealth==expected);
    }
    for(int health:{1,35,56,70}) {
        Zombie saved; saved.mBoard=&board; saved.mZombieType=ZOMBIE_BALLOON;
        saved.mZombiePhase=PHASE_BALLOON_FLYING; saved.mFlyingHealth=health; saved.mFlyingMaxHealth=70;
        ApplySavedBalloonBalance(&board,&saved);
        const int expected=std::max(1,health*100/70);
        assert(saved.mFlyingHealth==expected && saved.mFlyingMaxHealth==100);
        ApplySavedBalloonBalance(&board,&saved);
        assert(saved.mFlyingHealth==expected);
    }
    {
        Zombie mixed; mixed.mBoard=&board; mixed.mZombieType=ZOMBIE_BALLOON;
        mixed.mZombiePhase=PHASE_BALLOON_FLYING; mixed.InitBalloon();
        for(int damage:{14,20,28}) mixed.TakeDamage(damage,0);
        assert(mixed.mFlyingHealth==38 && mixed.mZombiePhase==PHASE_BALLOON_FLYING);
        mixed.TakeDamage(40,0);
        assert(mixed.mFlyingHealth==0 && mixed.mZombiePhase==PHASE_BALLOON_POPPING && mixed.health==998);
        Board vanilla; vanilla.world=0; Zombie ordinary; ordinary.mBoard=&vanilla;
        ordinary.mZombieType=ZOMBIE_BALLOON; ordinary.mZombiePhase=PHASE_BALLOON_FLYING;
        ordinary.InitBalloon(); ApplySavedBalloonBalance(&vanilla,&ordinary);
        assert(ordinary.mFlyingHealth==20 && ordinary.mFlyingMaxHealth==20);
        ordinary.TakeDamage(20,0);
        assert(ordinary.mZombiePhase==PHASE_BALLOON_POPPING && ordinary.health==1000);
    }
    for(bool dead:{false,true}) {
        Zombie landed; landed.mBoard=&board; landed.mZombieType=ZOMBIE_BALLOON;
        landed.mZombiePhase=dead?PHASE_BALLOON_FLYING:PHASE_BALLOON_WALKING;
        landed.mFlyingHealth=dead?20:0; landed.mFlyingMaxHealth=20; landed.mDead=dead;
        ApplySavedBalloonBalance(&board,&landed);
        assert(landed.mFlyingHealth==(dead?20:0) && landed.mFlyingMaxHealth==20);
    }
    {
        Zombie legacy; PortableSaveContext old; SyncBalloonHits(old,legacy);
        assert(!old.mFailed && legacy.mCataclysmCactusBalloonHits==0);
        for(int invalid:{-1,6}) {
            PortableSaveContext bad; bad.reader.values={static_cast<uint32_t>(invalid)};
            SyncBalloonHits(bad,legacy); assert(bad.mFailed);
        }
    }
    for (float direction : {-3.33f, 0.0f, 2.88f}) {
        std::vector<Zombie> crowd(3);
        board.mZombies = {&crowd.front()};
        Projectile star{&board,&app};
        star.mProjectileType = PROJECTILE_STAR; star.mMotionType = MOTION_STAR;
        star.mVelX = direction; star.mPosY = 200; star.mShadowY = 220;
        star.CheckForCollision();
        assert(!star.mDead && star.mStarHitZombieIDs.size() == 1);
        const unsigned expectedFlags = direction < 0 ? 1U << DAMAGE_BYPASSES_SHIELD : 0U;
        assert(crowd.front().hits == 2 && crowd.front().health == 966);
        assert((crowd.front().damage == std::vector<int>{20,14}));
        assert((crowd.front().flags == std::vector<unsigned>{expectedFlags,expectedFlags}));
        for (int tick=0; tick<100; ++tick) star.CheckForCollision();
        star.Hit(&crowd.front());
        star.mPosX = 200; star.CheckForCollision();
        star.mPosX = 0; star.CheckForCollision();
        assert(crowd.front().hits == 2);
        PortableSaveContext savedStar; savedStar.mReading = false;
        SyncProjectileExtras(savedStar, star);
        Projectile resumed{&board,&app};
        resumed.mProjectileType = PROJECTILE_STAR; resumed.mMotionType = MOTION_STAR;
        resumed.mVelX = direction; resumed.mPosY = 200; resumed.mShadowY = 220;
        PortableSaveContext loadStar; loadStar.reader.values = savedStar.output;
        SyncProjectileExtras(loadStar,resumed);
        assert(!loadStar.mFailed && !resumed.mDead && resumed.mStarHitZombieIDs == star.mStarHitZombieIDs);
        resumed.CheckForCollision();
        assert(crowd.front().hits == 2);
        crowd.front() = Zombie{}; crowd.front().generation = 2;
        resumed.CheckForCollision();
        assert(crowd.front().hits == 2 && crowd.front().health == 966 && resumed.mDead);
        assert(resumed.mStarHitZombieIDs.size() == 2);
        for (size_t i=1; i<crowd.size(); ++i) assert(crowd[i].hits == 0);
        for (auto& zombie : crowd) zombie = Zombie{};
        board.mZombies = {&crowd[0],&crowd[1],&crowd[2]};
        Projectile another{&board,&app};
        another.mProjectileType = PROJECTILE_STAR; another.mMotionType = MOTION_STAR;
        another.mVelX = direction; another.mPosY = 200; another.mShadowY = 220;
        another.CheckForCollision();
        assert(another.mDead && another.mStarHitZombieIDs.size() == 2);
        for (size_t i=0; i<2; ++i) {
            assert((crowd[i].damage == std::vector<int>{20,14}));
            assert((crowd[i].flags == std::vector<unsigned>{expectedFlags,expectedFlags}));
        }
        assert(crowd.back().hits == 0);
    }
    for (int previousTargets : {2,3,80}) {
        Projectile oldStar{&board,&app}; oldStar.mProjectileType = PROJECTILE_STAR;
        for (int i=0; i<previousTargets; ++i) oldStar.mStarHitZombieIDs.push_back(65536+i+1);
        PortableSaveContext saved; saved.mReading = false; SyncProjectileExtras(saved,oldStar);
        Projectile resumed{&board,&app}; resumed.mProjectileType = PROJECTILE_STAR;
        PortableSaveContext loaded; loaded.reader.values = saved.output; SyncProjectileExtras(loaded,resumed);
        assert(!loaded.mFailed && resumed.mDead);
        assert(resumed.mStarHitZombieIDs == oldStar.mStarHitZombieIDs);
    }
    {
        Zombie regular, dead, immune, otherLane, snorkel, digger, boss;
        dead.mDead = true; immune.eligible = false; otherLane.mRow = 3;
        snorkel.mZombiePhase = PHASE_SNORKEL_WALKING_IN_POOL;
        digger.mZombieType = ZOMBIE_DIGGER; boss.mZombieType = ZOMBIE_BOSS; boss.mRow = 0;
        board.mZombies = {&regular,&dead,&immune,&otherLane,&snorkel,&digger,&boss};
        Projectile star{&board,&app};
        star.mProjectileType = PROJECTILE_STAR; star.mMotionType = MOTION_STAR;
        star.mPosY = 200; star.mShadowY = 220;
        star.CheckForCollision();
        assert(regular.hits == 2 && boss.hits == 2 && star.mDead);
        for (auto* excluded : {&dead,&immune,&otherLane,&snorkel,&digger}) assert(excluded->hits == 0);
        board.mZombies = {&digger};
        Projectile later{&board,&app}; later.mProjectileType = PROJECTILE_STAR;
        later.mMotionType = MOTION_STAR; later.mPosY = 200; later.mShadowY = 220;
        later.CheckForCollision(); assert(digger.hits == 0);
        later.mProjectileAge = 25; later.CheckForCollision(); assert(digger.hits == 2 && !later.mDead);
        regular = Zombie{}; regular.generation = 2; regular.mOnHighGround = true;
        board.mZombies = {&regular};
        later.CheckForCollision(); assert(regular.hits == 0);
        later.mOnHighGround = true; later.CheckForCollision(); assert(regular.hits == 2 && later.mDead);
        Zombie weak; weak.health = 20; board.mZombies = {&weak};
        Projectile lethal{&board,&app}; lethal.mProjectileType = PROJECTILE_STAR;
        lethal.Hit(&weak); assert(weak.hits == 1 && weak.health == 0 && !lethal.mDead);
        Zombie phaseChange; phaseChange.immuneAfterHit = true; board.mZombies = {&phaseChange};
        Projectile phaseStar{&board,&app}; phaseStar.mProjectileType = PROJECTILE_STAR;
        phaseStar.Hit(&phaseChange); assert(phaseChange.hits == 1 && !phaseStar.mDead);
        Zombie boostedStarTarget; board.mZombies = {&boostedStarTarget}; board.mCoins = {&diamond};
        Projectile boostedStar{&board,&app}; boostedStar.mProjectileType = PROJECTILE_STAR;
        boostedStar.Hit(&boostedStarTarget);
        assert((boostedStarTarget.damage == std::vector<int>{40,28}));
        board.mCoins.clear();
        Zombie vanillaTarget; board.mZombies = {&vanillaTarget}; board.world = 0;
        Projectile vanillaStar{&board,&app}; vanillaStar.mProjectileType = PROJECTILE_STAR;
        vanillaStar.Hit(&vanillaTarget);
        assert(vanillaStar.mDead && vanillaTarget.hits == 1 && vanillaTarget.health == 980);
        board.world = 1;
        Projectile legacyStar{&board,&app}; legacyStar.mProjectileType = PROJECTILE_STAR;
        PortableSaveContext oldStar; oldStar.reader.values = {0,0};
        SyncProjectileExtras(oldStar,legacyStar);
        assert(!oldStar.mFailed && legacyStar.mStarHitZombieIDs.empty());
        legacyStar.Hit(&vanillaTarget); assert(vanillaTarget.hits == 3 && !legacyStar.mDead);
        Projectile terrainStar{&board,&app}; terrainStar.mProjectileType = PROJECTILE_STAR;
        terrainStar.Hit(nullptr); assert(terrainStar.mDead);
        for (auto values : {std::deque<uint32_t>{0,0,65537}, std::deque<uint32_t>{0,0,1,0}}) {
            Projectile corrupt{&board,&app}; PortableSaveContext invalid;
            invalid.reader.values = values; SyncProjectileExtras(invalid,corrupt); assert(invalid.mFailed);
        }
    }

    PortableSaveContext writing; writing.mReading = false;
    gun.mGatlingFireTicks = 999; gun.mGatlingIdleTicks = 123;
    SyncGatling(writing,gun);
    Plant loaded{&board,&app}; PortableSaveContext reading;
    reading.reader.values = writing.output; SyncGatling(reading,loaded);
    assert(!reading.mFailed && loaded.mGatlingFireTicks == 999 && loaded.mGatlingIdleTicks == 123);
    PortableSaveContext old; Plant legacy{&board,&app}; SyncGatling(old,legacy);
    assert(!old.mFailed && legacy.mGatlingFireTicks == 0 && legacy.mGatlingIdleTicks == 500);
    assert(loaded.AttackSpeedUnits() == 200 && legacy.AttackSpeedUnits() == 200);
    Projectile oldProjectile{&board,&app}; PortableSaveContext oldProjectileSave;
    oldProjectileSave.reader.values = {0};
    SyncProjectileExtras(oldProjectileSave, oldProjectile);
    assert(oldProjectile.mFirstPiercedZombieID == 0);
    for (auto values : {std::deque<uint32_t>{1501,0}, std::deque<uint32_t>{1,501}}) {
        PortableSaveContext invalid; invalid.reader.values = values; SyncGatling(invalid,legacy);
        assert(invalid.mFailed);
    }

    std::vector<Rect> draws; Graphics graphics{&draws};
    for (uint32_t ticks : {0,750,1500}) {
        draws.clear(); gun.mGatlingFireTicks = ticks;
        gun.DrawGatlingSpeedMeter(&graphics,4);
        assert(draws.size() == 2 && draws[0].mX == 70 && draws[0].mHeight == 40);
        assert(draws[1].mHeight == 36);
        assert(draws[1].mY + draws[1].mHeight == 52);
        assert(meterText == "1.00x");
    }
    draws.clear(); gun.onBoard = false; gun.DrawGatlingSpeedMeter(&graphics,0); assert(draws.empty());
    gun.onBoard = true; gun.mSquished = true; gun.DrawGatlingSpeedMeter(&graphics,0); assert(draws.empty());
    gun.mSquished = false; gun.mDead = true; gun.DrawGatlingSpeedMeter(&graphics,0); assert(draws.empty());
    std::cout << "Passed: Cactus ground/anti-air spikes deal 14 damage and pierce two enemies without repeat hits; balloons have 100 damage-based HP (8 normal / 4 boosted Cactus shots, 5 normal / 3 boosted Cattail shots), mixed attacks and overkill work normally; remaining balloon HP saves without healing, 70-HP saves rescale once, old hit counts migrate once and vanilla keeps 20 balloon HP; saved pierce; Gatling fires six straight 30-damage and six angled 15-damage peas per burst, crosses lanes on five/six-lane lawns, leaves lawn edges; Torchwood deals 60 straight / 30 angled damage with normal fire splash; diamond doubles direct and splash damage once; two-shot Repeater unchanged; "
                 "60 Torchwood damage with normal fire splash, radius, armor flags, resistance and crowd cap for all three shooters; Snow Peas pierce once with save/load preserving remaining hits; Peashooter piercing preserved; "
                 "vanilla Gatling speed with or without a Twin Sunflower; "
                 "complete Repeater pairs across target loss, planting phases and save/reload; "
                 "original shooting animations, 25-tick spacing and 136-150-tick cycles; "
                 "pause, gaps, Scaredy buffs, legacy projectile migration and speed meter; "
                 "Starfruit one-zombie piercing with at most two targets, per-zombie immediate 20+14 pairs, no repeat overlap hits, "
                 "directional shield flags, eligibility/terrain rules, diamond scaling, save history, recycled slots and former unlimited-save migration.\n";
}
"""

with tempfile.TemporaryDirectory(prefix="gatling-test-") as directory:
    executable = str(Path(directory) / "gatling-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness, text=True, check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
