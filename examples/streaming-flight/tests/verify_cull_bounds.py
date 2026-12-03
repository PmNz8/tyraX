"""Verify the streaming world's frustum bounds against the original bake and morphed surfaces."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "authoring/pages"))
import bake_world as pack


def verify(raw_path, root_path):
    root = root_path.read_bytes()
    header = pack.HEADER.unpack_from(root)
    if header[:6] != (pack.MAGIC, 3, 16384, 1024, 129, 128):
        raise ValueError("Unexpected world format")
    offset = pack.HEADER.size + header[7] * 4
    coarse = np.frombuffer(root, "<u2", 129**2, offset).reshape(129, 129)
    bounds = np.frombuffer(root, "<u2", 128**2 * 2, offset + coarse.nbytes).reshape(128, 128, 2)
    source = np.memmap(raw_path, "<u2", "r", shape=(pack.SIDE, pack.SIDE))
    for z in range(128):
        band = source[128*z:128*(z+1)+1]
        for x in range(128):
            tile = band[:, 128*x:128*(x+1)+1]
            assert tuple(bounds[z, x]) == (tile.min(), tile.max()), (x, z)
    axis = np.minimum(np.arange(129)*128, pack.SIDE-1)
    assert np.array_equal(coarse, source[np.ix_(axis, axis)])

    levels = [None] * 8
    levels[4] = bounds
    for level in range(5, 8):
        lo, hi = levels[level-1].transpose(2, 0, 1)
        side = lo.shape[0] // 2
        levels[level] = np.stack((lo.reshape(side, 2, side, 2).min((1, 3)),
                                  hi.reshape(side, 2, side, 2).max((1, 3))), axis=2)
    rng = np.random.default_rng(12864)
    # Follow random branches through every root. Interpolate the actually
    # displayed parent triangles, including accumulated morphs at all depths.
    u, v = np.meshgrid(np.arange(9, dtype=np.float32) / 2,
                       np.arange(9, dtype=np.float32) / 2)
    vertices = 0
    for rz in range(16):
        for rx in range(16):
            px, pz = rx, rz
            parent_grid = None
            for level in reversed(range(8)):
                step = 1 << level
                xs = np.minimum((8*px + np.arange(9)) * step, pack.SIDE-1)
                zs = np.minimum((8*pz + np.arange(9)) * step, pack.SIDE-1)
                grid = np.asarray(source[np.ix_(zs, xs)], np.float32)
                if parent_grid is not None:
                    u0 = u + 4*(px & 1)
                    v0 = v + 4*(pz & 1)
                    ix, iz = np.minimum(u0.astype(int), 7), np.minimum(v0.astype(int), 7)
                    fx, fz = (u0 - ix).astype(np.float32), (v0 - iz).astype(np.float32)
                    a, b = parent_grid[iz, ix], parent_grid[iz, ix+1]
                    c, d = parent_grid[iz+1, ix], parent_grid[iz+1, ix+1]
                    parent = np.where(fx+fz <= 1, a+(b-a)*fx+(c-a)*fz, d+(c-d)*(1-fx)+(b-d)*(1-fz))
                    weights = rng.integers(0, 1025, size=4)
                    wx, wz = u/4, v/4
                    weight = ((1-wz)*((1-wx)*weights[0]+wx*weights[1]) +
                              wz*((1-wx)*weights[2]+wx*weights[3])) / 1024
                    grid = (parent + (grid-parent)*weight).astype(np.float32)
                locality = max(0, 4-level)
                lo, hi = levels[max(4, level)][pz >> locality, px >> locality]
                # The runtime allows 0.1 m. This check is stricter (0.001 m).
                epsilon = 0.001 * 65535 / 840
                assert grid.min() >= float(lo)-epsilon and grid.max() <= float(hi)+epsilon, (level, px, pz)
                vertices += grid.size
                parent_grid = grid
                px, pz = 2*px + int(rng.integers(2)), 2*pz + int(rng.integers(2))
    return {"verified_64m_envelopes": 128**2, "verified_horizon_samples": int(coarse.size),
            "morphed_chain_vertex_checks": vertices, "map_width_m": 8192, "padding_m": 0.1}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("raw", type=Path)
    p.add_argument("root", type=Path)
    args = p.parse_args()
    print(json.dumps(verify(args.raw, args.root), indent=2))
