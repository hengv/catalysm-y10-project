#include "CataclysmAlmanac.h"
#include "Cataclysm.h"
#include "Plant.h"

#include <format>

namespace Cataclysm
{
const char* PlantAbilityDescription(SeedType theSeed)
{
    switch (theSeed)
    {
    case SEED_PEASHOOTER: return "Fires down its lane. In Day Adventure, each pea has a 50% chance to pierce one extra zombie at full damage.";
    case SEED_SUNFLOWER: return "Produces one 50-sun pickup per cycle. No random board-wipe ability.";
    case SEED_CHERRYBOMB: return "Single-use blast hitting its lane and adjacent lanes within 115 pixels. Uses Jalapeno-style burn behavior instead of ordinary blast damage.";
    case SEED_WALLNUT: return "Blocks grounded zombies with 6,000 health. Can be repaired by planting another Wall-nut over a damaged one after buying First Aid.";
    case SEED_POTATOMINE: return "Armed immediately in Adventure. Detonates twice before disappearing; survivors can trigger the second blast on the next tick.";
    case SEED_SNOWPEA: return "Each pea pierces one zombie, hitting up to two zombies, and chills eligible zombies centered on each hit tile. Normal chill immunities apply.";
    case SEED_CHOMPER: return "Repeatedly bites targets on its tile or anywhere ahead in its lane. Can hit vaulting Pole Vaulters; other airborne immunities remain.";
    case SEED_REPEATER: return "Fires complete pairs of two 30-damage peas without piercing, about 0.25 seconds apart. Finishes the pair even if its target disappears. Torchwood peas retain 60 direct damage and use normal fire-pea splash. Can be upgraded to Gatling Pea.";
    case SEED_PUFFSHROOM: return "Short-range spore shooter. Planting a regular seed packet adds 25 sun to your bank.";
    case SEED_SUNSHROOM: return "Produces 25 sun while small and 50 when grown. Grows after 120 seconds awake.";
    case SEED_FUMESHROOM: return "Damages eligible zombies to the far end of its lane and bypasses screen doors. Cannot hit flying Balloons, tunneling Diggers or submerged Snorkels.";
    case SEED_GRAVEBUSTER: return "Single-use grave removal. Plant directly on a gravestone to clear that tile.";
    case SEED_HYPNOSHROOM: return "When awake, instantly kills the zombie that bites it and is consumed. Does not convert that zombie.";
    case SEED_SCAREDYSHROOM: return "Fires purple peas for 10 damage, freezing the target for 0.7 seconds, then slowing it for 1 more. Cowers when a hostile zombie is within 120 pixels in its own or an adjacent lane, and cannot shoot until it stands back up. Normal cold immunities apply. Torchwood does not change these peas. Does not buff other plants. Cannot share a tile with another main plant.";
    case SEED_ICESHROOM: return "Single-use board-wide chill and freeze. Deals 20 damage to freeze-eligible zombies; freeze duration depends on prior chill and water. Normal immunities apply.";
    case SEED_DOOMSHROOM: return "Single-use blast across the lawn using Jalapeno-style burn behavior. Leaves no crater, but destroys plants sharing its tile. Normal target restrictions apply.";
    case SEED_LILYPAD: return "Water-only platform for a land plant. Required to upgrade to Cattail.";
    case SEED_SQUASH: return "Tracks its chosen target through a 1.79-second wind-up, then strikes in one tick. Deals damage only in its main slam; its 3x3 area still freezes eligible zombies for 4 seconds.";
    case SEED_THREEPEATER: return "Fires one 30-damage pea into every active lane, regardless of planting row: five peas on land and six on Pool/Fog lawns. Inactive rows are skipped, not redirected. Ordinary peas have no splash; Torchwood peas retain 60 direct damage and use normal fire-pea splash. Normal projectile targeting restrictions apply.";
    case SEED_TANGLEKELP: return "Captures one zombie on land, directly on roofs without a Flower Pot, or in water, including submerged Snorkels. Sacrifices itself; normal occupied-tile and hazard restrictions apply.";
    case SEED_JALAPENO: return "Single-use fire across its lane. Clears the lane's ice and ladders; normal targeting and fire-resistance rules apply.";
    case SEED_SPIKEWEED: return "Damages grounded enemies walking over it and punctures vehicles. Cannot be eaten; is sacrificed when destroying a vehicle.";
    case SEED_TORCHWOOD: return "Thaws frozen peas; ignites normal peas for double direct damage. Threepeater, Repeater and straight Gatling fire peas deal 60 direct damage; angled Gatling fire peas deal 30. All use normal fire-pea splash without piercing. Clears nearby fog, protecting plants in the cleared area from fog damage.";
    case SEED_TALLNUT: return "Blocks grounded zombies and regular/Giga Pole Vaulter vaults anywhere along their lane's jump path, including the landing tile. Blocked vaulters lose their poles without a landing crush and approach to eat. Does not stop Pogo jumps. Flying Balloons pass over it as before; grounded Balloons, disarmed Pogos and spent Pole Vaulters still eat it normally. Still blocks Dolphin jumps: a Tall-nut along the planned path or landing tile makes the rider play its full jump animation in place without carrying zombies or crushing plants, then land in front and approach to eat. Other Dolphins cannot push riders through it. Absorbs normal HP damage for plants in its centered 3x3 area. Overlapping protection uses only the nearest Tall-nut; excess damage spills through when it dies. Crushing, instant removal and self-costs bypass protection. Three normal Wall-nuts orbit it once every 1.44 seconds, damaging every hostile zombie in the centered 3x3 at 1.5x vanilla Peashooter DPS, including flying, submerged and underground enemies. The tile directly ahead in its lane takes 2x vanilla Peashooter DPS instead; its own tile uses the normal 1.5x area damage. Armor and immunity still apply.";
    case SEED_SEASHROOM: return "Costs 50 sun and immediately credits 350 sun when planted, including Imitater copies. Recharges in 50 seconds. Keeps its water-only short-range spores and daytime sleep.";
    case SEED_PLANTERN: return "Costs 125 sun. Ready immediately at level start, including Imitater copies; normal recharge after planting is unchanged. Planting it instantly stuns every living hostile zombie on the field for 2 seconds, including vehicles, flying and underground enemies, without damage or lingering slow. Longer existing stuns are preserved; loading does not trigger it again. While active, clears fog along five full columns: its own, two to the left and two to the right, clipped at the lawn edges. All rows in those columns are protected from fog damage in Adventure and minigames. Fog returns where no active Plantern covers the column.";
    case SEED_CACTUS: return "Shoots 14-damage spikes down its lane, 30% less than before. Each spike pierces two enemies, hitting up to three distinct targets once each. Extends to target flying Balloons. Fires at triple attack speed while fully raised; lowered, rising and lowering states keep normal speed. Shooting animations match the raised firing rate, without speeding up raising or lowering. Balloons have 100 HP: eight unboosted Cactus shots, or four with doubled damage. Other eligible attacks damage the same balloon health; normal excess damage reaches the zombie body. Pierce history and remaining balloon HP survive saving.";
    case SEED_BLOVER: return "Single-use gust blows away all living hostile flying Balloon Zombies, including Enraged Balloons and off-screen arrivals, using their original removal behavior without popping their balloons or creating graves. Mid-pop and grounded Balloons are not blown away. Also pushes every living hostile zombie on the field one tile away from the house, deals 80 damage to each, and applies five seconds of slow, including vehicles and Balloon Zombies. Longer existing slows are preserved. Temporarily clears fog. Plants outside the retreating fog are protected from its 100 damage per second.";
    case SEED_SPLITPEA: return "Fires one pea forward and two backward per cycle. Useful against enemies behind your defenses.";
    case SEED_STARFRUIT: return "Fires five stars in different directions. Each star pierces through one zombie, hitting at most two distinct eligible zombies before expiring. Each target takes two back-to-back hits on first contact: full damage, then 70%. A zombie killed or made ineligible by the first hit takes no second hit. The same star cannot hit that zombie again; defeated or removed targets do not refund piercing. Hit history survives saving/loading. Normal armor and targeting rules apply; terrain still stops stars.";
    case SEED_PUMPKINSHELL: return "Adds a separate 5,000-health shell. Instant-removal attacks, including grave replacement, crushing and Gargantuar smashes, deal exactly 5,000 damage directly to Pumpkin instead of removing its tile's plants. Tall-nut cannot absorb this hit. Even a full shell breaks on the first instant kill; enclosed and support plants survive that entire attack, with no overflow or grave over survivors. A later attack is unprotected unless another shell is present. Normal numeric damage is unchanged. Combat destruction explodes for 1,800 zombie damage in a 1x3 area without harming plants. Shoveling and replacement do not explode. First Aid can repair the shell.";
    case SEED_MAGNETSHROOM: return "Removes one eligible metal item, then recovers for 15 seconds. Cannot strip every armor or vehicle type.";
    case SEED_CABBAGEPULT: return "Lobs cabbages over obstacles and screen doors. Suitable for roof lanes.";
    case SEED_FLOWERPOT: return "Platform for planting on a roof. Takes its own damage separately from the plant it supports.";
    case SEED_KERNELPULT: return "Lobs kernels; each shot has a 25% chance to be butter, dealing extra damage and immobilizing its target. Two side-by-side Kernel-pults are needed for Cob Cannon.";
    case SEED_INSTANT_COFFEE: return "Single-use wake-up for a sleeping mushroom, letting it function during daytime.";
    case SEED_GARLIC: return "Redirects eligible biting zombies into an adjacent lane. Does not redirect vehicles or enemies that do not eat it.";
    case SEED_UMBRELLA: return "Protects its tile and the eight surrounding tiles against Bungees and basketballs.";
    case SEED_MARIGOLD: return "Produces a coin each cycle: 90% silver, 10% gold. Generates money, not sun.";
    case SEED_MELONPULT: return "Lobs melons with full direct damage and reduced splash to nearby eligible zombies in up to three lanes.";
    case SEED_GATLINGPEA: return "Upgrade for Repeater. Fires 12 peas per burst: six straight, three angled upward and three downward, at vanilla attack speed with no ramp or idle reset. Angled peas travel about 8.5 degrees across lanes and leave the lawn at its edges. Straight peas deal 30 damage; angled peas deal 15, without piercing. Torchwood gives straight peas 60 direct damage and angled peas 30; both use normal fire-pea splash. Side meter shows attack speed, not damage amplification.";
    case SEED_TWINSUNFLOWER: return "Upgrade for Sunflower costing 225 sun. Ready immediately at level start, including Imitater copies; normal 50-second recharge after planting is unchanged. Plant on an existing Sunflower, retaining its Lily Pad or Flower Pot support where required; cannot be planted on an empty tile or another plant type. Each cycle produces two 50-sun pickups and an uncollectable purple sun. Every third cycle adds a rainbow sun worth 100 sun; every sixth adds an uncollectable red diamond. Its first production counts as cycle six, including both extras. Purple suns pulse boardwide for 15 damage per second for 10 seconds. They damage and pop balloons before damaging their riders: seven normal pulses or four doubled pulses pop a fresh 100-HP balloon, with excess damage reaching the rider. Armor still applies to body damage. Red diamonds immediately double all plant damage boardwide for 12 seconds without stacking. No attack-speed or production buffs.";
    case SEED_GLOOMSHROOM: return "Upgrade for Fume-shroom. Fires four close-range 50-damage fumes per cycle around itself, dealing 200 damage per eligible target per cycle and bypassing screen doors. Damage is 2.5x its previous value; range and attack timing are unchanged.";
    case SEED_CATTAIL: return "Upgrade for Lily Pad. Fires two homing spikes per cycle at eligible zombies across the lawn, including flying Balloons.";
    case SEED_WINTERMELON: return "Upgrade for Melon-pult. Adds chill to direct hits and splash; normal chill immunities remain.";
    case SEED_GOLD_MAGNET: return "Upgrade for Magnet-shroom. Automatically collects nearby coins, not sun. Does not remove zombie armor.";
    case SEED_SPIKEROCK: return "Upgrade for Spikeweed. Strikes twice per attack cycle and survives multiple vehicle impacts. Cannot be eaten.";
    case SEED_COBCANNON: return "Replaces two adjacent Kernel-pults. Click the loaded cannon and choose a target for a large blast. Reloading and aiming, not seed recharge, limit repeated shots.";
    case SEED_IMITATER: return "Copies a selected non-upgrade plant after transforming, providing a second independently recharging seed packet. Final cost, recharge, health and attack match the copied plant.";
    default: return nullptr;
    }
}

std::string PlantAlmanacDescription(SeedType theSeed)
{
    const char* anAbility = PlantAbilityDescription(theSeed);
    if (!anAbility)
        return "No Almanac entry for this challenge-only plant.";
    if (theSeed == SEED_IMITATER)
        return std::format("CATACLYSM ADVENTURE\n\nSTATS\nCost / recharge: copied plant\nHealth: 300 HP before transforming\nDamage / DPS: copied plant\n\nABILITY\n{}", anAbility);

    const auto& aDefinition = GetPlantDefinition(theSeed);
    const auto* aTuning = FindPlantTuning(theSeed);
    const int aCost = aTuning ? aTuning->cost : aDefinition.mSeedCost;
    int aHealth = 300;
    if (theSeed == SEED_WALLNUT) aHealth = WALLNUT_MAX_HEALTH;
    else if (theSeed == SEED_TALLNUT) aHealth = TALLNUT_MAX_HEALTH;
    else if (theSeed == SEED_PUMPKINSHELL) aHealth = PUMPKIN_MAX_HEALTH;
    else if (theSeed == SEED_GARLIC) aHealth = 400;
    else if (theSeed == SEED_SPIKEROCK) aHealth = 450;
    if (aTuning && aTuning->health) aHealth = aTuning->health;

    std::string aDamage = "None (support)";
    std::string aDPS = "N/A (support)";
    double aVolleyDamage = 0;
    std::string aCadence;
    switch (theSeed)
    {
    case SEED_PEASHOOTER: case SEED_SNOWPEA: case SEED_PUFFSHROOM: case SEED_SEASHROOM:
        aDamage = "20 per projectile"; aVolleyDamage = 20; break;
    case SEED_CACTUS: aDamage = "14 per spike; up to 3 targets"; aVolleyDamage = 14; break;
    case SEED_REPEATER: aDamage = "30 per pea; 2 peas / burst"; aVolleyDamage = 60; break;
    case SEED_FUMESHROOM: aDamage = "30 per zombie / fume"; aVolleyDamage = 30; break;
    case SEED_SCAREDYSHROOM: aDamage = "10 per purple pea"; aVolleyDamage = 10; break;
    case SEED_THREEPEATER: aDamage = "30 per pea; no splash"; aVolleyDamage = 30; break;
    case SEED_SPLITPEA: aDamage = "20 per pea"; aVolleyDamage = 20; break;
    case SEED_STARFRUIT: aDamage = "20 + 14 per star per zombie; 5 directions"; aVolleyDamage = 34; break;
    case SEED_BLOVER: aDamage = "80 per zombie on the field"; aDPS = "Single-use gust"; break;
    case SEED_PUMPKINSHELL: aDamage = "1800 per zombie in a 1x3 blast"; aDPS = "On combat destruction"; break;
    case SEED_CABBAGEPULT: aDamage = "40 per cabbage"; aVolleyDamage = 40; break;
    case SEED_KERNELPULT: aDamage = "20 kernel / 40 butter"; aVolleyDamage = 25; break;
    case SEED_MELONPULT: case SEED_WINTERMELON:
        aDamage = "80 direct; 26 base splash"; aVolleyDamage = 80; break;
    case SEED_GATLINGPEA: aDamage = "30 straight / 15 angled; 12 peas / burst"; aVolleyDamage = 270; break;
    case SEED_TWINSUNFLOWER: aDamage = "15 per purple-sun pulse"; aDPS = "15 per target / active purple sun (unboosted)"; break;
    case SEED_TALLNUT:
    {
        const double aPeriod = GetPlantDefinition(SEED_PEASHOOTER).mLaunchRate - 7.0;
        aDamage = "30 per target; 40 directly ahead";
        aDPS = std::format("~{:.1f} per target; ~{:.1f} directly ahead", 3000 / aPeriod, 4000 / aPeriod);
        aCadence = std::format("Orbit pulse: {:.2f} s\n", aPeriod / 100);
        break;
    }
    case SEED_GLOOMSHROOM: aDamage = "50 per fume; 4 / cycle"; aVolleyDamage = 200; break;
    case SEED_CATTAIL: aDamage = "20 per spike; 2 / cycle"; aVolleyDamage = 40; break;
    case SEED_CHOMPER:
    {
        double aMeanTicks = 0;
        const int aPeaRate = GetPlantDefinition(SEED_PEASHOOTER).mLaunchRate;
        for (int i = 0; i < 15; ++i) aMeanTicks += (aPeaRate - i) / 2;
        aMeanTicks /= 15;
        aDamage = "70 per bite";
        aDPS = std::format("~{:.1f} per target", 7000 / aMeanTicks);
        aCadence = "Cycle: 0.68-0.75 s\n";
        break;
    }
    case SEED_SPIKEWEED: case SEED_SPIKEROCK:
        aDamage = theSeed == SEED_SPIKEROCK ? "20 per hit; 2 hits / cycle" : "20 per hit";
        aDPS = theSeed == SEED_SPIKEROCK ? "~39.6 per grounded target" : "~19.8 per grounded target";
        break;
    case SEED_CHERRYBOMB: case SEED_DOOMSHROOM: case SEED_JALAPENO:
        aDamage = "1,800 per target"; aDPS = "N/A (single-use blast)"; break;
    case SEED_POTATOMINE:
        aDamage = "1,800 per blast; 2 blasts"; aDPS = "N/A (triggered mine)"; break;
    case SEED_SQUASH:
        aDamage = "1,800 main slam; no aftershock damage"; aDPS = "N/A (single-use attack)"; break;
    case SEED_ICESHROOM:
        aDamage = "20 per freeze-eligible target"; aDPS = "N/A (single-use control)"; break;
    case SEED_HYPNOSHROOM: case SEED_TANGLEKELP:
        aDamage = "Execute eligible target(s)"; aDPS = "N/A (single-use execute)"; break;
    case SEED_COBCANNON:
        aDamage = "1,800 per target in blast"; aDPS = "Variable (manual fire / reload)"; break;
    default: break;
    }
    if (aVolleyDamage > 0)
    {
        const int aRate = aTuning && aTuning->launchRate ? aTuning->launchRate : aDefinition.mLaunchRate;
        const double aBaseDPS = aVolleyDamage * 100 / (aRate - 7.0);
        aDPS = std::format("~{:.1f}", aBaseDPS);
        aCadence = std::format("Cycle: {:.2f}-{:.2f} s\n", (aRate - 14) / 100.0, aRate / 100.0);
        if (theSeed == SEED_GATLINGPEA)
            aDPS += std::format(" total across all streams; {:.1f} straight, {:.1f} per angled stream (vanilla speed)", aBaseDPS * 2 / 3, aBaseDPS / 6);
        else if (theSeed == SEED_THREEPEATER) aDPS += " per shot stream; one stream per active lane";
        else if (theSeed == SEED_SPLITPEA) aDPS += std::format(" front / {:.1f} rear", aBaseDPS * 2);
        else if (theSeed == SEED_STARFRUIT) aDPS += " per eligible target per star direction (both hits)";
        else if (theSeed == SEED_FUMESHROOM || theSeed == SEED_GLOOMSHROOM) aDPS += " per eligible target";
        else if (theSeed == SEED_KERNELPULT) aDPS += " average (25% butter)";
        else if (theSeed == SEED_SCAREDYSHROOM) aDPS += " direct while not cowering";
        else if (theSeed == SEED_CACTUS)
        {
            aDPS += std::format(" lowered; ~{:.1f} raised (per target)", aBaseDPS * 3);
            aCadence += std::format("Raised cycle: {:.2f}-{:.2f} s\n", (aRate - 14) / 300.0, aRate / 300.0);
        }
        else aDPS += " direct, one target";
    }
    std::string aResult = std::format("CATACLYSM ADVENTURE\n\nBASE STATS\nCost: {}\nRecharge: {:g} s\nHealth: {} HP\nDamage: {}\nDPS: {}\n{}",
        aCost < 0 ? std::format("gain {} sun", -aCost) : std::format("{} sun", aCost),
        Plant::GetRefreshTime(theSeed) / 100.0, aHealth, aDamage, aDPS, aCadence);
    if (theSeed == SEED_SUNFLOWER || theSeed == SEED_SUNSHROOM || theSeed == SEED_TWINSUNFLOWER || theSeed == SEED_MARIGOLD)
        aResult += "Production cycle: 23.5-25 s\n";
    aResult += std::format("\nABILITY\n{}\n", anAbility);
    if (theSeed == SEED_TWINSUNFLOWER)
        aResult += "\nSPECIAL DROPS\nPurple sun: uncollectable, no sun value; ten 15-damage pulses once per second. Hits hostile on-board flying, submerged and underground enemies; armor applies and multiple purple suns stack.\nRainbow sun: automatically collected for 100 sun every third cycle; no damage.\nRed diamond: uncollectable, no sun or money value; 2x plant damage for 12 active seconds, including projectiles, explosions and purple suns. Multiple diamonds do not multiply the boost; it lasts while any diamond remains active. Does not change instant kills. Saving preserves cycle progress and remaining effect durations.\n";
    if (Plant::IsNocturnal(theSeed))
    {
        if (theSeed == SEED_FUMESHROOM || theSeed == SEED_GLOOMSHROOM ||
            theSeed == SEED_SCAREDYSHROOM || theSeed == SEED_HYPNOSHROOM)
            aResult += "\nDAYTIME\nStays awake on Roof stages. Elsewhere, sleeps until awakened with Coffee Bean.\n";
        else
            aResult += "\nDAYTIME\nSleeps until awakened with Coffee Bean.\n";
    }
    aResult += "\nDPS GUIDE\nUnbuffed sustained damage before armor, with targets continuously available. Excludes Torchwood, red-diamond damage amplification, extra piercing targets, and splash beyond the stated main target. Actual burst timing and target state matter.";
    return aResult;
}

std::string ZombieAlmanacDescription(ZombieType theType)
{
    int aBody = 270, aHelmet = 0, aShield = 0;
    std::string aSpeed = "Vanilla type/phase baseline";
    std::string aDamage = "4 plant HP per bite event";
    std::string aDPS = "100 plant HP/s while eating";
    std::string anAbility;
    switch (theType)
    {
    case ZOMBIE_NORMAL: anAbility = "Basic grounded zombie. May spawn as a Roadrunner; waterborne basics share its identity and variant rolls."; break;
    case ZOMBIE_FLAG: aBody = 1350; aSpeed = "Starts at 2.5x vanilla"; aDPS = "Starts at 100; ramps with age"; anAbility = "Raises graves on eligible open land or water as it walks. Every 0.1 seconds adds 1% of vanilla walking and biting speed."; break;
    case ZOMBIE_TRAFFIC_CONE: aHelmet = 370; anAbility = "Cone armor absorbs ordinary frontal damage. Ender Conehead and Cone Thrower are separate possible variants."; break;
    case ZOMBIE_POLEVAULTER: aBody = 1000; anAbility = "Vaults four tiles and crushes its landing tile. While airborne, clears mowers without triggering them or taking mower damage. A living grounded Tall-nut along its lane's vault path or landing tile interrupts the vault without a landing crush; after using its pole, eats Tall-nuts normally. Chill changes unobstructed vault duration, not its landing range."; break;
    case ZOMBIE_PAIL: aBody = BUCKETHEAD_TOTAL_HEALTH - 1100; aHelmet = 1100; anAbility = "Heavy bucket armor. Bucket Boi is a splitting variant; no new Bucket Bois spawn on Adventure 3-4."; break;
    case ZOMBIE_NEWSPAPER: aBody = NEWSPAPER_BODY_HEALTH; aShield = 150; aSpeed = "Vanilla intact; 14x after rage"; aDPS = "100 intact; 1,200 after rage"; anAbility = "Breaking its paper triggers a short transition before its fast charge. Squires use stronger paper and summon Knights when it breaks."; break;
    case ZOMBIE_DOOR: aBody = VANILLA_GARGANTUAR_HEALTH - 2200; aHelmet = 1100; aShield = 1100; anAbility = "Carries a bucket and a screen door. Fumes and lobbed attacks can bypass door protection. Protector variants also aid other zombies."; break;
    case ZOMBIE_FOOTBALL: aBody = FOOTBALL_BODY_HEALTH; aHelmet = 1400; anAbility = "Armored fast-running type. All-Star and Giga rolls are independent; both can occur on one zombie."; break;
    case ZOMBIE_DANCER: anAbility = "Summons Gatling Pea Zombies instead of Backup Dancers. Those minions have 810 body + 1,100 door HP. Regular Dancers and Kings summon only from column 8 or closer to the house, for both their first group and replacements. Already-pending summons also respect this limit. Kings of Dancers summon more Kings; each copy must reach column 8 itself, preventing a chain off the right edge."; break;
    case ZOMBIE_BACKUP_DANCER: anAbility = "Grounded follower. Regular Adventure Dancers instead summon Gatling Pea Zombies."; break;
    case ZOMBIE_DUCKY_TUBE: anAbility = "Waterborne basic. Bare Ducky Tubes use the basic zombie identity; Coneheads and Bucketheads keep their land health, armor, abilities and variant odds."; break;
    case ZOMBIE_SNORKEL: aDamage = "Destroys a bitten plant"; aDPS = "N/A (instant plant destruction)"; anAbility = "Submerged while swimming, avoiding normal straight shots. Surfaces to eat. Tangle Kelp can grab it while submerged."; break;
    case ZOMBIE_ZAMBONI: aBody = ZAMBONI_BODY_HEALTH; aSpeed = "8x vanilla driving speed"; aDamage = "Crushes plants on contact"; aDPS = "N/A (vehicle crushing)"; anAbility = "Lays ice and crushes plants. Regular and Black Ice Zombonis can spawn and drive in water lanes, keeping normal vehicle behavior. After its crushing check in column 3 from the left, dies and releases four regular Screen Door Zombies regardless of the level roster: above, below, left and right. Off-lawn or incompatible tiles redirect to the nearest valid adjacent tile, keeping four total. If no adjacent tile supports Screen Doors, delivers them directly into active lanes. Killing it earlier releases no cargo. Waits at the trigger if there is not room for all four. No escaping driver or replacement Zomboni; puncturing its tires stops the vehicle."; break;
    case ZOMBIE_BOBSLED: aDamage = "Vehicle / occupant dependent"; aDPS = "N/A while riding the sled"; anAbility = "Travels along an ice trail as a team. Listed HP is per zombie, not the combined health of all occupants."; break;
    case ZOMBIE_DOLPHIN_RIDER: aBody = DOLPHIN_BODY_HEALTH; aSpeed = "1.5x vanilla before and after jumping"; aDPS = "120 plant HP/s"; anAbility = "Immune only until entering the pool. Moves at 1.5x vanilla speed and eats at 1.2x normal rate, with no landing boost. A full jump travels exactly four tiles (320 pixels) from takeoff and carries every other living zombie horizontally without changing their lanes. Swimming never carries zombies. Overlapping jumps do not multiply their travel, and the landing pose does not snap passengers forward. While airborne, clears mowers without triggering them or taking mower damage. Chill changes jump duration, not range. A Tall-nut along the planned path or landing tile makes the rider play its full jump animation in place without carrying zombies or crushing plants, then land in front and approach to eat. This blocked jump survives saving and respects chill and freezing. Tall-nuts also stop already-airborne riders and prevent other Dolphins from pushing riders through in any movement phase. Golden Dolphins have 1,000 HP and crush plants in their unblocked leap's path; speed and other abilities are the same. Regular and Golden Dolphins delivered by Roof Bungee ambushes instead arrive on foot, vulnerable and unable to jump again, on land or water."; break;
    case ZOMBIE_JACK_IN_THE_BOX: aSpeed = "4.21875x vanilla"; aDamage = "Explosive plant destruction"; aDPS = "N/A (explosion)"; anAbility = "Regular Jacks have one life, with no orbiting life boxes. Plant contact and random fuses never trigger regular Jack explosions. The first lethal hit plays the entire ordinary collapsing death animation before a 90-pixel plant blast and permanent death. Regular Jacks never revive or start a countdown bomb. Doom Box variants have a Doom-shroom head and three lives with orbiting boxes: the first two plant contacts immediately explode and revive; lethal hits consume the same lives and retain collapse/blast revivals. The third contact or lethal hit starts a stationary full-health five-second countdown bomb. Kill the bomb again to defuse it; otherwise it finishes collapsing before a centered 5x5 final blast. Lethal instant-use plant hits permanently kill Doom Box at any life, including the timed bomb, without revival or a blast. Nonlethal instant-use hits do not affect later deaths. Both move another 25% slower than their previous 5.625x vanilla speed, without changing bite speed, countdowns or explosions. Neither can move, bite or take damage during collapse. Life counts, countdowns and pending death animations survive saving, including older armed bombs. Magnet-shroom can remove the box and disable its remaining lives and death blasts."; break;
    case ZOMBIE_BALLOON: aSpeed = "4.875x vanilla before and after landing"; aDamage = "Bites at 6.5x normal rate when grounded"; aDPS = "650 when grounded and eating"; anAbility = "Flying Balloons avoid ordinary ground attacks. The balloon has 100 HP, separate from body health: eight 14-damage Cactus shots, five 20-damage Cattail shots or seven normal 15-damage purple-sun pulses. Damage boosts reduce the required shots, mixed eligible attacks share the same health pool, and normal excess damage reaches the body. Regular and Enraged Balloons use the same balloon HP and move 25% slower than before, with bite rates unchanged. When popped, crushes every plant layer beneath it and leaves a grave on that tile, replacing craters or ladders. This triggers once per balloon, including on water and Roof tiles. Blover blows away regular and Enraged Balloons while flying without popping them or creating graves; mid-pop and grounded Balloons instead take its normal gust effects. Losing the balloon ends flight but preserves the speed buff. Regular and Enraged Balloons delivered by Roof Bungee ambushes land grounded without a balloon and are targetable by ordinary ground attacks. Delivery does not trigger a balloon pop, crush plants or create graves; body health, speed and bite rate are unchanged. Remaining balloon HP survives saving; older 70-HP balloons rescale proportionally once and legacy Cactus hit counts migrate once."; break;
    case ZOMBIE_DIGGER: aHelmet = 100; anAbility = "Tunnels beneath defenses and surfaces behind them. Spawns a Buckethead every 200 pixels of underground travel. Magnet-shroom can remove its pickaxe."; break;
    case ZOMBIE_POGO: aSpeed = "3.15x vanilla"; aDamage = "Crushes plants while bouncing"; aDPS = "N/A (bounce / crush)"; anAbility = "Movement is 30% slower than before. Rapid bounces squish plants. Fixed-range jumps and bounce timing are unchanged. Tall-nut does not block its jumps or break its pogo stick. Magnet-shroom still removes the pogo stick; disarmed Pogos eat Tall-nuts normally."; break;
    case ZOMBIE_YETI: aBody = 1350; anAbility = "A rare visitor that eventually retreats. Defeating it drops diamonds."; break;
    case ZOMBIE_BUNGEE: aBody = 450; aDamage = "Crushing / gravestone placement"; aDPS = "N/A (crushing / graves)"; anAbility = "Non-ambush Bungees crush all plants on their landing tile and leave a gravestone, including in column 1 and on water or Roof. Craters and ladders on the tile are replaced. Bungees have no variant, including in older saves. Regular Bungees drop no zombies immediately; new Bungee graves skip grave ambushes for 15 active seconds after landing. Newly generated Adventure and minigame waves contain at most 3 regular Bungees per wave, including flag waves and Bungee Blitz's fixed group. Restart older saved attempts to regenerate their wave lists. Separate Roof flag ambushes are not capped: they send three groups at 2.4, 5.4 and 8.4 seconds after each flag, each 6x the original count: 12 carriers per group in 5-1/5-2, otherwise 18, targeting columns 5-9. Roof carriers deliver the full 32-type non-Zomboss roster, including Jalapeno, without landing crushes or graves. Bungee-delivered Jacks and Dancing Zombies are always regular, never Doom Boxes or Kings of Dancers; other payload variants keep normal odds. Payload abilities wait until release. Umbrella Leaf protects its tile and adjacent tiles against both."; break;
    case ZOMBIE_LADDER: aBody = 1500; aShield = 1500; anAbility = "Heads toward the house without stopping to place ladders or eat plants. Instantly places ladders over any eligible grounded plant while moving. Ladders let grounded followers bypass that tile. Losing its carried ladder removes its shield and ability to place more, but it still does not eat plants."; break;
    case ZOMBIE_CATAPULT: aBody = 850; aDamage = "75 per basketball / plant crush"; aDPS = "Variable (reload and target state)"; anAbility = "Lobs basketballs at defenses, then drives forward when it cannot keep firing. Umbrella Leaf blocks basketballs."; break;
    case ZOMBIE_GARGANTUAR: aBody = 3000; aDamage = "Crushes plants with its smash"; aDPS = "N/A (animation-driven smash)"; anAbility = "Throws an Imp after losing enough health. The Garg-throwing variant throws a full-health Gargantuar instead."; break;
    case ZOMBIE_IMP: aBody = 1350; aSpeed = "6.5x vanilla"; aDPS = "500 plant HP/s while eating"; anAbility = "Small, fast attacker with five times normal health and bite rate in Adventure. Garg-throwing Imps retaliate when they survive damage."; break;
    case ZOMBIE_BOSS: aBody = 40000; aSpeed = "Boss-controlled"; aDamage = "Phase-dependent boss attacks"; aDPS = "N/A (summons and special attacks)"; anAbility = "Summons zombies and uses stomps, vehicles and elemental attacks. Ice-shroom counters fireballs; Jalapeno counters iceballs."; break;
    case ZOMBIE_REDEYE_GARGANTUAR: aBody = 6000; aDamage = "Crushes plants with its smash"; aDPS = "N/A (animation-driven smash)"; anAbility = "Giga-Gargantuar: double a regular Gargantuar's health. Uses a powerful smash and can throw Imps."; break;
    default: return "No Almanac entry for this challenge-only zombie.";
    }
    std::string aResult = std::format("CATACLYSM ADVENTURE\n\nREGULAR STATS\nHealth: {} HP total\nBody: {} | Helmet: {} | Shield: {}\nSpeed: {}\nAttack: {}\nDPS: {}\n\nABILITY\n{}\n",
        aBody + aHelmet + aShield, aBody, aHelmet, aShield, aSpeed, aDamage, aDPS, anAbility);
    if (const auto* aVariant = FindVariant(theType))
    {
        std::string aVariantText;
        switch (theType)
        {
        case ZOMBIE_NORMAL: aVariantText = "270 HP. Always walks at 6x vanilla basic speed and bites at 3x rate (300 plant HP/s), without sprint cycles."; break;
        case ZOMBIE_TRAFFIC_CONE: aVariantText = "640 total HP. Each survived hit has a 20% chance to teleport it one tile toward the house in its lane. Living grounded Tall-nuts block teleports onto or past them."; break;
        case ZOMBIE_POLEVAULTER: aVariantText = "2,000 HP. Four-tile vault; its landing also crushes the adjacent lanes."; break;
        case ZOMBIE_PAIL: aVariantText = "3,000 combined HP. Splits into two children for three generations: 1,800, 1,080, then 648 HP per child. Each generation is 20% smaller. Disabled on Adventure 3-4."; break;
        case ZOMBIE_NEWSPAPER: aVariantText = "1,200 body + 600 paper HP. Summons bucket-and-door Knights on its tile and eligible tiles above/below when the paper breaks. Same rage as regular Newspaper."; break;
        case ZOMBIE_DOOR: aVariantText = "Normal-sized Yeti head under its bucket; keeps its screen door. 3,000 combined HP before protection. Takes 60% less damage and grants an additional 1,100-HP door every 5 seconds to the eligible on-screen ally with the most remaining body, armor and balloon HP. No Dancer or King priority."; break;
        case ZOMBIE_FOOTBALL: aVariantText = "3,000 total HP, 4.5x vanilla walking speed and 3x bite rate. A separate 15% Giga roll gives 9,000 total HP; without All-Star it keeps vanilla walking/bite rate. Both rolls combine."; break;
        case ZOMBIE_DANCER: aVariantText = "270 body + 1,100 door HP. Diamond head; summons copies that can keep summoning. Every King must reach column 8 before summoning, including copies and replacement groups."; break;
        case ZOMBIE_ZAMBONI: aVariantText = std::format("{} HP. Threepeater driver head (cosmetic only). Keeps 8x driving speed and changes to a legal adjacent lane every second, including water lanes. Uses the same column-3 death and four-Screen-Door deployment as regular Zombonis. Flat tires, control effects and death stop switching.", BLACK_ICE_BODY_HEALTH); break;
        case ZOMBIE_BOBSLED: aVariantText = "Snow Pea heads. Unloads four zombies from the level's allowed roster, excluding Zombonis."; break;
        case ZOMBIE_DOLPHIN_RIDER: aVariantText = std::format("{} HP. Sunflower head. Immune only until pool entry; 1.5x movement speed and 1.2x eating rate. Full leaps travel exactly 320 pixels from takeoff, carry every other living zombie and crush plants in their path. A Tall-nut along the planned path or landing tile instead makes it jump in place without carrying or crushing, then land in front of the blocker. Swimming does not carry zombies.", GOLDEN_DOLPHIN_BODY_HEALTH); break;
        case ZOMBIE_BALLOON: aVariantText = "270 HP. Jalapeno head. Moves at 6.375x vanilla speed before and after landing and bites at 8.5x normal rate when grounded (850 plant HP/s). Crushes plants while airborne. Popping its balloon crushes every plant layer beneath it and leaves a grave, then ends airborne crushing without losing its speed buffs."; break;
        case ZOMBIE_LADDER: aVariantText = "1,500 body + 1,500 ladder HP. Wall-nut head. Moves at 3.5x vanilla speed and attempts to raise a legal grave every 2 seconds."; break;
        case ZOMBIE_GARGANTUAR: aVariantText = "3,000 HP. Imp head. Throws a full-health Gargantuar at half health instead of an Imp; thrown Gargantuars can repeat the chain."; break;
        case ZOMBIE_IMP: aVariantText = "1,350 HP. Gargantuar head. Each survived damaging hit throws a Gargantuar. Its health and movement retain the regular Adventure Imp balance."; break;
        default: aVariantText = aVariant->description; break;
        }
        aResult += std::format("\nVARIANT - {} ({}%)\n{}\n", aVariant->name, VariantChance(theType), aVariantText);
        if (theType == ZOMBIE_TRAFFIC_CONE)
            aResult += std::format("\nVARIANT - {} ({}%)\n640 total HP. Launches a 250-damage piercing cone toward plants every 3.2 seconds, up to three tiles ahead.\n", ConeThrowerVariant().name, VARIANT_CHANCE);
    }
    aResult += "\nREADING THESE STATS\nSpeed is relative to that zombie type's vanilla movement, before opening slowdown, chill or immobilization. Bite DPS assumes uninterrupted contact with a plant. Armor, shields, protection and attack phase affect actual results.";
    return aResult;
}
}
