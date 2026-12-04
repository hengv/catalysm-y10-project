/*
 * Copyright (C) 2026 Zhou Qiankang <wszqkzqk@qq.com>
 *
 * SPDX-License-Identifier: LGPL-3.0-or-later
 *
 * This file is part of PvZ-Portable.
 *
 * PvZ-Portable is free software: you can redistribute it and/or modify
 * it under the terms of the GNU Lesser General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * PvZ-Portable is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
 * GNU Lesser General Public License for more details.
 *
 * You should have received a copy of the GNU Lesser General Public License
 * along with PvZ-Portable. If not, see <https://www.gnu.org/licenses/>.
 */

#ifndef __DATAARRAY_H__
#define __DATAARRAY_H__

#include <algorithm>
#include <iterator>
#include <vector>
#include <memory>
#include <new>
#include "PvzpDebug.h"
#include "PvzpCommon.h"

enum
{
	DATA_ARRAY_INDEX_MASK = 65535,
	DATA_ARRAY_KEY_MASK = -65536,
	DATA_ARRAY_KEY_SHIFT = 16,
	DATA_ARRAY_MAX_SIZE = 65536,
	DATA_ARRAY_KEY_FIRST = 1
};

template <typename T> class DataArray
{
	// Value-initialization zeroes T's members only while this constructor stays implicit.
	struct DataArrayItem : T
	{
		unsigned int mIndex;
	};

	// Each block owns its slots, so growing the pool never moves existing objects.
	std::vector<std::unique_ptr<DataArrayItem[]>> mItemBlocks;
	std::vector<unsigned int> mItemIds;
	unsigned int mInitialSize = 0U;
	bool mCanGrow = false;

	DataArrayItem& GetSlot(unsigned int theIndex) const
	{
		return mItemBlocks[theIndex / mInitialSize][theIndex % mInitialSize];
	}

	void Resize(unsigned int theCapacity)
	{
		while (mItemBlocks.size() * mInitialSize < theCapacity)
			mItemBlocks.push_back(std::make_unique<DataArrayItem[]>(mInitialSize));

		mItemIds.resize(theCapacity);
		for (unsigned int i = mMaxSize; i < theCapacity; ++i)
			GetSlot(i).mIndex = i;
		mMaxSize = theCapacity;
	}

public:
	unsigned int			mMaxUsedCount = 0U;
	unsigned int			mMaxSize = 0U;
	unsigned int			mFreeListHead = 0U;
	unsigned int			mSize = 0U;
	unsigned int			mNextKey = 1U;
	const char*				mName = nullptr;

public:
	DataArray() = default;

	~DataArray()
	{
		DataArrayDispose();
	}

	void DataArrayInitialize(unsigned int theMaxSize, const char* theName, bool theCanGrow = false)
	{
		PVZP_ASSERT(mItemBlocks.empty() && theMaxSize > 0 && theMaxSize <= DATA_ARRAY_MAX_SIZE);
		mInitialSize = theMaxSize;
		Resize(theMaxSize);
		mCanGrow = theCanGrow;
		mNextKey = 1001U;
		mName = theName;
	}

	bool DataArrayCanFit(unsigned int theCount) const
	{
		const unsigned int aLimit = mCanGrow ? DATA_ARRAY_MAX_SIZE : mMaxSize;
		return theCount <= aLimit - mSize;
	}

	bool DataArrayReserve(unsigned int theCapacity)
	{
		if (theCapacity <= mMaxSize)
			return true;
		if (!mCanGrow || theCapacity > DATA_ARRAY_MAX_SIZE)
			return false;

		Resize(std::max(theCapacity, std::min(mMaxSize * 2U, static_cast<unsigned int>(DATA_ARRAY_MAX_SIZE))));
		return true;
	}

	bool DataArrayAcceptSavedCapacity(unsigned int theCapacity)
	{
		return mCanGrow ? theCapacity >= mInitialSize && DataArrayReserve(theCapacity) : theCapacity == mMaxSize;
	}

	void DataArrayDispose()
	{
		DataArrayFreeAll();  // no-ops when uninitialized
		mItemBlocks.clear();
		mItemIds.clear();
		mInitialSize = 0U;
		mCanGrow = false;
		mMaxUsedCount = 0U;
		mMaxSize = 0U;
		mFreeListHead = 0U;
		mSize = 0U;
		mName = nullptr;
	}

	void DataArrayFree(T* theItem)
	{
		unsigned int anIndex = DataArrayGetIndex(theItem);
		PVZP_ASSERT(DataArrayGet(mItemIds[anIndex]) == theItem, "Failed: DataArrayFree({:p}) in {}", (void*)theItem, mName);
		DataArrayResetItemAt(anIndex);
		mItemIds[anIndex] = mFreeListHead;
		mFreeListHead = anIndex;
		mSize--;
	}

	void DataArrayFreeAll()
	{
		for (T* aItem : *this)
			DataArrayFree(aItem);

		mFreeListHead = 0U;
		mMaxUsedCount = 0U;
	}

	unsigned int DataArrayGetIndex(const T* theItem) const
	{
		return static_cast<const DataArrayItem*>(theItem)->mIndex;
	}

	inline unsigned int DataArrayGetID(T* theItem)
	{
		unsigned int anIndex = DataArrayGetIndex(theItem);
		unsigned int anId = mItemIds[anIndex];
		PVZP_ASSERT(DataArrayGet(anId) == theItem, "Failed: DataArrayGetID({:p}) for {}", (void*)theItem, mName);
		return anId;
	}

	// Index-ascending, live-slots-only iteration; end re-checked against the live mMaxUsedCount.
	// The item address is resolved on dereference, so freeing it mid-loop is safe.
	class Iterator
	{
		const DataArray*	mArray;
		unsigned int		mIndex;

	public:
		Iterator(const DataArray* theArray, unsigned int theIndex) : mArray(theArray), mIndex(theIndex) {}

		T* operator*() const
		{
			return &mArray->GetSlot(mIndex);
		}

		Iterator& operator++()
		{
			do
			{
				mIndex++;
			} while (mIndex < mArray->mMaxUsedCount && !(mArray->mItemIds[mIndex] & DATA_ARRAY_KEY_MASK));
			return *this;
		}

		bool operator==(std::default_sentinel_t) const
		{
			return mIndex >= mArray->mMaxUsedCount;
		}
	};

	Iterator begin() const
	{
		Iterator anIterator(this, 0U);
		if (mMaxUsedCount != 0U && !(mItemIds[0] & DATA_ARRAY_KEY_MASK))
			++anIterator;
		return anIterator;
	}

	std::default_sentinel_t end() const
	{
		return std::default_sentinel;
	}

	T* DataArrayAlloc()
	{
		if (mSize == mMaxSize && !DataArrayReserve(mSize + 1))
			throw std::bad_alloc();
		PVZP_ASSERT(mFreeListHead <= mMaxUsedCount, "DataArrayAlloc error in {}", mName);
		unsigned int aNext = mMaxUsedCount;
		if (mFreeListHead == mMaxUsedCount)
			mFreeListHead = ++mMaxUsedCount;
		else
		{
			aNext = mFreeListHead;
			mFreeListHead = mItemIds[mFreeListHead];
		}

		T& aNewItem = DataArrayResetItemAt(aNext);
		mItemIds[aNext] = (mNextKey++ << DATA_ARRAY_KEY_SHIFT) | aNext;
		if (mNextKey == DATA_ARRAY_MAX_SIZE) mNextKey = 1;
		mSize++;

		return &aNewItem;
	}

	T* DataArrayTryToGet(unsigned int theId)
	{
		if (!theId || (theId & DATA_ARRAY_INDEX_MASK) >= mMaxSize)
			return nullptr;

		unsigned int anIndex = theId & DATA_ARRAY_INDEX_MASK;
		return (mItemIds[anIndex] == theId) ? &GetSlot(anIndex) : nullptr;
	}

	T* DataArrayGet(unsigned int theId)
	{
		PVZP_ASSERT(DataArrayTryToGet(theId) != nullptr, "Failed: DataArrayGet(0x{:x}) for {}", theId, mName);
		return &GetSlot(theId & DATA_ARRAY_INDEX_MASK);
	}

	T& DataArrayGetItemAt(unsigned int theIndex)
	{
		return GetSlot(theIndex);
	}

	void DataArrayRestoreLegacyItemAt(unsigned int theIndex, const unsigned char* theItemBytes, size_t theItemSize)
	{
		auto& anItem = GetSlot(theIndex);
		std::copy_n(theItemBytes, theItemSize, reinterpret_cast<unsigned char*>(static_cast<T*>(&anItem)));
		// A derived member may occupy padding covered by the old format's raw copy.
		anItem.mIndex = theIndex;
	}

	T& DataArrayResetItemAt(unsigned int theIndex)
	{
		DataArrayItem* aItem = &GetSlot(theIndex);
		std::destroy_at(aItem);
		std::construct_at(aItem);
		aItem->mIndex = theIndex;
		return *aItem;
	}

	unsigned int& DataArrayGetIDAt(unsigned int theIndex)
	{
		return mItemIds[theIndex];
	}
};

#endif
