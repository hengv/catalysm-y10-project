import argparse
from pathlib import Path
import subprocess
import tempfile


parser = argparse.ArgumentParser()
parser.add_argument("--compile-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
source = (root / "src/Lawn/Zombie.cpp").read_text()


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
            "else if (mZombieType == ZOMBIE_DANCER)")
drop = block(source, "void Zombie::DropHead(")
drop = drop[:drop.index("\n\tif (Zombie::IsZombotany")] + "\n\t++droppedHeads;\n}"
harness = r"""
#include "Lawn/Cataclysm.h"
#include <cassert>
#include <iostream>
#include <map>
#include <string>
constexpr int RENDER_GROUP_VARIANT_DETAILS = 9, RENDER_GROUP_HIDDEN = -1;
struct Image {};
Image diamond, original;
Image* IMAGE_REANIM_DIAMOND = &diamond;
Image* IMAGE_SPOTLIGHT = &original;
Image* IMAGE_SPOTLIGHT2 = &original;
struct Color {
    int red, green, blue, mAlpha;
    Color(int r = 255, int g = 255, int b = 255, int alpha = 255)
        : red(r), green(g), blue(b), mAlpha(alpha) {}
    bool operator==(const Color&) const = default;
};
struct Graphics {
    void SetColorizeImages(bool) {}
    void SetColor(Color) {}
};
void PvzpDrawImageScaledF(Graphics*, Image*, float, float, float, float) {}
struct Track {
    Image* mImageOverride = &original;
    Color mTrackColor{50, 60, 70, 80};
    bool mIgnoreColorOverride = false;
};
struct Reanimation {
    Track head;
    std::map<std::string, int> groups;
    bool mEnableExtraAdditiveDraw = true;
    Color mColorOverride{120, 100, 80, 170};
    int normalDraws = 0, detailDraws = 0;
    Image* drawnHead = nullptr;
    Color drawnColor;
    Track* GetTrackInstanceByName(const char* name) {
        assert(std::string(name) == "anim_head1");
        return &head;
    }
    void AssignRenderGroupToTrack(const char* name, int group) { groups[name] = group; }
    void AssignRenderGroupToPrefix(const char* name, int group) { groups[name] = group; }
    void Draw(Graphics*) { ++normalDraws; }
    void DrawRenderGroup(Graphics*, int group) {
        assert(group == RENDER_GROUP_VARIANT_DETAILS);
        assert(groups["anim_head1"] == RENDER_GROUP_VARIANT_DETAILS);
        assert(head.mIgnoreColorOverride);
        assert(!mEnableExtraAdditiveDraw);
        ++detailDraws;
        drawnHead = head.mImageOverride;
        drawnColor = head.mTrackColor;
    }
};
struct LawnApp {
    Reanimation body;
    GameScenes mGameScene = SCENE_PLAYING;
    Reanimation* ReanimationGet(int) { return &body; }
};
struct Zombie {
    LawnApp* mApp;
    int mBodyReanimID = 0, mZombieAge = 500, mButteredCounter = 0;
    bool mHasHead = true, variant = true;
    int droppedHeads = 0;
    ZombieType mZombieType = ZOMBIE_DANCER;
    ZombiePhase mZombiePhase = PHASE_ZOMBIE_NORMAL;
    bool CanLoseBodyParts() { return true; }
    void UpdateAnimSpeed() {}
    void SetupReanimForLostHead();
    void ReanimShowPrefix(const char* name, int group) {
        mApp->body.groups[name] = group;
    }
    void ApplyArt() {
        auto* aReanim = &mApp->body;
        if (!variant) return;
        if (false) {}
""" + art + r"""
    }
    void DrawDancerReanim(Graphics*);
    void DropHead(unsigned int);
};
namespace Cataclysm {
const Variant* ActiveVariant(const Zombie& zombie) {
    static const Variant king{ZOMBIE_DANCER, "King", "Diamond head", 250, 157, 255};
    return zombie.variant ? &king : nullptr;
}
}
bool TestBit(unsigned flags, int bit) { return flags & (1U << bit); }
""" + drop + "\n" + block(source, "void Zombie::SetupReanimForLostHead()") + "\n"
harness += block(source, "void Zombie::DrawDancerReanim(")
harness += r"""
int main() {
    for (ZombiePhase phase : {PHASE_ZOMBIE_NORMAL, PHASE_DANCER_DANCING_IN,
                              PHASE_DANCER_SNAPPING_FINGERS, PHASE_ZOMBIE_BURNED}) {
        LawnApp app;
        Zombie king{&app};
        king.mZombiePhase = phase;
        king.ApplyArt();
        assert(app.body.groups["anim_head1"] == RENDER_GROUP_VARIANT_DETAILS);
        for (const char* name : {"anim_head2", "anim_hair", "Zombie_disco_chops", "Zombie_disco_glasses"})
            assert(app.body.groups[name] == RENDER_GROUP_HIDDEN);
        const Color savedColor = app.body.head.mTrackColor;
        Graphics graphics;
        king.DrawDancerReanim(&graphics);
        assert(app.body.detailDraws == 1 && app.body.drawnHead == &diamond);
        assert(app.body.drawnColor.mAlpha == 170);
        assert(app.body.drawnColor.red == (phase == PHASE_ZOMBIE_BURNED ? 0 : 255));
        assert(app.body.head.mImageOverride == &original);
        assert(app.body.head.mTrackColor == savedColor && app.body.mEnableExtraAdditiveDraw);
        // Reapplying saved-zombie art uses the same asset-free setup.
        king.ApplyArt();
        king.DrawDancerReanim(&graphics);
        assert(app.body.detailDraws == 2 && app.body.drawnHead == &diamond);
        king.DropHead(0);
        assert(!king.mHasHead && king.droppedHeads == 0);
        king.DrawDancerReanim(&graphics);
        assert(app.body.detailDraws == 2);
    }
    LawnApp app;
    Zombie regular{&app};
    regular.variant = false;
    regular.ApplyArt();
    Graphics graphics;
    regular.DrawDancerReanim(&graphics);
    assert(app.body.normalDraws == 1 && app.body.detailDraws == 0);
    regular.DropHead(0);
    assert(regular.droppedHeads == 1);
    std::cout << "Passed: Kings draw the built-in diamond head without custom "
                 "images; head layers, burn tint, alpha, restored track state, "
                 "resume and head loss work; regular Dancers are unchanged.\n";
}
"""

with tempfile.TemporaryDirectory(prefix="king-diamond-test-") as directory:
    executable = str(Path(directory) / "diamond-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness,
        text=True,
        check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
