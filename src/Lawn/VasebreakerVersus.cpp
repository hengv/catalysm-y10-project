#include "Challenge.h"
#include "CursorObject.h"
#include "GridItem.h"
#include "Plant.h"
#include "SeedPacket.h"
#include "Zombie.h"
#include "../LawnApp.h"
#include "../Resources.h"
#include "../PvzpLib/Attachment.h"
#include "../PvzpLib/PvzpCommon.h"
#include "../PvzpLib/PvzpFoley.h"
#include "../PvzpLib/PvzpStringFile.h"
#include "../PvzpLib/Reanimator.h"

#include <algorithm>
#include <array>
#include <format>

namespace
{
constexpr std::array VERSUS_ATTACKERS{
	SEED_PEASHOOTER, SEED_CHERRYBOMB, SEED_WALLNUT, SEED_POTATOMINE, SEED_SNOWPEA, SEED_CHOMPER,
	SEED_REPEATER, SEED_PUFFSHROOM, SEED_FUMESHROOM, SEED_SCAREDYSHROOM, SEED_ICESHROOM,
	SEED_DOOMSHROOM, SEED_SQUASH, SEED_THREEPEATER, SEED_TANGLEKELP, SEED_JALAPENO,
	SEED_SPIKEWEED, SEED_SEASHROOM, SEED_CACTUS, SEED_BLOVER, SEED_SPLITPEA,
	SEED_STARFRUIT, SEED_CABBAGEPULT, SEED_KERNELPULT, SEED_MELONPULT,
	SEED_GATLINGPEA, SEED_GLOOMSHROOM, SEED_CATTAIL, SEED_WINTERMELON,
	SEED_SPIKEROCK, SEED_COBCANNON, SEED_TWINSUNFLOWER
};
}

int Challenge::VersusPotsRemaining(int thePlayer) const
{
	int aCount = 0;
	for (GridItem* aPot : mBoard->mGridItems)
		if (!aPot->mDead && aPot->mGridItemType == GRIDITEM_SCARY_POT && aPot->mGridY / 3 == thePlayer)
			++aCount;
	return aCount;
}

void Challenge::VersusRollPlants()
{
	mBoard->RefreshSeedPacketFromCursor();
	auto aChoices = VERSUS_ATTACKERS;
	mBoard->mSeedBank->mNumPackets = 10;
	for (int i = 0; i < 10; ++i)
	{
		const int aPick = i + Rand(static_cast<int>(aChoices.size()) - i);
		std::swap(aChoices[i], aChoices[aPick]);
		auto& aPacket = mBoard->mSeedBank->mSeedPackets[i];
		aPacket.SetPacketType(aChoices[i]);
		aPacket.mActive = true;
		aPacket.mRefreshing = false;
		aPacket.mRefreshCounter = 0;
	}
	mBoard->mSeedBank->mY = 0;
}

void Challenge::VersusInit()
{
	mVersusPlayer = 0;
	mVersusPhase = VERSUS_PLANT;
	mVersusLives[0] = mVersusLives[1] = 3;
	mVersusWinner = -1;
	mBoard->mLevel = 1;
	mBoard->mSunMoney = 9990;
	for (int row = 0; row < MAX_GRID_SIZE_Y; ++row)
	{
		mBoard->mPlantRow[row] = PLANTROW_NORMAL;
		for (int col = 0; col < MAX_GRID_SIZE_X; ++col)
			mBoard->mGridSquareType[col][row] = GRIDSQUARE_GRASS;
		for (int col = 3; col < MAX_GRID_SIZE_X; ++col)
		{
			GridItem* aPot = mBoard->mGridItems.DataArrayAlloc();
			aPot->mGridItemType = GRIDITEM_SCARY_POT;
			aPot->mGridItemState = GRIDITEM_STATE_SCARY_POT_QUESTION;
			aPot->mGridX = col;
			aPot->mGridY = row;
			aPot->mRenderOrder = Board::MakeRenderOrder(RENDER_LAYER_PLANT, row, 0);
			aPot->mScaryPotType = SCARYPOT_ZOMBIE;
			aPot->mZombieType = static_cast<ZombieType>(Rand(NUM_ZOMBIE_TYPES));
			aPot->mSeedType = SEED_NONE;
		}
	}
	mScaryPotterPots = 36;
	VersusRollPlants();
}

bool Challenge::VersusCanPlant(int theCol, int theRow, SeedType theSeed)
{
	if (mVersusPhase != VERSUS_PLANT || theRow < 0 || theRow >= 6 ||
		theCol < 0 || theCol >= 9 || theRow / 3 != mVersusPlayer ||
		std::find(VERSUS_ATTACKERS.begin(), VERSUS_ATTACKERS.end(), theSeed) == VERSUS_ATTACKERS.end())
		return false;
	bool anOfferedSeed = false;
	for (int i = 0; i < mBoard->mSeedBank->mNumPackets; ++i)
		anOfferedSeed |= mBoard->mSeedBank->mSeedPackets[i].mPacketType == theSeed;
	if (!anOfferedSeed)
		return false;
	const int aWidth = theSeed == SEED_COBCANNON ? 2 : 1;
	if (theCol + aWidth > MAX_GRID_SIZE_X)
		return false;
	for (int col = theCol; col < theCol + aWidth; ++col)
	{
		if (mBoard->GetGridItemAt(GRIDITEM_SCARY_POT, col, theRow) ||
			mBoard->GetGraveStoneAt(col, theRow) || mBoard->GetCraterAt(col, theRow))
			return false;
		for (Plant* aPlant : mBoard->mPlants)
			if (!aPlant->mDead && aPlant->mRow == theRow &&
				(aPlant->mPlantCol == col ||
					(aPlant->mSeedType == SEED_COBCANNON && aPlant->mPlantCol + 1 == col)))
				return false;
	}
	return true;
}

bool Challenge::VersusCanSmash(const GridItem* thePot) const
{
	return thePot && !thePot->mDead && thePot->mGridItemType == GRIDITEM_SCARY_POT &&
		mVersusPhase == VERSUS_SMASH && thePot->mGridY / 3 == mVersusPlayer;
}

bool Challenge::VersusOpenPot(GridItem* thePot)
{
	if (!VersusCanSmash(thePot))
	{
		mApp->PlaySample(Sexy::SOUND_BUZZER);
		return false;
	}
	const ZombieType aType = thePot->mZombieType;
	const int aSlots = aType == ZOMBIE_BOBSLED ? 4 : 1;
	if (!mBoard->HasRoomForZombies(aSlots))
	{
		mBoard->DisplayAdvice("Too many zombies. Wait, then smash the vase again.",
			MESSAGE_STYLE_HINT_FAST, ADVICE_NONE);
		return false;
	}
	Zombie* aZombie = mBoard->AddZombieInRow(aType == ZOMBIE_BOSS ? ZOMBIE_NORMAL : aType,
		thePot->mGridY, 0, aType == ZOMBIE_BOSS ? std::optional<bool>(false) : std::nullopt);
	if (!aZombie)
	{
		mBoard->DisplayAdvice("Could not release the zombie. Try the vase again.",
			MESSAGE_STYLE_HINT_FAST, ADVICE_NONE);
		return false;
	}
	const float aX = static_cast<float>(mBoard->GridToPixelX(thePot->mGridX, thePot->mGridY));
	const float aShift = aX - aZombie->mPosX;
	const ZombieID aLeader = mBoard->ZombieGetID(aZombie);
	for (Zombie* aMember : mBoard->mZombies)
	{
		if (aMember == aZombie || (aType == ZOMBIE_BOBSLED && aMember->mRelatedZombieID == aLeader))
		{
			aMember->mPosX += aShift;
			aMember->mX = static_cast<int>(aMember->mPosX);
		}
	}
	if (aType == ZOMBIE_BUNGEE)
		aZombie->mTargetCol = thePot->mGridX;
	if (aType == ZOMBIE_BOSS)
	{
		aZombie->mCataclysmRole = CataclysmZombieRole::VASE_BOSS;
		aZombie->mBodyHealth = aZombie->mBodyMaxHealth = 6000;
		aZombie->mScaleZombie = 1.25f;
		aZombie->mVelX = 0.13f;
		Reanimation* aBody = mApp->ReanimationGet(aZombie->mBodyReanimID);
		aZombie->ReanimShowPrefix("anim_hair", RENDER_GROUP_HIDDEN);
		aZombie->ReanimShowPrefix("Zombie_head", RENDER_GROUP_HIDDEN);
		auto* aTrack = aBody->GetTrackInstanceByName("anim_head1");
		aTrack->mImageOverride = Sexy::IMAGE_BLANK;
		Reanimation* aHead = mApp->AddReanimation(0, 0, 0, REANIM_BOSS_DRIVER);
		aHead->PlayReanim("anim_idle", REANIM_LOOP, 0, 15.0f);
		aZombie->mSpecialHeadReanimID = mApp->ReanimationGetID(aHead);
		AttachEffect* anAttachment = AttachReanim(aTrack->mAttachmentID, aHead, 0, 0);
		PvzpScaleRotateTransformMatrix(anAttachment->mOffset, 50, -20, 0, -0.5f, 0.5f);
	}
	mVersusPhase = VERSUS_FIGHT;
	thePot->GridItemDie();
	mApp->PlaySample(Sexy::SOUND_BONK);
	mApp->PlayFoley(FOLEY_VASE_BREAKING);
	mApp->AddPvzpParticle(aX + 20, mBoard->GridToPixelY(thePot->mGridX, thePot->mGridY),
		RENDER_LAYER_GROUND, PARTICLE_VASE_SHATTER);
	return true;
}

void Challenge::VersusFinish(int theWinner)
{
	mVersusWinner = theWinner;
	mVersusPhase = VERSUS_FINISHED;
	mBoard->RefreshSeedPacketFromCursor();
	VersusClearEnemies();
	SpawnLevelAward(4, 2);
}

void Challenge::VersusClearEnemies()
{
	for (Zombie* aZombie : mBoard->mZombies)
		if (!aZombie->mDead && !aZombie->mMindControlled)
			aZombie->DieNoLoot();
	for (GridItem* aItem : mBoard->mGridItems)
		if (!aItem->mDead && aItem->mGridItemType == GRIDITEM_BUCKET_BOI)
			aItem->GridItemDie();
}

void Challenge::VersusEndTurn()
{
	if (mVersusPhase == VERSUS_FINISHED)
		return;
	if (mVersusLives[0] == 0 || mVersusLives[1] == 0)
	{
		VersusFinish(mVersusLives[0] == 0 ? 1 : 0);
		return;
	}
	if (VersusPotsRemaining(0) == 0 && VersusPotsRemaining(1) == 0)
	{
		VersusFinish(mVersusLives[0] == mVersusLives[1] ? -1 : (mVersusLives[0] > mVersusLives[1] ? 0 : 1));
		return;
	}
	mVersusPlayer = 1 - mVersusPlayer;
	if (VersusPotsRemaining(mVersusPlayer) == 0)
		mVersusPlayer = 1 - mVersusPlayer;
	mVersusPhase = VERSUS_PLANT;
	VersusRollPlants();
}

void Challenge::VersusBreach(Zombie* theZombie)
{
	if (mVersusPhase == VERSUS_FINISHED || !theZombie || theZombie->mMindControlled)
		return;
	const int aPlayer = std::clamp(theZombie->mRow / 3, 0, 1);
	mVersusLives[aPlayer] = std::max(0, mVersusLives[aPlayer] - 1);
	VersusClearEnemies();
	VersusEndTurn();
}

void Challenge::VersusUpdate()
{
	if (mBoard->mPaused || mBoard->mTimeStopCounter > 0 || mApp->mGameScene != SCENE_PLAYING ||
		mVersusPhase == VERSUS_FINISHED || mBoard->HasLevelAwardDropped())
		return;
	bool anEnemyAlive = false;
	for (GridItem* aItem : mBoard->mGridItems)
		if (!aItem->mDead && aItem->mGridItemType == GRIDITEM_BUCKET_BOI)
			anEnemyAlive = true;
	for (Zombie* aZombie : mBoard->mZombies)
	{
		if (aZombie->mDead || aZombie->IsDeadOrDying() || aZombie->mMindControlled)
			continue;
		anEnemyAlive = true;
		if (aZombie->mCataclysmRole != CataclysmZombieRole::VASE_BOSS || !aZombie->mHasHead ||
			aZombie->IsImmobilizied())
			continue;
		if (aZombie->mZombieAge > 0 && aZombie->mZombieAge % 200 == 0)
		{
			for (Plant* aPlant : mBoard->mPlants)
			{
				if (aPlant->mDead || !aPlant->IsOnBoard() || aPlant->mRow != aZombie->mRow)
					continue;
				aPlant->mPlantHealth -= 40;
				aPlant->mRecentlyEatenCountdown = 50;
				if (aPlant->mPlantHealth <= 0)
					aPlant->Die();
			}
		}
	}
	if (mVersusPhase == VERSUS_FIGHT && !anEnemyAlive)
		VersusEndTurn();
}

void Challenge::VersusDraw(Graphics* g)
{
	if (mApp->mGameScene != SCENE_PLAYING)
		return;
	g->SetColor(Color(255, 215, 80, 190));
	g->FillRect(0, mBoard->GridToPixelY(0, 3) - 3, BOARD_WIDTH, 3);
	g->SetColor(Color(20, 25, 30, 230));
	g->FillRect(0, 574, BOARD_WIDTH, 26);
	const std::string aScore = std::format("P1 TOP: {} lives / {} vases    |    P2 BOTTOM: {} lives / {} vases    |    INFINITE SUN",
		mVersusLives[0], VersusPotsRemaining(0), mVersusLives[1], VersusPotsRemaining(1));
	PvzpDrawString(g, aScore, 400, 584, Sexy::FONT_TINYBOLD, Color::White, DS_ALIGN_CENTER);
	std::string aStatus;
	if (mVersusPhase == VERSUS_FINISHED)
		aStatus = mVersusWinner < 0 ? "DRAW! Collect the trophy to finish." :
			std::format("PLAYER {} WINS! Collect the trophy to finish.", mVersusWinner + 1);
	else
		aStatus = std::format("PLAYER {}: {}", mVersusPlayer + 1,
			mVersusPhase == VERSUS_PLANT ? "Choose ONE plant and place it in your half." :
			mVersusPhase == VERSUS_SMASH ? "Smash ONE vase in your half." : "Battle! Next turn starts when all hostile zombies are gone.");
	PvzpDrawString(g, aStatus, 400, 597, Sexy::FONT_TINYBOLD, Color(255, 225, 100), DS_ALIGN_CENTER);
	for (Zombie* aZombie : mBoard->mZombies)
		if (!aZombie->mDead && aZombie->mCataclysmRole == CataclysmZombieRole::VASE_BOSS)
			PvzpDrawString(g, "ZOMBOSS", aZombie->mX + 60, aZombie->mY - 5,
				Sexy::FONT_TINYBOLD, Color(255, 100, 100), DS_ALIGN_CENTER);
}
