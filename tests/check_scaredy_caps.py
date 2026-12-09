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
tuning = (root / "src/Lawn/Cataclysm.cpp").read_text()
save = (root / "src/Lawn/System/SaveGame.cpp").read_text()
projectile = (root / "src/Lawn/Projectile.cpp").read_text()
projectile_header = (root / "src/Lawn/Projectile.h").read_text()
zombie = (root / "src/Lawn/Zombie.cpp").read_text()


def block(text, marker):
    start = text.index(marker)
    opening = text.index("{", start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    return text[start:end]


save_tail = block(save, "static void SyncPlantTailPortable(")
source_tail = save_tail[save_tail.index("\t// Older saves retain their total bonus;"):
                        save_tail.index("\n\tif (!theContext.mReading",
                                        save_tail.index("thePlant.mScaredyPulseStacks = std::min"))]
fire = block(plant, "void Plant::Fire(")
marking = fire[fire.index("\tif (mSeedType == SEED_SCAREDYSHROOM)"):
               fire.index("\tif (mSeedType == SEED_PEASHOOTER &&")]
abilities = block(plant, "void Plant::UpdateAbilities()")
restore_shooter = block(abilities, "if (mSeedType == SEED_SCAREDYSHROOM &&")
shooting_gate = block(abilities, "if (mSubclass == PlantSubClass::SUBCLASS_SHOOTER &&")
definition = next(line.strip().rstrip(",") for line in plant.splitlines()
                  if ".mSeedType = SeedType::SEED_SCAREDYSHROOM," in line)
torchwood_guard = block(projectile, "void Projectile::ConvertToFireball(").split(
    "\n\tmProjectileType =")[0]
harness = r"""
#include "Lawn/Cataclysm.h"
#include <algorithm>
#include <cassert>
#include <cmath>
#include <deque>
#include <iostream>
#include <limits>
#include <vector>
#define PVZP_ASSERT(condition) assert(condition)
""" + block(header, "enum PlantState :") + ";\n"
harness += block(header, "enum PlantSubClass :") + ";\n"
harness += block(header, "enum PlantOnBungeeState :") + r""";
class Image;
""" + block(header, "class PlantDefinition") + r""";
const PlantDefinition& GetPlantDefinition(SeedType seed) {
    assert(seed == SEED_SCAREDYSHROOM);
    static const PlantDefinition definition = """ + definition + r""";
    return definition;
}
constexpr int SCAREDY_PULSE_INTERVAL = 1000;
constexpr uint32_t DATA_ARRAY_MAX_SIZE = 65536;
enum class FoleyType { FOLEY_PLANTGROW, FOLEY_FROZEN };
struct Reanimation { int mLoopCount = 1; };
struct LawnApp {
    Reanimation body;
    Reanimation* ReanimationGet(int) { return &body; }
    void PlayFoley(FoleyType) {}
    void AddPvzpParticle(float, float, int, ParticleEffect) {}
};
float RandRangeFloat(float low, float) { return low; }
int RandRangeInt(int low, int) { return low; }
struct Plant;
struct Projectile;
struct Plants : std::vector<Plant*> {
    Plant* DataArrayTryToGet(uint32_t);
    uint32_t DataArrayGetID(Plant*);
};
struct Board {
    Plants mPlants;
    void RemoveParticleByType(ParticleEffect) {}
};
struct Plant {
    static constexpr uint32_t ATTACK_RATE_SCALE = 200;
    static constexpr uint32_t GATLING_ACCELERATION_TICKS = 1500;
    Board* mBoard;
    LawnApp* mApp;
    uint32_t id;
    int mPlantCol = 3, mRow = 2, mPlantHealth = 300, mBodyReanimID = 0;
    int mStateCountdown = 0, mEatenFlashCountdown = 0;
    int mShootingCounter = 0, mLaunchCounter = 0, mLaunchRate = 0, shooterTicks = 0;
    PlantSubClass mSubclass = SUBCLASS_NORMAL;
    bool mDead = false, mSquished = false, mIsOnBoard = true, sun = false;
    PlantState mState = STATE_READY;
    PlantOnBungeeState mOnBungeeState = NOT_ON_BUNGEE;
    SeedType mSeedType = SEED_SUNFLOWER;
    uint32_t mScaredyPulseStacks = 0;
    uint32_t mGatlingFireTicks = 0;
    struct ScaredyPulseSource { uint32_t mPlantID, mStacks; };
    std::vector<ScaredyPulseSource> mScaredyPulseSources;
    void PlayBodyReanim(const char*, ReanimLoopType, int, float) {}
    void PlayIdleAnim(float) {}
    bool MakesSun() const { return sun; }
    uint32_t AttackSpeedUnits() const;
    int DamageWithScaredyPulse(int) const;
    void UpdateScaredyShroom();
    void UpdateShooter() { ++shooterTicks; }
    void RestoreShooter() {
""" + restore_shooter + r"""
    }
    void TickShooter() {
        int anAttackTicks = 1;
""" + shooting_gate + r"""
    }
    ProjectileType ShotType() {
        ProjectileType aProjectileType;
""" + block(fire, "switch (mSeedType)") + r"""
        return aProjectileType;
    }
    void MarkShot(Projectile*);
    void Pulse() {
        mState = STATE_SCAREDYSHROOM_RAISING;
        UpdateScaredyShroom();
    }
};
Plant* Plants::DataArrayTryToGet(uint32_t id) {
    for (Plant* plant : *this) if (plant->id == id) return plant;
    return nullptr;
}
uint32_t Plants::DataArrayGetID(Plant* plant) { return plant->id; }
namespace Cataclysm {
const World& ForBoard(const Board*) {
    static const World world{1, 100, 100, 100, 150, 15};
    return world;
}
""" + block(tuning, "int ScaredyPulseDamage(") + "\n}\n"
harness += "\n".join(
    block(plant, marker)
    for marker in (
        "void Plant::UpdateScaredyShroom()",
        "int Plant::DamageWithScaredyPulse(",
        "uint32_t Plant::AttackSpeedUnits() const",
    )
)
harness += r"""
struct Zombie {
    LawnApp* mApp;
    Board* mBoard;
    ZombieType mZombieType = ZOMBIE_NORMAL;
    ZombiePhase mZombiePhase = PHASE_ZOMBIE_NORMAL;
    int mIceTrapCounter = 0, mChilledCounter = 0, health = 1000, hits = 0;
    bool mInPool = false, mMindControlled = false, eligible = true;
    bool IsDeadOrDying() { return health <= 0; }
    bool IsBobsledTeamWithSled() { return false; }
    bool IsFlying() { return false; }
    bool IsBouncingPogo() { return false; }
    bool IsChilled() { return mChilledCounter > 0; }
    bool IsFireResistant() { return false; }
    bool EffectedByDamage(unsigned) { return eligible; }
    void TakeDamage(int damage, unsigned flags) {
        assert(flags == 0);
        if (eligible) { health -= damage; ++hits; }
    }
    void UpdateAnimSpeed() {}
    void StopZombieSound() {}
    void StartZombieSound() {}
    void BalloonPropellerHatSpin(bool) {}
    void AddAttachedParticle(int, int, ParticleEffect) {}
    bool CanBeChilled();
    bool CanBeFrozen();
    void ApplyChill(bool, int duration = 0);
    void HitIceTrap(int duration = 0);
    void RemoveIceTrap();
    void TickCold() {
""" + block(block(zombie, "void Zombie::UpdatePlaying()"), "if (mIceTrapCounter > 0)") + "\n"
harness += block(block(zombie, "void Zombie::UpdatePlaying()"), "if (mChilledCounter > 0)") + r"""
    }
};
""" + "\n".join(block(zombie, marker) for marker in (
    "bool Zombie::CanBeChilled()", "bool Zombie::CanBeFrozen()",
    "void Zombie::ApplyChill(", "void Zombie::HitIceTrap(", "void Zombie::RemoveIceTrap()",
)) + "\n"
harness += block(projectile_header, "class ProjectileDefinition") + ";\n"
harness += block(projectile, "constinit const ProjectileDefinition gProjectileDefinition[]") + r""";
void SetBit(unsigned& flags, int bit, bool set) {
    if (set) flags |= 1U << bit; else flags &= ~(1U << bit);
}
struct Projectile {
""" + "\n".join(line for line in projectile_header.splitlines() if "static constexpr int CATACLYSM_" in line) + r"""
    LawnApp* mApp;
    int mDamageRangeFlags = 1, mRenderOrder = 0, mHitTorchwoodGridX = -1;
    uint32_t mScaredyPulseStacks = 0;
    float mPosX = 0, mPosY = 0, mVelX = 3.33f;
    ProjectileType mProjectileType = PROJECTILE_PEA;
    ProjectileMotion mMotionType = MOTION_STRAIGHT;
    bool mDead = false;
    void Die() { mDead = true; }
    bool IsSplashDamage(Zombie*) { return false; }
    const ProjectileDefinition& GetProjectileDef();
    unsigned GetDamageFlags(Zombie*);
    void ConvertForTest(int);
    void Hit(Zombie* theZombie) {
""" + block(block(projectile, "void Projectile::DoImpact("),
            "if (theZombie && (mDamageRangeFlags & CATACLYSM_SCAREDY)") + r"""
    }
};
""" + block(projectile, "const ProjectileDefinition& Projectile::GetProjectileDef()") + "\n"
harness += block(projectile, "unsigned int Projectile::GetDamageFlags(") + "\n"
harness += torchwood_guard.replace("Projectile::ConvertToFireball", "Projectile::ConvertForTest") + r"""
    mProjectileType = PROJECTILE_FIREBALL;
}
"""
harness += "\nvoid Plant::MarkShot(Projectile* aProjectile) {\n" + marking + "\n}\n"
harness += r"""
struct Reader {
    std::deque<uint32_t> values;
    bool AtEnd() { return values.empty(); }
};
struct PortableSaveContext {
    bool mReading = true, mFailed = false;
    Reader reader;
    Reader* mReader = &reader;
    std::vector<uint32_t> output;
    void SyncUInt32(uint32_t& value) {
        if (!mReading) { output.push_back(value); return; }
        assert(!reader.values.empty());
        value = reader.values.front();
        reader.values.pop_front();
    }
};
void SyncSources(PortableSaveContext& theContext, Plant& thePlant) {
""" + source_tail + r"""
}

int main() {
    Board board;
    LawnApp app;
    Plant scaredy{&board, &app, 999};
    scaredy.mSeedType = SEED_SCAREDYSHROOM;
    scaredy.mState = STATE_SCAREDYSHROOM_LOWERING;
    scaredy.RestoreShooter();
    assert(scaredy.mSubclass == SUBCLASS_SHOOTER && scaredy.mLaunchRate == 150);
    assert(scaredy.mState == STATE_SCAREDYSHROOM_LOWERING);
    scaredy.TickShooter();
    assert(scaredy.shooterTicks == 0);
    scaredy.mState = STATE_READY; scaredy.mStateCountdown = 0; scaredy.mShootingCounter = 10;
    scaredy.UpdateScaredyShroom();
    assert(scaredy.mState == STATE_READY);
    scaredy.TickShooter();
    assert(scaredy.shooterTicks == 0);
    scaredy.mShootingCounter = 0;
    scaredy.UpdateScaredyShroom();
    assert(scaredy.mState == STATE_SCAREDYSHROOM_LOWERING);
    scaredy.mState = STATE_READY; scaredy.mStateCountdown = 500;
    scaredy.TickShooter();
    assert(scaredy.shooterTicks == 1);
    Projectile pea{&app};
    pea.mProjectileType = scaredy.ShotType();
    scaredy.MarkShot(&pea);
    assert(pea.mProjectileType == PROJECTILE_PEA && pea.GetProjectileDef().mDamage == 10);
    pea.ConvertForTest(4);
    assert(pea.mProjectileType == PROJECTILE_PEA);
    Zombie target{&app, &board};
    pea.Hit(&target);
    assert(pea.mDead && target.health == 990 && target.hits == 1);
    assert(target.mIceTrapCounter == 50 && target.mChilledCounter == 200);
    for (int tick = 0; tick < 49; ++tick) target.TickCold();
    assert(target.mIceTrapCounter == 1 && target.mChilledCounter == 151);
    target.TickCold();
    assert(target.mIceTrapCounter == 0 && target.mChilledCounter == 150);
    for (int tick = 0; tick < 149; ++tick) target.TickCold();
    assert(target.mChilledCounter == 1);
    target.TickCold();
    assert(target.mChilledCounter == 0);
    target.mIceTrapCounter = 25; target.mChilledCounter = 175;
    pea.Hit(&target);
    assert(target.mIceTrapCounter == 50 && target.mChilledCounter == 200);
    target.mIceTrapCounter = 600; target.mChilledCounter = 1300;
    pea.Hit(&target);
    assert(target.mIceTrapCounter == 600 && target.mChilledCounter == 1300);
    Zombie immune{&app, &board}; immune.mZombieType = ZOMBIE_ZAMBONI;
    pea.Hit(&immune);
    assert(immune.health == 990 && immune.mIceTrapCounter == 0 && immune.mChilledCounter == 0);
    Zombie jumping{&app, &board}; jumping.mZombiePhase = PHASE_POLEVAULTER_IN_VAULT;
    pea.Hit(&jumping);
    assert(jumping.mIceTrapCounter == 0 && jumping.mChilledCounter == 150);
    Zombie protectedZombie{&app, &board}; protectedZombie.eligible = false;
    pea.Hit(&protectedZombie);
    assert(protectedZombie.health == 1000 && protectedZombie.mIceTrapCounter == 0 && protectedZombie.mChilledCounter == 0);
    Zombie buffedTarget{&app, &board}; pea.mScaredyPulseStacks = 20;
    pea.Hit(&buffedTarget);
    assert(buffedTarget.health == 980 && buffedTarget.mIceTrapCounter == 50 && buffedTarget.mChilledCounter == 200);
    Plant recipient{&board, &app, 1};
    recipient.sun = true;
    std::vector<Plant> donors;
    donors.reserve(8);
    for (int i = 0; i < 8; ++i) {
        donors.push_back(Plant{&board, &app, static_cast<uint32_t>(i + 2)});
        donors.back().mSeedType = SEED_SCAREDYSHROOM;
        donors.back().mPlantCol = 2 + i % 3;
        donors.back().mRow = 1 + i / 3;
    }
    board.mPlants.push_back(&recipient);
    for (Plant& donor : donors) board.mPlants.push_back(&donor);

    for (int pulse = 0; pulse < 9; ++pulse) donors[0].Pulse();
    assert(recipient.mScaredyPulseStacks == 9);
    assert(recipient.DamageWithScaredyPulse(20) == 29);
    assert(recipient.AttackSpeedUnits() == 290);
    donors[0].Pulse();
    for (int pulse = 0; pulse < 30; ++pulse) donors[0].Pulse();
    assert(recipient.mScaredyPulseStacks == 10);
    assert(recipient.mScaredyPulseSources.front().mStacks == 10);
    assert(recipient.DamageWithScaredyPulse(20) == 30);
    assert(recipient.AttackSpeedUnits() == 300);

    for (int source = 1; source < 8; ++source)
        for (int pulse = 0; pulse < 30; ++pulse) donors[source].Pulse();
    assert(recipient.mScaredyPulseStacks == 40);
    assert(recipient.DamageWithScaredyPulse(20) == 60);
    assert(recipient.AttackSpeedUnits() == 600);
    for (const auto& source : recipient.mScaredyPulseSources)
        assert(source.mStacks <= 10);
    assert(recipient.mScaredyPulseSources[3].mStacks == 10);
    assert(recipient.mScaredyPulseSources[4].mStacks == 0);
    assert(recipient.mScaredyPulseSources[6].mStacks == 0);
    assert(recipient.mScaredyPulseSources[7].mStacks == 0);

    donors[0].mDead = true;
    Plant replacement{&board, &app, 100};
    replacement.mSeedType = SEED_SCAREDYSHROOM;
    board.mPlants.push_back(&replacement);
    for (int pulse = 0; pulse < 30; ++pulse) replacement.Pulse();
    assert(recipient.mScaredyPulseStacks == 40);
    assert(recipient.DamageWithScaredyPulse(20) == 60);
    assert(recipient.AttackSpeedUnits() == 600);

    // Old in-flight projectiles and unattributed stacks use the same total limit.
    assert(Cataclysm::ScaredyPulseDamage(20, UINT32_MAX) == 60);
    recipient.mScaredyPulseStacks = UINT32_MAX;
    assert(recipient.AttackSpeedUnits() == 600);
    assert(Cataclysm::ScaredyPulseDamage(20, 0) == 20);

    for (uint32_t oldStacks : {20U, 50U}) {
        Plant oldSource{&board, &app, 200};
        oldSource.mScaredyPulseStacks = oldStacks;
        PortableSaveContext oldSave;
        oldSave.reader.values = {1, 2, oldStacks};
        SyncSources(oldSave, oldSource);
        assert(!oldSave.mFailed);
        assert(oldSource.mScaredyPulseStacks == 10);
        assert(oldSource.mScaredyPulseSources[0].mStacks == 10);
    }

    Plant oldCombined{&board, &app, 201};
    oldCombined.mScaredyPulseStacks = 350;
    PortableSaveContext combinedSave;
    combinedSave.reader.values.push_back(7);
    for (uint32_t id = 2; id < 9; ++id) {
        combinedSave.reader.values.push_back(id);
        combinedSave.reader.values.push_back(50);
    }
    SyncSources(combinedSave, oldCombined);
    assert(!combinedSave.mFailed && oldCombined.mScaredyPulseStacks == 40);
    for (const auto& source : oldCombined.mScaredyPulseSources)
        assert(source.mStacks == 10);

    Plant unattributed{&board, &app, 202};
    unattributed.mScaredyPulseStacks = 300;
    PortableSaveContext legacySave;
    SyncSources(legacySave, unattributed);
    assert(!legacySave.mFailed && unattributed.mScaredyPulseStacks == 40);

    PortableSaveContext writer;
    writer.mReading = false;
    SyncSources(writer, oldCombined);
    PortableSaveContext reloaded;
    reloaded.reader.values.assign(writer.output.begin(), writer.output.end());
    Plant roundTrip{&board, &app, 203};
    roundTrip.mScaredyPulseStacks = oldCombined.mScaredyPulseStacks;
    SyncSources(reloaded, roundTrip);
    assert(!reloaded.mFailed && roundTrip.mScaredyPulseStacks == 40);
    assert(roundTrip.mScaredyPulseSources.size() == 7);

    PortableSaveContext invalid;
    invalid.reader.values = {1, 2, 51};
    SyncSources(invalid, roundTrip);
    assert(invalid.mFailed);
    std::cout << "Passed: purple peas deal 10 base damage, freeze for 0.5 seconds then slow for 1.5, "
                 "respect immunities, preserve Torchwood behavior and shooting/pulse states; "
                 "+50% per source, +200% total for damage and sun speed; "
                 "replacement sources cannot exceed the total; old saves migrate "
                 "without rejection, and invalid source data still fails.\n";
}
"""

with tempfile.TemporaryDirectory(prefix="scaredy-caps-test-") as directory:
    executable = str(Path(directory) / "caps-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness,
        text=True,
        check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
