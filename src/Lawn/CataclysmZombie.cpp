#include "Zombie.h"
#include "Board.h"
#include "Cataclysm.h"
#include "GridItem.h"
#include "Plant.h"
#include "LawnApp.h"
#include "Resources.h"
#include "PvzpLib/PvzpParticle.h"
#include "graphics/Graphics.h"
#include "misc/ResourceManager.h"
#include "PvzpLib/Reanimator.h"
#include "System/ReanimationLawn.h"
#include "graphics/MemoryImage.h"

#include <algorithm>
#include <array>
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

void Zombie::DeliverCataclysmBungee()
{
    SquishAllInSquare(mTargetCol, mRow, ATTACKTYPE_CHEW, true);
    const bool aGrave = Cataclysm::ActiveVariant(*this) != nullptr;
    // Squashed plants can remain in the array until their disappearance animation ends.
    bool aRaised = false;
    if (aGrave && mTargetCol >= 0 && mTargetCol < MAX_GRID_SIZE_X &&
        mBoard->mGridItems.mSize < mBoard->mGridItems.mMaxSize &&
        mBoard->CanAddGraveStoneAt(mTargetCol, mRow))
    {
        mBoard->mEnableGraveStones = true;
        mBoard->AddAGraveStone(mTargetCol, mRow);
        aRaised = true;
    }
    for (int i = 0; i < (aGrave ? 2 : 1); ++i)
        mBoard->SpawnZombieFromGrave(mTargetCol, mRow, mFromWave, aRaised && i == 0);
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
    if (mBoard->AddZombieInRow(ZOMBIE_ZAMBONI, mRow, mFromWave, false))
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

    if (mZombieType != ZOMBIE_ZAMBONI)
        return;

    if (auto* aDriver = mBoard->AddZombieInRow(ZOMBIE_NORMAL, mRow, mFromWave, false))
    {
        mCataclysmReinforcementsReleased = true;
        aDriver->mCataclysmRole = CataclysmZombieRole::ZAMBONI_DRIVER;
        PlaceReinforcement(*aDriver, std::clamp(mPosX + 50.0f, 0.0f, 780.0f));
        if (auto* aBody = mApp->ReanimationTryToGet(aDriver->mBodyReanimID))
        {
            aBody->AssignRenderGroupToPrefix("anim_cone", RENDER_GROUP_NORMAL);
            aBody->AssignRenderGroupToPrefix("anim_hair", RENDER_GROUP_HIDDEN);
            aBody->SetImageOverride("anim_cone", Sexy::IMAGE_REANIM_ZOMBIE_DIGGER_HARDHAT);
        }
        aDriver->StartWalkAnim(0);
    }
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
        Zombie* aPassenger = nullptr;
        if (aType == ZOMBIE_BOBSLED && mBoard->HasRoomForZombies(1))
        {
            // A bobsledder in the passenger pool is one zombie on foot.
            aPassenger = mBoard->mZombies.DataArrayAlloc();
            aPassenger->ZombieInitialize(mRow, aType, false, nullptr, mFromWave);
            aPassenger->mZombiePhase = PHASE_ZOMBIE_NORMAL;
            aPassenger->mZombieRect = Rect(36, 0, 42, 115);
            aPassenger->mHelmType = HELMTYPE_NONE;
            aPassenger->mHelmHealth = aPassenger->mHelmMaxHealth = 0;
            aPassenger->mAltitude = 0;
            aPassenger->StartWalkAnim(0);
        }
        else
        {
            aPassenger = mBoard->AddZombieInRow(aType, mRow, mFromWave, false);
        }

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
    std::pair<bool, int> aBestPriority{false, 0};
    for (auto* aZombie : mBoard->mZombies)
    {
        if (aZombie == this || aZombie->mFromWave < 0 || aZombie->mMindControlled ||
            aZombie->IsDeadOrDying() || aZombie->HasCataclysmGrantedDoor() ||
            !aScreen.Intersects(aZombie->GetZombieRect()))
            continue;

        const int aHealth = aZombie->mBodyHealth + aZombie->mShieldHealth + aZombie->mHelmHealth + aZombie->mFlyingHealth;
        const auto aPriority = std::pair{aZombie->mZombieType == ZOMBIE_DANCER, aHealth};
        if (aHealth > 0 && aPriority > aBestPriority)
        {
            aBestPriority = aPriority;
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
        Cataclysm::HasZombieAbilities(mBoard) &&
        (mZombiePhase == PHASE_DOLPHIN_WALKING || mZombiePhase == PHASE_DOLPHIN_INTO_POOL ||
         mZombiePhase == PHASE_DOLPHIN_RIDING))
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
        if (mHasHead)
            aDrawOnTrack("anim_head1", IMAGE_ZOMBIEYETIHEAD, 0.68f, 0.0f, -2.0f);
        if (mShieldType == SHIELDTYPE_DOOR)
            aDrawOnTrack("anim_screendoor", IMAGE_PROJECTILE_STAR, 0.70f, 2.0f, -20.0f);
    }
    else if (mZombieType == ZOMBIE_NEWSPAPER && mHasHead)
    {
        auto aHelmet = mApp->mResourceManager->GetImage("IMAGE_ZOMBATAR_HATS_11");
        aDrawOnTrack("anim_head1", aHelmet, 0.52f, 3.0f, 14.0f);
    }
    else if (mZombieType == ZOMBIE_ZAMBONI && mHasHead)
    {
        auto* aCache = mApp->mReanimatorCache.get();
        auto& aHead = aCache->mPlantImages[SEED_THREEPEATER];
        if (!aHead)
            aHead = aCache->MakeCachedPlantFrame(SEED_THREEPEATER, VARIATION_NORMAL);
        aDrawOnTrack("Zombie_head", aHead.get(), 0.65f, 55.0f, -25.0f, true);
    }
}
