"""Cold-boot an optical image, run a continuous guest route and record every frame via PINE."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import socket
import struct
import subprocess
import time

ROOT=Path(__file__).resolve().parents[3]
LEGACY_COLS=139
AUDIT_LEVELS=range(7)
AUDIT_REASONS=("render","collision","prefetch","metadata","unknown")
AUDIT_WORDS=(7*6)+(5*3)+(7*5*2)+(7*2)+(5*2)+5
CONFIG_WORDS=15
PLAN_WORDS=86
COLS=LEGACY_COLS+AUDIT_WORDS+CONFIG_WORDS+PLAN_WORDS
PLAN_LEVELS=range(8)
CULL_FIELDS=("cull_walk","cull_tests","cull_outside","cull_inside",
             "cull_intersect","hash_masks","hash_corners","hash_draw",
             "hash_revisions","hash_weights","hash_surface",
             "quality_sample","quality_vertices")
AUDIT_PHASES={
    4: (("warm-high",0,12),("settled-high",12,16),
        ("fixed-eye-turn",16,20),("high-fast-outward",20,26),
        ("high-fast-return",26,32),("high-repeat",32,38),
        ("high-repeat-return",38,44),("high-slow",44,68),
        ("short-no-io",68,78),("slope-descent",78,86),
        ("low-settle",86,96)),
    5: (("warm-high",0,12),("settled-high",12,16),
        ("fixed-eye-turn",16,20),("high-fast-outward",20,26),
        ("high-fast-return",26,32),("high-repeat",32,38)),
}
RING=128
FIELDS=("frame seq route_frame mode hz period ticks present seconds duration x y z yaw pitch "
        "agl wanted speed limit braking minimum flags triangles native morph pack recycle fences "
        "fence_ticks select_ticks draw_ticks bank_bytes asset_bytes").split()
FIELDS += [f"selected{i}" for i in range(8)]+[f"drawn{i}" for i in range(8)]
FIELDS += "heap_base arena_peak stack_reserved stack_peak thread_stacks reserve gs_free".split()
FIELDS += [f"dvd{i}" for i in range(24)]+[f"geometry{i}" for i in range(16)]
FIELDS += "previous_wait previous_full_work vif_bytes retained_bytes".split()
FIELDS += "queue_ticks eye_x_bits eye_y_bits eye_z_bits aim_x_bits aim_y_bits aim_z_bits page_bytes".split()
FIELDS += ["cache_allocation","reservation_errors"]+[f"ideal{i}" for i in range(8)]+["queue_frames","fine_requests"]
FIELDS += "native_ticks morph_ticks pack_ticks optical_ticks".split()
FIELDS += "retained_hits retained_builds".split()
FIELDS += "pad_axes pad_buttons".split()
FIELDS += ["iop_largest_free_boot"]
FIELDS += "disc_type directory_read_errors directory_crc_errors".split()
FIELDS += "planner_ticks logical_bytes logical_slots detail_deferred".split()
FIELDS += "effective_outer effective_horizon".split()
FIELDS += ["trial_setup_ticks"]
for _name in ("attempts","unique","repeat","hits","misses","completed"):
    FIELDS += [f"audit_{_name}_l{i}" for i in AUDIT_LEVELS]
for _name in ("attempts","repeats","completed"):
    FIELDS += [f"audit_{_name}_{reason}" for reason in AUDIT_REASONS]
for _name in ("unique","repeat"):
    FIELDS += [f"audit_{_name}_l{i}_{reason}"
               for i in AUDIT_LEVELS for reason in AUDIT_REASONS]
for _name in ("queue_frames","latency_frames"):
    FIELDS += [f"audit_{_name}_l{i}" for i in AUDIT_LEVELS]
for _name in ("queue_frames","latency_frames"):
    FIELDS += [f"audit_{_name}_{reason}" for reason in AUDIT_REASONS]
FIELDS += "audit_metadata_misses audit_request_rejections audit_dedup_overflows".split()
FIELDS += "audit_transfers_polled audit_transfer_frames".split()
FIELDS += "lod_range_steps lod_enabled_levels lod_logical_slots lod_expanded_slots lod_max_visible lod_prepare_budget_ticks".split()
FIELDS += [f"lod_split{i}_mm" for i in range(8)]
FIELDS += ["lod_diagnostic_min"]
FIELDS += [f"plan_phase_{name}_ticks" for name in
           ("root_order","ideal","admission","balance_sort",
            "balance_neighbors","corner_sort","corner_neighbors",
            "finalize")]
FIELDS += [f"plan_distance_calls_{name}" for name in
           ("root_order","ideal","admission","balance_sort",
            "balance_neighbors","corner_sort","corner_neighbors",
            "finalize")]
FIELDS += [f"plan_ideal_visits_l{i}" for i in PLAN_LEVELS]
FIELDS += ["plan_pending_pops"]
FIELDS += [f"plan_candidate_tests_l{i}" for i in PLAN_LEVELS]
FIELDS += [f"plan_accepted_nodes_l{i}" for i in PLAN_LEVELS]
FIELDS += [f"plan_ready_tests_l{i}" for i in PLAN_LEVELS]
FIELDS += [f"plan_ready_misses_l{i}" for i in PLAN_LEVELS]
FIELDS += [f"plan_ready_ticks_l{i}" for i in PLAN_LEVELS]
FIELDS += "plan_budget_rejects plan_outside_split_rejects plan_balance_rounds plan_balance_targets plan_balance_leaves plan_balance_edges plan_raw_nodes plan_leaf_count plan_active_nodes plan_balance_reused prepare_ticks prepare_calls prepare_failures prepare_no_progress prepare_root_visits prepare_trimmed prepare_slot_rejects prepare_fresh prepare_refresh pending_retries plan_publications".split()
assert len(FIELDS)==COLS
# The frozen pre-corner-instrumentation fixture has the same row prefix but
# six planner phases instead of eight.  Keep its CSV labels exact rather than
# silently assigning the new names to the old words.
LEGACY_FIELDS=[name for name in FIELDS if name not in {
    "plan_phase_corner_sort_ticks", "plan_phase_corner_neighbors_ticks",
    "plan_distance_calls_corner_sort", "plan_distance_calls_corner_neighbors",
}]
assert len(LEGACY_FIELDS)==LEGACY_COLS+AUDIT_WORDS+CONFIG_WORDS+82


def exact(sock, size):
    data=bytearray()
    while len(data)<size:
        part=sock.recv(size-len(data))
        if not part:
            raise ConnectionError("Guest PINE socket closed")
        data.extend(part)
    return data


def request(sock, packet):
    sock.sendall(struct.pack("<I",len(packet)+4)+packet)
    size,=struct.unpack("<I",exact(sock,4))
    data=exact(sock,size-4)
    if not data or data[0]:
        raise RuntimeError("PCSX2 rejected the PINE request")
    return data[1:]


def read(sock, base, n=1):
    block=request(sock,b"".join(struct.pack("<BI",2,base+i*4) for i in range(n)))
    return struct.unpack("<"+"I"*n,block)


def parameters(sock, base, args, command_words):
    cmd=read(sock,base)[0]+1
    flags=(args.mode,args.rate,int(args.reserve),args.outer,args.horizon,args.delay,args.fail,
           int(args.no_prefetch))
    if args.recover_after or args.arena_log:
        flags+= (round(args.rate*args.recover_after),)
    if args.arena_log:
        flags+=(1,)
    values=list(flags)
    # Preserve the fixed legacy positions for recover-after and arena-log
    # even when those optional controls are not requested.
    values += [0] * (10-len(values))
    # Extension words are appended after the original eleven-word command
    # ABI. Old ELFs remain usable: only write a value when the symbol exports
    # that word, otherwise the guest sees its legacy defaults.
    if command_words >= 13:
        values += [round(args.route_start*1000), round(args.route_scale*1000)]
    if command_words >= 14:
        values += [args.diagnostic_flags]
    if command_words >= 15:
        values += [args.turn_rate_mdeg]
    if command_words >= 16:
        values += [int(args.audit)]
    values=values[:max(0,command_words-1)]
    request(sock,b"".join(struct.pack("<BII",6,base+4*(i+1),v & 0xffffffff)
                             for i,v in enumerate(values))
            +struct.pack("<BII",6,base,cmd))
    return cmd


def symbols(nm, elf):
    out=subprocess.check_output([nm,"-S","-n",elf],encoding="utf-8",errors="replace")
    wanted={"flightCmd","flightRows","flightReady","flightPublished","flightBootTicks"}
    optional={"flightCullRows"}
    table={}
    for line in out.splitlines():
        words=line.split()
        if len(words)==4 and words[-1] in wanted|optional:
            table[words[-1]]=int(words[0],16)
            if words[-1]=="flightRows":
                table["columns"]=int(words[1],16)//(RING*4)
            if words[-1]=="flightCmd":
                table["command_words"]=int(words[1],16)//4
            if words[-1]=="flightCullRows":
                table["cull_words"]=int(words[1],16)//(RING*4)
    if not wanted<=table.keys():
        raise ValueError(f"Missing guest symbols: {wanted-table.keys()}")
    return table


def phase_definition(args):
    """Return reproducible half-open frame windows for audit routes."""
    phases=AUDIT_PHASES.get(args.mode)
    if phases:
        return {
            "kind":"route-clock",
            "sample_rate_hz":args.rate,
            "interval_alignment":"row [start,end) uses the next row for work/period; stage counters are from the preceding row",
            "windows":[{"name":name,"start_s":start,"end_s":end,
                        "start_frame":round(start*args.rate),
                        "end_frame":round(end*args.rate)}
                       for name,start,end in phases],
        }
    return {
        "kind":"agl-buckets",
        "interval_alignment":"row [start,end) uses the next row for work/period; stage counters are from the preceding row",
        "labels":{"warm-high":"agl > 100 m",
                  "high-core":"agl > 300 m",
                  "transition-high":"32 m < agl <= 100 m"},
    }


def record(proc,args,syms,destination):
    cols=syms["columns"]
    if not 100<=cols<=len(FIELDS):
        raise ValueError(f"Unknown guest telemetry width {cols}")
    if cols==len(FIELDS):
        row_fields=FIELDS
    elif cols==len(LEGACY_FIELDS):
        row_fields=LEGACY_FIELDS
    else:
        raise ValueError(f"Unsupported guest telemetry width {cols}; expected {len(LEGACY_FIELDS)} or {len(FIELDS)}")
    cull_words=syms.get("cull_words",0) if args.audit else 0
    if cull_words not in (0,len(CULL_FIELDS)+1):
        raise ValueError(f"Unknown flightCullRows width {cull_words}")
    start=time.monotonic()
    deadline=start+args.timeout
    sock=None
    while time.monotonic()<deadline and proc.poll() is None:
        try:
            if not sock:
                sock=socket.create_connection(("127.0.0.1",args.port),1)
                sock.settimeout(8)
            if read(sock,syms["flightReady"])[0]==1:
                break
        except (OSError,ValueError,RuntimeError,struct.error):
            if sock:
                sock.close()
            sock=None
        time.sleep(.15)
    else:
        raise RuntimeError(f"No ready optical game (emulator exit {proc.poll()}); see {destination / 'boot.log'}")
    startup=dict(host_seconds_to_ready=round(time.monotonic()-start,3),
                 guest_scene_ticks=read(sock,syms["flightBootTicks"])[0])
    next_frame=read(sock,syms["flightPublished"])[0]+1
    seq=parameters(sock,syms["flightCmd"],args,
                   syms.get("command_words",11))
    stop_frame=None
    seen=0
    last_progress=time.monotonic()
    with sock,(destination/"frames.csv").open("w",newline="",encoding="ascii") as stream:
        writer=csv.writer(stream)
        writer.writerow(row_fields[:cols]+(list(CULL_FIELDS) if cull_words else []))
        while stop_frame is None or seen<stop_frame:
            if proc.poll() is not None or time.monotonic()-last_progress>args.timeout:
                raise RuntimeError(f"Guest stopped publishing during run, last trial frame {seen-1}")
            head,=read(sock,syms["flightPublished"])
            if head-next_frame>=RING-1:
                raise RuntimeError("PINE capture overran its ring")
            if head<next_frame:
                time.sleep(.02)
                continue
            length=min(12,head-next_frame+1,RING-next_frame%RING)
            values=read(sock,syms["flightRows"]+4*cols*(next_frame%RING),length*cols)
            cull_values=()
            if cull_words:
                cull_values=read(sock,syms["flightCullRows"]+
                                 4*cull_words*(next_frame%RING),length*cull_words)
            for off in range(length):
                row=list(values[off*cols:(off+1)*cols])
                if row[0]!=next_frame+off:
                    raise ValueError(f"Guest overwrote frame {next_frame+off} during read")
                if row[1]!=seq:
                    continue
                if row[2]!=seen:
                    raise ValueError(f"Missing trial frame {seen}, got {row[2]}")
                if cols>=138 and row[136:138]!=[args.outer,args.horizon]:
                    raise ValueError(f"Guest uses different terrain ranges: {row[136:138]}")
                row[8:21]=struct.unpack("<13f",struct.pack("<13I",*row[8:21]))
                if stop_frame is None:
                    if cols>=139:
                        startup["trial_setup_ms"]=round(row[138]/294912,3)
                    seconds=args.seconds if args.seconds else row[9]*args.laps
                    stop_frame=int(round(args.rate*seconds))+1
                extra=[]
                if cull_words:
                    cull=list(cull_values[off*cull_words:(off+1)*cull_words])
                    if cull[0] != row[0]:
                        raise ValueError(f"Cull row frame {cull[0]} != main frame {row[0]}")
                    extra=cull[1:]
                writer.writerow(row+extra)
                seen+=1
                if seen>=stop_frame:
                    break
            next_frame+=length
            last_progress=time.monotonic()
    return dict(**startup,frames=seen,host_seconds=round(time.monotonic()-start,2))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iso",type=Path)
    parser.add_argument("destination",type=Path)
    parser.add_argument("--emulator",type=Path,default=ROOT/".tyrax-tools/streaming/player/pcsx2-qt.exe")
    parser.add_argument("--nm",type=Path,default=ROOT/".tyrax-tools/data/tyra-editor/toolchain/ps2dev/ee/bin/mips64r5900el-ps2-elf-nm.exe")
    parser.add_argument("--elf",type=Path)
    parser.add_argument("--port",type=int,default=28961)
    parser.add_argument("--mode",type=int,choices=(0,1,2,3,4,5),default=1,help="0 physical pad, 1 fixed replay, 2 controlled flight, 3 stationary, 4 diagnostic eye route, 5 natural/forced L7 route")
    parser.add_argument("--rate",type=int,choices=(30,60),default=30)
    parser.add_argument("--reserve",action="store_true")
    parser.add_argument("--outer",type=int,default=1024)
    parser.add_argument("--horizon",type=int,default=4096)
    parser.add_argument("--delay",type=int,default=0)
    parser.add_argument("--fail",type=int,default=0)
    parser.add_argument("--recover-after",type=float,default=0,help="clear optical fault injection after these guest seconds")
    parser.add_argument("--arena-log",action="store_true",help="enable the engine's periodic synchronous frame-arena report for a comparison")
    parser.add_argument("--no-prefetch",action="store_true")
    parser.add_argument("--laps",type=int,default=2)
    parser.add_argument("--seconds",type=float,default=0)
    parser.add_argument("--timeout",type=float,default=180)
    parser.add_argument("--route-start",type=float,default=0,
                        help="route seconds at the first trial frame")
    parser.add_argument("--route-scale",type=float,default=1,
                        help="route-time multiplier (1 keeps the original path speed)")
    parser.add_argument("--diagnostic-flags",type=int,default=0,
                        help="guest diagnostic bit mask; ignored by legacy ELFs")
    parser.add_argument("--turn-rate-mdeg",type=int,default=0,
                        help="diagnostic camera turn rate in millidegrees/s")
    parser.add_argument("--no-audit",dest="audit",action="store_false",
                        help="disable bounded page-audit counters")
    parser.set_defaults(audit=True)
    args=parser.parse_args()
    iso=args.iso.resolve(strict=True)
    elf=args.elf or next((iso.parent/"bin").glob("*.elf.sym"))
    syms=symbols(args.nm,elf)
    dest=args.destination.resolve()
    dest.mkdir(parents=True,exist_ok=True)
    # Refuse to attach to a user's emulator which already owns this port.
    with socket.socket() as test:
        test.settimeout(.3)
        if test.connect_ex(("127.0.0.1",args.port))==0:
            raise RuntimeError(f"PINE port {args.port} already in use")
    cmd=[str(args.emulator.resolve(strict=True)),"-batch","-fastboot","-nofullscreen",
         "-logfile",str(dest/"boot.log"),str(iso)]
    proc=subprocess.Popen(cmd,cwd=args.emulator.resolve().parent,stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL)
    try:
        meta=record(proc,args,syms,dest)
        meta["guest_columns"]=syms["columns"]
        meta["guest_command_words"]=syms.get("command_words",11)
        meta["guest_cull_words"]=syms.get("cull_words",0)
        if syms["columns"]==len(FIELDS):
            meta["main_row_schema"]=FIELDS
        elif syms["columns"]==len(LEGACY_FIELDS):
            meta["main_row_schema"]=LEGACY_FIELDS
        else:
            raise ValueError(f"Unsupported guest telemetry width {syms['columns']}")
        meta["cull_row_schema"]=list(CULL_FIELDS) if syms.get("cull_words",0) else []
        meta["phase_definition"]=phase_definition(args)
        meta.update({k:v for k,v in vars(args).items() if isinstance(v,(str,float,int,bool))})
        with iso.open("rb") as stream:
            meta["iso_sha256"]=hashlib.file_digest(stream,"sha256").hexdigest()
        (dest/"run.json").write_text(json.dumps(meta,indent=2)+"\n",encoding="utf-8")
        print(json.dumps(meta))
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=15)


if __name__=="__main__":
    main()
