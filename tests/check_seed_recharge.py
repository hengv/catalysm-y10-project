import argparse
from pathlib import Path
import re
import subprocess
import tempfile


parser = argparse.ArgumentParser()
parser.add_argument("--compile-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
plant = (root / "src/Lawn/Plant.cpp").read_text()
packet = (root / "src/Lawn/SeedPacket.cpp").read_text()


def block(text, marker):
    start = text.index(marker)
    opening = text.index("{", start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    return text[start:end]


kelp = next(line for line in plant.splitlines() if ".mSeedType = SeedType::SEED_TANGLEKELP," in line)
base_refresh = int(re.search(r"\.mRefreshTime = (\d+)", kelp).group(1))
gatling = next(line for line in plant.splitlines() if ".mSeedType = SeedType::SEED_GATLINGPEA," in line)
gatling_refresh = int(re.search(r"\.mRefreshTime = (\d+)", gatling).group(1))
blover = next(line for line in plant.splitlines() if ".mSeedType = SeedType::SEED_BLOVER," in line)
blover_refresh = int(re.search(r"\.mRefreshTime = (\d+)", blover).group(1))
twin = next(line for line in plant.splitlines() if ".mSeedType = SeedType::SEED_TWINSUNFLOWER," in line)
twin_refresh = int(re.search(r"\.mRefreshTime = (\d+)", twin).group(1))
harness = r"""
#include "Lawn/Cataclysm.h"
#include <cassert>
#include <iostream>
struct Plant {
    static int GetBaseRefreshTime(SeedType seed, SeedType imitater) {
        const auto actualSeed = seed == SEED_IMITATER && imitater != SEED_NONE ? imitater : seed;
        if (actualSeed == SEED_BLOVER) return BLOVER_REFRESH;
        if (actualSeed == SEED_TWINSUNFLOWER) return TWIN_REFRESH;
        if (actualSeed == SEED_CHERRYBOMB) return 5000;
        return actualSeed == SEED_GATLINGPEA ? GATLING_REFRESH : BASE_REFRESH;
    }
    static int GetRefreshTime(SeedType, SeedType);
    static bool IsUpgrade(SeedType);
};
struct Challenge { int mSurvivalStage=0; };
struct Board { Challenge challenge; Challenge* mChallenge=&challenge; };
struct App {
    GameMode mGameMode=GAMEMODE_ADVENTURE;
    bool IsIZombieLevel() const { return false; }
    bool IsScaryPotterLevel() const { return false; }
    bool IsWhackAZombieLevel() const { return false; }
    bool IsSurvivalMode() const { return mGameMode==GAMEMODE_SURVIVAL_NORMAL_STAGE_1; }
};
struct SeedPacket {
    bool mActive = false, mRefreshing = true;
    int mRefreshTime = 3000, mRefreshCounter = 500, mTimesUsed = 1;
    SeedType mPacketType = SEED_TANGLEKELP, mImitaterType = SEED_NONE;
    App app; App* mApp=&app;
    Board board; Board* mBoard=&board;
    int GetBaseInitialRefreshTime() const;
    void SetPacketType(SeedType,SeedType);
    void UpdateRechargeAfterLoad();
};
""".replace("BASE_REFRESH", str(base_refresh)).replace("GATLING_REFRESH", str(gatling_refresh)).replace("BLOVER_REFRESH", str(blover_refresh)).replace("TWIN_REFRESH", str(twin_refresh))
harness += block(plant, "int Plant::GetRefreshTime(") + "\n"
harness += block(plant, "bool Plant::IsUpgrade(") + "\n"
harness += block(packet, "int SeedPacket::GetBaseInitialRefreshTime() const") + "\n"
harness += block(packet, "void SeedPacket::SetPacketType(") + "\n"
harness += block(packet, "void SeedPacket::UpdateRechargeAfterLoad()") + r"""
int main() {
    for (bool imitater : {false, true}) {
        for (auto type : {SEED_CHERRYBOMB,SEED_POTATOMINE}) {
            SeedPacket packet;
            packet.SetPacketType(imitater?SEED_IMITATER:type,imitater?type:SEED_NONE);
            const int initial=packet.mRefreshTime;
            assert(initial==(type==SEED_CHERRYBOMB?2100:2000));
            const int duration=type==SEED_CHERRYBOMB?5000:3000;
            assert(Plant::GetRefreshTime(packet.mPacketType,packet.mImitaterType)==duration);
            packet.mTimesUsed=0; packet.UpdateRechargeAfterLoad();
            assert(packet.mRefreshTime==initial);
            packet.mActive=false; packet.mRefreshing=true; packet.mTimesUsed=1;
            for(int oldDuration : {1500,2000,3000,4000}) {
                packet.mRefreshTime=type==SEED_CHERRYBOMB?4500:oldDuration; packet.mRefreshCounter=500;
                packet.UpdateRechargeAfterLoad();
                assert(packet.mRefreshTime==duration && packet.mRefreshCounter==500);
                packet.UpdateRechargeAfterLoad();
                assert(packet.mRefreshTime==duration && packet.mRefreshCounter==500);
            }
            packet.mRefreshTime=777; packet.UpdateRechargeAfterLoad(); assert(packet.mRefreshTime==777);
        }
        SeedPacket blover;
        blover.SetPacketType(imitater?SEED_IMITATER:SEED_BLOVER,imitater?SEED_BLOVER:SEED_NONE);
        assert(blover.mActive && !blover.mRefreshing && blover.mRefreshTime==0);
        assert(Plant::GetRefreshTime(blover.mPacketType,blover.mImitaterType)==2500);
        blover.mActive=false; blover.mRefreshing=true; blover.mTimesUsed=1;
        blover.mRefreshTime=750; blover.mRefreshCounter=500;
        blover.UpdateRechargeAfterLoad();
        assert(blover.mRefreshTime==2500 && blover.mRefreshCounter==500);
        assert(blover.mRefreshing && !blover.mActive);
        blover.UpdateRechargeAfterLoad();
        assert(blover.mRefreshTime==2500 && blover.mRefreshCounter==500);
        blover.mRefreshTime=777; blover.UpdateRechargeAfterLoad();
        assert(blover.mRefreshTime==777);
        blover.mActive=true; blover.mRefreshTime=750; blover.UpdateRechargeAfterLoad();
        assert(blover.mRefreshTime==750);
        for (auto mode : {GAMEMODE_ADVENTURE,GAMEMODE_CHALLENGE_WAR_AND_PEAS,GAMEMODE_SURVIVAL_NORMAL_STAGE_1}) {
            SeedPacket twin; twin.app.mGameMode=mode;
            twin.SetPacketType(imitater?SEED_IMITATER:SEED_TWINSUNFLOWER,imitater?SEED_TWINSUNFLOWER:SEED_NONE);
            assert(twin.mActive && !twin.mRefreshing && twin.mRefreshTime==0 && twin.mRefreshCounter==0);
            assert(Plant::GetRefreshTime(twin.mPacketType,twin.mImitaterType)==5000);
            for (int used : {0,1}) {
                twin.mActive=false; twin.mRefreshing=true; twin.mTimesUsed=used;
                twin.mRefreshTime=used?5000:3500; twin.mRefreshCounter=500;
                twin.UpdateRechargeAfterLoad();
                assert(twin.mActive==!used && twin.mRefreshing==static_cast<bool>(used));
                assert(twin.mRefreshTime==(used?5000:0) && twin.mRefreshCounter==(used?500:0));
                twin.UpdateRechargeAfterLoad();
                assert(twin.mRefreshTime==(used?5000:0) && twin.mRefreshCounter==(used?500:0));
            }
            SeedPacket plantern; plantern.app.mGameMode=mode;
            plantern.SetPacketType(imitater?SEED_IMITATER:SEED_PLANTERN,imitater?SEED_PLANTERN:SEED_NONE);
            assert(plantern.mActive && !plantern.mRefreshing && plantern.mRefreshTime==0);
            assert(plantern.mRefreshCounter==0);
            assert(Plant::GetRefreshTime(plantern.mPacketType,plantern.mImitaterType)==3000);
            plantern.mActive=false; plantern.mRefreshing=true; plantern.mTimesUsed=1;
            plantern.mRefreshTime=3000; plantern.mRefreshCounter=500;
            plantern.UpdateRechargeAfterLoad();
            assert(plantern.mRefreshTime==3000 && plantern.mRefreshCounter==500 && !plantern.mActive);
        }
        SeedPacket seed;
        if (imitater) {
            seed.mPacketType = SEED_IMITATER;
            seed.mImitaterType = SEED_TANGLEKELP;
        }
        for (int oldDuration : {3000, 1800, 1250}) {
            seed.mRefreshTime = oldDuration;
            seed.mRefreshCounter = 500;
            seed.UpdateRechargeAfterLoad();
            assert(seed.mRefreshTime == 2000);
            assert(seed.mRefreshCounter == 500);
            assert(seed.mRefreshing && !seed.mActive);
        }
        seed.mRefreshCounter = 2500;
        seed.mRefreshTime = 3000;
        seed.UpdateRechargeAfterLoad();
        assert(seed.mRefreshTime == 2000 && seed.mRefreshCounter > seed.mRefreshTime);
        seed.mRefreshTime = 2000;
        seed.UpdateRechargeAfterLoad();
        assert(seed.mRefreshTime == 2000);
        seed.mRefreshTime = 777;
        seed.UpdateRechargeAfterLoad();
        assert(seed.mRefreshTime == 777);
        seed.mRefreshTime = 3000; seed.mActive = true;
        seed.UpdateRechargeAfterLoad();
        assert(seed.mRefreshTime == 3000);
        assert(Plant::GetRefreshTime(seed.mPacketType, seed.mImitaterType) == 2000);

        SeedPacket sea;
        sea.mPacketType = imitater ? SEED_IMITATER : SEED_SEASHROOM;
        sea.mImitaterType = imitater ? SEED_SEASHROOM : SEED_NONE;
        assert(Plant::GetRefreshTime(sea.mPacketType, sea.mImitaterType) == 5000);
        for (int oldDuration : {3000,1800,1100}) {
            sea.mRefreshTime = oldDuration; sea.mRefreshCounter = 500;
            sea.UpdateRechargeAfterLoad();
            assert(sea.mRefreshTime == 5000 && sea.mRefreshCounter == 500);
        }

        SeedPacket gatling;
        gatling.mPacketType = imitater ? SEED_IMITATER : SEED_GATLINGPEA;
        gatling.mImitaterType = imitater ? SEED_GATLINGPEA : SEED_NONE;
        assert(Plant::GetRefreshTime(gatling.mPacketType, gatling.mImitaterType) == 4000);
        for (int oldDuration : {5000, 4000, 3000, 1000}) {
            gatling.mRefreshTime = oldDuration;
            gatling.mRefreshCounter = 500;
            gatling.UpdateRechargeAfterLoad();
            assert(gatling.mRefreshTime == 4000 && gatling.mRefreshCounter == 500);
            assert(gatling.mRefreshing && !gatling.mActive);
        }
        gatling.mRefreshTime = 1000;
        gatling.mRefreshCounter = 1500;
        gatling.UpdateRechargeAfterLoad();
        assert(gatling.mRefreshTime == 4000 && gatling.mRefreshCounter == 1500);
        gatling.mRefreshTime = 5000;
        gatling.mRefreshCounter = 4500;
        gatling.UpdateRechargeAfterLoad();
        assert(gatling.mRefreshTime == 4000 && gatling.mRefreshCounter == 4500);
        gatling.mRefreshCounter = 1500;
        gatling.mTimesUsed = 0;
        for (int initialDuration : {3500, 2100}) {
            gatling.mRefreshTime = initialDuration;
            gatling.UpdateRechargeAfterLoad();
            assert(gatling.mRefreshTime == 3500 && gatling.mRefreshCounter == 1500);
        }
        gatling.mRefreshTime = 1000;
        gatling.UpdateRechargeAfterLoad();
        assert(gatling.mRefreshTime == 1000);
        gatling.mTimesUsed = 1;
        gatling.mActive = true;
        gatling.UpdateRechargeAfterLoad();
        assert(gatling.mRefreshTime == 1000);
    }
    assert(Plant::GetRefreshTime(SEED_SNOWPEA, SEED_NONE) == 600);
    assert(Plant::GetRefreshTime(SEED_POTATOMINE, SEED_NONE) == 3000);
    std::cout << "Passed: Twin Sunflower starts ready, clears saved unused opening waits and retains its 50-second post-planting recharge; Plantern starts ready with unchanged post-planting recharge; Blover starts ready and recharges in 25 seconds, Kelp in 20 seconds, Sea-shroom in 50 seconds and Gatling in 40 seconds, including Imitater; old saved "
                 "cooldowns migrate without losing elapsed time or altering "
                 "initial waits, custom deadlines, or active packets.\n";
}
"""
with tempfile.TemporaryDirectory(prefix="seed-recharge-test-") as directory:
    executable = str(Path(directory) / "seed-recharge-test")
    subprocess.run(
        ["/usr/bin/c++", "-std=c++20", "-I", str(root / "src"), "-x", "c++", "-", "-o", executable],
        input=harness, text=True, check=True,
    )
    if not args.compile_only:
        subprocess.run([executable], check=True)
