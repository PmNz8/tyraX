# Resident terrain selection

The header `qcut.hpp` reads the node layout defined in [the QDV1 converter](pack/README.md). `Cut<N>::reset` installs the complete breadth-first tree and publishes the resident root. The game validates the binary index and makes the root ready first. All selector storage has compile-time capacity. A traversal visits the relevant descendants, with direct child access from the parent ID.

`plan(view, limits, frame, memoryPressure)` computes the desired quality cut independently of residency. It prunes traversal AABBs against closed X/Z exposure bounds, optional X/Z radius and the camera planes. An inherited plane mask avoids repeating fully accepted tests. Publication decisions use focal length in pixels, sampled error in metres and the 3D distance to the traversal AABB with a 0.1 m denominator floor. The initial split and merge thresholds are 1.2 and 0.8 times the quality target. A separate predicted-eye sphere admits low-priority offscreen requests. Camera orientation, height and availability can change without horizontal motion.

The published cut always covers the complete map. `draw` submits only visible published leaves and tests final draw bounds. Triangle, record, bag and package caps apply to prospective visible submissions. After a sudden turn, a previously legal cut can temporarily exceed the visible cap. The planner records this before publication and prefers a nonincreasing-cost merge. It preserves current geometry until its parent is ready. A single resident root remains available even if it exceeds a user-supplied cap.

A separate admission limit counts the whole published cut's block-rounded positions and colours, the pinned root, the four incoming children and a reserve for reloading the largest intermediate parent. The default 3 MiB stream arena, two 16-byte streams and 32-record allocation unit match the experimental game. Resident inactive buffers, renderer leases and fragmentation still have to pass the real allocator. A budget-driven quality trade coarsens a lower-benefit subdivision only when its saved visible work and stream bytes fund the specific waiting split. It also checks that the waiting region will remain published. The stationary replay holds four archived cameras for 500 frames and checks for zero publications in the final 100 frames. Its counters distinguish visible budget and stream admission failures.

Every request returned by `plan` carries a parent ID, old and new node IDs, a publication revision and a plan epoch. `publish` checks the current old cut and verifies all new nodes via the caller's ready predicate before replacing the entire quartet. A refreshed plan invalidates the previous decision even at unchanged publication revision. Existing, still useful reads belong to the stream store and retain their node and slot-generation identities. A change of publication never authorizes reuse of a renderer buffer still referenced by DMA.

## Host verification

```sh
c++ -std=c++17 -Wall -Wextra -Werror -pedantic -O2 test_qcut.cpp -o test_qcut
./test_qcut
c++ -std=c++17 -Wall -Wextra -Werror -pedantic -O2 replay_qcut.cpp -o replay_qcut
python replay_cuts.py ./replay_qcut route-windows.csv.gz packed_E32 packed_E64 results
```

The small fixture checks atomic full-quartet publication, missing intermediate parents, retarget rejection, RAM pressure on the waiting split's ancestry, change of yaw, hysteresis, altitude, OUT and EDGE planes, radius and prefetch. The replay uses the archived moving cameras, their rounded retention envelope, 448-square render dimensions, FOV 60 degrees, projection aspect 512/448, 0.1 m near and 51200 m far. The entire native retention envelope is a conservative exposure bound for this host diagnostic.

The replay reads actual packed positions, checks payload CRCs and reserves 32 bytes per resident record. It retains the root, simulates a three-frame retirement, and reserves space for a merge. It checks every finest region for exactly one published owner in every retained frame. The two availability profiles use immediate preparation and three unchanged frames before preparation. These are deterministic host control cases. The CSV records denied work, retargets, publications, coarser-than-desired visible bags, turnover and peak stream storage. It includes all frames for both routes, 10k/15k triangle caps and both export sizes. Native timing, actual DVD latency, renderer clipping and real EE DMA leases are tested separately in the game.
