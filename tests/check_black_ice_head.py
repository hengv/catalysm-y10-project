import argparse
from pathlib import Path
import subprocess
import tempfile


parser = argparse.ArgumentParser()
parser.add_argument("--compile-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
source = (root / "src/Lawn/Zombie.cpp").read_text()
accessories = (root / "src/Lawn/CataclysmZombie.cpp").read_text()


def block(text, marker):
    start = text.index(marker)
    opening = text.index("{", start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    return text[start:end]


art = block(block(source, "void Zombie::ApplyDayVariantArt()"),
            "else if (mZombieType == ZOMBIE_ZAMBONI)")
draw = block(accessories, "void Zombie::DrawCataclysmVariantAccessory(")
draw = draw[:draw.index("    if (mZombieType == ZOMBIE_DOOR)")] + \
    block(draw, "else if (mZombieType == ZOMBIE_ZAMBONI").replace("else if", "if", 1) + "\n}"
hook_start = source.index("\tif (theBaseRenderGroup == RENDER_GROUP_NORMAL && mZombieType == ZOMBIE_ZAMBONI)")
hook = source[hook_start:source.index(";", hook_start) + 1]

harness = r"""
#include "Lawn/Cataclysm.h"
#include <array>
#include <cassert>
#include <cmath>
#include <iostream>
#include <map>
#include <memory>
#include <set>
#include <string>
constexpr int RENDER_GROUP_NORMAL = 0, RENDER_GROUP_HIDDEN = -1;
struct Image {};
struct Color {
    int r = 255, g = 255, b = 255, a = 255;
    Color() = default;
    Color(int red, int green, int blue, int alpha) : r(red), g(green), b(blue), a(alpha) {}
    bool operator==(const Color&) const = default;
};
struct SexyTransform2D {
    float sx = 1, sy = 1, x = 0, y = 0;
    void Scale(float a, float b) { sx *= a; sy *= b; }
    void Translate(float a, float b) { x += a; y += b; }
};
void SexyMatrix3Multiply(SexyTransform2D& out, const SexyTransform2D& a, const SexyTransform2D& b) {
    out = {a.sx * b.sx, a.sy * b.sy, a.x + a.sx * b.x, a.y + a.sy * b.y};
}
struct Drawn { Image* image; Color color; SexyTransform2D matrix; int calls = 0; } drawn;
struct Graphics {
    Color color{10, 20, 30, 40};
    bool colorized = false;
    void SetColorizeImages(bool value) { colorized = value; }
    void SetColor(Color value) { color = value; }
    void DrawImageMatrix(Image* image, SexyTransform2D matrix) {
        assert(colorized);
        drawn.image = image; drawn.color = color; drawn.matrix = matrix; ++drawn.calls;
    }
};
struct Reanimation {
    std::set<std::string> tracks{"Zombie_head", "Zombie_jaw", "Zombie_zambonidriver_mullet2", "Zombie_zambonidriver_beanie"};
    std::map<std::string, int> groups;
    bool showing = true;
    bool TrackExists(const char* name) { return tracks.contains(name); }
    bool IsTrackShowing(const char*) { return showing; }
    int FindTrackIndex(const char* name) { assert(TrackExists(name)); return 0; }
    void GetTrackMatrix(int, SexyTransform2D& out) { out = {0.8f, 0.8f, 22.9f, 0.1f}; }
    void AssignRenderGroupToTrack(const char* name, int group) {
        assert(TrackExists(name)); groups[name] = group;
    }
};
struct ReanimatorCache {
    std::array<std::unique_ptr<Image>, SEED_IMITATER + 1> mPlantImages;
    int makes = 0;
    std::unique_ptr<Image> MakeCachedPlantFrame(SeedType seed, DrawVariation variation) {
        assert(seed == SEED_THREEPEATER && variation == VARIATION_NORMAL);
        ++makes;
        return std::make_unique<Image>();
    }
};
struct LawnApp {
    Reanimation body;
    std::unique_ptr<ReanimatorCache> mReanimatorCache = std::make_unique<ReanimatorCache>();
};
struct Zombie {
    LawnApp* mApp;
    bool variant = false, mHasHead = true;
    ZombieType mZombieType = ZOMBIE_ZAMBONI;
    ZombiePhase mZombiePhase = PHASE_ZOMBIE_NORMAL;
    void ApplyArt() {
        if (!variant) return;
        auto* aReanim = &mApp->body;
        if (false) {}
""" + art + r"""
    }
    void DrawCataclysmVariantAccessory(Graphics*, Reanimation&, int);
    void DrawTest(Graphics* g, int theBaseRenderGroup = RENDER_GROUP_NORMAL, int aFadeAlpha = 173) {
        auto* aBodyReanim = &mApp->body;
""" + hook + r"""
    }
};
namespace Cataclysm {
const Variant* ActiveVariant(const Zombie& z) {
    static const Variant ice{ZOMBIE_ZAMBONI, "Black Ice", "Threepeater driver", 255, 255, 255};
    return z.variant ? &ice : nullptr;
}
}
""" + draw + r"""
int main() {
    LawnApp app;
    Zombie regular{&app};
    Graphics g;
    regular.ApplyArt(); regular.DrawTest(&g);
    assert(app.body.groups.empty() && drawn.calls == 0 && app.mReanimatorCache->makes == 0);
    Zombie ice{&app, true};
    ice.ApplyArt();
    assert(app.body.groups.size() == 4);
    for (const auto& [name, group] : app.body.groups) assert(group == RENDER_GROUP_HIDDEN);
    ice.DrawTest(&g);
    assert(drawn.calls == 1 && app.mReanimatorCache->makes == 1);
    assert(drawn.image == app.mReanimatorCache->mPlantImages[SEED_THREEPEATER].get());
    assert(drawn.color == Color(255, 255, 255, 173));
    assert(drawn.matrix.sx < 0 && drawn.matrix.sy > 0);
    assert(std::abs(drawn.matrix.x - 66.9f) < 0.01f);
    assert(!g.colorized && g.color == Color(10, 20, 30, 40));
    auto* cached = drawn.image;
    Zombie other{&app, true};
    other.DrawTest(&g);
    assert(drawn.image == cached && app.mReanimatorCache->makes == 1);
    ice.mZombiePhase = PHASE_ZOMBIE_BURNED;
    ice.DrawTest(&g, RENDER_GROUP_NORMAL, 80);
    assert(drawn.color == Color(0, 0, 0, 80));
    int count = drawn.calls;
    ice.DrawTest(&g, 9);
    ice.mHasHead = false; ice.DrawTest(&g);
    ice.mHasHead = true; app.body.showing = false; ice.DrawTest(&g);
    app.body.showing = true; app.body.tracks.erase("Zombie_head"); ice.DrawTest(&g);
    assert(drawn.calls == count);
    app.body.tracks.erase("Zombie_zambonidriver_beanie");
    ice.ApplyArt();
    std::cout << "Passed: only Black Ice replaces driver layers, cached Threepeater follows/mirrors the head track, fade/burn/head-loss safety and unchanged graphics state.\n";
}
"""

with tempfile.TemporaryDirectory(prefix="black-ice-head-test-") as directory:
    executable = str(Path(directory) / "head-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness, text=True, check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
