#include "Zombie.h"
#include "Board.h"
#include "Cataclysm.h"
#include "Challenge.h"
#include "GridItem.h"
#include "Plant.h"
#include "LawnApp.h"
#include "Resources.h"
#include "PvzpLib/PvzpParticle.h"
#include "PvzpLib/PvzpDebug.h"
#include "graphics/Graphics.h"
#include "misc/ResourceManager.h"
#include "PvzpLib/Reanimator.h"
#include "PvzpLib/ReanimAtlas.h"
#include "System/ReanimationLawn.h"
#include "graphics/MemoryImage.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <utility>

namespace
{
void PlaceReinforcement(Zombie& theZombie, float theX)
{
    theZombie.mPosX = theX;
    theZombie.mPosY = theZombie.GetPosYBasedOnRow(theZombie.mRow);
    theZombie.mX = static_cast<int>(theZombie.mPosX);
    theZombie.mY = static_cast<int>(theZombie.mPosY);
}
}

bool Zombie::RaiseCataclysmGrave(int theCol)
{
    if (theCol < 0 || theCol >= MAX_GRID_SIZE_X ||
        mBoard->mGridItems.mSize >= mBoard->mGridItems.mMaxSize ||
        !mBoard->CanAddGraveStoneAt(theCol, mRow) ||
        mBoard->GetTopPlantAt(theCol, mRow, TOPPLANT_ANY))
        return false;
    mBoard->mEnableGraveStones = true;
    mBoard->AddAGraveStone(theCol, mRow);
    mApp->AddPvzpParticle(mBoard->GridToPixelX(theCol, mRow) + 40,
        mBoard->GridToPixelY(theCol, mRow) + 68, mRenderOrder - 1, PARTICLE_GRAVE_STONE_RISE);
    return true;
}

bool Zombie::HasCataclysmJackDeathBlast() const
{
    return mZombieType == ZOMBIE_JACK_IN_THE_BOX && mFromWave >= 0 && !mMindControlled &&
        mHasHead && !mDead && mCataclysmJackDeaths < 4 &&
        (mZombiePhase == PHASE_JACK_IN_THE_BOX_RUNNING || mZombiePhase == PHASE_JACK_IN_THE_BOX_POPPING) &&
        mZombieHeight != HEIGHT_GETTING_BUNGEE_DROPPED &&
        Cataclysm::HasZombieAbilities(mBoard) && !mBoard->HasLevelAwardDropped();
}

bool Zombie::TryCataclysmJackDeath(unsigned int theDamageFlags, bool theContact)
{
    if (mCataclysmJackExploding || mCataclysmJackDeathAnimation > 0)
        return true;
    if (!HasCataclysmJackDeathBlast())
        return false;
    if ((theDamageFlags & (1U << DAMAGE_INSTANT_USE_PLANT)) != 0 && Cataclysm::ActiveVariant(*this))
    {
        mCataclysmJackDeaths = 4;
        mCataclysmJackCountdown = 0;
        return false;
    }
    if (mCataclysmJackDeaths == 3)
    {
        mCataclysmJackDeaths = 4;
        mCataclysmJackCountdown = 0;
        StartCataclysmJackDeathAnimation(3);
        return true;
    }

    if (Cataclysm::ActiveVariant(*this))
    {
        if (++mCataclysmJackDeaths >= 3)
        {
            mBodyHealth = mBodyMaxHealth;
            StopEating();
            StopZombieSound();
            mZombiePhase = PHASE_JACK_IN_THE_BOX_RUNNING;
            mPhaseCounter = 1;
            mCataclysmJackCountdown = 500;
            PlayZombieReanim("anim_idle", REANIM_LOOP, 0, 10.0f);
            return true;
        }
    }
    else
    {
        // Keep the legacy save encoding for a pending ordinary death blast.
        mCataclysmJackDeaths = 1;
    }
    if (theContact)
    {
        StopEating();
        mBodyHealth = mBodyMaxHealth;
        ExplodeCataclysmJack(false);
        mZombiePhase = PHASE_JACK_IN_THE_BOX_RUNNING;
        mPhaseCounter = 1;
        StartWalkAnim(0);
    }
    else
        StartCataclysmJackDeathAnimation(1);
    return true;
}

void Zombie::StartCataclysmJackDeathAnimation(int theAnimation)
{
    StopEating();
    StopZombieSound();
    mBodyHealth = mBodyMaxHealth;
    mCataclysmJackDeathAnimation = theAnimation;
    mZombiePhase = PHASE_JACK_IN_THE_BOX_POPPING;
    mPhaseCounter = 0;
    PlayZombieReanim("anim_death", REANIM_PLAY_ONCE_AND_HOLD, 0, 26.0f);
}

void Zombie::ExplodeCataclysmJack(bool theFinalBlast)
{
    mCataclysmJackExploding = true;
    const int aPosX = mX + mWidth / 2;
    const int aPosY = mY + mHeight / 2;
    mApp->PlayFoley(FOLEY_EXPLOSION);
    if (theFinalBlast)
    {
        const int aCol = mBoard->PixelToGridXKeepOnBoard(mX + 60, mY);
        const int aLeft = mBoard->GridToPixelX(std::max(0, aCol - 2), mRow);
        const int aRight = mBoard->GridToPixelX(std::min(MAX_GRID_SIZE_X - 1, aCol + 2), mRow) + 80;
        PlantHazard aHazard(mBoard);
        for (Plant* aPlant : mBoard->mPlants)
        {
            if (!aPlant->mDead && std::abs(aPlant->mRow - mRow) <= 2 &&
                std::abs(aPlant->mPlantCol - aCol) <= 2 && !aHazard.Protect(aPlant))
            {
                ++mBoard->mPlantsEaten;
                aPlant->mPlantHealth = 0;
                aPlant->Die();
            }
        }
        for (Zombie* aZombie : mBoard->mZombies)
        {
            if (aZombie == this || aZombie->mDead || aZombie->IsDeadOrDying() ||
                std::abs(aZombie->mRow - mRow) > 2 || !aZombie->EffectedByDamage(255))
                continue;
            const Rect aRect = aZombie->GetZombieRect();
            const int aCenter = aRect.mX + aRect.mWidth / 2;
            if (aCenter >= aLeft && aCenter < aRight)
                aZombie->ApplyBurn();
        }
    }
    else
    {
        mBoard->KillAllZombiesInRadius(mRow, aPosX, aPosY, 115, 1, true, 255);
        mBoard->KillAllPlantsInRadius(aPosX, aPosY, Cataclysm::ActiveVariant(*this) ? 155 : 90);
    }
    mApp->AddPvzpParticle(aPosX, aPosY, Board::MakeRenderOrder(RENDER_LAYER_TOP, 0, 0), PARTICLE_JACKEXPLODE);
    mBoard->ShakeBoard(4, -6);
    if (mApp->IsScaryPotterLevel())
        mBoard->mChallenge->ScaryPotterJackExplode(aPosX, aPosY);
    mCataclysmJackExploding = false;
}

bool Zombie::UpdateCataclysmJackCountdown()
{
    if (mApp->mGameScene != SCENE_PLAYING || mBoard->HasLevelAwardDropped())
        return false;
    if (mCataclysmJackDeathAnimation > 0)
    {
        const auto* aBody = mApp->ReanimationGet(mBodyReanimID);
        if (aBody->mLoopCount == 0)
            return false;
        const int anAnimation = mCataclysmJackDeathAnimation;
        // Keep the guard active throughout the blast and its chain reactions.
        if (anAnimation != 3)
            ExplodeCataclysmJack(anAnimation == 2);
        mCataclysmJackDeathAnimation = 0;
        if (anAnimation == 1 && Cataclysm::ActiveVariant(*this))
        {
            mBodyHealth = mBodyMaxHealth;
            mZombiePhase = PHASE_JACK_IN_THE_BOX_RUNNING;
            mPhaseCounter = 1;
            StartWalkAnim(0);
            return false;
        }
        mCataclysmJackDeaths = 4;
        DieWithLoot();
        return true;
    }
    if (mCataclysmJackCountdown > 0 && mZombiePhase != PHASE_JACK_IN_THE_BOX_RUNNING)
    {
        mCataclysmJackCountdown = 0;
        mCataclysmJackDeaths = 4;
    }
    if (mCataclysmJackCountdown <= 0)
        return false;
    mJustGotShotCounter = 25;
    if (--mCataclysmJackCountdown > 0)
        return false;
    mCataclysmJackDeaths = 4;
    StartCataclysmJackDeathAnimation(2);
    return false;
}

void Zombie::DrawCataclysmJackLives(Graphics* g)
{
    if (!HasCataclysmJackDeathBlast() || !Cataclysm::ActiveVariant(*this))
        return;
    const int aLives = std::clamp(3 - mCataclysmJackDeaths, 0, 3);
    for (int i = 0; i < aLives; ++i)
    {
        const float anAngle = (mBoard->mMainCounter % 360) * (2.0f * PI / 360.0f) +
            i * (2.0f * PI / aLives);
        PvzpDrawImageCenterScaledF(g, IMAGE_REANIM_ZOMBIE_JACKBOX_BOX,
            mX + 55.0f + 60.0f * std::cos(anAngle),
            mY + 45.0f + 35.0f * std::sin(anAngle), 0.45f, 0.45f);
    }
}

void Zombie::UpdateCataclysmAbilities()
{
    if (mFromWave < 0 || !mHasHead || mMindControlled || IsDeadOrDying() ||
        !Cataclysm::HasZombieAbilities(mBoard) || mBoard->HasLevelAwardDropped())
        return;

    const int aCol = mBoard->PixelToGridX(static_cast<int>(mPosX) + 60, mY);
    if (aCol >= 0 && aCol < MAX_GRID_SIZE_X &&
        ((mZombieType == ZOMBIE_BALLOON && mZombiePhase == PHASE_BALLOON_FLYING && Cataclysm::ActiveVariant(*this)) ||
         (mZombieType == ZOMBIE_POGO && IsBouncingPogo() && mAltitude > 40.0f)))
        SquishAllInSquare(aCol, mRow, ATTACKTYPE_CHEW, true);

    if (mZombieType == ZOMBIE_LADDER && Cataclysm::ActiveVariant(*this) &&
        ++mCataclysmGraveCounter >= 200)
    {
        mCataclysmGraveCounter = 0;
        RaiseCataclysmGrave(aCol);
    }

    if (mZombieType == ZOMBIE_ZAMBONI && Cataclysm::ActiveVariant(*this) &&
        mZombieAge % 100 == 0 && !mFlatTires && !IsImmobilizied() &&
        mZombiePhase == PHASE_ZOMBIE_NORMAL)
    {
        std::array<int, 2> aRows;
        int aCount = 0;
        for (int aRow : {mRow - 1, mRow + 1})
        {
            if (mBoard->RowCanHaveZombieType(aRow, mZombieType))
                aRows[aCount++] = aRow;
        }
        if (aCount > 0)
        {
            SetRow(aRows[Rand(aCount)]);
            mPosY = GetPosYBasedOnRow(mRow);
            mY = static_cast<int>(mPosY);
        }
    }
}

bool Zombie::CrushSquareAndRaiseGrave(int theCol, int theRow, int theSpawnCooldown)
{
    PVZP_ASSERT(theCol >= 0 && theCol < MAX_GRID_SIZE_X && theRow >= 0 && theRow < MAX_GRID_SIZE_Y);
    if (PlantHazard(mBoard).Protect(theCol, theRow))
        return true;
    SquishAllInSquare(theCol, theRow, ATTACKTYPE_CHEW, true);
    for (GridItem* aItem : mBoard->mGridItems)
    {
        if (!aItem->mDead && aItem->mGridX == theCol && aItem->mGridY == theRow &&
            (aItem->mGridItemType == GRIDITEM_CRATER || aItem->mGridItemType == GRIDITEM_LADDER))
            aItem->GridItemDie();
    }
    if (!mBoard->GetGraveStoneAt(theCol, theRow))
    {
        if (!mBoard->mGridItems.DataArrayCanFit(1))
        {
            PvzpTraceWithoutSpamming("Unable to raise crush grave: grid item array is full");
            return false;
        }
        mBoard->AddAGraveStone(theCol, theRow)->mBungeeGraveSpawnCooldown = theSpawnCooldown;
    }
    mBoard->mEnableGraveStones = true;
    return true;
}

bool Zombie::DeliverCataclysmBungee()
{
    return CrushSquareAndRaiseGrave(mTargetCol, mRow, 1500);
}

void Zombie::LaunchCataclysmZombie(Zombie& theZombie, float theTargetX)
{
    theZombie.StopEating();
    theZombie.mZombiePhase = PHASE_ZOMBIE_NORMAL;
    theZombie.mCataclysmFlightStartX = theZombie.mPosX;
    theZombie.mCataclysmFlightEndX = std::max(0.0f, theTargetX);
    theZombie.mCataclysmFlightTime = 0.0f;
    theZombie.mCataclysmFlightDuration = std::max(1,
        static_cast<int>(std::abs(theZombie.mPosX - theTargetX) / 3.0f));
    theZombie.mAltitude = 88.0f;
    theZombie.mZombieHeight = HEIGHT_ZOMBIE_NORMAL;
    PlaceReinforcement(theZombie, theZombie.mPosX);
    theZombie.StartWalkAnim(0);
}

bool Zombie::UpdateCataclysmFlight()
{
    if (mCataclysmFlightDuration <= 0 || IsDeadOrDying())
        return false;
    if (IsImmobilizied())
        return true;
    mCataclysmFlightTime += IsMovingAtChilledSpeed() ? CHILLED_SPEED_FACTOR : 1.0f;
    const float aProgress = std::min(1.0f, mCataclysmFlightTime / mCataclysmFlightDuration);
    PlaceReinforcement(*this, mCataclysmFlightStartX +
        (mCataclysmFlightEndX - mCataclysmFlightStartX) * aProgress);
    mAltitude = 88.0f * (1.0f - aProgress) + 400.0f * aProgress * (1.0f - aProgress);
    if (aProgress >= 1.0f)
    {
        mCataclysmFlightDuration = 0;
        mAltitude = 0.0f;
        StartWalkAnim(0);
    }
    return true;
}

void Zombie::ThrowCataclysmGargantuar(bool theVariant)
{
    auto* aGarg = mBoard->AddZombieInRow(ZOMBIE_GARGANTUAR, mRow, mFromWave, theVariant);
    if (!aGarg)
        return;
    const float aDistance = std::max(40.0f, mPosX - 360.0f - (mBoard->StageHasRoof() ? 180.0f : 0.0f));
    aGarg->mPosX = std::max(0.0f, mPosX - 133.0f);
    LaunchCataclysmZombie(*aGarg, std::max(0.0f, aGarg->mPosX - aDistance));
    mApp->PlayFoley(FOLEY_SWING);
}

bool Zombie::IsCataclysmRetreating() const
{
    return !mMindControlled && mCataclysmRole == CataclysmZombieRole::ZAMBONI_DRIVER;
}

void Zombie::FinishCataclysmRetreat()
{
    // Older saves can still contain retreating Zomboni drivers.
    DieNoLoot();
}

void Zombie::TrySummonSquireKnights()
{
    if (mCataclysmReinforcementsReleased || !mHasHead || mBodyHealth <= 0 || IsDeadOrDying() ||
        mShieldHealth != 0 || mMindControlled || mFromWave < 0 ||
        !Cataclysm::ActiveVariant(*this) || mBoard->HasLevelAwardDropped())
        return;

    const std::array<int, 3> aRows{mRow, mRow - 1, mRow + 1};
    const auto aCanSpawnKnight = [&](int theRow)
    {
        return mBoard->RowCanHaveZombieType(theRow, ZOMBIE_DOOR);
    };
    const size_t aCount = std::ranges::count_if(aRows, aCanSpawnKnight);
    if (!mBoard->HasRoomForZombies(static_cast<unsigned int>(aCount)))
        return;

    const float aCenterOffset = mZombieRect.mX + mZombieRect.mWidth * 0.5f;
    const float aKnightX = std::clamp(mPosX, LAWN_XMIN - aCenterOffset,
        WIDE_BOARD_WIDTH - LAWN_XMIN - 1.0f - aCenterOffset);
    mCataclysmReinforcementsReleased = true;
    for (const int aRow : aRows)
    {
        if (!aCanSpawnKnight(aRow))
            continue;
        auto* aKnight = mBoard->AddZombieInRow(ZOMBIE_DOOR, aRow, mFromWave, false);
        if (!aKnight)
            continue;
        aKnight->mCataclysmRole = CataclysmZombieRole::KNIGHT;
        PlaceReinforcement(*aKnight, aKnightX);
    }
}

void Zombie::ReleaseCataclysmReinforcements(bool theAllowBucketSplit)
{
    if (mCataclysmReinforcementsReleased || mDead || mMindControlled || mFromWave < 0 ||
        mBoard->HasLevelAwardDropped() ||
        (!Cataclysm::HasZombieAbilities(mBoard) && !Cataclysm::ActiveVariant(*this)))
        return;

    if (mCataclysmBucketDepth >= 0 && mCataclysmBucketDepth < 3)
    {
        if (!theAllowBucketSplit)
            return;
        if (mBoard->mGridItems.mSize >= mBoard->mGridItems.mMaxSize)
            return;
        mCataclysmReinforcementsReleased = true;
        auto* aBucket = mBoard->mGridItems.DataArrayAlloc();
        aBucket->mGridItemType = GRIDITEM_BUCKET_BOI;
        aBucket->mGridItemCounter = 60;
        aBucket->mGridY = mRow;
        aBucket->mGridX = mBoard->PixelToGridXKeepOnBoard(static_cast<int>(mPosX) + 55, mY);
        aBucket->mPosX = std::clamp(mPosX, 0.0f, 720.0f);
        aBucket->mPosY = mBoard->GridToPixelY(aBucket->mGridX, mRow) + 45.0f;
        aBucket->mRenderOrder = Board::MakeRenderOrder(RENDER_LAYER_GRAVE_STONE, mRow, 9);
        // Store the split's depth and health in the grid item's existing save fields.
        aBucket->mTransparentCounter = mCataclysmBucketDepth + 1;
        aBucket->mSunCount = (mBodyMaxHealth + mHelmMaxHealth + mShieldMaxHealth) * 3 / 5;
        return;
    }

    if (mZombieType == ZOMBIE_BOBSLED && GetBobsledPosition() == 0 && Cataclysm::ActiveVariant(*this))
    {
        SpawnElitePassengers();
        return;
    }

}

Zombie* Zombie::SpawnRosterPassenger(ZombieType theType, int theRow, int theCol)
{
    Zombie* aPassenger = nullptr;
    if (theType == ZOMBIE_BOBSLED && mBoard->HasRoomForZombies(1))
    {
        // A passenger is one bobsledder on foot, not another four-zombie team.
        aPassenger = mBoard->mZombies.DataArrayAlloc();
        aPassenger->ZombieInitialize(theRow, theType, false, nullptr, mFromWave);
        aPassenger->mZombiePhase = PHASE_ZOMBIE_NORMAL;
        aPassenger->mZombieRect = Rect(36, 0, 42, 115);
        aPassenger->mHelmType = HELMTYPE_NONE;
        aPassenger->mHelmHealth = aPassenger->mHelmMaxHealth = 0;
        aPassenger->mAltitude = 0;
        aPassenger->StartWalkAnim(0);
    }
    else
    {
        aPassenger = mBoard->AddZombieInRow(theType, theRow, mFromWave, false, theCol);
    }
    return aPassenger;
}

bool Zombie::UpdateZamboniDeployment(bool theCheckCrush)
{
    if (mZombieType != ZOMBIE_ZAMBONI || mDead || IsDeadOrDying() || IsImmobilizied() || mMindControlled ||
        mFromWave < 0 || mCataclysmReinforcementsReleased || !Cataclysm::HasZombieAbilities(mBoard) ||
        mBoard->HasLevelAwardDropped() || !mBoard->RowCanHaveZombies(mRow))
        return false;

    constexpr int aDropCol = 2;
    if (mPosX + 60.0f > mBoard->GridToPixelX(aDropCol, mRow) + 40.0f)
        return false;
    if (theCheckCrush)
    {
        CheckForZombieStep();
        if (mDead || IsDeadOrDying())
            return true;
    }
    if (!mBoard->HasRoomForZombies(4))
    {
        PvzpTraceWithoutSpamming("Zomboni cargo is waiting for four free zombie slots.");
        return true;
    }

    const std::array<std::pair<int, int>, 4> aTiles{{
        {aDropCol, mRow - 1}, {aDropCol, mRow + 1},
        {aDropCol - 1, mRow}, {aDropCol + 1, mRow}}};
    std::array<bool, 4> aValidTiles{};
    for (int i = 0; i < 4; ++i)
        aValidTiles[i] = mBoard->RowCanHaveZombieType(aTiles[i].second, ZOMBIE_DOOR);
    if (std::none_of(aValidTiles.begin(), aValidTiles.end(), [](bool aValid) { return aValid; }))
    {
        PvzpLogLn("Zomboni cargo has no compatible adjacent tiles; deploying Screen Doors in active lanes.");
        for (int i = 0; i < 4; ++i)
            aValidTiles[i] = mBoard->RowCanHaveZombies(aTiles[i].second);
    }

    std::array<Zombie*, 4> aPassengers{};
    for (int i = 0; i < 4; ++i)
    {
        int aTile = i;
        if (!aValidTiles[aTile])
        {
            int aDistance = MAX_GRID_SIZE_X + MAX_GRID_SIZE_Y;
            for (int j = 0; j < 4; ++j)
            {
                const int aCandidateDistance = std::abs(aTiles[j].first - aTiles[i].first) +
                    std::abs(aTiles[j].second - aTiles[i].second);
                if (aValidTiles[j] && aCandidateDistance < aDistance)
                {
                    aTile = j;
                    aDistance = aCandidateDistance;
                }
            }
        }
        const auto [aCol, aRow] = aTiles[aTile];
        Zombie* aPassenger = SpawnRosterPassenger(ZOMBIE_DOOR, aRow, aCol);
        aPassengers[i] = aPassenger;
        if (!aPassenger || aPassenger->mDead)
        {
            PvzpLogLn("Zomboni cargo allocation failed; rolling back and retrying the complete group.");
            for (Zombie* aSpawned : aPassengers)
                if (aSpawned && !aSpawned->mDead)
                    aSpawned->DieNoLoot();
            return true;
        }
        const float aX = mBoard->GridToPixelX(aCol, aRow);
        PlaceReinforcement(*aPassenger,
            aX + 40.0f - aPassenger->mZombieRect.mX - aPassenger->mZombieRect.mWidth * 0.5f);
        aPassenger->CheckForPool();
    }
    mCataclysmReinforcementsReleased = true;
    ZamboniDeath(0U);
    return true;
}

void Zombie::SpawnElitePassengers()
{
    if (mCataclysmReinforcementsReleased)
        return;
    mCataclysmReinforcementsReleased = true;

    std::array<ZombieType, NUM_ZOMBIE_TYPES> aRoster;
    int aCount = 0;
    for (int aIndex = ZOMBIE_NORMAL; aIndex < NUM_ZOMBIE_TYPES; ++aIndex)
    {
        if (mBoard->mZombieAllowed[aIndex] && aIndex != ZOMBIE_ZAMBONI)
            aRoster[aCount++] = static_cast<ZombieType>(aIndex);
    }

    for (int i = 0; i < 4; ++i)
    {
        auto aType = aCount > 0 ? aRoster[Rand(aCount)] : ZOMBIE_NORMAL;
        Zombie* aPassenger = SpawnRosterPassenger(aType, mRow);

        if (aPassenger && !aPassenger->mDead)
            PlaceReinforcement(*aPassenger, mPosX + i * 23.0f);
    }
}

void Zombie::TryGrantCataclysmDoor()
{
    if (mZombieType != ZOMBIE_DOOR || mFromWave < 0 || !mHasHead || mMindControlled ||
        IsDeadOrDying() || !Cataclysm::ActiveVariant(*this) || mBoard->HasLevelAwardDropped())
        return;

    if (mCataclysmDoorGrantCounter > 0 && --mCataclysmDoorGrantCounter > 0)
        return;

    const Rect aScreen(0, 0, BOARD_WIDTH, BOARD_HEIGHT);
    if (!aScreen.Intersects(GetZombieRect()))
        return;

    Zombie* aRecipient = nullptr;
    int aBestHealth = 0;
    for (auto* aZombie : mBoard->mZombies)
    {
        if (aZombie == this || aZombie->mFromWave < 0 || aZombie->mMindControlled ||
            aZombie->IsDeadOrDying() || aZombie->HasCataclysmGrantedDoor() ||
            !aScreen.Intersects(aZombie->GetZombieRect()))
            continue;

        const int aHealth = aZombie->mBodyHealth + aZombie->mShieldHealth + aZombie->mHelmHealth + aZombie->mFlyingHealth;
        if (aHealth > aBestHealth)
        {
            aBestHealth = aHealth;
            aRecipient = aZombie;
        }
    }
    if (!aRecipient)
        return;

    aRecipient->mCataclysmGrantedDoorHealth = Cataclysm::GRANTED_DOOR_HEALTH;
    aRecipient->mCataclysmDoorProtectorID = mBoard->ZombieGetID(this);
    mCataclysmDoorGrantCounter = Cataclysm::PROTECTOR_GRANT_INTERVAL;
    float aX, aY;
    aRecipient->GetGrantedDoorCenter(aX, aY);
    mApp->AddPvzpParticle(aX, aY, aRecipient->mRenderOrder + 1, PARTICLE_STAR_SPLAT);
}

Zombie* Zombie::GetLivingCataclysmDoorProtector()
{
    if (!mBoard || mCataclysmDoorProtectorID == ZombieID::ZOMBIEID_NULL)
        return nullptr;

    auto* aProtector = mBoard->ZombieTryToGet(mCataclysmDoorProtectorID);
    return aProtector && aProtector->mZombieType == ZOMBIE_DOOR && !aProtector->IsDeadOrDying() ? aProtector : nullptr;
}

bool Zombie::HasCataclysmDoorProtection()
{
    auto* aProtector = GetLivingCataclysmDoorProtector();
    return aProtector && Rect(0, 0, BOARD_WIDTH, BOARD_HEIGHT).Intersects(aProtector->GetZombieRect());
}

bool Zombie::HasCataclysmGrantedDoor()
{
    return mCataclysmGrantedDoorHealth > 0 && HasCataclysmDoorProtection();
}

int Zombie::CataclysmDamageReductionPercent()
{
    if (mZombieType == ZOMBIE_DOLPHIN_RIDER && mFromWave >= 0 &&
        Cataclysm::HasZombieAbilities(mBoard) && !mInPool && !mCataclysmDolphinEnteredPool &&
        (mZombiePhase == PHASE_DOLPHIN_WALKING || mZombiePhase == PHASE_DOLPHIN_INTO_POOL))
        return 100;

    if (mZombieType == ZOMBIE_DOOR && Cataclysm::ActiveVariant(*this))
        return 60;

    return HasCataclysmDoorProtection() ? 60 : 0;
}

int Zombie::GetGrantedDoorDamageIndex() const
{
    if (mCataclysmGrantedDoorHealth < Cataclysm::GRANTED_DOOR_HEALTH / 3)
        return 2;
    return mCataclysmGrantedDoorHealth < Cataclysm::GRANTED_DOOR_HEALTH * 2 / 3 ? 1 : 0;
}

void Zombie::GetGrantedDoorCenter(float& thePosX, float& thePosY)
{
    const Rect aRect = GetZombieRect();
    const float aFront = IsWalkingBackwards() ? 0.65f : 0.35f;
    thePosX = aRect.mX + aRect.mWidth * aFront;
    thePosY = aRect.mY + mZombieRect.mHeight * 0.55f;
}

void Zombie::GetScreenDoorPosition(float& thePosX, float& thePosY)
{
    if (mZombieType == ZOMBIE_DANCER)
    {
        GetGrantedDoorCenter(thePosX, thePosY);
        thePosX += IsWalkingBackwards() ? -10.0f : 10.0f;
    }
    else
    {
        GetTrackPosition("anim_screendoor", thePosX, thePosY);
    }
}

void Zombie::DrawScreenDoorSprite(Graphics* g, int theAlpha, bool theGifted)
{
    const int aDamageIndex = theGifted ? GetGrantedDoorDamageIndex() : GetShieldDamageIndex();
    Image* aDoor = aDamageIndex == 2 ? IMAGE_REANIM_ZOMBIE_SCREENDOOR3 :
        aDamageIndex == 1 ? IMAGE_REANIM_ZOMBIE_SCREENDOOR2 : IMAGE_REANIM_ZOMBIE_SCREENDOOR1;
    if (!aDoor)
        return;

    float aX, aY;
    if (theGifted)
        GetGrantedDoorCenter(aX, aY);
    else
        GetScreenDoorPosition(aX, aY);
    const float aScale = std::clamp(mZombieRect.mHeight / 160.0f, 0.50f, 1.25f) * mScaleZombie;
    Graphics aDoorGraphics(*g);
    aDoorGraphics.SetColorizeImages(true);
    aDoorGraphics.SetColor(theGifted ? Color(122, 229, 255, theAlpha) : Color(255, 255, 255, theAlpha));
    PvzpDrawImageScaledF(&aDoorGraphics, aDoor, aX - mX - aDoor->GetWidth() * aScale * 0.5f,
        aY - mY - aDoor->GetHeight() * aScale * 0.5f, aScale, aScale);
}

void Zombie::DrawCataclysmVariantAccessory(Graphics* g, Reanimation& theBody, int theAlpha)
{
    if (!Cataclysm::ActiveVariant(*this))
        return;

    const auto aDrawOnTrack = [&](const char* theTrack, Image* theImage, float theScale, float theX, float theY, bool theMirror = false)
    {
        if (!theImage || !theBody.TrackExists(theTrack) || !theBody.IsTrackShowing(theTrack))
            return;

        SexyTransform2D aTrackMatrix;
        theBody.GetTrackMatrix(theBody.FindTrackIndex(theTrack), aTrackMatrix);
        SexyTransform2D anOffset;
        anOffset.Scale(theMirror ? -theScale : theScale, theScale);
        anOffset.Translate(theX, theY);
        SexyTransform2D aMatrix;
        SexyMatrix3Multiply(aMatrix, aTrackMatrix, anOffset);
        Graphics aGraphics(*g);
        aGraphics.SetColorizeImages(true);
        aGraphics.SetColor(mZombiePhase == PHASE_ZOMBIE_BURNED ? Color(0, 0, 0, theAlpha) : Color(255, 255, 255, theAlpha));
        aGraphics.DrawImageMatrix(theImage, aMatrix);
    };
    if (mZombieType == ZOMBIE_DOOR)
    {
        if (mShieldType == SHIELDTYPE_DOOR)
            aDrawOnTrack("anim_screendoor", IMAGE_PROJECTILE_STAR, 0.70f, 2.0f, -20.0f);
    }
    else if (mZombieType == ZOMBIE_NEWSPAPER && mHasHead)
    {
        auto aHelmet = mApp->mResourceManager->GetImage("IMAGE_ZOMBATAR_HATS_11");
        aDrawOnTrack("anim_head1", aHelmet, 0.52f, 3.0f, 14.0f);
    }
}

bool Zombie::DrawCataclysmVariantHead(Graphics* g, Reanimation& theBody, int theRenderGroup)
{
    if (theRenderGroup != RENDER_GROUP_NORMAL || !mHasHead || !Cataclysm::ActiveVariant(*this))
        return false;
    auto* aHead = mApp->mReanimatorCache->GetVariantHeadImage(mZombieType);
    if (!aHead)
        return false;
    const char* aHeadTrack = mZombieType == ZOMBIE_ZAMBONI ? "Zombie_head" : "anim_head1";
    if (!theBody.TrackExists(aHeadTrack) || !theBody.IsTrackShowing(aHeadTrack))
        return false;

    const int aHeadIndex = theBody.FindTrackIndex(aHeadTrack);
    ReanimatorTransform aTransform;
    theBody.GetCurrentTransform(aHeadIndex, &aTransform);
    float aWidth = 0.0f;
    if (theBody.mDefinition->mReanimAtlas && aTransform.mImage)
    {
        if (auto* anAtlas = theBody.mDefinition->mReanimAtlas->GetEncodedReanimAtlas(aTransform.mImage))
            aWidth = static_cast<float>(anAtlas->mWidth);
    }
    else if (aTransform.mImage)
        aWidth = static_cast<float>(aTransform.mImage->GetCelWidth());
    if (aWidth <= 0.0f)
    {
        PvzpTraceWithoutSpamming("Missing original head dimensions for variant");
        return false;
    }

    SexyTransform2D aTrackMatrix;
    theBody.GetTrackMatrix(aHeadIndex, aTrackMatrix);
    std::vector<std::pair<ReanimatorTrackInstance*, int>> aHidden;
    for (const char* aTrack : {aHeadTrack, "anim_head2", "anim_hair", "Zombie_gargantua_jaw",
        "Zombie_jaw", "Zombie_zambonidriver_mullet2", "Zombie_zambonidriver_beanie"})
    {
        if (!theBody.TrackExists(aTrack))
            continue;
        auto* anInstance = theBody.GetTrackInstanceByName(aTrack);
        aHidden.emplace_back(anInstance, anInstance->mRenderGroup);
        anInstance->mRenderGroup = RENDER_GROUP_HIDDEN;
    }
    ReanimatorTrackInstance* aBucket = nullptr;
    int aBucketGroup = RENDER_GROUP_HIDDEN;
    if (mZombieType == ZOMBIE_DOOR && theBody.TrackExists("anim_bucket"))
    {
        auto* anInstance = theBody.GetTrackInstanceByName("anim_bucket");
        if (anInstance->mRenderGroup == RENDER_GROUP_NORMAL)
        {
            aBucket = anInstance;
            aBucketGroup = aBucket->mRenderGroup;
            aBucket->mRenderGroup = RENDER_GROUP_HIDDEN;
        }
    }
    theBody.DrawRenderGroup(g, theRenderGroup);
    const float aScale = aWidth * (mZombieType == ZOMBIE_ZAMBONI ? 1.5f : 1.0f) / aHead->GetWidth();
    SexyTransform2D anOffset;
    anOffset.Scale(mZombieType == ZOMBIE_ZAMBONI ? -aScale : aScale, aScale);
    SexyTransform2D aMatrix;
    SexyMatrix3Multiply(aMatrix, aTrackMatrix, anOffset);
    Graphics aGraphics(*g);
    aGraphics.SetColorizeImages(true);
    const int anAlpha = theBody.mColorOverride.mAlpha;
    aGraphics.SetColor(mZombiePhase == PHASE_ZOMBIE_BURNED ? Color(0, 0, 0, anAlpha) : Color(255, 255, 255, anAlpha));
    aGraphics.DrawImageMatrix(aHead, aMatrix);
    if (aBucket)
    {
        constexpr int aBucketDrawGroup = 9;
        aBucket->mRenderGroup = aBucketGroup == RENDER_GROUP_HIDDEN ? RENDER_GROUP_HIDDEN : aBucketDrawGroup;
        theBody.DrawRenderGroup(g, aBucketDrawGroup);
        aBucket->mRenderGroup = aBucketGroup;
    }
    for (auto [aTrack, aGroup] : aHidden)
        aTrack->mRenderGroup = aGroup;
    return true;
}
