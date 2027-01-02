import argparse
from pathlib import Path
import subprocess
import tempfile


parser = argparse.ArgumentParser()
parser.add_argument("--compile-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
plant = (root / "src/Lawn/Plant.cpp").read_text()
tuning = (root / "src/Lawn/Cataclysm.cpp").read_text()
dialog = (root / "src/Lawn/Widget/AlmanacDialog.cpp").read_text()
catalog = (root / "src/Lawn/CataclysmAlmanac.cpp").read_text()
plant_header = (root / "src/Lawn/Plant.h").read_text()
dialog_header = (root / "src/Lawn/Widget/AlmanacDialog.h").read_text()


def block(text, marker):
    start = text.index(marker)
    opening = text.index("{", start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    return text[start:end]


def declaration(text, marker):
    start = text.index(marker)
    return text[start:text.index(";", start) + 1]


harness = r"""
#include "Lawn/CataclysmAlmanac.h"
#include "Lawn/Cataclysm.h"
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <format>
#include <iostream>
#include <memory>
#include <ranges>
#include <vector>
struct Board {};
struct Widgets { int mLastMouseX = 0, mLastMouseY = 0; };
struct LawnApp {
    Board* mBoard = nullptr;
    Widgets widgets;
    Widgets* mWidgetManager = &widgets;
    int closed = 0, taps = 0;
    void KillAlmanacDialog() { ++closed; }
    void PlaySample(int) { ++taps; }
} app;
LawnApp* gLawnApp = &app;
struct Challenge { static bool IsZombieSeedType(SeedType) { return false; } };
""" + block(plant_header, "enum PlantSubClass") + ";\n" + \
    declaration(dialog_header, "constexpr const int NUM_ALMANAC_SEEDS") + \
    declaration(dialog_header, "constexpr const int NUM_ALMANAC_ZOMBIES") + r"""
struct PlantDefinition {
    SeedType mSeedType;
    void* mPlantImage;
    ReanimationType mReanimationType;
    int mPacketIndex, mSeedCost, mRefreshTime;
    PlantSubClass mSubClass;
    int mLaunchRate;
    const char* mPlantName;
};
struct Plant {
    void Die() {}
    static int GetBaseRefreshTime(SeedType, SeedType = SEED_NONE);
    static int GetRefreshTime(SeedType, SeedType = SEED_NONE);
    static bool IsNocturnal(SeedType);
};
struct Zombie { void DieNoLoot() {} };
""" + block(plant, "constinit const PlantDefinition gPlantDefs") + r""";
const PlantDefinition& GetPlantDefinition(SeedType seed) { return gPlantDefs[seed]; }
namespace Cataclysm {
""" + declaration(tuning, "constexpr std::array ACTIVE_PLANT_MODS") + \
    declaration(tuning, "constexpr std::array ADVENTURE_VARIANTS") + \
    block(tuning, "constexpr auto PLANTS") + "();\n" + \
    block(tuning, "constexpr Variant VARIANTS[]") + ";\n" + \
    block(tuning, "const PlantTuning* FindPlantTuning(") + \
    block(tuning, "const Variant* FindVariant(") + \
    block(tuning, "const Variant& ConeThrowerVariant(") + \
    block(tuning, "int VariantChance(") + r"""
const PlantTuning* PlantTuningFor(const Board* board, SeedType seed) {
    return board ? FindPlantTuning(seed) : nullptr;
}
}
""" + block(plant, "int Plant::GetBaseRefreshTime(") + \
    block(plant, "int Plant::GetRefreshTime(") + \
    block(plant, "bool Plant::IsNocturnal(") + \
    "\n".join(line for line in catalog.splitlines() if not line.startswith("#include")) + r"""
struct Rect {
    int mX = 0, mY = 0, mWidth = 0, mHeight = 0;
    Rect() = default;
    Rect(int x, int y, int w, int h) : mX(x), mY(y), mWidth(w), mHeight(h) {}
    bool Contains(int x, int y) const { return x >= mX && y >= mY && x < mX + mWidth && y < mY + mHeight; }
};
struct Color { Color(int, int, int) {} };
struct Graphics {
    Rect clip;
    void SetClipRect(Rect r) { clip = r; }
    void SetColor(Color) {}
    void FillRect(int, int, int, int) {}
};
constexpr int FONT_BRIANNETOD12 = 1, FONT_TINYBOLD = 2;
namespace Sexy { constexpr int SOUND_TAP = 0; }
int measuredHeight = 900, drawnY = 0;
Rect drawnClip;
int PvzpDrawStringWrappedHelper(Graphics*, const std::string&, Rect, int, Color, int, bool draw) {
    assert(!draw);
    return measuredHeight;
}
void PvzpDrawStringWrapped(Graphics* g, const std::string&, Rect r, int, Color, int) {
    drawnClip = g->clip; drawnY = r.mY;
}
void PvzpDrawString(Graphics*, const std::string&, int, int, int, Color, int) {}
enum KeyCode { KEYCODE_UP, KEYCODE_DOWN, KEYCODE_PRIOR, KEYCODE_NEXT, KEYCODE_HOME, KEYCODE_END, KEYCODE_ESCAPE, OTHER_KEY };
struct LawnDialog { int delegated = 0; void KeyDown(KeyCode) { ++delegated; } };
struct AlmanacDialog : LawnDialog {
    LawnApp* mApp = &app;
    AlmanacPage mOpenPage = ALMANAC_PAGE_PLANTS;
    Rect mDescriptionBounds;
    int mDescriptionScroll = 0, mDescriptionMaxScroll = 0, dirty = 0;
    std::unique_ptr<Plant> mPlant;
    std::unique_ptr<Zombie> mZombie;
    std::vector<std::unique_ptr<Zombie>> mZombiePerfTest;
    void MarkDirty() { ++dirty; }
    void SetPage(AlmanacPage page) { mOpenPage = page; ClearPlantsAndZombies(); }
    void DrawDescription(Graphics*, const std::string&, const Rect&);
    void ScrollDescription(int);
    void MouseWheel(int);
    void MouseDown(int, int, int);
    void KeyDown(KeyCode);
    void ClearPlantsAndZombies();
};
""" + block(dialog, "void AlmanacDialog::DrawDescription(") + \
    block(dialog, "void AlmanacDialog::ScrollDescription(") + \
    block(dialog, "void AlmanacDialog::MouseWheel(") + \
    block(dialog, "void AlmanacDialog::KeyDown(") + \
    block(dialog, "void AlmanacDialog::ClearPlantsAndZombies(") + \
    block(dialog, "void AlmanacDialog::MouseDown(").split("\n\tif (mPlantButton")[0] + "}\n" + r"""
void Has(const std::string& text, const std::string& part) {
    if (text.find(part)==std::string::npos) {
        std::cerr << "Missing Almanac text: " << part << "\nIn:\n" << text << '\n';
        assert(false);
    }
}
double DPS(SeedType seed) {
    auto text = Cataclysm::PlantAlmanacDescription(seed);
    return std::stod(text.substr(text.find("DPS: ~") + 6));
}
int main() {
    for (int i = 0; i < NUM_ALMANAC_SEEDS; ++i) {
        auto seed = static_cast<SeedType>(i);
        assert(Cataclysm::PlantAbilityDescription(seed));
        auto text = Cataclysm::PlantAlmanacDescription(seed);
        for (auto section : {"CATACLYSM ADVENTURE", "Health:", "ABILITY", "DPS"}) Has(text, section);
        if (seed == SEED_IMITATER) Has(text, "recharge: copied plant");
        if (seed != SEED_IMITATER) {
            Has(text, "Cost:"); Has(text, "Recharge:"); Has(text, "Damage:"); Has(text, "DPS GUIDE");
        }
        Has(text, Cataclysm::PlantAbilityDescription(seed));
    }
    Has(Cataclysm::PlantAlmanacDescription(SEED_WALLNUT), "Health: 6000 HP");
    Has(Cataclysm::PlantAlmanacDescription(SEED_CHERRYBOMB), "Recharge: 50 s");
    Has(Cataclysm::PlantAlmanacDescription(SEED_POTATOMINE), "Recharge: 30 s");
    Has(Cataclysm::ZombieAlmanacDescription(ZOMBIE_TRAFFIC_CONE), "Tall-nuts block teleports onto or past them");
    Has(Cataclysm::PlantAlmanacDescription(SEED_TALLNUT), "Health: 12000 HP");
    Has(Cataclysm::PlantAlmanacDescription(SEED_DOOMSHROOM), "Cost: 125 sun");
    Has(Cataclysm::PlantAlmanacDescription(SEED_SNOWPEA), "Cost: 250 sun");
    Has(Cataclysm::PlantAlmanacDescription(SEED_SNOWPEA), "pierces one zombie, hitting up to two zombies");
    Has(Cataclysm::PlantAlmanacDescription(SEED_PLANTERN), "Ready immediately at level start");
    Has(Cataclysm::PlantAlmanacDescription(SEED_PLANTERN), "Cost: 125 sun");
    Has(Cataclysm::PlantAlmanacDescription(SEED_PLANTERN), "clears fog along five full columns");
    Has(Cataclysm::PlantAlmanacDescription(SEED_PLANTERN), "stuns every living hostile zombie on the field for 2 seconds");
    Has(Cataclysm::PlantAlmanacDescription(SEED_CACTUS), "14 per spike; up to 3 targets");
    Has(Cataclysm::PlantAlmanacDescription(SEED_CACTUS), "Balloons have 100 HP");
    Has(Cataclysm::PlantAlmanacDescription(SEED_CACTUS), "triple attack speed while fully raised");
    Has(Cataclysm::PlantAlmanacDescription(SEED_CACTUS), "~9.8 lowered; ~29.4 raised");
    Has(Cataclysm::PlantAlmanacDescription(SEED_CACTUS), "Raised cycle: 0.45-0.50 s");
    Has(Cataclysm::ZombieAlmanacDescription(ZOMBIE_BALLOON), "balloon has 100 HP, separate from body health");
    Has(Cataclysm::ZombieAlmanacDescription(ZOMBIE_BALLOON), "650 when grounded");
    Has(Cataclysm::PlantAlmanacDescription(SEED_TALLNUT), "regular/Giga Pole Vaulter vaults");
    Has(Cataclysm::PlantAlmanacDescription(SEED_TALLNUT), "Does not stop Pogo jumps");
    Has(Cataclysm::PlantAlmanacDescription(SEED_TALLNUT), "Still blocks Dolphin jumps");
    Has(Cataclysm::ZombieAlmanacDescription(ZOMBIE_POLEVAULTER), "interrupts the vault without a landing crush");
    Has(Cataclysm::PlantAlmanacDescription(SEED_TANGLEKELP), "directly on roofs without a Flower Pot");
    Has(Cataclysm::ZombieAlmanacDescription(ZOMBIE_POGO), "Tall-nut does not block its jumps");
    Has(Cataclysm::ZombieAlmanacDescription(ZOMBIE_POGO), "3.15x vanilla");
    Has(Cataclysm::ZombieAlmanacDescription(ZOMBIE_BALLOON), "crushes every plant layer beneath it and leaves a grave");
    Has(Cataclysm::ZombieAlmanacDescription(ZOMBIE_BALLOON), "land grounded without a balloon");
    Has(Cataclysm::ZombieAlmanacDescription(ZOMBIE_BALLOON), "targetable by ordinary ground attacks");
    Has(Cataclysm::ZombieAlmanacDescription(ZOMBIE_BALLOON), "8.5x normal rate");
    Has(Cataclysm::PlantAlmanacDescription(SEED_BLOVER), "blows away all living hostile flying Balloon Zombies");
    Has(Cataclysm::PlantAlmanacDescription(SEED_BLOVER), "without popping their balloons or creating graves");
    Has(Cataclysm::PlantAlmanacDescription(SEED_BLOVER), "Mid-pop and grounded Balloons are not blown away");
    Has(Cataclysm::PlantAlmanacDescription(SEED_SPIKEWEED), "Cost: 6969 sun");
    Has(Cataclysm::PlantAlmanacDescription(SEED_PUFFSHROOM), "gain 25 sun");
    Has(Cataclysm::PlantAlmanacDescription(SEED_TANGLEKELP), "Recharge: 20 s");
    Has(Cataclysm::PlantAlmanacDescription(SEED_GATLINGPEA), "Recharge: 40 s");
    Has(Cataclysm::PlantAlmanacDescription(SEED_GATLINGPEA), "188.8 total across all streams; 125.9 straight, 31.5 per angled stream");
    Has(Cataclysm::PlantAlmanacDescription(SEED_GATLINGPEA), "30 straight / 15 angled; 12 peas / burst");
    Has(Cataclysm::PlantAlmanacDescription(SEED_THREEPEATER), "Cost: 550 sun");
    Has(Cataclysm::PlantAlmanacDescription(SEED_THREEPEATER), "every active lane, regardless of planting row");
    Has(Cataclysm::PlantAlmanacDescription(SEED_THREEPEATER), "Inactive rows are skipped, not redirected");
    Has(Cataclysm::PlantAlmanacDescription(SEED_THREEPEATER), "30 per pea; no splash");
    for (auto seed : {SEED_THREEPEATER,SEED_GATLINGPEA,SEED_REPEATER,SEED_TORCHWOOD}) {
        const auto description = Cataclysm::PlantAlmanacDescription(seed);
        Has(description, "60 direct damage");
        Has(description, "normal fire-pea splash");
    }
    assert(std::abs(DPS(SEED_THREEPEATER) - 30 / 1.43) < 0.06);
    Has(Cataclysm::PlantAlmanacDescription(SEED_TWINSUNFLOWER), "rainbow sun worth 100 sun");
    Has(Cataclysm::PlantAlmanacDescription(SEED_TWINSUNFLOWER), "15 per purple-sun pulse");
    Has(Cataclysm::PlantAlmanacDescription(SEED_TWINSUNFLOWER), "Cost: 225 sun");
    Has(Cataclysm::PlantAlmanacDescription(SEED_TWINSUNFLOWER), "Ready immediately at level start");
    Has(Cataclysm::PlantAlmanacDescription(SEED_TWINSUNFLOWER), "Recharge: 50 s");
    Has(Cataclysm::PlantAlmanacDescription(SEED_TWINSUNFLOWER), "Upgrade for Sunflower");
    Has(Cataclysm::PlantAlmanacDescription(SEED_TWINSUNFLOWER), "12 seconds without stacking");
    Has(Cataclysm::PlantAlmanacDescription(SEED_TWINSUNFLOWER), "first production counts as cycle six");
    Has(Cataclysm::PlantAlmanacDescription(SEED_TWINSUNFLOWER), "damage and pop balloons before damaging their riders");
    Has(Cataclysm::ZombieAlmanacDescription(ZOMBIE_BALLOON), "4.875x vanilla");
    Has(Cataclysm::ZombieAlmanacDescription(ZOMBIE_BALLOON), "6.375x vanilla");
    Has(Cataclysm::ZombieAlmanacDescription(ZOMBIE_JACK_IN_THE_BOX), "4.21875x vanilla");
    Has(Cataclysm::PlantAlmanacDescription(SEED_GLOOMSHROOM), "50 per fume; 4 / cycle");
    const auto tallnut = Cataclysm::PlantAlmanacDescription(SEED_TALLNUT);
    Has(tallnut, "centered 3x3 area"); Has(tallnut, "Three normal Wall-nuts orbit");
    Has(tallnut, "30 per target; 40 directly ahead");
    Has(tallnut, "21.0 per target; ~28.0 directly ahead");
    Has(tallnut, "excess damage spills through");
    Has(Cataclysm::ZombieAlmanacDescription(ZOMBIE_LADDER), "without stopping to place ladders or eat plants");
    auto dolphin = Cataclysm::ZombieAlmanacDescription(ZOMBIE_DOLPHIN_RIDER);
    Has(dolphin, "Health: 800 HP total"); Has(dolphin, "Immune only until entering the pool");
    Has(dolphin, "1000 HP. Sunflower head. Immune only until pool entry");
    Has(dolphin, "1.5x vanilla before and after jumping"); Has(dolphin, "120 plant HP/s");
    Has(dolphin, "every other living zombie");
    Has(dolphin, "exactly four tiles (320 pixels) from takeoff");
    Has(dolphin, "Swimming never carries zombies");
    Has(dolphin, "full jump animation in place without carrying zombies or crushing plants");
    Has(dolphin, "then land in front and approach to eat");
    Has(dolphin, "prevent other Dolphins from pushing riders through in any movement phase");
    Has(Cataclysm::ZombieAlmanacDescription(ZOMBIE_DANCER), "summon only from column 8 or closer to the house");
    Has(Cataclysm::ZombieAlmanacDescription(ZOMBIE_DOOR), "No Dancer or King priority");
    auto bungee = Cataclysm::ZombieAlmanacDescription(ZOMBIE_BUNGEE);
    Has(bungee, "Bungees have no variant");
    Has(bungee, "at most 3 regular Bungees per wave");
    Has(bungee, "Separate Roof flag ambushes are not capped");
    assert(bungee.find("Grave Bungee")==std::string::npos && bungee.find("VARIANT")==std::string::npos);
    Has(bungee, "Regular Bungees drop no zombies immediately");
    Has(bungee, "Craters and ladders on the tile are replaced");
    Has(bungee, "full 32-type non-Zomboss roster, including Jalapeno");
    Has(bungee, "each 6x the original count");
    Has(bungee, "12 carriers per group in 5-1/5-2, otherwise 18");
    Has(bungee, "never Doom Boxes or Kings of Dancers");
    Has(bungee, "2.4, 5.4 and 8.4 seconds after each flag");
    auto sea = Cataclysm::PlantAlmanacDescription(SEED_SEASHROOM);
    Has(sea, "Cost: 50 sun"); Has(sea, "350 sun"); Has(sea, "50 seconds");
    Has(Cataclysm::PlantAlmanacDescription(SEED_BLOVER), "80 per zombie");
    Has(Cataclysm::PlantAlmanacDescription(SEED_BLOVER), "Recharge: 25 s");
    auto star = Cataclysm::PlantAlmanacDescription(SEED_STARFRUIT);
    Has(star, "20 + 14 per star per zombie"); Has(star, "pierces through one zombie");
    Has(star, "at most two distinct eligible zombies"); Has(star, "two back-to-back hits"); Has(star, "70%");
    Has(star, "Cost: 125 sun"); Has(star, "Recharge: 7.5 s");
    assert(std::abs(DPS(SEED_STARFRUIT) - 3400 / 143.0) < 0.06);
    Has(Cataclysm::PlantAlmanacDescription(SEED_PUMPKINSHELL), "1800 per zombie in a 1x3 blast");
    Has(Cataclysm::PlantAlmanacDescription(SEED_PUMPKINSHELL), "Health: 5000 HP");
    Has(Cataclysm::PlantAlmanacDescription(SEED_PUMPKINSHELL), "Tall-nut cannot absorb this hit");
    Has(Cataclysm::PlantAlmanacDescription(SEED_PUMPKINSHELL), "exactly 5,000 damage directly to Pumpkin");
    Has(Cataclysm::PlantAlmanacDescription(SEED_PUMPKINSHELL), "full shell breaks on the first instant kill");
    auto jack = Cataclysm::ZombieAlmanacDescription(ZOMBIE_JACK_IN_THE_BOX);
    Has(jack, "one life"); Has(jack, "permanent death"); Has(jack, "90-pixel plant blast");
    Has(jack, "no orbiting life boxes"); Has(jack, "entire ordinary collapsing death animation");
    Has(jack, "never revive or start a countdown bomb");
    Has(jack, "Doom Box (15%)"); Has(jack, "three lives with orbiting boxes");
    Has(jack, "five-second countdown bomb"); Has(jack, "centered 5x5 final blast");
    Has(jack, "Lethal instant-use plant hits permanently kill Doom Box");
    Has(jack, "Nonlethal instant-use hits do not affect later deaths");
    Has(jack, "Plant contact and random fuses never trigger regular Jack explosions");
    Has(jack, "Doom-shroom head");
    Has(jack, "first two plant contacts immediately explode and revive");
    Has(jack, "third contact or lethal hit");
    Has(Cataclysm::PlantAlmanacDescription(SEED_REPEATER), "30 per pea; 2 peas / burst");
    assert(std::abs(DPS(SEED_REPEATER) - 60 / 1.43) < 0.06);
    Has(Cataclysm::PlantAlmanacDescription(SEED_FUMESHROOM), "30 per zombie / fume");
    assert(std::abs(DPS(SEED_FUMESHROOM) - 30 / 1.43) < 0.06);
    Has(Cataclysm::PlantAlmanacDescription(SEED_SCAREDYSHROOM), "10 per purple pea");
    Has(Cataclysm::PlantAlmanacDescription(SEED_SCAREDYSHROOM), "Cost: 125 sun");
    Has(Cataclysm::PlantAlmanacDescription(SEED_SCAREDYSHROOM), "freezing the target for 0.7 seconds, then slowing it for 1 more");
    Has(Cataclysm::PlantAlmanacDescription(SEED_SCAREDYSHROOM), "Does not buff other plants");
    Has(Cataclysm::PlantAlmanacDescription(SEED_SCAREDYSHROOM), "Cowers when a hostile zombie is within 120 pixels");
    assert(std::abs(DPS(SEED_SCAREDYSHROOM) - 10 / 1.43) < 0.06);
    assert(std::abs(DPS(SEED_KERNELPULT) - 25 / 2.93) < 0.06);
    assert(std::abs(DPS(SEED_GLOOMSHROOM) - 200 / 1.93) < 0.06);
    assert(std::abs(DPS(SEED_CHOMPER) - 98.22) < 0.06);
    assert(Cataclysm::PlantAlmanacDescription(SEED_SUNFLOWER).find("DPS: ~") == std::string::npos);
    for (int i = 0; i < NUM_ALMANAC_ZOMBIES; ++i) {
        auto type = i == NUM_ALMANAC_ZOMBIES - 1 ? ZOMBIE_REDEYE_GARGANTUAR : static_cast<ZombieType>(i);
        auto text = Cataclysm::ZombieAlmanacDescription(type);
        for (auto section : {"REGULAR STATS", "Health:", "Body:", "Helmet:", "Shield:", "Attack:", "DPS:", "ABILITY"})
            Has(text, section);
        assert((text.find("\nVARIANT - ") != std::string::npos) == (Cataclysm::FindVariant(type) != nullptr));
    }
    auto ice = Cataclysm::ZombieAlmanacDescription(ZOMBIE_ZAMBONI);
    Has(ice, "Regular and Black Ice Zombonis can spawn and drive in water lanes");
    Has(ice, "including water lanes");
    Has(ice, "After its crushing check in column 3 from the left");
    Has(ice, "four regular Screen Door Zombies regardless of the level roster");
    Has(ice, "keeping four total");
    Has(ice, "Killing it earlier releases no cargo");
    Has(ice, "Health: 1350 HP total"); Has(ice, "2000 HP"); Has(ice, "cosmetic only");
    Has(ice, "8x vanilla driving speed"); Has(ice, "Keeps 8x driving speed");
    Has(Cataclysm::ZombieAlmanacDescription(ZOMBIE_REDEYE_GARGANTUAR), "Health: 6000 HP total");
    Has(Cataclysm::ZombieAlmanacDescription(ZOMBIE_NEWSPAPER), "Health: 1350 HP total");

    AlmanacDialog ui;
    Graphics g;
    Rect plantBounds(485, 309, 258, 228), zombieBounds(484, 377, 258, 160);
    for (auto bounds : {plantBounds, zombieBounds}) {
        measuredHeight = 900;
        ui.DrawDescription(&g, ice, bounds);
        assert(ui.mDescriptionMaxScroll == 900 - bounds.mHeight);
        assert(drawnClip.mY + drawnClip.mHeight == 537);
        assert(drawnClip.mWidth == bounds.mWidth - 22);
        ui.KeyDown(KEYCODE_END);
        ui.DrawDescription(&g, ice, bounds);
        assert(ui.mDescriptionScroll == ui.mDescriptionMaxScroll);
        assert(drawnY + measuredHeight == 537);
        ui.KeyDown(KEYCODE_DOWN);
        assert(ui.mDescriptionScroll == ui.mDescriptionMaxScroll);
        ui.KeyDown(KEYCODE_HOME);
        ui.KeyDown(KEYCODE_PRIOR);
        assert(ui.mDescriptionScroll == 0);
        ui.KeyDown(KEYCODE_NEXT);
        assert(ui.mDescriptionScroll == bounds.mHeight - 24);
        app.widgets = {bounds.mX + 10, bounds.mY + 10};
        ui.MouseWheel(-1);
        assert(ui.mDescriptionScroll == bounds.mHeight + 24);
        app.widgets = {0, 0};
        ui.MouseWheel(1);
        assert(ui.mDescriptionScroll == bounds.mHeight + 24);
        ui.MouseDown(bounds.mX + bounds.mWidth - 5, bounds.mY + 5, 1);
        assert(ui.mDescriptionScroll == bounds.mHeight - 24);
        ui.mPlant = std::make_unique<Plant>();
        ui.mZombie = std::make_unique<Zombie>();
        ui.ClearPlantsAndZombies();
        assert(ui.mDescriptionScroll == 0 && ui.mDescriptionMaxScroll == 0);
        assert(!ui.mPlant && !ui.mZombie);
    }
    ui.mOpenPage = ALMANAC_PAGE_INDEX;
    ui.KeyDown(KEYCODE_NEXT);
    assert(ui.delegated == 1 && ui.mDescriptionScroll == 0);
    ui.mOpenPage = ALMANAC_PAGE_PLANTS;
    measuredHeight = 30;
    ui.mDescriptionScroll = 100;
    ui.DrawDescription(&g, "Short entry", plantBounds);
    assert(ui.mDescriptionMaxScroll == 0 && ui.mDescriptionScroll == 0);
    assert(g.clip.mHeight == 0);
    std::cout << "Passed: complete formatted plant/zombie catalogs, active-only variants, current stats/DPS, clipped scrolling, input clamping and selection reset.\n";
}
"""

with tempfile.TemporaryDirectory(prefix="almanac-test-") as directory:
    executable = str(Path(directory) / "almanac-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness, text=True, check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
