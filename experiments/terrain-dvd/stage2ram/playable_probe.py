"""Read the sampled playable RAM and snapshot its installed IOP modules."""
import csv
import hashlib
import inspect
import json
import os
from pathlib import Path
import struct
import time

def sequence(proc,pine,symbols,output,cfg):
    from disc_pine import elf_symbol
    addr=elf_symbol(symbols,"qfree_mailbox")
    end=time.monotonic()+300
    while time.monotonic()<end:
        magic,state,size,ptr=struct.unpack("<4I",pine.read(addr,16))
        if magic==0x32465251 and state==1:break
        if proc.poll() is not None:raise RuntimeError("guest exited")
        time.sleep(.25)
    else:raise RuntimeError("free-memory probe timed out")
    assert size==32*9*4 and 0x80000<=ptr<(32<<20)-size
    payload=pine.read(ptr,size)
    assert (magic,state,size,ptr)==struct.unpack("<4I",pine.read(addr,16))
    (output/"headroom.bin").write_bytes(payload)
    rows=list(struct.iter_unpack("<9I",payload))
    assert [r[0] for r in rows]==list(range(64,2049,64)) and all(r[4]==5 for r in rows)
    with (output/"headroom.csv").open("w",newline="") as f:
        csvout=csv.writer(f);csvout.writerow("frame freeEE freeGS sampledMinEE stage bags reads publishes records".split());csvout.writerows(rows)
    kit=Path(os.environ["TYRAX_STAGE1"])
    src=(kit/"controls/iop_inventory.py").read_text()
    start=src.index("    deadline=time.monotonic()+120")
    stop=src.index("    def packet",start)
    src=src[:start]+'    log=(output/"emulog.txt").read_text(errors="replace")\n'+src[stop:]
    ns={}
    exec(compile(src,"frozen_iop_inventory_after_observed_game_frames","exec"),ns)
    inv=ns["sequence"](proc,pine,symbols,output,cfg)
    return dict(samples=len(rows),minFreeEE=min(r[1] for r in rows),minFreeGS=min(r[2] for r in rows),
                sha256=hashlib.sha256(payload).hexdigest(),iop=inv)
