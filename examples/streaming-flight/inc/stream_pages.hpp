#pragma once

#include <cstddef>
#include <cstdint>

namespace streaming {

constexpr std::uint32_t kPageCells = 64;
// 64 cells have 65 lattice points; one sample of halo is kept on either side.
constexpr std::uint32_t kPageSamples = kPageCells + 3;
constexpr std::uint32_t kPageSampleCount = kPageSamples * kPageSamples;
constexpr std::uint32_t kPageRawBytes = kPageSampleCount * sizeof(std::uint16_t);
constexpr std::uint32_t kSectorBytes = 2048;
constexpr std::uint32_t kReadGroupBytes = 64 * 1024;
// The decoder yields after this many samples so a large page never monopolises
// one frame.  This is deliberately public for host acceptance tests and HUD
// budget documentation.
constexpr std::uint32_t kDecodeBudgetSamples = 768;

// The level is part of the key: the same x/z page coordinate can be resident
// for several terrain levels at once.
struct PageKey {
  std::uint8_t level = 0;
  std::uint16_t x = 0;
  std::uint16_t z = 0;
  bool operator==(const PageKey&) const = default;
};

struct PageLevel {
  std::uint16_t level = 0;
  std::uint32_t width = 0;
  std::uint32_t height = 0;
  std::uint32_t pagesX = 0;
  std::uint32_t pagesZ = 0;
  std::uint32_t recordStart = 0;
  std::uint32_t recordCount = 0;
  // Distance between samples in this level, in LOD0 sample steps.
  std::uint32_t sampleStep = 1;
};

struct PageRecord {
  // The encoded bytes stay inside one 64 KiB-aligned read group.
  std::uint32_t offset = 0;
  std::uint32_t encodedBytes = 0;
  std::uint32_t rawBytes = 0;
  std::uint32_t crc32 = 0;
  std::uint32_t flags = 0;
  std::uint16_t minimum = 0;
  std::uint16_t maximum = 0;
};

struct PageManifest {
  std::uint32_t levelCount = 0;
  std::uint32_t recordCount = 0;
  std::uint32_t pageCells = kPageCells;
  std::uint32_t payloadOffset = 0;
  std::uint32_t payloadBytes = 0;
  const PageLevel* levels = nullptr;
  const PageRecord* records = nullptr;
  // Optional directory-backed lookup. It is useful when the per-page table
  // is itself streamed in regional pieces; the returned record must remain
  // valid until the next lookup call completes.
  const PageRecord* (*lookup)(PageKey key) = nullptr;

  bool valid() const;
  const PageLevel* findLevel(std::uint8_t level) const;
  const PageRecord* find(PageKey key) const;
};

enum class PageState : std::uint8_t { Missing, Queued, Reading, Decoding, Ready, Error };

struct PageSample {
  float height = 0.0F;
  std::uint16_t source = 0;
  bool exact = false;
};

struct PageRange {
  std::uint16_t minimum = 0;
  std::uint16_t maximum = 0;
  bool exact = false;
};

// Request attribution is kept with the page request, not inferred from its
// priority later. A visible terrain page and a collision page can have the
// same priority while having very different consequences when the queue is
// full.
enum class RequestReason : std::uint8_t {
  Render = 0,
  Collision = 1,
  Prefetch = 2,
  Metadata = 3,
  Unknown = 4,
  Count = 5,
};

constexpr std::size_t kStreamLevelCount = 7;
constexpr std::size_t kRequestReasonCount =
    static_cast<std::size_t>(RequestReason::Count);

// Counters are cumulative for the lifetime of a PageCache. They intentionally
// include both successful and failed work, making an ISO fault/latency test
// visible without a debugger.
struct StreamStats {
  std::uint32_t frames = 0;
  std::uint32_t requests = 0;
  std::uint32_t cacheHits = 0;
  std::uint32_t cacheMisses = 0;
  std::uint32_t completed = 0;
  std::uint32_t failures = 0;
  std::uint32_t bytesRead = 0;
  std::uint32_t usefulBytes = 0;
  std::uint32_t reads = 0;
  std::uint32_t groupReuses = 0;
  std::uint32_t staleRequests = 0;
  std::uint32_t pagesEvicted = 0;
  std::uint32_t maxQueueDepth = 0;
  std::uint32_t queueTicks = 0;
  std::uint32_t queueFrames = 0;
  std::uint32_t decodeTicks = 0;
  std::uint32_t seeks = 0;
  std::uint32_t latencyFrames = 0;
  std::uint32_t late = 0;
  std::uint32_t pins = 0;
  std::uint32_t peakPinned = 0;
  std::uint32_t queueDepth = 0;
  std::uint32_t residentPages = 0;
  // Audit counters are cumulative like the legacy counters above. A request
  // is an attempted page lookup, so a hit, queued duplicate and metadata
  // miss are all represented in attemptsByLevel/reason. uniqueByLevel and
  // repeatByLevel are exact per-frame PageKey counts while the dedup recorder
  // remains below its bounded capacity.
  std::uint32_t attemptsByLevel[kStreamLevelCount]{};
  std::uint32_t uniqueByLevel[kStreamLevelCount]{};
  std::uint32_t repeatByLevel[kStreamLevelCount]{};
  std::uint32_t hitsByLevel[kStreamLevelCount]{};
  std::uint32_t missesByLevel[kStreamLevelCount]{};
  std::uint32_t completedByLevel[kStreamLevelCount]{};
  std::uint32_t attemptsByReason[kRequestReasonCount]{};
  std::uint32_t repeatsByReason[kRequestReasonCount]{};
  std::uint32_t completedByReason[kRequestReasonCount]{};
  // Unique identities are counted within a frame as (PageKey, reason), not
  // inferred from a Missing/Ready state. They remain exact while the bounded
  // per-frame recorder has no overflow.
  std::uint32_t uniqueByReasonLevel[kStreamLevelCount * kRequestReasonCount]{};
  std::uint32_t repeatByReasonLevel[kStreamLevelCount * kRequestReasonCount]{};
  // Queue wait is enqueue -> read start; ready wait is enqueue -> decoded
  // page publication. Both are cumulative frame ticks.
  std::uint32_t queueFramesByLevel[kStreamLevelCount]{};
  std::uint32_t latencyFramesByLevel[kStreamLevelCount]{};
  std::uint32_t queueFramesByReason[kRequestReasonCount]{};
  std::uint32_t latencyFramesByReason[kRequestReasonCount]{};
  std::uint32_t metadataMisses = 0;
  std::uint32_t requestRejections = 0;
  std::uint32_t auditedTransfers = 0, observedTransferFrames = 0;
  std::uint32_t auditDedupOverflows = 0;
};

struct PageSource {
  virtual ~PageSource() = default;
  // byteOffset is absolute inside the aliased file, and byteCount is always
  // one 64 KiB group for the built-in DVD source.
  virtual bool begin(std::uint32_t byteOffset, std::uint32_t byteCount,
                     void* destination) = 0;
  // true means pending; false means complete or failed.
  virtual bool poll() = 0;
  virtual bool failed() const = 0;
  virtual void configureTest(std::uint32_t extraFrames,
                             std::uint32_t failEvery) {
    (void)extraFrames;
    (void)failEvery;
  }
};

// A fixed-size decoded-page cache. request()/requestRegion() only enqueue
// work; tick() observes at most one DVD completion and starts at most one new
// transfer. No method waits for the disc.
class PageCache {
 public:
  static constexpr std::size_t kMaxSlots = 96;
  static constexpr std::size_t kMaxQueue = 64;
  static constexpr std::size_t kAuditFrameRequestCapacity = 512;
  // Separate fixed open-addressed indices keep the hot page lookup below the
  // cache/queue capacities while avoiding EE heap allocation. They are larger
  // than the active sets. Deletions close probe chains after an eviction.
  static constexpr std::size_t kSlotIndexCapacity = 128;
  static constexpr std::size_t kQueueIndexCapacity = 128;

  PageCache() = default;
  ~PageCache();
  PageCache(const PageCache&) = delete;
  PageCache& operator=(const PageCache&) = delete;

  bool open(const PageManifest& manifest, PageSource& source, float worldOrigin,
            float sampleSpacing, float heightOrigin, float heightScale);
  void close();
  bool isOpen() const { return slots_ != nullptr && source_ != nullptr; }
  bool transferActive() const { return readActive_; }
  // The regional index shares the drive. Its service frames still age requests.
  void advanceClock() { ++frame_; ++stats_.frames; }
  void tick(std::uint32_t budgetTicks = 0);

  bool request(PageKey key, std::uint8_t priority, bool pin = false,
               RequestReason reason = RequestReason::Unknown);
  void requestRegion(std::uint8_t level, float minX, float minZ, float maxX,
                     float maxZ, std::uint8_t priority, bool pin = false,
                     RequestReason reason = RequestReason::Unknown);
  void requestRegion(float minX, float minZ, float maxX, float maxZ,
                     std::uint8_t priority, bool pin = false,
                     RequestReason reason = RequestReason::Unknown) {
    requestRegion(0, minX, minZ, maxX, maxZ, priority, pin,
                  reason);
  }
  void pin(PageKey key);
  void unpin(PageKey key);
  void unpinAll();
  PageKey keyForWorld(float worldX, float worldZ,
                      std::uint8_t level = 0) const;
  PageState state(PageKey key) const;
  bool ready(PageKey key) const;
  // Returns the stable decoded page buffer until the next service call or
  // eviction. The first sample is the left/top halo; cell (0,0) is [1,1].
  const std::uint16_t* samples(PageKey key) const;

  // Exact triangle support on the decoded page. The cell diagonal is shared
  // with the renderer; the one-sample halo removes page-edge special cases.
  bool sample(PageKey key, float worldX, float worldZ, PageSample& out) const;
  bool sample(float worldX, float worldZ, PageSample& out) const {
    return sample(keyForWorld(worldX, worldZ), worldX, worldZ, out);
  }
  // Conservative rectangle range. Missing pages use their recorded metadata;
  // exact is false until every intersected page has decoded successfully.
  bool range(std::uint8_t level, float minX, float minZ, float maxX,
             float maxZ, PageRange& out) const;
  bool range(float minX, float minZ, float maxX, float maxZ,
             PageRange& out) const {
    return range(0, minX, minZ, maxX, maxZ, out);
  }
  float heightOrigin() const { return heightOrigin_; }
  float heightScale() const { return heightScale_; }
  float sampleSpacing() const { return sampleSpacing_; }
  // Called only for a required collision/deadline miss.  Optional renderer or
  // camera probes must not call this when a page is simply not resident yet.
  void noteLate() { ++stats_.late; }
  const StreamStats& stats() const { return stats_; }
  // Every open cache allocates all decoded slots up front.  residentBytes()
  // intentionally reports occupancy, while this reports the fixed raw
  // decoded-page allocation (excluding the one read and one decode scratch
  // buffer).
  std::size_t allocatedBytes() const {
    return slots_ ? kMaxSlots * std::size_t(kPageRawBytes) : 0;
  }
  std::size_t residentBytes() const { return residentBytes_; }
  void configureDiscTest(std::uint32_t extraFrames, std::uint32_t failEvery) {
    if (source_) source_->configureTest(extraFrames, failEvery);
  }
  // The audit counters are enabled by default for the controlled audit
  // fixture. Turning them off leaves the page scheduler and legacy telemetry
  // unchanged; the bounded recorder then adds no per-request scan.
  void setAuditEnabled(bool enabled) { auditEnabled_ = enabled; }
  bool auditEnabled() const { return auditEnabled_; }

 private:
  struct Slot;
  struct Request;
  struct AuditFrameRequest {
    PageKey key{};
    RequestReason reason = RequestReason::Unknown;
  };
  struct IndexEntry {
    PageKey key{};
    std::uint8_t value = 0;
    std::uint8_t state = 0;  // 0 empty, 1 occupied
  };
  PageManifest manifest_{};
  PageSource* source_ = nullptr;
  float worldOrigin_ = 0.0F;
  float sampleSpacing_ = 1.0F;
  float heightOrigin_ = 0.0F;
  float heightScale_ = 1.0F;
  Slot* slots_ = nullptr;
  Request* queue_ = nullptr;
  IndexEntry slotIndex_[kSlotIndexCapacity]{};
  IndexEntry queueIndex_[kQueueIndexCapacity]{};
  std::uint8_t* readBuffer_ = nullptr;
  std::uint8_t* decodeBuffer_ = nullptr;
  Slot* activeSlot_ = nullptr;
  std::uint32_t activeOffset_ = 0;
  std::uint32_t activeGroupOffset_ = 0;
  PageRecord activeRecord_{};
  bool activeRecordValid_ = false;
  std::uint32_t cachedGroupOffset_ = 0;
  std::uint32_t lastGroupOffset_ = 0;
  PageRecord decodeRecord_{};
  Slot* decodeSlot_ = nullptr;
  std::uint32_t decodeInput_ = 0;
  std::uint32_t decodeOutput_ = 0;
  std::uint32_t decodeRow_ = 0;
  std::uint32_t decodeColumn_ = 0;
  std::uint16_t decodeValue_ = 0;
  bool cachedGroupValid_ = false;
  bool lastGroupValid_ = false;
  bool readFromCache_ = false;
  bool decodeActive_ = false;
  bool decodeFailed_ = false;
  std::size_t residentBytes_ = 0;
  std::size_t queueDepth_ = 0;
  std::uint32_t pinnedCount_ = 0;
  std::uint32_t frame_ = 0;
  AuditFrameRequest auditFrameRequests_[kAuditFrameRequestCapacity]{};
  std::size_t auditFrameRequestCount_ = 0;
  std::uint32_t auditFrame_ = 0xFFFFFFFFU;
  bool auditEnabled_ = false;
  bool readActive_ = false;
  std::uint32_t transferStartFrame_ = 0;
  StreamStats stats_{};

  Slot* find(PageKey key);
  const Slot* find(PageKey key) const;
  bool enqueue(PageKey key, const PageRecord& record, std::uint8_t priority,
               bool pin, RequestReason reason);
  static std::uint32_t keyHash(PageKey key);
  static int indexLookup(const IndexEntry* index, std::size_t capacity,
                         PageKey key);
  static bool indexInsert(IndexEntry* index, std::size_t capacity,
                          PageKey key, std::uint8_t value);
  static void indexErase(IndexEntry* index, std::size_t capacity, PageKey key);
  bool startNext();
  void finishRead();
  void beginDecode(Slot& slot, const PageRecord& record);
  bool decodeStep(std::uint32_t budgetSamples);
};

// PS2 implementation of PageSource. It starts sceCdRead() and observes
// completion with sceCdSync(1); no caller is allowed to use a blocking sync.
class DvdPageSource final : public PageSource {
 public:
  explicit DvdPageSource(std::uint32_t fileLba = 0) : fileLba_(fileLba) {}
  bool begin(std::uint32_t byteOffset, std::uint32_t byteCount,
             void* destination) override;
  bool poll() override;
  bool failed() const override { return failed_; }
  void configureTest(std::uint32_t extraFrames,
                     std::uint32_t failEvery) override;
  bool busy() const { return busy_; }

 private:
  std::uint32_t fileLba_ = 0;
  std::uint32_t sectors_ = 0;
  std::uint32_t transferCount_ = 0;
  std::uint32_t delayedFrames_ = 0;
  std::uint32_t testExtraFrames_ = 0;
  std::uint32_t testFailEvery_ = 0;
  bool busy_ = false;
  bool failed_ = false;
};

std::uint32_t crc32(const void* bytes, std::size_t count);

// Optional regional-directory hooks. The default weak implementations are
// no-ops; the DVD world bootstrap supplies strong definitions when metadata
// is itself loaded in pages.
void requestDirectory(PageKey key, unsigned priority);
unsigned directoryReads();
unsigned directoryFailures();
unsigned directoryReadErrors();
unsigned directoryCrcErrors();
unsigned directorySeekSectors();
unsigned residentWorldMetadataBytes();

// Small world-facing adapter used by flight and the renderer. The executable
// binds the same PageCache once with bindWorld(); all callers then share its
// pages, pins and telemetry.
void bindWorld(PageCache* cache);
PageCache* worldCache();
bool openWorld();
void beginWorldFrame(float seconds);
void requestGround(float worldX, float worldZ, unsigned priority, bool pin);
bool exactGround(float worldX, float worldZ, float& metres);
float coarseGround(float worldX, float worldZ);
float ceiling(float minX, float minZ, float maxX, float maxZ);
void serviceWorld();
const StreamStats& worldStats();
// Writes at most 24 cumulative DWORDs in this fixed order:
// frames, requests, hits, misses, completed, failures, bytesRead,
// usefulBytes, reads, groupReuses, queueDepth, maxQueueDepth, residentPages, pins,
// peakPinned, pagesEvicted, staleRequests, late, seeks, latencyFrames,
// decodeTicks, directoryReads, directoryFailures, directorySeekSectors.
void writeTelemetry(volatile unsigned* row);
// Writes the extended LOD-audit snapshot. The first six groups of seven words
// are attempts, unique, repeats, cache hits, cache misses and completions per
// page level. The next three groups of five are attempts, repeats and
// completions per RequestReason. Two 7x5 groups follow for unique/repeat
// (level, reason) identities, then queue-wait/ready-wait frame groups per
// level and reason, metadata misses, queue rejections and the bounded
// per-frame dedup overflow count.
constexpr unsigned kAuditTelemetryWords =
    static_cast<unsigned>(kStreamLevelCount * 6U +
                          kRequestReasonCount * 3U +
                          kStreamLevelCount * kRequestReasonCount * 2U +
                          kStreamLevelCount * 2U + kRequestReasonCount * 2U +
                          5U);
void writeAuditTelemetry(volatile unsigned* row);
void setAuditEnabled(bool enabled);
bool auditEnabled();
void configureDiscTest(unsigned extraFrames, unsigned failEvery);
void setPrefetchEnabled(bool enabled);
bool prefetchEnabled();

}  // namespace streaming
