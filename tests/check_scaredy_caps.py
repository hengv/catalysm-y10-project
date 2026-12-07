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
harness = r"""
#include "Lawn/Cataclysm.h"
#include <algorithm>
#include <cassert>
#include <cmath>
#include <deque>
#include <iostream>
#include <limits>
#include <vector>
""" + block(header, "enum PlantState :") + ";\n"
harness += block(header, "enum PlantOnBungeeState :") + r""";
constexpr int SCAREDY_PULSE_INTERVAL = 1000;
constexpr uint32_t DATA_ARRAY_MAX_SIZE = 65536;
enum class FoleyType { FOLEY_PLANTGROW };
struct Reanimation { int mLoopCount = 1; };
struct LawnApp {
    Reanimation body;
    Reanimation* ReanimationGet(int) { return &body; }
    void PlayFoley(FoleyType) {}
};
float RandRangeFloat(float low, float) { return low; }
struct Plant;
struct Plants : std::vector<Plant*> {
    Plant* DataArrayTryToGet(uint32_t);
    uint32_t DataArrayGetID(Plant*);
};
struct Board { Plants mPlants; };
struct Plant {
    static constexpr uint32_t ATTACK_RATE_SCALE = 200;
    static constexpr uint32_t GATLING_ACCELERATION_TICKS = 1500;
    Board* mBoard;
    LawnApp* mApp;
    uint32_t id;
    int mPlantCol = 3, mRow = 2, mPlantHealth = 300, mBodyReanimID = 0;
    int mStateCountdown = 0, mEatenFlashCountdown = 0;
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
    bool ProvidesAttackSpeedBoost() const;
    uint32_t AttackSpeedUnits() const;
    int DamageWithScaredyPulse(int) const;
    void UpdateScaredyShroom();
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
        "bool Plant::ProvidesAttackSpeedBoost() const",
        "int Plant::DamageWithScaredyPulse(",
        "uint32_t Plant::AttackSpeedUnits() const",
    )
)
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

    for (int pulse = 0; pulse < 19; ++pulse) donors[0].Pulse();
    assert(recipient.mScaredyPulseStacks == 19);
    assert(recipient.DamageWithScaredyPulse(20) == 39);
    assert(recipient.AttackSpeedUnits() == 390);
    donors[0].Pulse();
    for (int pulse = 0; pulse < 30; ++pulse) donors[0].Pulse();
    assert(recipient.mScaredyPulseStacks == 20);
    assert(recipient.mScaredyPulseSources.front().mStacks == 20);
    assert(recipient.DamageWithScaredyPulse(20) == 40);
    assert(recipient.AttackSpeedUnits() == 400);

    for (int source = 1; source < 8; ++source)
        for (int pulse = 0; pulse < 30; ++pulse) donors[source].Pulse();
    assert(recipient.mScaredyPulseStacks == 120);
    assert(recipient.DamageWithScaredyPulse(20) == 140);
    assert(recipient.AttackSpeedUnits() == 1400);
    for (const auto& source : recipient.mScaredyPulseSources)
        assert(source.mStacks <= 20);
    assert(recipient.mScaredyPulseSources[6].mStacks == 0);
    assert(recipient.mScaredyPulseSources[7].mStacks == 0);

    donors[0].mDead = true;
    Plant replacement{&board, &app, 100};
    replacement.mSeedType = SEED_SCAREDYSHROOM;
    board.mPlants.push_back(&replacement);
    for (int pulse = 0; pulse < 30; ++pulse) replacement.Pulse();
    assert(recipient.mScaredyPulseStacks == 120);
    assert(recipient.DamageWithScaredyPulse(20) == 140);
    assert(recipient.AttackSpeedUnits() == 1400);

    // Old in-flight projectiles and unattributed stacks use the same total limit.
    assert(Cataclysm::ScaredyPulseDamage(20, UINT32_MAX) == 140);
    recipient.mScaredyPulseStacks = UINT32_MAX;
    assert(recipient.AttackSpeedUnits() == 1400);
    assert(Cataclysm::ScaredyPulseDamage(20, 0) == 20);

    Plant oldSource{&board, &app, 200};
    oldSource.mScaredyPulseStacks = 50;
    PortableSaveContext oldSave;
    oldSave.reader.values = {1, 2, 50};
    SyncSources(oldSave, oldSource);
    assert(!oldSave.mFailed);
    assert(oldSource.mScaredyPulseStacks == 20);
    assert(oldSource.mScaredyPulseSources[0].mStacks == 20);

    Plant oldCombined{&board, &app, 201};
    oldCombined.mScaredyPulseStacks = 350;
    PortableSaveContext combinedSave;
    combinedSave.reader.values.push_back(7);
    for (uint32_t id = 2; id < 9; ++id) {
        combinedSave.reader.values.push_back(id);
        combinedSave.reader.values.push_back(50);
    }
    SyncSources(combinedSave, oldCombined);
    assert(!combinedSave.mFailed && oldCombined.mScaredyPulseStacks == 120);
    for (const auto& source : oldCombined.mScaredyPulseSources)
        assert(source.mStacks == 20);

    Plant unattributed{&board, &app, 202};
    unattributed.mScaredyPulseStacks = 300;
    PortableSaveContext legacySave;
    SyncSources(legacySave, unattributed);
    assert(!legacySave.mFailed && unattributed.mScaredyPulseStacks == 120);

    PortableSaveContext writer;
    writer.mReading = false;
    SyncSources(writer, oldCombined);
    PortableSaveContext reloaded;
    reloaded.reader.values.assign(writer.output.begin(), writer.output.end());
    Plant roundTrip{&board, &app, 203};
    roundTrip.mScaredyPulseStacks = oldCombined.mScaredyPulseStacks;
    SyncSources(reloaded, roundTrip);
    assert(!reloaded.mFailed && roundTrip.mScaredyPulseStacks == 120);
    assert(roundTrip.mScaredyPulseSources.size() == 7);

    PortableSaveContext invalid;
    invalid.reader.values = {1, 2, 51};
    SyncSources(invalid, roundTrip);
    assert(invalid.mFailed);
    std::cout << "Passed: +100% per source, +600% total for damage and sun speed; "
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
