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
cache = (root / "src/Lawn/System/ReanimationLawn.cpp").read_text()


def block(text, marker):
    start = text.index(marker)
    opening = text.index("{", start)
    depth, end = 1, opening + 1
    while depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    return text[start:end]


art = block(block(source, "void Zombie::ApplyDayVariantArt()"),
            "else if (mZombieType == ZOMBIE_ZAMBONI)")
harness = r"""
#include "Lawn/Cataclysm.h"
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <iostream>
#include <map>
#include <memory>
#include <string>
#include <vector>
constexpr int RENDER_GROUP_NORMAL=0, RENDER_GROUP_HIDDEN=-1;
int logs=0;
void PvzpLogLn(const char*) { ++logs; }
void PvzpTraceWithoutSpamming(const char*) { ++logs; }
struct Rect { int x,y,w,h; Rect(int a,int b,int c,int d):x(a),y(b),w(c),h(d){} };
struct Image {
    int w,h;
    std::vector<uint32_t> bits;
    explicit Image(int width=120,int height=120):w(width),h(height),bits(w*h,0) {
        for(int y=10;y<h-10;++y) for(int x=20;x<w-20;++x) bits[y*w+x]=0xffffffff;
    }
    virtual ~Image()=default;
    int GetWidth() const { return w; }
    int GetHeight() const { return h; }
    int GetCelWidth() const { return w; }
    int GetCelHeight() const { return h; }
};
struct MemoryImage : Image {
    using Image::Image;
    uint32_t* GetBits() { return bits.data(); }
};
Image yeti(100,100), imp(80,90), garg(150,160);
Image* IMAGE_ZOMBIEYETIHEAD=&yeti;
Image* IMAGE_ZOMBIEIMPHEAD=&imp;
Image* IMAGE_REANIM_ZOMBIE_GARGANTUAR_HEAD_REDEYE=&garg;
struct Color {
    int r=255,g=255,b=255,mAlpha=255;
    Color()=default;
    Color(int a,int b,int c,int d):r(a),g(b),b(c),mAlpha(d){}
    bool operator==(const Color&) const=default;
};
struct SexyTransform2D {
    float sx=1,sy=1,x=0,y=0;
    void Scale(float a,float b) { sx*=a; sy*=b; }
};
void SexyMatrix3Multiply(SexyTransform2D& out,const SexyTransform2D& a,const SexyTransform2D& b) {
    out={a.sx*b.sx,a.sy*b.sy,a.x+a.sx*b.x,a.y+a.sy*b.y};
}
struct Drawn { Image* image; Color color; SexyTransform2D matrix; };
std::vector<std::string> events;
std::vector<Drawn> draws;
struct Graphics {
    Image* target=nullptr;
    Color color{10,20,30,40};
    bool colorized=false;
    Graphics()=default;
    explicit Graphics(Image* image):target(image) { std::fill(image->bits.begin(),image->bits.end(),0); }
    void SetColorizeImages(bool value) { colorized=value; }
    void SetColor(Color value) { color=value; }
    void DrawImage(Image* image,int,int,const Rect& rect) {
        assert(target && rect.w==target->w && rect.h==target->h);
        for(int y=0;y<rect.h;++y) for(int x=0;x<rect.w;++x)
            target->bits[y*target->w+x]=image->bits[(rect.y+y)*image->w+rect.x+x];
    }
    void DrawImageMatrix(Image* image,const SexyTransform2D& matrix) {
        assert(colorized); draws.push_back({image,color,matrix}); events.push_back("head");
    }
};
struct ReanimatorCache {
    std::array<std::unique_ptr<MemoryImage>,NUM_ZOMBIE_TYPES> mVariantHeadImages;
    std::array<std::unique_ptr<MemoryImage>,NUM_SEED_TYPES> mPlantImages;
    int makes=0;
    std::unique_ptr<MemoryImage> MakeBlankMemoryImage(int w,int h) { return std::make_unique<MemoryImage>(w,h); }
    std::unique_ptr<MemoryImage> MakeCachedPlantFrame(SeedType,DrawVariation) {
        ++makes; return std::make_unique<MemoryImage>();
    }
    MemoryImage* GetVariantHeadImage(ZombieType);
};
struct ReanimatorTrackInstance { int mRenderGroup=0; };
struct ReanimatorTransform { Image* mImage=nullptr; };
struct AtlasImage { int mWidth=50; };
struct Atlas {
    AtlasImage image;
    AtlasImage* GetEncodedReanimAtlas(Image*) { return &image; }
};
struct Definition { Atlas* mReanimAtlas=nullptr; };
struct Reanimation {
    Image original{90,90};
    Definition definition; Definition* mDefinition=&definition;
    Color mColorOverride{100,110,120,173};
    std::map<std::string,ReanimatorTrackInstance> tracks{
        {"anim_head1",{}},{"anim_head2",{}},{"anim_hair",{}},{"anim_bucket",{}},
        {"Zombie_head",{}},{"Zombie_jaw",{}},{"Zombie_zambonidriver_mullet2",{}},
        {"Zombie_zambonidriver_beanie",{}},{"Zombie_gargantua_jaw",{}}
    };
    bool showing=true;
    int bodyDraws=0,bucketDraws=0;
    bool TrackExists(const char* name) { return tracks.contains(name); }
    bool IsTrackShowing(const char*) { return showing; }
    int FindTrackIndex(const char* name) { assert(TrackExists(name)); return 0; }
    ReanimatorTrackInstance* GetTrackInstanceByName(const char* name) { return &tracks.at(name); }
    void GetCurrentTransform(int,ReanimatorTransform* out) { out->mImage=&original; }
    void GetTrackMatrix(int,SexyTransform2D& out) { out={0.8f,0.8f,22.9f,0.1f}; }
    void AssignRenderGroupToTrack(const char* name,int group) { tracks.at(name).mRenderGroup=group; }
    void DrawRenderGroup(Graphics*,int group) {
        if(group==0) {
            ++bodyDraws; events.push_back("body");
            assert(tracks["anim_head1"].mRenderGroup==-1 || tracks["Zombie_head"].mRenderGroup==-1);
        } else {
            assert(group==9); ++bucketDraws; events.push_back("bucket");
            assert(tracks["anim_bucket"].mRenderGroup==9);
        }
    }
};
struct LawnApp {
    Reanimation body;
    std::unique_ptr<ReanimatorCache> mReanimatorCache=std::make_unique<ReanimatorCache>();
};
struct Zombie {
    LawnApp* mApp;
    bool variant=false,mHasHead=true;
    ZombieType mZombieType=ZOMBIE_ZAMBONI;
    ZombiePhase mZombiePhase=PHASE_ZOMBIE_NORMAL;
    void ApplyArt() {
        if(!variant) return;
        auto* aReanim=&mApp->body;
        if(false) {}
""" + art + r"""
    }
    bool DrawCataclysmVariantHead(Graphics*,Reanimation&,int);
};
namespace Cataclysm {
const Variant* ActiveVariant(const Zombie& z) { static Variant variant{}; return z.variant?&variant:nullptr; }
}
""" + block(cache, "MemoryImage* ReanimatorCache::GetVariantHeadImage(") + "\n" + \
    block(accessories, "bool Zombie::DrawCataclysmVariantHead(") + r"""
int main() {
    const std::pair<ZombieType,SeedType> plants[]={
        {ZOMBIE_BOBSLED,SEED_SNOWPEA},{ZOMBIE_DOLPHIN_RIDER,SEED_SUNFLOWER},
        {ZOMBIE_BALLOON,SEED_JALAPENO},{ZOMBIE_LADDER,SEED_WALLNUT},
        {ZOMBIE_JACK_IN_THE_BOX,SEED_DOOMSHROOM},{ZOMBIE_ZAMBONI,SEED_THREEPEATER}
    };
    for(auto [type,seed]:plants) {
        LawnApp app; auto* head=app.mReanimatorCache->GetVariantHeadImage(type);
        assert(head && head->w==80 && head->h==100);
        assert(app.mReanimatorCache->mPlantImages[seed] && app.mReanimatorCache->makes==1);
        assert(app.mReanimatorCache->GetVariantHeadImage(type)==head && app.mReanimatorCache->makes==1);
    }
    for(auto type:{ZOMBIE_DOOR,ZOMBIE_GARGANTUAR,ZOMBIE_IMP,ZOMBIE_BOBSLED,
        ZOMBIE_DOLPHIN_RIDER,ZOMBIE_BALLOON,ZOMBIE_LADDER,ZOMBIE_JACK_IN_THE_BOX,ZOMBIE_ZAMBONI}) {
        for(bool atlased:{false,true}) for(bool burned:{false,true}) {
            LawnApp app; Zombie z{&app,true}; z.mZombieType=type;
            z.mZombiePhase=burned?PHASE_ZOMBIE_BURNED:PHASE_ZOMBIE_NORMAL;
            Atlas atlas; if(atlased) app.body.definition.mReanimAtlas=&atlas;
            z.ApplyArt(); auto groups=app.body.tracks;
            Graphics g; events.clear(); draws.clear();
            assert(z.DrawCataclysmVariantHead(&g,app.body,0));
            assert(draws.size()==1 && events[0]=="body" && events[1]=="head");
            const auto& draw=draws.back();
            const float width=std::abs(draw.matrix.sx)*draw.image->w;
            const float expected=0.8f*(atlased?50:90)*(type==ZOMBIE_ZAMBONI?1.5f:1.0f);
            assert(std::abs(width-expected)<0.001f);
            assert(draw.matrix.x==22.9f && draw.matrix.y==0.1f);
            assert((draw.matrix.sx<0)==(type==ZOMBIE_ZAMBONI));
            assert(draw.color==Color(burned?0:255,burned?0:255,burned?0:255,173));
            if(type==ZOMBIE_DOOR) assert(events==std::vector<std::string>({"body","head","bucket"}));
            for(auto& [name,track]:app.body.tracks) assert(track.mRenderGroup==groups[name].mRenderGroup);
            assert(!g.colorized && g.color==Color(10,20,30,40));
            z.mHasHead=false; assert(!z.DrawCataclysmVariantHead(&g,app.body,0));
            z.mHasHead=true; z.variant=false; assert(!z.DrawCataclysmVariantHead(&g,app.body,0));
            z.variant=true; assert(!z.DrawCataclysmVariantHead(&g,app.body,3));
            app.body.showing=false; assert(!z.DrawCataclysmVariantHead(&g,app.body,0));
        }
    }
    {
        LawnApp app; Zombie z{&app,true}; z.mZombieType=ZOMBIE_DOOR;
        Graphics g;
        app.body.tracks["anim_bucket"].mRenderGroup=-1;
        events.clear(); assert(z.DrawCataclysmVariantHead(&g,app.body,0));
        assert(events==std::vector<std::string>({"body","head"}));
        assert(app.body.tracks["anim_bucket"].mRenderGroup==-1);
        app.body.tracks["anim_bucket"].mRenderGroup=4;
        events.clear(); assert(z.DrawCataclysmVariantHead(&g,app.body,0));
        assert(events==std::vector<std::string>({"body","head"}));
        assert(app.body.tracks["anim_bucket"].mRenderGroup==4);
    }
    assert(!ReanimatorCache().GetVariantHeadImage(ZOMBIE_BUNGEE));
    assert(logs==0);
    std::cout<<"Passed: nine approved variant heads use existing assets, alpha-trimmed cached sprites, native head widths, atlas/non-atlas pivots, normal Yeti under bucket, larger centered/mirrored Black Ice Threepeater, fade/burn/head-loss safety, no duplicate bucket draw and restored graphics/track state; Bungees have no replacement head.\n";
}
"""
with tempfile.TemporaryDirectory(prefix="variant-head-test-") as directory:
    executable = str(Path(directory) / "head-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness, text=True, check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
