#include "Cataclysm.h"
#include "Board.h"
#include "LawnApp.h"
#include "Zombie.h"
#include "Coin.h"
#include "Common.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <limits>

namespace Cataclysm
{
int ScaredyPulseDamage(int theDamage, uint32_t)
{
    return theDamage;
}

int PlantDamage(const Board* theBoard, int theDamage)
{
    if (theBoard && theDamage > 0)
    {
        for (const Coin* aCoin : theBoard->mCoins)
        {
            if (aCoin->mType == COIN_RED_DIAMOND && !aCoin->mDead &&
                aCoin->mCoinAge < 1200 && !aCoin->mIsBeingCollected)
                return static_cast<int>(std::min<int64_t>(static_cast<int64_t>(theDamage) * 2, std::numeric_limits<int>::max()));
        }
    }
    return theDamage;
}

namespace
{
constexpr World VANILLA{0, 100, 100, 100,   0,  0};
constexpr World WORLDS[] = {
    {1, 100, 100, 100, 150, VARIANT_CHANCE},
    {2, 100, 100, 100, 375, 0},
    {3, 100, 100, 100, 475, 0},
    {4, 100, 100, 100, 600, 0},
    {5, 100, 100, 100, 750, 0},
};

// Add a seed or zombie type here to enable its redesigned roster entry.
constexpr std::array ACTIVE_PLANT_MODS{SEED_SNOWPEA, SEED_CHOMPER, SEED_REPEATER};
constexpr std::array ADVENTURE_VARIANTS{ZOMBIE_NORMAL, ZOMBIE_TRAFFIC_CONE, ZOMBIE_POLEVAULTER,
    ZOMBIE_PAIL, ZOMBIE_NEWSPAPER, ZOMBIE_DOOR,
    ZOMBIE_FOOTBALL, ZOMBIE_DANCER, ZOMBIE_ZAMBONI, ZOMBIE_BOBSLED, ZOMBIE_DOLPHIN_RIDER,
    ZOMBIE_JACK_IN_THE_BOX, ZOMBIE_BALLOON, ZOMBIE_LADDER, ZOMBIE_GARGANTUAR, ZOMBIE_IMP};

// Times are in centiseconds. Zero health or launch rate uses the stock value.
constexpr auto PLANTS = [] {
    std::array<PlantTuning, SEED_IMITATER> aPlants{};
    aPlants[SEED_PEASHOOTER]     = {100,  750};
    aPlants[SEED_SUNFLOWER]      = { 50,  520,  350, 2050, 0, "Produces 50 sun, with a 20% chance of a 100-sun windfall."};
    aPlants[SEED_CHERRYBOMB]     = {150, 2900,    0, 0, 0, "Detonates after 0.8 seconds. Its blast has a 140-pixel radius and reaches the adjacent lanes."};
    aPlants[SEED_WALLNUT]        = { 75, 1750, 7000, 0, 0, "At half health, sheds its shell once and hits nearby zombies in its lane for 90 damage."};
    aPlants[SEED_POTATOMINE]     = { 25, 1600,  350, 0, 0, "Starts rising after 6 seconds. Hits enemies up to 80 pixels away in its lane."};
    aPlants[SEED_SNOWPEA]        = {250,  750,    0, 0, 0, "Each pea pierces one zombie, hitting up to two zombies. Each hit chills all normally chillable zombies centered on its tile throughout Adventure. Peas deal damage on direct hits."};
    aPlants[SEED_CHOMPER]        = {375,  750,    0, 0, 0, "Bites enemies on its own tile or anywhere ahead in the same lane, with no distance limit. Can hit regular and Giga Pole Vaulters before, during and after their jump. Attacks at twice Peashooter's normal firing rate. Each bite deals 70 damage, the same as three-and-a-half peas."};
    aPlants[SEED_REPEATER]       = {200,  750,    0, 0, 0, "Fires complete pairs of two 30-damage peas without piercing, 0.25 seconds apart. Finishes the pair even if its target disappears."};
    aPlants[SEED_PUFFSHROOM]     = {  0,  720,  325, 120};
    aPlants[SEED_SUNSHROOM]      = { 25,  640,  325, 2050, 0, "Produces 25 sun while small and 50 once grown."};
    aPlants[SEED_FUMESHROOM]     = { 75,  560,  450, 130, 0, "Each fume hits for 28 damage and passes through screen doors."};
    aPlants[SEED_GRAVEBUSTER]    = { 60,  550,  425};
    aPlants[SEED_HYPNOSHROOM]    = { 65, 1700};
    aPlants[SEED_SCAREDYSHROOM]  = { 25,  595,  350, 120};
    aPlants[SEED_ICESHROOM]      = { 75, 3100};
    aPlants[SEED_DOOMSHROOM]     = {125, 3400};
    aPlants[SEED_LILYPAD]        = { 25,  410,  425};
    aPlants[SEED_SQUASH]         = { 50, 1700};
    aPlants[SEED_THREEPEATER]    = {275,  595,  475, 115};
    aPlants[SEED_TANGLEKELP]     = { 25, 1450};
    aPlants[SEED_JALAPENO]       = {125, 2900};
    aPlants[SEED_SPIKEWEED]      = { 90,  520,    0, 0, 0, "Each ground hit deals 30 damage."};
    aPlants[SEED_TORCHWOOD]      = {150,  550,  550};
    aPlants[SEED_TALLNUT]        = {125, 2050, 13500};
    aPlants[SEED_SEASHROOM]      = {  0, 1100,  350, 115};
    aPlants[SEED_PLANTERN]       = { 25,  665,  650};
    aPlants[SEED_CACTUS]         = {110,  540,  400, 115};
    aPlants[SEED_BLOVER]         = { 75,  650};
    aPlants[SEED_SPLITPEA]       = {115,  580,  450, 110};
    aPlants[SEED_STARFRUIT]      = {115,  575,  450, 120};
    aPlants[SEED_PUMPKINSHELL]   = {125, 1850, 7500};
    aPlants[SEED_MAGNETSHROOM]   = {100,  590,  450, 0, 0, "Recharges its magnet in 9 seconds. When ready again it flings scrap for 90 damage at a target ahead in its lane."};
    aPlants[SEED_CABBAGEPULT]    = {100,  570,  425, 206};
    aPlants[SEED_FLOWERPOT]      = { 25,  405,  425};
    aPlants[SEED_KERNELPULT]     = {100,  590,  425, 210, 0, "Has a one-in-three chance to throw butter on each shot."};
    aPlants[SEED_INSTANT_COFFEE] = { 60,  565};
    aPlants[SEED_GARLIC]         = { 50,  570,  900};
    aPlants[SEED_UMBRELLA]       = {100,  580,  650};
    aPlants[SEED_MARIGOLD]       = { 50, 1350,  425, 1875};
    aPlants[SEED_MELONPULT]      = {275,  675,  550, 230};
    aPlants[SEED_GATLINGPEA]     = {225, 2850,  625, 135, 5};
    aPlants[SEED_TWINSUNFLOWER]  = {225, 2800,  550, 1850, 0, "Upgrade for Sunflower. Produces two normal suns and one purple sun per cycle; every third adds rainbow sun, every sixth a red damage diamond. Starts on cycle six. Purple suns damage balloons before their riders."};
    aPlants[SEED_GLOOMSHROOM]    = {150, 2800,  650, 200, 0, "Each fume hits for 50 damage."};
    aPlants[SEED_CATTAIL]        = {200, 2750,  550, 130};
    aPlants[SEED_WINTERMELON]    = {175, 3000,  650, 220};
    aPlants[SEED_GOLD_MAGNET]    = { 50, 2100,  450};
    aPlants[SEED_SPIKEROCK]      = {125, 2500,  850, 0, 0, "Each ground hit deals 30 damage."};
    aPlants[SEED_COBCANNON]      = {425, 3400, 1100, 0, 0, "Waits 14 seconds before starting its reload animation."};
    return aPlants;
}();

constexpr Variant VARIANTS[] = {
    {ZOMBIE_NORMAL, "Roadrunner", "Lime visor and a spark trail. Always moves at 6 times and bites at three times a basic zombie's base rate, without sprint cycles. Damage per bite is unchanged. Opening slowdown and plant chill still apply.", 62, 255, 35, 100, 100, 450},
    {ZOMBIE_FLAG, "War Banner", "A gold flag bearer has 75% more health. Every three seconds it calls three backups into its lane and one into each playable adjacent lane. Every flag from Night onward is a War Banner.", 255, 205, 70, 175},
    {ZOMBIE_TRAFFIC_CONE, "Ender Conehead", "Purple, with a fertilizer bag for a head under its traffic cone. Each hit it survives has a 20% chance to teleport it one tile toward the house in the same lane. Living grounded Tall-nuts block teleports onto or past them.", 178, 100, 255},
    {ZOMBIE_PAIL, "Bucket Boi", "Gift-box head. Each split generation is 20% smaller than its parent. Starts with Gargantuar health. Death drops a bucket that splits into two Bucket Bois in adjacent lanes, each with 60% of its parent's maximum health (40% lost per split). Splits up to three generations.", 134, 220, 255},
    {ZOMBIE_POLEVAULTER, "Giga Pole Vaulter", "Has four times vanilla health. Its four-tile vault also crushes the tiles directly above and below its landing. A living grounded Tall-nut along its own lane's vault path or landing tile stops the vault without a landing crush. Costs 4 wave points, the same as a regular Pole Vaulter.", 255, 132, 85, 400},
    {ZOMBIE_NEWSPAPER, "Squire", "Wears a horned helmet and reads a gold newspaper. Has 600 paper health and 1,200 body health. When its paper breaks, it calls in a bucket-and-door Knight on its own tile and on each eligible tile directly above and below it. After the usual paper-loss transition, it charges and bites as fast as an enraged regular Newspaper Zombie.", 245, 203, 137},
    {ZOMBIE_DOOR, "Protector", "Yeti head. Takes 60% less damage. Every 5s, grants a 1,100-HP door to the eligible on-screen zombie with the most remaining body, armor and balloon HP. No Dancing Zombie or King priority. Gifts work while the giver is visible. The 60% ally protection outlasts broken doors.", 125, 236, 201},
    {ZOMBIE_FOOTBALL, "All-Star", "3,000 combined health, 4.5 times walking speed and triple bite rate. Giga rolls independently for 9,000 health, 1.25x visual size and normal speed. Both rolls give 9,000 health, 4.5 times walking speed and triple bite rate.", 255, 139, 95},
    {ZOMBIE_DANCER, "King of Dancers", "Has a diamond for a head and starts with a 1,100-HP screen door. Summons more Kings, each with its own door and the ability to summon another group. Every King must reach column 8 before summoning.", 250, 157, 255},
    {ZOMBIE_DUCKY_TUBE, "Undertow", "A teal Ducky Tube Zombie moves 85% faster and has 25% more body health.", 78, 235, 208, 125, 100, 185},
    {ZOMBIE_SNORKEL, "Riptide", "A blue Snorkel Zombie moves twice as fast and has 50% more body health. It bites twice as hard when it surfaces.", 85, 143, 255, 150, 100, 200, 200},
    {ZOMBIE_DOLPHIN_RIDER, "Golden Dolphin", "Has 1,000 health, moves at 1.5x vanilla speed and bites at 1.2x its normal rate. Its four-tile jump crushes all plants it passes over, including plants on its landing tile.", 255, 225, 124},
    {ZOMBIE_ZAMBONI, "Black Ice", "A dark-blue Zomboni with a Threepeater for its driver's head and 2,000 health. Moves at 8 times vanilla speed and randomly switches to a legal adjacent lane every second, including water lanes. Can spawn and drive in water. After crushing in column 3, dies and releases four regular Screen Door Zombies on adjacent tiles regardless of the level roster. Still lays ice; the Threepeater head is cosmetic.", 64, 105, 190, 200},
    {ZOMBIE_JACK_IN_THE_BOX, "Doom Box", "Doom-shroom head and three lives with orbiting life boxes. The first two plant contacts immediately explode and revive at full health without loot. Lethal hits consume the same lives, finishing the full collapsing death animation before a 155-pixel plant blast and revival. The third contact or lethal hit starts a stationary full-health five-second bomb: kill it again to defuse it, or it finishes collapsing before a centered 5x5 explosion. Lethal instant-use plant hits end all lives and defuse it without a blast. No random-fuse explosions.", 255, 177, 58, 130},
    {ZOMBIE_BALLOON, "Enraged Balloon", "Moves at 6.375 times vanilla speed before and after landing, and bites at 8.5 times normal rate when grounded. Crushes plants on every tile it flies over. Popping its balloon crushes every plant layer beneath it and leaves a grave, then ends airborne crushing.", 255, 75, 90},
    {ZOMBIE_DIGGER, "Tunnel King", "An ochre Digger tunnels twice as fast. It has 50% more body health and bites twice as hard after climbing out.", 234, 175, 91, 150, 100, 200, 200},
    {ZOMBIE_POGO, "Ricochet", "A mint Pogo Zombie moves 80% faster and has 50% more body health. Tall-nut and Magnet-shroom still counter its pogo stick.", 104, 255, 174, 150, 100, 180},
    {ZOMBIE_LADDER, "Constructor", "Has triple health, 3.5 times walking speed and unlimited ladders. Places ladders while moving and never eats plants. Builds a gravestone on eligible empty land or water every two seconds.", 255, 232, 92},
    {ZOMBIE_CATAPULT, "Barrage Engine", "An orange catapult has 75% more body health and reloads its basketballs faster. Umbrella Leaf still protects nearby plants.", 255, 129, 65, 175},
    {ZOMBIE_GARGANTUAR, "Garg-throwing Garg", "At half health, throws another full-health Garg-throwing Garg instead of jumping and throwing Imps. Each Garg throws once; its child can continue the chain.", 255, 85, 78},
    {ZOMBIE_IMP, "Garg-throwing Imp", "Has five times vanilla health and bite rate, and 6.5 times walking speed. Every damaging hit it survives throws a normal Gargantuar toward the house.", 255, 160, 60},
    {ZOMBIE_BOBSLED, "Elite Sled Team", "Its sled carries random zombies from the level roster. Zombonis stay out of the sled.", 132, 230, 255},
    {ZOMBIE_REDEYE_GARGANTUAR, "Siege Giga", "A red Giga-Gargantuar has 80% more body health. Each smash also crushes the plants one tile to either side in its lane.", 255, 66, 55, 180},
};
}

const World& ForBoard(const Board* theBoard)
{
    if (theBoard && theBoard->mApp->mGameMode == GAMEMODE_VASEBREAKER_VERSUS)
        return WORLDS[0];
    if (theBoard && IsMinigameMode(theBoard->mApp->mGameMode))
    {
        const int aWorld = theBoard->mBackground == BACKGROUND_ZOMBIQUARIUM ? 2 :
            std::clamp(static_cast<int>(theBoard->mBackground) - static_cast<int>(BACKGROUND_1_DAY), 0, 4);
        return WORLDS[aWorld];
    }
    if (!theBoard || !theBoard->mApp->IsAdventureMode() || theBoard->mLevel <= 0 ||
        theBoard->mApp->IsWhackAZombieLevel() || theBoard->mApp->IsScaryPotterLevel())
        return VANILLA;

    const int aWorld = std::clamp((theBoard->mLevel - 1) / 10, 0, 4);
    return WORLDS[aWorld];
}

bool IsDay(const Board* theBoard)
{
    return (theBoard && IsMinigameMode(theBoard->mApp->mGameMode)) || ForBoard(theBoard).number == 1;
}

bool HasZombieAbilities(const Board* theBoard)
{
    return theBoard && (IsMinigameMode(theBoard->mApp->mGameMode) ||
        (theBoard->mApp->IsAdventureMode() && theBoard->mLevel > 0));
}

bool IsDayFinale(const Board* theBoard)
{
    return theBoard && theBoard->mApp->IsAdventureMode() && IsDay(theBoard) && theBoard->mLevel == 10;
}

const char* DayPlantAbility(SeedType theSeed)
{
    switch (theSeed)
    {
    case SEED_PEASHOOTER: return "Each pea has a 50% chance to pass through its first zombie and hit one more.";
    case SEED_SUNFLOWER: return "Produces 50 sun per drop.";
    case SEED_WALLNUT: return "When destroyed, deals 300 damage to each enemy centered on its tile.";
    case SEED_POTATOMINE: return "Explodes twice, staying armed after its first blast. Hits enemies centered on its own tile and zombies eating it, including Pole Vaulters that land on it.";
    default: return nullptr;
    }
}

const char* ZombieAbility(ZombieType theType)
{
    switch (theType)
    {
    case ZOMBIE_FLAG: return "Has five times normal health. Starts at 2.5 times vanilla walking speed and gains 1% of vanilla walking and biting speed every 0.1 seconds. Bite rate starts normal. Raises graves on open tiles as it walks.";
    case ZOMBIE_POLEVAULTER: return "Has twice normal health. Vaults four tiles and crushes the plant on its landing tile. Clears mowers without triggering them or taking mower damage while airborne. A living grounded Tall-nut along its lane's vault path or landing tile stops the vault without a landing crush; after using its pole, eats Tall-nuts normally. Costs 4 wave points.";
    case ZOMBIE_PAIL: return "Has 2,700 total health in regular Cataclysm Adventure: 1,600 body health and a 1,100-health bucket.";
    case ZOMBIE_NEWSPAPER: return "Has 150 paper health and 1,200 body health. Walks and bites at normal speed while reading. After losing the paper, walks at 14 times and bites at 12.5 times the vanilla rates.";
    case ZOMBIE_DOOR: return "Has 3,000 total health in regular Cataclysm Adventure: 800 body health, a 1,100-health screen door, and a 1,100-health bucket helmet.";
    case ZOMBIE_FOOTBALL: return "Has 3,500 combined health (2,100 body and 1,400 helmet). All-Star has 3,000 health, 4.5 times walking speed and triple bite rate; Giga has 9,000 health at normal speed. Both rolls give 9,000 health, 4.5 times walking speed and triple bite rate.";
    case ZOMBIE_DANCER: return "Summons only from column 8 or closer to the house, including its first group and replacements. Summons Gatling Pea Zombies with 810 body HP and 1,100-HP screen doors. When ready to replace missing followers, it starts its summon after 0.23 seconds.";
    case ZOMBIE_DUCKY_TUBE: return "Waterborne basics, Coneheads and Bucketheads keep their land stats, abilities and variant chances.";
    case ZOMBIE_SNORKEL: return "Destroys plants as soon as it starts biting them.";
    case ZOMBIE_ZAMBONI: return "Has vanilla 1,350 health and moves at 8 times vanilla speed. Can spawn and drive in water lanes. After its crushing check in column 3, dies and releases four regular Screen Door Zombies above, below, left and right regardless of the level roster. Invalid spawn tiles redirect to valid neighbors. Killing it earlier releases no cargo; no drivers or replacement Zombonis.";
    case ZOMBIE_DOLPHIN_RIDER: return "Has 800 health (1,000 for Golden Dolphins) and is immune only until entering the pool. Moves at 1.5x vanilla speed and eats at 1.2x its normal rate. A full jump travels exactly four tiles (320 pixels) from takeoff and carries every other living zombie forward without changing lanes or multiplying overlapping jumps. A Tall-nut along the planned path or landing tile makes it play the full jump animation in place without carrying or crushing, then land in front. Swimming never carries zombies. Clears mowers without triggering them or taking mower damage while airborne. Golden Dolphins also crush plants in their unblocked leap's path. Roof Bungee ambush deliveries arrive on foot, vulnerable and permanently unable to jump.";
    case ZOMBIE_JACK_IN_THE_BOX: return "Moves at 4.21875 times vanilla speed with one life. No contact or random-fuse explosions. The first lethal hit finishes the collapsing death animation before exploding and dying permanently, without revival or a countdown bomb.";
    case ZOMBIE_BALLOON: return "Has 100 balloon HP, separate from body health. Moves at 4.875 times vanilla speed before and after landing, and bites at 6.5 times normal rate when grounded. Popping its balloon crushes every plant layer beneath it and leaves a grave on that tile. Blover blows it away while flying without popping its balloon or creating a grave; mid-pop and grounded Balloons take normal gust damage, push and slow. Regular and Enraged Balloons delivered by Roof Bungee ambushes instead land grounded without a balloon, targetable by ordinary ground attacks, without popping, crushing plants or creating graves.";
    case ZOMBIE_DIGGER: return "Spawns a Buckethead every 2.5 tiles of underground travel.";
    case ZOMBIE_POGO: return "Moves at 3.15 times vanilla speed, 30% slower than before. Bounces take 30% of the usual time and crush plants it jumps over. Tall-nut cannot block its jumps or break its pogo stick; Magnet-shroom still removes the stick. Disarmed Pogos eat Tall-nuts normally. Fixed-range jumps are unchanged.";
    case ZOMBIE_BUNGEE: return "Non-ambush Bungees crush their landing tile and leave a grave, including in column 1 and over craters/ladders. Bungees have no variant and drop no zombies immediately; new Bungee graves skip grave ambushes for 15 active seconds after landing. Roof flag ambushes instead send three carrier groups three seconds apart, each 6x the original count: 12 carriers per group in 5-1/5-2, otherwise 18. Their payloads include all 32 non-Zomboss types, including Jalapeno, without landing crushes or graves. Bungee-delivered Jacks and Dancing Zombies are always regular, never Doom Boxes or Kings of Dancers; other payload variants keep normal odds. Umbrella Leaf blocks both.";
    case ZOMBIE_LADDER: return "Has triple body and ladder health, 3.5 times walking speed, and unlimited ladders. Keeps moving toward the house, placing ladders on grounded plants without stopping or biting them.";
    case ZOMBIE_GARGANTUAR: return "At half health, jumps toward the house and throws four Imps instead of one.";
    case ZOMBIE_IMP: return "Has five times vanilla health and bite rate, and 6.5 times walking speed.";
    case ZOMBIE_PEA_HEAD: return "Shoots ten times as often.";
    default: return nullptr;
    }
}

const PlantTuning* FindPlantTuning(SeedType theSeed)
{
    if (theSeed < SEED_PEASHOOTER || theSeed >= SEED_IMITATER ||
        std::ranges::find(ACTIVE_PLANT_MODS, theSeed) == ACTIVE_PLANT_MODS.end())
        return nullptr;

    return &PLANTS[theSeed];
}

const PlantTuning* PlantTuningFor(const Board* theBoard, SeedType theSeed)
{
    if (theSeed < SEED_PEASHOOTER || theSeed >= SEED_IMITATER || ForBoard(theBoard).number == 0)
        return nullptr;

    return FindPlantTuning(theSeed);
}

Breach BreachForWave(Board& theBoard, int theWave)
{
    const auto& aWorld = ForBoard(&theBoard);
    if (aWorld.number == 0 || (theBoard.mApp->IsAdventureMode() && theBoard.mLevel < 2) ||
        theWave <= 0 || theWave >= theBoard.mNumWaves ||
        theBoard.mApp->IsWallnutBowlingLevel() || theBoard.mApp->IsLittleTroubleLevel() ||
        theBoard.mApp->IsBungeeBlitzLevel() || theBoard.mApp->IsFinalBossLevel())
        return {};

    const int aCycle = aWorld.number <= 2 ? 3 : 2;
    if (!theBoard.IsFlagWave(theWave) && theWave % aCycle != 1)
        return {};

    const int aFirstBreachColumn = aWorld.number == 5 ? 5 : 4;
    const int aLastBreachColumn = aWorld.number == 5 ? 7 : MAX_GRID_SIZE_X - 1;
    std::array<int, MAX_GRID_SIZE_X * MAX_GRID_SIZE_Y> aTiles;
    unsigned int aCount = 0;
    for (int aRow = 0; aRow < MAX_GRID_SIZE_Y; ++aRow)
    {
        if (!theBoard.RowCanHaveZombies(aRow))
            continue;
        for (int aCol = aFirstBreachColumn; aCol <= aLastBreachColumn; ++aCol)
        {
            const auto aTile = theBoard.mGridSquareType[aCol][aRow];
            if (aTile != GRIDSQUARE_DIRT && aTile != GRIDSQUARE_NONE)
                aTiles[aCount++] = aRow * MAX_GRID_SIZE_X + aCol;
        }
    }
    if (aCount == 0)
        return {};

    // Use the saved board seed so a warning always marks the actual strike.
    uint32_t aRoll = static_cast<uint32_t>(theBoard.mBoardRandSeed) + 0x9e3779b9u * static_cast<uint32_t>(theWave);
    aRoll = (aRoll ^ (aRoll >> 16)) * 0x85ebca6bu;
    aRoll = (aRoll ^ (aRoll >> 13)) * 0xc2b2ae35u;
    aRoll ^= aRoll >> 16;
    const int aTile = aTiles[aRoll % aCount];
    const int aCol = aTile % MAX_GRID_SIZE_X;
    const int aRow = aTile / MAX_GRID_SIZE_X;

    constexpr ZombieType LEADERS[] = {
        ZOMBIE_REDEYE_GARGANTUAR, ZOMBIE_GARGANTUAR,
        ZOMBIE_PAIL, ZOMBIE_TRAFFIC_CONE, ZOMBIE_NORMAL,
    };
    const bool aPool = theBoard.IsPoolSquare(aCol, aRow);
    ZombieType aLeader = ZOMBIE_NORMAL;
    for (ZombieType aType : LEADERS)
    {
        if (!theBoard.mZombieAllowed[aType])
            continue;
        if (aPool ? Zombie::ZombieTypeCanGoInPool(aType) : theBoard.RowCanHaveZombieType(aRow, aType))
        {
            aLeader = aType;
            break;
        }
    }

    return {aCol, aRow, 3 + aWorld.number, aLeader};
}

ZombieType RollGraveZombie()
{
    int aRoll = Sexy::Rand(NUM_ZOMBIE_TYPES - 2);
    if (aRoll >= ZOMBIE_BOSS)
        ++aRoll;
    if (aRoll >= ZOMBIE_JALAPENO_HEAD)
        ++aRoll;
    return static_cast<ZombieType>(aRoll);
}

ZombieType RollRoofAmbushZombie()
{
    int aRoll = Sexy::Rand(NUM_ZOMBIE_TYPES - 1);
    if (aRoll >= ZOMBIE_BOSS)
        ++aRoll;
    return static_cast<ZombieType>(aRoll);
}

const Variant* FindVariant(ZombieType theType)
{
    if (std::ranges::find(ADVENTURE_VARIANTS, theType) == ADVENTURE_VARIANTS.end())
        return nullptr;

    for (const Variant& aVariant : VARIANTS)
    {
        if (aVariant.type == theType)
            return &aVariant;
    }
    return nullptr;
}

bool VariantAllowed(const Board* theBoard, ZombieType theType)
{
    if (!theBoard || !FindVariant(theType))
        return false;
    if (IsMinigameMode(theBoard->mApp->mGameMode))
        return true;
    if (theBoard->mApp->IsAdventureMode() && theBoard->mLevel == 24 && theType == ZOMBIE_PAIL)
        return false;
    if (theBoard->mLevel < 3)
        return false;
    if (theType == ZOMBIE_NORMAL && theBoard->mLevel < 4)
        return false;
    return HasZombieAbilities(theBoard);
}

const Variant& ConeThrowerVariant()
{
    static constexpr Variant aVariant{ZOMBIE_TRAFFIC_CONE, "Cone Thrower",
        "Teal Conehead carrying a spare cone in its hand. Every 3.2 seconds it throws a cone three tiles toward the house. The first plant hit on each tile takes 250 damage.",
        77, 228, 213};
    return aVariant;
}

const Variant* ActiveVariant(const Zombie& theZombie)
{
    if (theZombie.mCataclysmRole == CataclysmZombieRole::CONE_THROWER && theZombie.mZombieType == ZOMBIE_TRAFFIC_CONE &&
        (theZombie.mFromWave == Zombie::ZOMBIE_WAVE_UI ||
            (theZombie.mFromWave >= 0 && VariantAllowed(theZombie.mBoard, theZombie.mZombieType))))
        return &ConeThrowerVariant();

    if (!theZombie.mVariant)
        return nullptr;
    if (theZombie.mFromWave == Zombie::ZOMBIE_WAVE_UI ||
        (theZombie.mFromWave >= 0 && VariantAllowed(theZombie.mBoard, theZombie.mZombieType)))
        return FindVariant(theZombie.mZombieType);
    return nullptr;
}

bool IsEnderConehead(const Zombie& theZombie)
{
    return theZombie.mZombieType == ZOMBIE_TRAFFIC_CONE && theZombie.mVariant &&
        theZombie.mCataclysmRole != CataclysmZombieRole::CONE_THROWER && ActiveVariant(theZombie);
}

bool UsesLongPoleVault(const Zombie& theZombie)
{
    return theZombie.mZombieType == ZOMBIE_POLEVAULTER && theZombie.mFromWave >= 0 &&
        (!theZombie.mApp->IsWallnutBowlingLevel() || IsMinigameMode(theZombie.mApp->mGameMode)) &&
        (HasZombieAbilities(theZombie.mBoard) || ActiveVariant(theZombie));
}

int VariantChance(ZombieType theType)
{
    if (theType == ZOMBIE_NORMAL)
        return 30;
    if (theType == ZOMBIE_PAIL)
        return 22;
    return VARIANT_CHANCE;
}

ZombieVariantRoll RollVariant(const Board& theBoard, ZombieType theType)
{
    if (!HasZombieAbilities(&theBoard) && !theBoard.mApp->IsWhackAZombieLevel())
        return {Sexy::Rand(5) == 0};
    if (!VariantAllowed(&theBoard, theType))
        return {};

    const int aRoll = Sexy::Rand(100);
    if (theType == ZOMBIE_TRAFFIC_CONE && aRoll >= VARIANT_CHANCE && aRoll < 2 * VARIANT_CHANCE)
        return {false, CataclysmZombieRole::CONE_THROWER};
    return {aRoll < VariantChance(theType)};
}

int WaveBudget(const World& theWorld, int thePoints)
{
    return theWorld.number > 0 ? thePoints * ADVENTURE_SPAWN_MULTIPLIER : thePoints;
}

bool IsGigaPoleInWave(const Board& theBoard, int theWave, int theIndex)
{
    if (!VariantAllowed(&theBoard, ZOMBIE_POLEVAULTER))
        return false;

    // Keep the budgeted variant stable through deferred spawning and save/resume.
    uint32_t aRoll = static_cast<uint32_t>(theBoard.mBoardRandSeed) ^
        0x9e3779b9u * (static_cast<uint32_t>(theWave) + 1u) ^
        0x85ebca6bu * (static_cast<uint32_t>(theIndex) + 1u);
    aRoll = (aRoll ^ (aRoll >> 16)) * 0x85ebca6bu;
    aRoll = (aRoll ^ (aRoll >> 13)) * 0xc2b2ae35u;
    aRoll ^= aRoll >> 16;
    return aRoll % 100 < VARIANT_CHANCE;
}

int ZombieWaveCost(const Board& theBoard, ZombieType theType, int, int)
{
    if (theType == ZOMBIE_POLEVAULTER && HasZombieAbilities(&theBoard))
        return 4;
    return GetZombieDefinition(theType).mZombieValue;
}

int FlagSpeedPercent(const Zombie& theZombie)
{
    if (theZombie.mZombieType == ZOMBIE_FLAG && theZombie.mFromWave >= 0 &&
        !theZombie.mMindControlled && HasZombieAbilities(theZombie.mBoard))
        return 100 + theZombie.mZombieAge / FLAG_SPEED_STEP_TICKS;
    return 100;
}

static float BaseWalkMultiplier(const Zombie& theZombie)
{
    if (theZombie.mFromWave < 0 || theZombie.mMindControlled ||
        theZombie.mZombiePhase == PHASE_ZOMBIE_DYING ||
        theZombie.mZombiePhase == PHASE_POLEVAULTER_IN_VAULT ||
        theZombie.mZombiePhase == PHASE_DOLPHIN_IN_JUMP ||
        theZombie.mZombiePhase == PHASE_SNORKEL_INTO_POOL ||
        theZombie.mZombiePhase == PHASE_BOBSLED_SLIDING)
        return 1.0f;

    if (theZombie.mCataclysmRole == CataclysmZombieRole::ZAMBONI_DRIVER)
        return 3.0f;
    const Variant* aVariant = ActiveVariant(theZombie);
    const bool aRegularAdventure = HasZombieAbilities(theZombie.mBoard);
    if (theZombie.mZombieType == ZOMBIE_NEWSPAPER && theZombie.mZombiePhase == PHASE_NEWSPAPER_MAD && theZombie.mBoard &&
        (aRegularAdventure || aVariant))
    {
        constexpr float NEWSPAPER_SPEED_BOOST = 2.5f;
        if (aRegularAdventure || aVariant)
            return NEWSPAPER_SPEED_BOOST * 5.0f;
        return NEWSPAPER_SPEED_BOOST;
    }
    if (theZombie.mZombieType == ZOMBIE_FOOTBALL && (aVariant || theZombie.mCataclysmFootballGiga))
        return aVariant ? 3.0f : aRegularAdventure ? 1.0f : 0.5f;
    if (aRegularAdventure)
    {
        switch (theZombie.mZombieType)
        {
        case ZOMBIE_ZAMBONI: return 6.5f;
        case ZOMBIE_JACK_IN_THE_BOX: return 6.0f;
        case ZOMBIE_BALLOON: return aVariant ? 7.0f : 5.0f;
        case ZOMBIE_POGO: return 3.0f;
        case ZOMBIE_LADDER: return 2.0f;
        case ZOMBIE_DOLPHIN_RIDER: return 1.5f;
        case ZOMBIE_IMP: return 5.0f;
        default: break;
        }
    }
    const float aScale = FlagSpeedPercent(theZombie) / 100.0f;
    if (!aVariant)
        return aScale;

    return aScale * aVariant->walkSpeed / 100.0f;
}

float WalkMultiplier(const Zombie& theZombie)
{
    const float aBase = BaseWalkMultiplier(theZombie);
    if (theZombie.mZombieType != ZOMBIE_DOLPHIN_RIDER &&
        HasZombieAbilities(theZombie.mBoard) && theZombie.mFromWave >= 0 &&
        !theZombie.mMindControlled && theZombie.mZombiePhase != PHASE_ZOMBIE_DYING &&
        (aBase > 1.0f || theZombie.mZombieType == ZOMBIE_FLAG))
    {
        const float aSpeed = aBase + 1.5f;
        if (theZombie.mZombieType == ZOMBIE_JACK_IN_THE_BOX)
            return aSpeed * 0.5625f;
        if (theZombie.mZombieType == ZOMBIE_BALLOON)
            return aSpeed * 0.75f;
        if (theZombie.mZombieType == ZOMBIE_POGO)
            return aSpeed * 0.7f;
        return aSpeed;
    }
    return aBase;
}

bool IsRoadrunner(const Zombie& theZombie)
{
    return theZombie.mZombieType == ZOMBIE_NORMAL && ActiveVariant(theZombie);
}

int ChewSpeedPercent(const Zombie& theZombie)
{
    if (theZombie.mFromWave < 0 || theZombie.mMindControlled)
        return 100;
    if (IsRoadrunner(theZombie))
        return 300;
    if (theZombie.mZombieType == ZOMBIE_BALLOON && HasZombieAbilities(theZombie.mBoard))
    {
        const float aBase = BaseWalkMultiplier(theZombie);
        return static_cast<int>((aBase > 1.0f ? aBase + 1.5f : aBase) * 100.0f);
    }
    if (theZombie.mZombieType == ZOMBIE_IMP && HasZombieAbilities(theZombie.mBoard))
        return 500;
    if (theZombie.mZombieType == ZOMBIE_DOLPHIN_RIDER && HasZombieAbilities(theZombie.mBoard))
        return 120;
    if (theZombie.mZombieType == ZOMBIE_FOOTBALL || theZombie.mZombieType == ZOMBIE_NEWSPAPER ||
        theZombie.mZombieType == ZOMBIE_DOLPHIN_RIDER)
        return static_cast<int>(BaseWalkMultiplier(theZombie) * 100.0f);
    return FlagSpeedPercent(theZombie);
}

int ChewDamage(const Zombie&, int theBaseDamage)
{
    return theBaseDamage;
}
}
