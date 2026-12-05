"""Compute storage capacities for an 8 km R16 model using measured R16 record costs."""
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument("out",type=Path);a=p.parse_args()
area=8192; leaf=32; depth=8
nodes=sum(4**d for d in range(depth+1));tile_nodes=sum(4**d for d in range(6))
model=dict(worldMetres=area,sourceStepMetres=2,nodes=nodes,fullIndexIncludingHeader=32+80*nodes,
    fullEmbeddedCollisionBytes=(area//2+1)**2*4,
    exampleDirectory=dict(globalNodes=sum(4**d for d in range(4)),entryBytes=80),
    fourLocalFullCatalogs=4*(32+80*tile_nodes),
    nineCollisionPages65x65=9*65*65*4,
    all64TileRootExpandedBytes=64*597*32,allTileRootDescriptors=64,
    status="Capacity arithmetic for a 64-tile forest; no 8 km map, rendering, optical performance or correctness claim. Local catalogs include duplicated tile-root metadata.")
a.out.write_text(json.dumps(model,indent=2)+"\n")

