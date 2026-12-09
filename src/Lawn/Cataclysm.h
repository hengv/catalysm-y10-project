#pragma once

#include "ConstEnums.h"
#include <cstdint>

class Board;
class Zombie;

namespace Cataclysm
{
struct World
{
    int number;
    int health;
    int walkSpeed;
    int chewDamage;
    int startingSun;
    int variantChance;
};

struct Variant
{
    ZombieType type;
    const char* name;
    const char* description;
    int red, green, blue;
    int bodyHealth = 100;
    int armorHealth = 100;
    int walkSpeed = 100;
    int chewDamage = 100;
};

struct PlantTuning
{
    int cost;
    int recharge;
    int health = 0;
    int launchRate = 0;
    int shots = 0;
    const char* ability = nullptr;
};

inline constexpr int SCAREDY_PULSE_BONUS_PERCENT = 5;
inline constexpr int SCAREDY_PULSE_MAX_BONUS_PERCENT = 100;
inline constexpr uint32_t SCAREDY_PULSE_MAX_STACKS =
    (SCAREDY_PULSE_MAX_BONUS_PERCENT + SCAREDY_PULSE_BONUS_PERCENT - 1) / SCAREDY_PULSE_BONUS_PERCENT;
inline constexpr int SCAREDY_PULSE_TOTAL_MAX_BONUS_PERCENT = 600;
inline constexpr uint32_t SCAREDY_PULSE_TOTAL_MAX_STACKS =
    SCAREDY_PULSE_TOTAL_MAX_BONUS_PERCENT / SCAREDY_PULSE_BONUS_PERCENT;
inline constexpr uint64_t ScaredyPulseBonusPercent(uint32_t theStacks)
{
    const uint32_t aStacks = theStacks > SCAREDY_PULSE_TOTAL_MAX_STACKS ? SCAREDY_PULSE_TOTAL_MAX_STACKS : theStacks;
    return static_cast<uint64_t>(aStacks) * SCAREDY_PULSE_BONUS_PERCENT;
}
int ScaredyPulseDamage(int theDamage, uint32_t theStacks);

const PlantTuning* FindPlantTuning(SeedType theSeed);
const PlantTuning* PlantTuningFor(const Board* theBoard, SeedType theSeed);
inline constexpr int ScaleSeedRecharge(int theTicks) { return theTicks * 3 / 5; }
inline constexpr int SeedRechargeTime(SeedType theSeed, SeedType theImitaterType, int theBaseTicks)
{
    const SeedType aSeed = theSeed == SEED_IMITATER && theImitaterType != SEED_NONE ? theImitaterType : theSeed;
    if (aSeed >= SEED_PUFFSHROOM || aSeed == SEED_PEASHOOTER || aSeed == SEED_SUNFLOWER ||
        aSeed == SEED_POTATOMINE || aSeed == SEED_CHOMPER || aSeed == SEED_REPEATER)
        return theBaseTicks;
    return ScaleSeedRecharge(theBaseTicks);
}

struct Breach
{
    int col = -1;
    int row = -1;
    int squad = 0;
    ZombieType leader = ZOMBIE_INVALID;
    explicit operator bool() const { return row >= 0; }
};

inline constexpr bool ENABLE_BOSS_ESCORT = false;

const World& ForBoard(const Board* theBoard);
bool HasZombieAbilities(const Board* theBoard);
bool IsDay(const Board* theBoard);
bool IsDayFinale(const Board* theBoard);
const char* DayPlantAbility(SeedType theSeed);
const char* ZombieAbility(ZombieType theType);
inline constexpr int VARIANT_CHANCE = 15;
inline constexpr int ADVENTURE_SPAWN_MULTIPLIER = 8;
inline constexpr int VANILLA_WALLNUT_HEALTH = 4000;
inline constexpr int WALLNUT_MAX_HEALTH = 6000;
inline constexpr int VANILLA_GARGANTUAR_HEALTH = 3000;
inline constexpr int VANILLA_BUCKETHEAD_HEALTH = 1370;
inline constexpr int BUCKETHEAD_TOTAL_HEALTH = 2700;
inline constexpr int VANILLA_CONEHEAD_HEALTH = 640;
inline constexpr int VANILLA_NEWSPAPER_PAPER_HEALTH = 150;
inline constexpr int SQUIRE_PAPER_HEALTH = 4 * VANILLA_NEWSPAPER_PAPER_HEALTH;
inline constexpr int GRANTED_DOOR_HEALTH = 1100;
inline constexpr int PROTECTOR_GRANT_INTERVAL = 500;
inline constexpr int NEWSPAPER_BODY_HEALTH = 1200;
inline constexpr int FOOTBALL_BODY_HEALTH = 2100;
inline constexpr int DOLPHIN_BODY_HEALTH = 2500;
inline constexpr int ZAMBONI_BODY_HEALTH = 1350;
inline constexpr int BLACK_ICE_BODY_HEALTH = 2000;
inline constexpr int VANILLA_GATLING_HEAD_HEALTH = 270;
inline constexpr int GATLING_HEAD_HEALTH = 3 * VANILLA_GATLING_HEAD_HEALTH;
Breach BreachForWave(Board& theBoard, int theWave);
ZombieType RollGraveZombie();
const Variant* FindVariant(ZombieType theType);
const Variant& ConeThrowerVariant();
const Variant* ActiveVariant(const Zombie& theZombie);
bool IsEnderConehead(const Zombie& theZombie);
bool UsesLongPoleVault(const Zombie& theZombie);
bool VariantAllowed(const Board* theBoard, ZombieType theType);
int VariantChance(ZombieType theType);
int ChewSpeedPercent(const Zombie& theZombie);
struct ZombieVariantRoll
{
    bool variant = false;
    CataclysmZombieRole role = CataclysmZombieRole::NONE;
};
ZombieVariantRoll RollVariant(const Board& theBoard, ZombieType theType);
int WaveBudget(const World& theWorld, int thePoints);
bool IsGigaPoleInWave(const Board& theBoard, int theWave, int theIndex);
int ZombieWaveCost(const Board& theBoard, ZombieType theType, int theWave, int theIndex);
inline constexpr int FLAG_SPEED_STEP_TICKS = 10;
int FlagSpeedPercent(const Zombie& theZombie);
float WalkMultiplier(const Zombie& theZombie);
bool IsRoadrunner(const Zombie& theZombie);
int ChewDamage(const Zombie& theZombie, int theBaseDamage);
}
