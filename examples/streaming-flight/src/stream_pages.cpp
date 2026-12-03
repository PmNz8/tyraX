#include "stream_pages.hpp"

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <malloc.h>

#ifdef _EE
#include <libcdvd.h>
#endif

namespace streaming {
namespace {

std::uint8_t* alignedBytes(std::size_t bytes) {
#ifdef _WIN32
  return static_cast<std::uint8_t*>(_aligned_malloc(bytes, 64));
#else
  return static_cast<std::uint8_t*>(memalign(64, bytes));
#endif
}

void freeAligned(void* bytes) {
#ifdef _WIN32
  _aligned_free(bytes);
#else
  std::free(bytes);
#endif
}

std::uint32_t groupBase(std::uint32_t offset) {
  return offset & ~(kReadGroupBytes - 1);
}

std::uint32_t cpuTicks() {
#ifdef _EE
  std::uint32_t value;
  asm volatile("mfc0 %0, $9" : "=r"(value) : : "memory");
  return value;
#else
  return 0;
#endif
}

std::size_t levelIndex(PageKey key) {
  return key.level < kStreamLevelCount ? key.level : kStreamLevelCount - 1;
}

std::size_t reasonIndex(RequestReason reason) {
  const auto value = static_cast<std::size_t>(reason);
  return value < kRequestReasonCount
             ? value
             : static_cast<std::size_t>(RequestReason::Unknown);
}

unsigned reasonPriority(RequestReason reason) {
  switch (reason) {
    case RequestReason::Collision: return 4;
    case RequestReason::Render: return 3;
    case RequestReason::Prefetch: return 2;
    case RequestReason::Metadata: return 1;
    default: return 0;
  }
}

}  // namespace

std::uint32_t crc32(const void* data, std::size_t count) {
  const auto* bytes = static_cast<const std::uint8_t*>(data);
  std::uint32_t crc = 0xFFFFFFFFU;
  for (std::size_t i = 0; i < count; ++i) {
    crc ^= bytes[i];
    for (int bit = 0; bit < 8; ++bit)
      crc = (crc >> 1) ^ (0xEDB88320U & (-(crc & 1U)));
  }
  return ~crc;
}

#if defined(__GNUC__)
__attribute__((weak)) void requestDirectory(PageKey, unsigned) {}
__attribute__((weak)) unsigned directoryReads() { return 0; }
__attribute__((weak)) unsigned directoryFailures() { return 0; }
__attribute__((weak)) unsigned directorySeekSectors() { return 0; }
#else
void requestDirectory(PageKey, unsigned) {}
unsigned directoryReads() { return 0; }
unsigned directoryFailures() { return 0; }
unsigned directorySeekSectors() { return 0; }
#endif

bool PageManifest::valid() const {
  return levels && (records || lookup) && levelCount && recordCount &&
         pageCells == kPageCells;
}

const PageLevel* PageManifest::findLevel(std::uint8_t level) const {
  if (!valid()) return nullptr;
  for (std::uint32_t i = 0; i < levelCount; ++i)
    if (levels[i].level == level) return &levels[i];
  return nullptr;
}

const PageRecord* PageManifest::find(PageKey key) const {
  if (lookup) return lookup(key);
  const PageLevel* level = findLevel(key.level);
  if (!level || key.x >= level->pagesX || key.z >= level->pagesZ) return nullptr;
  const std::uint32_t index = level->recordStart +
      std::uint32_t(key.z) * level->pagesX + key.x;
  return index < recordCount ? &records[index] : nullptr;
}

struct PageCache::Slot {
  PageKey key{};
  PageState state = PageState::Missing;
  std::uint8_t priority = 0;
  bool pinned = false;
  std::uint32_t lastUse = 0;
  std::uint32_t queuedFrame = 0;
  RequestReason reason = RequestReason::Unknown;
  std::uint16_t* samples = nullptr;
};

struct PageCache::Request {
  PageKey key{};
  std::uint8_t priority = 0;
  bool pin = false;
  std::uint32_t queuedFrame = 0;
  RequestReason reason = RequestReason::Unknown;
  // Directory lookup may return a short-lived static record and the directory
  // can be evicted while this request waits behind another DVD transfer.  A
  // queued request owns its small descriptor copy so that eviction cannot
  // turn a valid pending page into a false Error.
  PageRecord record{};
};

PageCache::~PageCache() { close(); }

bool PageCache::open(const PageManifest& manifest, PageSource& source,
                     float worldOrigin, float sampleSpacing, float heightOrigin,
                     float heightScale) {
  close();
  if (!manifest.valid() || sampleSpacing <= 0.0F || heightScale <= 0.0F)
    return false;
  manifest_ = manifest;
  source_ = &source;
  worldOrigin_ = worldOrigin;
  sampleSpacing_ = sampleSpacing;
  heightOrigin_ = heightOrigin;
  heightScale_ = heightScale;
  slots_ = static_cast<Slot*>(std::calloc(kMaxSlots, sizeof(Slot)));
  queue_ = static_cast<Request*>(std::calloc(kMaxQueue, sizeof(Request)));
  readBuffer_ = alignedBytes(kReadGroupBytes);
  decodeBuffer_ = alignedBytes(kPageRawBytes);
  if (!slots_ || !queue_ || !readBuffer_ || !decodeBuffer_) {
    close();
    return false;
  }
  for (std::size_t i = 0; i < kMaxSlots; ++i)
    slots_[i].samples = reinterpret_cast<std::uint16_t*>(alignedBytes(kPageRawBytes));
  for (std::size_t i = 0; i < kMaxSlots; ++i) {
    if (!slots_[i].samples) {
      close();
      return false;
    }
  }
  return true;
}

void PageCache::close() {
  if (slots_) {
    for (std::size_t i = 0; i < kMaxSlots; ++i)
      freeAligned(slots_[i].samples);
  }
  std::free(slots_);
  std::free(queue_);
  freeAligned(readBuffer_);
  freeAligned(decodeBuffer_);
  for (auto& entry : slotIndex_) entry = {};
  for (auto& entry : queueIndex_) entry = {};
  slots_ = nullptr;
  queue_ = nullptr;
  readBuffer_ = nullptr;
  decodeBuffer_ = nullptr;
  activeSlot_ = nullptr;
  activeOffset_ = 0;
  activeGroupOffset_ = 0;
  activeRecord_ = {};
  activeRecordValid_ = false;
  cachedGroupOffset_ = 0;
  lastGroupOffset_ = 0;
  decodeRecord_ = {};
  decodeSlot_ = nullptr;
  decodeInput_ = decodeOutput_ = 0;
  decodeRow_ = decodeColumn_ = 0;
  decodeValue_ = 0;
  cachedGroupValid_ = false;
  lastGroupValid_ = false;
  readFromCache_ = false;
  decodeActive_ = false;
  decodeFailed_ = false;
  residentBytes_ = 0;
  queueDepth_ = 0;
  pinnedCount_ = 0;
  auditFrameRequestCount_ = 0;
  auditFrame_ = 0xFFFFFFFFU;
  auditEnabled_ = false;
  readActive_ = false;
  stats_ = {};
  manifest_ = {};
  source_ = nullptr;
}

std::uint32_t PageCache::keyHash(PageKey key) {
  std::uint32_t hash = std::uint32_t(key.level) * 0x9E3779B1U;
  hash ^= std::uint32_t(key.x) * 0x85EBCA77U;
  hash ^= std::uint32_t(key.z) * 0xC2B2AE3DU;
  hash ^= hash >> 16;
  hash *= 0x7FEB352DU;
  hash ^= hash >> 15;
  return hash;
}

int PageCache::indexLookup(const IndexEntry* index, std::size_t capacity,
                           PageKey key) {
  const std::size_t mask = capacity - 1;
  const std::size_t start = keyHash(key) & mask;
  for (std::size_t probe = 0; probe < capacity; ++probe) {
    const IndexEntry& entry = index[(start + probe) & mask];
    if (!entry.state) return -1;
    if (entry.state == 1 && entry.key == key)
      return static_cast<int>(entry.value);
  }
  return -1;
}

bool PageCache::indexInsert(IndexEntry* index, std::size_t capacity,
                            PageKey key, std::uint8_t value) {
  const std::size_t mask = capacity - 1;
  const std::size_t start = keyHash(key) & mask;
  for (std::size_t probe = 0; probe < capacity; ++probe) {
    IndexEntry& entry = index[(start + probe) & mask];
    if (!entry.state || entry.key == key) {
      entry = IndexEntry{key, value, 1};
      return true;
    }
  }
  return false;
}

void PageCache::indexErase(IndexEntry* index, std::size_t capacity,
                           PageKey key) {
  const std::size_t mask = capacity - 1;
  std::size_t hole = keyHash(key) & mask;
  while (index[hole].state && !(index[hole].key == key))
    hole = (hole + 1) & mask;
  if (!index[hole].state) return;
  // Close the probe chain at deletion. A long flight must not turn every
  // formerly empty bucket into a tombstone and every miss into a full scan.
  for (std::size_t pos = (hole + 1) & mask; index[pos].state; pos = (pos + 1) & mask) {
    const std::size_t home = keyHash(index[pos].key) & mask;
    if (((pos - home) & mask) > ((hole - home) & mask)) {
      index[hole] = index[pos];
      hole = pos;
    }
  }
  index[hole].state = 0;
}

PageCache::Slot* PageCache::find(PageKey key) {
  if (!slots_) return nullptr;
  const int index = indexLookup(slotIndex_, kSlotIndexCapacity, key);
  if (index >= 0 && static_cast<std::size_t>(index) < kMaxSlots &&
      slots_[index].state != PageState::Missing)
    return &slots_[index];
  return nullptr;
}

const PageCache::Slot* PageCache::find(PageKey key) const {
  return const_cast<PageCache*>(this)->find(key);
}

bool PageCache::enqueue(PageKey key, const PageRecord& record,
                        std::uint8_t priority, bool pin,
                        RequestReason reason) {
  if (auto* slot = find(key)) {
    slot->lastUse = frame_;
    slot->priority = std::max(slot->priority, priority);
    if (slot->state == PageState::Error) {
      if (slot->pinned) {
        slot->pinned = false;
        if (pinnedCount_) --pinnedCount_;
      }
      indexErase(slotIndex_, kSlotIndexCapacity, key);
      slot->state = PageState::Missing;
    }
    if (slot->state != PageState::Missing && pin && !slot->pinned) {
      slot->pinned = true;
      ++pinnedCount_;
    }
    // A request refreshed while a transfer/decode is in flight is already
    // represented by that slot.  Do not enqueue a duplicate which could be
    // selected after the active work and then counted as stale.
    if (slot->state == PageState::Reading ||
        slot->state == PageState::Decoding) {
      if (reasonPriority(reason) > reasonPriority(slot->reason))
        slot->reason = reason;
      return true;
    }
    if (slot->state == PageState::Ready)
      return true;
  }
  const int queuedIndex = indexLookup(queueIndex_, kQueueIndexCapacity, key);
  if (queuedIndex >= 0 && static_cast<std::size_t>(queuedIndex) < queueDepth_) {
    queue_[queuedIndex].priority = std::max(queue_[queuedIndex].priority,
                                            priority);
    if (reasonPriority(reason) > reasonPriority(queue_[queuedIndex].reason))
      queue_[queuedIndex].reason = reason;
    if (pin && !queue_[queuedIndex].pin) {
      queue_[queuedIndex].pin = true;
      ++pinnedCount_;
    }
    return true;
  }
  if (queueDepth_ == kMaxQueue) {
    std::size_t victim = queueDepth_;
    unsigned victimScore = 0xFFFFFFFFU;
    for (std::size_t i = 0; i < queueDepth_; ++i) {
      if (queue_[i].pin) continue;
      const unsigned score = unsigned(queue_[i].priority) +
          std::min<std::uint32_t>(31, frame_ - queue_[i].queuedFrame);
      if (score < victimScore) {
        victim = i;
        victimScore = score;
      }
    }
    const unsigned candidateScore = unsigned(priority) + (pin ? 256U : 0U);
    if (victim == queueDepth_ || candidateScore <= victimScore) {
      ++stats_.staleRequests;
      return false;
    }

    // The queue is fixed-size. An urgent request may replace only the least
    // urgent unpinned entry; pinned safety work is never displaced.
    const Request displaced = queue_[victim];
    indexErase(queueIndex_, kQueueIndexCapacity, displaced.key);
    Request& queued = queue_[victim];
    queued.key = key;
    queued.priority = priority;
    queued.pin = pin;
    queued.queuedFrame = frame_;
    queued.reason = reason;
    queued.record = record;
    if (!indexInsert(queueIndex_, kQueueIndexCapacity, key,
                     static_cast<std::uint8_t>(victim))) {
      queued = displaced;
      indexInsert(queueIndex_, kQueueIndexCapacity, displaced.key,
                  static_cast<std::uint8_t>(victim));
      ++stats_.staleRequests;
      return false;
    }
    if (pin) ++pinnedCount_;
    ++stats_.staleRequests;
    stats_.peakPinned = std::max(stats_.peakPinned, pinnedCount_);
    return true;
  }
  Request& queued = queue_[queueDepth_++];
  queued.key = key;
  queued.priority = priority;
  queued.pin = pin;
  queued.queuedFrame = frame_;
  queued.reason = reason;
  queued.record = record;
  if (!indexInsert(queueIndex_, kQueueIndexCapacity, key,
                   static_cast<std::uint8_t>(queueDepth_ - 1))) {
    --queueDepth_;
    ++stats_.staleRequests;
    return false;
  }
  if (pin) ++pinnedCount_;
  stats_.queueDepth = static_cast<std::uint32_t>(queueDepth_);
  stats_.maxQueueDepth = std::max<std::uint32_t>(stats_.maxQueueDepth,
                                                   stats_.queueDepth);
  return true;
}

bool PageCache::request(PageKey key, std::uint8_t priority, bool pin,
                        RequestReason reason) {
  const std::size_t level = levelIndex(key);
  const std::size_t why = reasonIndex(reason);
  if (auditEnabled_) {
    ++stats_.attemptsByLevel[level];
    ++stats_.attemptsByReason[why];

    // Requests are issued before serviceWorld() ticks the cache, so frame_ is
    // a stable game-frame stamp for all planner, renderer and collision calls.
    // Keep the dedup set bounded and report overflow rather than pretending a
    // state-based Missing check is a distinct-key count.
    if (auditFrame_ != frame_) {
      auditFrame_ = frame_;
      auditFrameRequestCount_ = 0;
    }
    bool keySeen = false;
    bool eventSeen = false;
    for (std::size_t i = 0; i < auditFrameRequestCount_; ++i) {
      const auto& event = auditFrameRequests_[i];
      if (event.key == key) {
        keySeen = true;
        if (event.reason == reason) eventSeen = true;
      }
    }
    if (auditFrameRequestCount_ < kAuditFrameRequestCapacity) {
      const std::size_t pair = level * kRequestReasonCount + why;
      if (keySeen) {
        ++stats_.repeatByLevel[level];
      } else {
        ++stats_.uniqueByLevel[level];
      }
      if (eventSeen) {
        ++stats_.repeatsByReason[why];
        ++stats_.repeatByReasonLevel[pair];
      } else {
        ++stats_.uniqueByReasonLevel[pair];
      }
      auditFrameRequests_[auditFrameRequestCount_++] = {key, reason};
    } else {
      ++stats_.auditDedupOverflows;
    }
  }

  const PageRecord* record = manifest_.find(key);
  if (!record) {
    requestDirectory(key, pin ? 255U : priority);
    ++stats_.cacheMisses;
    if (auditEnabled_) ++stats_.metadataMisses;
    return false;
  }
  ++stats_.requests;
  const bool hit = [&]() {
    const auto* slot = find(key);
    return slot && slot->state == PageState::Ready;
  }();
  if (hit)
    ++stats_.cacheHits;
  else
    ++stats_.cacheMisses;
  if (auditEnabled_) {
    if (hit)
      ++stats_.hitsByLevel[level];
    else
      ++stats_.missesByLevel[level];
  }
  const bool accepted = enqueue(key, *record, priority, pin, reason);
  if (!accepted && auditEnabled_) ++stats_.requestRejections;
  if (accepted && pin) {
    ++stats_.pins;
  }
  stats_.peakPinned = std::max(stats_.peakPinned, pinnedCount_);
  return accepted;
}

PageKey PageCache::keyForWorld(float worldX, float worldZ,
                               std::uint8_t level) const {
  PageKey key{};
  key.level = level;
  const PageLevel* info = manifest_.findLevel(level);
  if (!info) return key;
  const float spacing = sampleSpacing_ * static_cast<float>(info->sampleStep);
  const int sampleX = std::clamp(static_cast<int>(std::floor((worldX - worldOrigin_) /
                                                               spacing)),
                                 0, static_cast<int>(info->width) - 2);
  const int sampleZ = std::clamp(static_cast<int>(std::floor((worldZ - worldOrigin_) /
                                                               spacing)),
                                 0, static_cast<int>(info->height) - 2);
  key.x = static_cast<std::uint16_t>(sampleX / static_cast<int>(kPageCells));
  key.z = static_cast<std::uint16_t>(sampleZ / static_cast<int>(kPageCells));
  return key;
}

void PageCache::requestRegion(std::uint8_t level, float minX, float minZ,
                              float maxX, float maxZ, std::uint8_t priority,
                              bool pin, RequestReason reason) {
  const PageLevel* info = manifest_.findLevel(level);
  if (!info) return;
  const float loX = std::min(minX, maxX), loZ = std::min(minZ, maxZ);
  const float hiX = std::max(minX, maxX), hiZ = std::max(minZ, maxZ);
  const float spacing = sampleSpacing_ * static_cast<float>(info->sampleStep);
  auto toCell = [&](float value) {
    return static_cast<int>(std::floor((value - worldOrigin_) / spacing));
  };
  const int firstX = std::clamp(toCell(loX), 0, static_cast<int>(info->width) - 2);
  const int firstZ = std::clamp(toCell(loZ), 0, static_cast<int>(info->height) - 2);
  const int lastX = std::clamp(toCell(hiX), 0, static_cast<int>(info->width) - 2);
  const int lastZ = std::clamp(toCell(hiZ), 0, static_cast<int>(info->height) - 2);
  const int firstPageX = firstX / static_cast<int>(kPageCells);
  const int firstPageZ = firstZ / static_cast<int>(kPageCells);
  const int lastPageX = lastX / static_cast<int>(kPageCells);
  const int lastPageZ = lastZ / static_cast<int>(kPageCells);
  for (int z = firstPageZ; z <= lastPageZ; ++z)
    for (int x = firstPageX; x <= lastPageX; ++x)
      request({level, static_cast<std::uint16_t>(x),
               static_cast<std::uint16_t>(z)}, priority, pin, reason);
}

void PageCache::pin(PageKey key) {
  if (auto* slot = find(key); slot && slot->state != PageState::Error) {
    if (!slot->pinned) {
      slot->pinned = true;
      ++pinnedCount_;
    }
    slot->lastUse = frame_;
    ++stats_.pins;
  } else {
    request(key, 255, true, RequestReason::Render);
    return;
  }
  stats_.peakPinned = std::max(stats_.peakPinned, pinnedCount_);
}

void PageCache::unpin(PageKey key) {
  if (auto* slot = find(key); slot && slot->pinned) {
    slot->pinned = false;
    if (pinnedCount_) --pinnedCount_;
  }
}

void PageCache::unpinAll() {
  if (!slots_) return;
  for (std::size_t i = 0; i < kMaxSlots; ++i) slots_[i].pinned = false;
  for (std::size_t i = 0; i < queueDepth_; ++i) queue_[i].pin = false;
  pinnedCount_ = 0;
}

PageState PageCache::state(PageKey key) const {
  if (const auto* slot = find(key)) return slot->state;
  const int queued = indexLookup(queueIndex_, kQueueIndexCapacity, key);
  if (queued >= 0 && static_cast<std::size_t>(queued) < queueDepth_)
    return PageState::Queued;
  return PageState::Missing;
}

bool PageCache::ready(PageKey key) const { return state(key) == PageState::Ready; }

const std::uint16_t* PageCache::samples(PageKey key) const {
  const Slot* slot = find(key);
  return slot && slot->state == PageState::Ready ? slot->samples : nullptr;
}

bool PageCache::startNext() {
  if (readActive_ || decodeActive_ || !queueDepth_ || !source_) return false;
  std::size_t selected = 0;
  auto groupDistance = [&](const Request& request) {
    if (!lastGroupValid_) return std::uint32_t(0xFFFFFFFFU);
    const std::uint32_t group = groupBase(request.record.offset);
    return group > lastGroupOffset_ ? group - lastGroupOffset_
                                    : lastGroupOffset_ - group;
  };
  auto better = [&](std::size_t candidate, std::size_t current) {
    // Age is a bounded deadline surrogate: a low-priority request cannot be
    // postponed forever by a stream of fresh high-priority requests.  Urgency
    // still wins first; optical seek distance is used only for equal urgency.
    const unsigned candidateScore =
        unsigned(queue_[candidate].priority) +
        std::min<std::uint32_t>(31, frame_ - queue_[candidate].queuedFrame);
    const unsigned currentScore =
        unsigned(queue_[current].priority) +
        std::min<std::uint32_t>(31, frame_ - queue_[current].queuedFrame);
    if (candidateScore != currentScore) return candidateScore > currentScore;
    const std::uint32_t candidateDistance = groupDistance(queue_[candidate]);
    const std::uint32_t currentDistance = groupDistance(queue_[current]);
    if (candidateDistance != currentDistance)
      return candidateDistance < currentDistance;
    if (queue_[candidate].priority != queue_[current].priority)
      return queue_[candidate].priority > queue_[current].priority;
    return queue_[candidate].queuedFrame < queue_[current].queuedFrame;
  };
  for (std::size_t i = 1; i < queueDepth_; ++i)
    if (better(i, selected)) selected = i;
  const Request request = queue_[selected];
  indexErase(queueIndex_, kQueueIndexCapacity, request.key);
  if (request.pin && pinnedCount_) --pinnedCount_;
  const std::size_t lastQueued = --queueDepth_;
  if (selected != lastQueued) {
    queue_[selected] = queue_[lastQueued];
    indexInsert(queueIndex_, kQueueIndexCapacity, queue_[selected].key,
                static_cast<std::uint8_t>(selected));
  }
  stats_.queueDepth = static_cast<std::uint32_t>(queueDepth_);

  Slot* slot = find(request.key);
  if (slot && slot->state == PageState::Ready) {
    // A lower-priority duplicate can survive a directory refresh after the
    // page was published. Do not evict and reread the already-ready slot.
    if (request.pin && !slot->pinned) {
      slot->pinned = true;
      ++pinnedCount_;
      stats_.peakPinned = std::max(stats_.peakPinned, pinnedCount_);
    }
    ++stats_.staleRequests;
    return startNext();
  }
  if (!slot) {
    Slot* missing = nullptr;
    Slot* error = nullptr;
    Slot* ready = nullptr;
    for (std::size_t i = 0; i < kMaxSlots; ++i) {
      if (slots_[i].state == PageState::Missing) {
        missing = &slots_[i];
        break;
      }
      if (!slots_[i].pinned && slots_[i].state == PageState::Error &&
          (!error || slots_[i].lastUse < error->lastUse))
        error = &slots_[i];
      if (!slots_[i].pinned && slots_[i].state == PageState::Ready &&
          (!ready || slots_[i].lastUse < ready->lastUse))
        ready = &slots_[i];
    }
    // Failed pages are free storage too.  Keeping them in the replacement
    // pool avoids a permanent full-cache deadlock after a bad read/CRC.
    slot = missing ? missing : (error ? error : ready);
  }
  if (!slot || slot->state == PageState::Reading ||
      slot->state == PageState::Decoding) {
    ++stats_.staleRequests;
    return false;
  }
  if (slot->state == PageState::Ready) {
    residentBytes_ -= kPageRawBytes;
    --stats_.residentPages;
    ++stats_.pagesEvicted;
  }
  if (slot->state != PageState::Missing)
    indexErase(slotIndex_, kSlotIndexCapacity, slot->key);
  if (slot->pinned) {
    slot->pinned = false;
    if (pinnedCount_) --pinnedCount_;
  }
  slot->key = request.key;
  slot->priority = request.priority;
  slot->pinned = request.pin;
  slot->reason = request.reason;
  if (request.pin) ++pinnedCount_;
  slot->state = PageState::Reading;
  slot->lastUse = frame_;
  slot->queuedFrame = request.queuedFrame;
  indexInsert(slotIndex_, kSlotIndexCapacity, slot->key,
              static_cast<std::uint8_t>(slot - slots_));
  const PageRecord& record = request.record;
  if (!record.encodedBytes || record.rawBytes != kPageRawBytes ||
      record.offset - groupBase(record.offset) + record.encodedBytes >
          kReadGroupBytes) {
    slot->state = PageState::Error;
    if (slot->pinned) {
      slot->pinned = false;
      if (pinnedCount_) --pinnedCount_;
    }
    activeRecordValid_ = false;
    ++stats_.failures;
    return false;
  }
  activeSlot_ = slot;
  activeGroupOffset_ = groupBase(record.offset);
  activeOffset_ = record.offset - activeGroupOffset_;
  activeRecord_ = record;
  activeRecordValid_ = true;
  if (cachedGroupValid_ && cachedGroupOffset_ == activeGroupOffset_) {
    readFromCache_ = true;
    readActive_ = true;
    ++stats_.groupReuses;
    lastGroupOffset_ = activeGroupOffset_;
    lastGroupValid_ = true;
    const std::uint32_t waitFrames = frame_ - request.queuedFrame;
    stats_.queueFrames += waitFrames;
    if (auditEnabled_) {
      stats_.queueFramesByLevel[levelIndex(request.key)] += waitFrames;
      stats_.queueFramesByReason[reasonIndex(request.reason)] += waitFrames;
    }
    return true;
  }
  readFromCache_ = false;
  readActive_ = source_->begin(activeGroupOffset_, kReadGroupBytes, readBuffer_);
  transferStartFrame_ = frame_;
  if (!readActive_) {
    slot->state = PageState::Error;
    if (slot->pinned) {
      slot->pinned = false;
      if (pinnedCount_) --pinnedCount_;
    }
    activeSlot_ = nullptr;
    activeRecordValid_ = false;
    ++stats_.failures;
    return false;
  }
  ++stats_.seeks;
  ++stats_.reads;
  lastGroupOffset_ = activeGroupOffset_;
  lastGroupValid_ = true;
  cachedGroupValid_ = false;
  const std::uint32_t waitFrames = frame_ - request.queuedFrame;
  stats_.queueFrames += waitFrames;
  if (auditEnabled_) {
    stats_.queueFramesByLevel[levelIndex(request.key)] += waitFrames;
    stats_.queueFramesByReason[reasonIndex(request.reason)] += waitFrames;
  }
  return true;
}

void PageCache::beginDecode(Slot& slot, const PageRecord& record) {
  decodeRecord_ = record;
  decodeSlot_ = &slot;
  decodeInput_ = decodeOutput_ = 0;
  decodeRow_ = decodeColumn_ = 0;
  decodeValue_ = 0;
  decodeFailed_ = false;
  decodeActive_ = true;
}

bool PageCache::decodeStep(std::uint32_t budgetSamples) {
  if (!decodeActive_ || !decodeSlot_) return false;
  const auto fail = [&]() {
    decodeSlot_->state = PageState::Error;
    if (decodeSlot_->pinned) {
      decodeSlot_->pinned = false;
      if (pinnedCount_) --pinnedCount_;
    }
    decodeSlot_ = nullptr;
    decodeActive_ = false;
    decodeFailed_ = true;
    ++stats_.failures;
    return true;
  };
  const PageRecord& record = decodeRecord_;
  const std::uint8_t* encoded = readBuffer_ + activeOffset_;
  std::uint32_t done = 0;
  if (record.flags != 1) return fail();
  while (done < budgetSamples && decodeRow_ < kPageSamples) {
    if (!decodeColumn_) {
      if (decodeInput_ + 2 > record.encodedBytes) return fail();
      decodeValue_ = std::uint16_t(encoded[decodeInput_] |
                                    (encoded[decodeInput_ + 1] << 8));
      decodeInput_ += 2;
      decodeBuffer_[decodeOutput_ * 2] = static_cast<std::uint8_t>(decodeValue_);
      decodeBuffer_[decodeOutput_ * 2 + 1] = static_cast<std::uint8_t>(decodeValue_ >> 8);
      ++decodeOutput_; ++decodeColumn_; ++done;
      continue;
    }
    if (decodeInput_ >= record.encodedBytes) return fail();
    const std::uint8_t token = encoded[decodeInput_++];
    if (token == 255) {
      if (decodeInput_ + 2 > record.encodedBytes) return fail();
      decodeValue_ = std::uint16_t(encoded[decodeInput_] |
                                    (encoded[decodeInput_ + 1] << 8));
      decodeInput_ += 2;
    } else {
      decodeValue_ = std::uint16_t(decodeValue_ + static_cast<int>(token) - 127);
    }
    decodeBuffer_[decodeOutput_ * 2] = static_cast<std::uint8_t>(decodeValue_);
    decodeBuffer_[decodeOutput_ * 2 + 1] = static_cast<std::uint8_t>(decodeValue_ >> 8);
    ++decodeOutput_; ++decodeColumn_; ++done;
    if (decodeColumn_ == kPageSamples) {
      decodeColumn_ = 0;
      ++decodeRow_;
    }
  }
  if (decodeOutput_ < kPageSampleCount) return false;
  if (decodeInput_ != record.encodedBytes || decodeOutput_ != kPageSampleCount)
    return fail();
  std::memcpy(decodeSlot_->samples, decodeBuffer_, record.rawBytes);
  decodeSlot_->state = PageState::Ready;
  decodeActive_ = false;
  decodeSlot_ = nullptr;
  return true;
}

void PageCache::finishRead() {
  if (!readActive_ || !source_) return;
  if (!readFromCache_ && source_->poll()) return;
  readActive_ = false;
  const bool reused = readFromCache_;
  if (!reused && auditEnabled_) {
    ++stats_.auditedTransfers;
    stats_.observedTransferFrames += frame_ - transferStartFrame_;
  }
  readFromCache_ = false;
  Slot* slot = activeSlot_;
  activeSlot_ = nullptr;
  if (!slot) return;
  if (!activeRecordValid_ || (!reused && source_->failed())) {
    slot->state = PageState::Error;
    if (slot->pinned) {
      slot->pinned = false;
      if (pinnedCount_) --pinnedCount_;
    }
    cachedGroupValid_ = false;
    activeRecordValid_ = false;
    ++stats_.failures;
    return;
  }
  if (!reused) {
    cachedGroupOffset_ = activeGroupOffset_;
    cachedGroupValid_ = true;
    stats_.bytesRead += kReadGroupBytes;
  }
  const PageRecord record = activeRecord_;
  activeRecordValid_ = false;
  if (record.encodedBytes > kReadGroupBytes ||
      crc32(readBuffer_ + activeOffset_, record.encodedBytes) != record.crc32) {
    slot->state = PageState::Error;
    if (slot->pinned) {
      slot->pinned = false;
      if (pinnedCount_) --pinnedCount_;
    }
    cachedGroupValid_ = false;
    ++stats_.failures;
    return;
  }
  slot->state = PageState::Decoding;
  beginDecode(*slot, record);
}

void PageCache::tick(std::uint32_t) {
  if (!isOpen()) return;
  advanceClock();
  finishRead();
  if (decodeActive_) {
    Slot* slot = decodeSlot_;
    const std::uint32_t decodeStart = cpuTicks();
    const bool finished = decodeStep(kDecodeBudgetSamples);
    const std::uint32_t decodeElapsed = cpuTicks() - decodeStart;
    stats_.decodeTicks += decodeElapsed;
    if (finished && slot && !decodeFailed_ && slot->state == PageState::Ready) {
      residentBytes_ += kPageRawBytes;
      ++stats_.residentPages;
      stats_.usefulBytes += decodeRecord_.encodedBytes;
      const std::uint32_t readyFrames = frame_ - slot->queuedFrame;
      stats_.latencyFrames += readyFrames;
      ++stats_.completed;
      if (auditEnabled_) {
        ++stats_.completedByLevel[levelIndex(slot->key)];
        ++stats_.completedByReason[reasonIndex(slot->reason)];
        stats_.latencyFramesByLevel[levelIndex(slot->key)] += readyFrames;
        stats_.latencyFramesByReason[reasonIndex(slot->reason)] += readyFrames;
      }
    }
  }
  const std::uint32_t schedulerStart = cpuTicks();
  startNext();
  stats_.queueTicks += cpuTicks() - schedulerStart;
}

bool PageCache::sample(PageKey key, float worldX, float worldZ,
                       PageSample& out) const {
  const PageLevel* level = manifest_.findLevel(key.level);
  const Slot* slot = find(key);
  if (!level || !slot || slot->state != PageState::Ready) return false;
  const float spacing = sampleSpacing_ * static_cast<float>(level->sampleStep);
  const float fx = (worldX - worldOrigin_) / spacing;
  const float fz = (worldZ - worldOrigin_) / spacing;
  if (fx < 0.0F || fz < 0.0F || fx > level->width - 1.0F ||
      fz > level->height - 1.0F)
    return false;
  const int cellX = std::clamp(static_cast<int>(std::floor(fx)), 0,
                               static_cast<int>(level->width) - 2);
  const int cellZ = std::clamp(static_cast<int>(std::floor(fz)), 0,
                               static_cast<int>(level->height) - 2);
  if (cellX / static_cast<int>(kPageCells) != key.x ||
      cellZ / static_cast<int>(kPageCells) != key.z)
    return false;
  const int localX = cellX % static_cast<int>(kPageCells) + 1;
  const int localZ = cellZ % static_cast<int>(kPageCells) + 1;
  const float tx = fx - cellX, tz = fz - cellZ;
  const auto at = [&](int x, int z) {
    return slot->samples[z * kPageSamples + x];
  };
  const float a = heightOrigin_ + heightScale_ * at(localX, localZ);
  const float b = heightOrigin_ + heightScale_ * at(localX + 1, localZ);
  const float c = heightOrigin_ + heightScale_ * at(localX, localZ + 1);
  const float d = heightOrigin_ + heightScale_ * at(localX + 1, localZ + 1);
  if (tx + tz <= 1.0F) {
    out.height = a + tx * (b - a) + tz * (c - a);
    out.source = at(localX, localZ);
  } else {
    out.height = d + (1.0F - tx) * (c - d) + (1.0F - tz) * (b - d);
    out.source = at(localX + 1, localZ + 1);
  }
  out.exact = true;
  return true;
}

bool PageCache::range(std::uint8_t levelNumber, float minX, float minZ,
                      float maxX, float maxZ, PageRange& out) const {
  const PageLevel* level = manifest_.findLevel(levelNumber);
  if (!level) return false;
  const float loX = std::min(minX, maxX), loZ = std::min(minZ, maxZ);
  const float hiX = std::max(minX, maxX), hiZ = std::max(minZ, maxZ);
  const float spacing = sampleSpacing_ * static_cast<float>(level->sampleStep);
  auto cell = [&](float value) {
    return static_cast<int>(std::floor((value - worldOrigin_) / spacing));
  };
  const int firstX = std::clamp(cell(loX), 0, static_cast<int>(level->width) - 2);
  const int firstZ = std::clamp(cell(loZ), 0, static_cast<int>(level->height) - 2);
  const int lastX = std::clamp(cell(hiX), 0, static_cast<int>(level->width) - 2);
  const int lastZ = std::clamp(cell(hiZ), 0, static_cast<int>(level->height) - 2);
  const int firstPageX = firstX / static_cast<int>(kPageCells);
  const int firstPageZ = firstZ / static_cast<int>(kPageCells);
  const int lastPageX = lastX / static_cast<int>(kPageCells);
  const int lastPageZ = lastZ / static_cast<int>(kPageCells);
  out.minimum = 65535;
  out.maximum = 0;
  out.exact = true;
  for (int z = firstPageZ; z <= lastPageZ; ++z) {
    for (int x = firstPageX; x <= lastPageX; ++x) {
      const PageKey key{levelNumber, static_cast<std::uint16_t>(x),
                        static_cast<std::uint16_t>(z)};
      const PageRecord* record = manifest_.find(key);
      if (!record) return false;
      const Slot* slot = find(key);
      if (!slot || slot->state != PageState::Ready) {
        out.exact = false;
        out.minimum = std::min(out.minimum, record->minimum);
        out.maximum = std::max(out.maximum, record->maximum);
      } else {
        const auto* begin = slot->samples;
        const auto* end = begin + kPageSampleCount;
        out.minimum = std::min(out.minimum,
                               *std::min_element(begin, end));
        out.maximum = std::max(out.maximum,
                               *std::max_element(begin, end));
      }
    }
  }
  return true;
}

void DvdPageSource::configureTest(std::uint32_t extraFrames,
                                  std::uint32_t failEvery) {
  testExtraFrames_ = extraFrames;
  testFailEvery_ = failEvery;
}

bool DvdPageSource::begin(std::uint32_t byteOffset, std::uint32_t byteCount,
                          void* destination) {
  if (busy_ || !destination || byteOffset % kSectorBytes ||
      byteCount != kReadGroupBytes || byteCount % kSectorBytes) return false;
  ++transferCount_;
  failed_ = testFailEvery_ && transferCount_ % testFailEvery_ == 0;
  if (failed_) return false;
#ifdef _EE
  sectors_ = byteCount / kSectorBytes;
  sceCdRMode mode{};
  mode.trycount = 3;
  if (!sceCdRead(fileLba_ + byteOffset / kSectorBytes, sectors_, destination, &mode)) {
    failed_ = true;
    return false;
  }
  busy_ = true;
  delayedFrames_ = testExtraFrames_;
  return true;
#else
  (void)byteOffset;
  (void)byteCount;
  failed_ = true;
  return false;
#endif
}

bool DvdPageSource::poll() {
#ifdef _EE
  if (!busy_) return false;
  if (delayedFrames_) {
    --delayedFrames_;
    return true;
  }
  if (sceCdSync(1) != 0) return true;
  failed_ = sceCdGetError() != 0;
  busy_ = false;
  return false;
#else
  return false;
#endif
}

namespace {
PageCache* world = nullptr;
bool prefetch = true;
StreamStats emptyStats{};
}

void bindWorld(PageCache* cache) { world = cache; }
PageCache* worldCache() { return world; }

void requestGround(float worldX, float worldZ, unsigned priority, bool pin) {
  if (!world) return;
  // The explicit flight corridor uses unpinned priority-2 requests for
  // prediction.  Disabling prefetch must suppress those requests as well as
  // the local ring; required/pinned collision pages remain active.
  if (!prefetch && !pin && priority > 0) return;
  const PageKey key = world->keyForWorld(worldX, worldZ);
  const std::uint8_t mainPriority = static_cast<std::uint8_t>(
      std::min(pin ? 255U : priority, 255U));
  world->request(key, mainPriority, pin,
                 pin ? RequestReason::Collision : RequestReason::Prefetch);
  if (prefetch && pin) {
    // Corridor prediction already requests its future center pages. Only a
    // required/pinned ground point gets a low-priority local ring; it cannot
    // outrank visible parents (220+) or displace pinned safety work.
    const float span = world->sampleSpacing() * kPageCells;
    constexpr std::uint8_t neighbourPriority = 96;
    world->requestRegion(0, worldX - span, worldZ - span,
                         worldX + span, worldZ + span,
                         neighbourPriority, false, RequestReason::Prefetch);
  }
}

bool exactGround(float worldX, float worldZ, float& metres) {
  if (!world) return false;
  PageSample sample;
  if (!world->sample(worldX, worldZ, sample)) {
    return false;
  }
  metres = sample.height;
  return sample.exact;
}

const StreamStats& worldStats() { return world ? world->stats() : emptyStats; }

void writeTelemetry(volatile unsigned* row) {
  if (!row) return;
  const StreamStats& s = worldStats();
  const unsigned values[24] = {
      s.frames,       s.requests,      s.cacheHits,      s.cacheMisses,
      s.completed,    s.failures,      s.bytesRead,      s.usefulBytes,
      s.reads,        s.groupReuses,   s.queueDepth,     s.maxQueueDepth,
      s.residentPages, s.pins,         s.peakPinned,     s.pagesEvicted,
      s.staleRequests, s.late,         s.seeks,          s.latencyFrames,
      s.decodeTicks,  directoryReads(), directoryFailures(),
      directorySeekSectors()};
  for (unsigned i = 0; i < 24; ++i) row[i] = values[i];
}

void writeAuditTelemetry(volatile unsigned* row) {
  if (!row) return;
  const StreamStats& s = worldStats();
  unsigned offset = 0;
  auto copy = [&](const auto& values) {
    for (const auto value : values) row[offset++] = value;
  };
  copy(s.attemptsByLevel);
  copy(s.uniqueByLevel);
  copy(s.repeatByLevel);
  copy(s.hitsByLevel);
  copy(s.missesByLevel);
  copy(s.completedByLevel);
  copy(s.attemptsByReason);
  copy(s.repeatsByReason);
  copy(s.completedByReason);
  copy(s.uniqueByReasonLevel);
  copy(s.repeatByReasonLevel);
  copy(s.queueFramesByLevel);
  copy(s.latencyFramesByLevel);
  copy(s.queueFramesByReason);
  copy(s.latencyFramesByReason);
  row[offset++] = s.metadataMisses;
  row[offset++] = s.requestRejections;
  row[offset++] = s.auditDedupOverflows;
  row[offset++] = s.auditedTransfers;
  row[offset++] = s.observedTransferFrames;
}

void setAuditEnabled(bool enabled) {
  if (world) world->setAuditEnabled(enabled);
}

bool auditEnabled() { return world && world->auditEnabled(); }

void configureDiscTest(unsigned extraFrames, unsigned failEvery) {
  if (world) world->configureDiscTest(extraFrames, failEvery);
}

void setPrefetchEnabled(bool enabled) { prefetch = enabled; }
bool prefetchEnabled() { return prefetch; }

}  // namespace streaming
