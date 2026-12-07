"""Reproduce the Stage 4 terrain-DVD experiment from a clean checkout."""
import argparse
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
EXPERIMENT = HERE.parent
REPO = EXPERIMENT.parents[1]
FIXTURES = HERE / "fixtures"
GUEST_ELFS = {
    "final": "12baa0dbd7bb2e44ef801b8ed65f0f70861c4cfd962129d7d391b681b557af57",
    "S2b": "5eb8fb2be8ab291a12320fc76a0e80ee233f00bcb756b9ef1ef4af949247a6cb",
    "profile-S3b": "2cf70b3296da44ada3066658483d16257f8d4422b7b400c8a74a4ec10d5bacc2",
}


def sha(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")


def call(script, *args):
    cmd = [sys.executable, "-B", str(EXPERIMENT / script), *map(str, args)]
    print(subprocess.list2cmdline(cmd), flush=True)
    subprocess.run(cmd, check=True)


def unpack(inputs, manifest):
    archive = FIXTURES / manifest["archive"]
    if sha(archive) != manifest["archiveSHA256"]:
        raise ValueError(f"Archive checksum mismatch: {archive}")
    expected = manifest["files"]
    if not inputs.exists():
        with tempfile.TemporaryDirectory(dir=inputs.parent) as tmp:
            tree = Path(tmp) / "inputs"
            with tarfile.open(archive, "r|xz") as bundle:
                seen = set()
                for member in bundle:
                    name = PurePosixPath(member.name)
                    if (not member.isfile() or member.name not in expected or
                            name.is_absolute() or ".." in name.parts or "\\" in member.name or
                            ":" in member.name or member.name in seen):
                        raise ValueError(f"Unexpected archive member: {member.name}")
                    path = tree.joinpath(*name.parts)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with bundle.extractfile(member) as src, path.open("xb") as dst:
                        shutil.copyfileobj(src, dst)
                    seen.add(member.name)
            if seen != set(expected):
                raise ValueError("Incomplete fixture archive")
            verify_inputs(tree, expected)
            tree.rename(inputs)
    else:
        verify_inputs(inputs, expected)


def verify_inputs(tree, expected):
    for name, entry in expected.items():
        path = tree / name
        if not path.is_file() or path.stat().st_size != entry["bytes"] or sha(path) != entry["sha256"]:
            raise ValueError(f"Incorrect fixture: {path}")


def ee_runtime_files(directory):
    """The release's cc1plus is a 32-bit Windows executable."""
    for name in ("libisl-23.dll", "libmpc-3.dll"):
        path = directory / name
        if not path.is_file():
            return False
        with path.open("rb") as f:
            if f.read(2) != b"MZ":
                return False
            f.seek(60)
            header = f.read(4)
            if len(header) != 4:
                return False
            f.seek(struct.unpack("<I", header)[0])
            if f.read(6) != struct.pack("<4sH", b"PE", 0x014c):
                return False
    return True


def preserve_partial(build):
    if build.is_dir() and not (build / "manifest.json").is_file():
        saved = Path(tempfile.mkdtemp(dir=build.parent, prefix=build.name + "-interrupted-"))
        build.rename(saved / "partial")
        print(f"Preserved the incomplete build under {saved}", flush=True)


class Experiment:
    def __init__(self, a):
        self.w = a.work.resolve()
        self.w.mkdir(parents=True, exist_ok=True)
        self.inputs = self.w / "inputs"
        self.kit = self.inputs / "kit"
        self.pack = self.inputs / "R16"
        self.s3 = self.inputs / "stage3"
        self.controls = self.inputs / "controls"
        self.library = self.inputs / "quiet/libtyra.a"
        self.results = self.w / "results"
        self.ee_runtime = a.ee_runtime
        self.manifest = read(FIXTURES / "inputs.json")
        self.cxx = Path(shutil.which(str(a.cxx)) or a.cxx).expanduser().resolve() if a.cxx else None
        self.sdk = a.ps2dev.expanduser().resolve() if a.ps2dev else None
        emulator = a.pcsx2.expanduser().resolve() if a.pcsx2 else None
        ini = a.ini or (emulator.parent / "inis/PCSX2.ini" if emulator else None)
        tmp = self.w / "temp"
        tmp.mkdir(exist_ok=True)
        os.environ.update(PYTHONUTF8="1", TEMP=str(tmp), TMP=str(tmp), TMPDIR=str(tmp),
                          TYRAX_DVD_RUNTIME=str(self.w / "emulator"))
        options = {"CXX": self.cxx, "PS2DEV": self.sdk, "NM": a.nm,
                   "TYRAX_PCSX2": emulator, "TYRAX_PCSX2_INI": ini, "ZSTD_DLL": a.zstd}
        if not a.zstd and self.cxx and (self.cxx.parent / "libzstd.dll").is_file():
            options["ZSTD_DLL"] = self.cxx.parent / "libzstd.dll"
        for name, path in options.items():
            if path:
                os.environ[name] = str(Path(path).expanduser().resolve())
        if self.cxx:
            os.environ["PATH"] = str(self.cxx.parent) + os.pathsep + os.environ.get("PATH", "")

    def prepare(self):
        unpack(self.inputs, self.manifest)
        # Match the checked-out producer and dependent files before reusing any binary or trace.
        stamp = self.w / "prepared.json"
        files = [p for p in EXPERIMENT.rglob("*")
                 if p.is_file() and p.suffix in (".py", ".cpp", ".inc", ".hpp") and FIXTURES not in p.parents]
        files += [REPO / "src/iso9660.cpp", REPO / "src/iso9660.hpp"]
        fingerprint = hashlib.sha256()
        for p in sorted(files):
            fingerprint.update(p.relative_to(REPO).as_posix().encode() + b"\0" + p.read_bytes())
        identity = {"archive": self.manifest["archiveSHA256"], "producer": fingerprint.hexdigest()}
        if stamp.exists():
            if read(stamp) != identity:
                raise ValueError(f"The producer or its inputs changed. Use a fresh --work directory: {self.w}")
            return
        shutil.copytree(self.controls / "S2b", self.w / "overlay-S2b", dirs_exist_ok=True)
        shutil.copytree(self.controls / "S2b", self.w / "overlay-S3b", dirs_exist_ok=True)
        shutil.copytree(self.controls / "S3b-changes", self.w / "overlay-S3b", dirs_exist_ok=True)
        for script, source, target in [
                ("compose4", "overlay-S2b", "overlay-P4"), ("slice4", "overlay-P4", "overlay-P4i"),
                ("finalize4", "overlay-P4i", "overlay-final"), ("light", "overlay-final", "light-final"),
                ("light", "overlay-S2b", "matched-S2b"), ("instrument", "overlay-S3b", "profile-S3b")]:
            call("stage4/" + script + ".py", self.w / source, self.w / target)
        write(stamp, identity)

    def compiler(self):
        if not self.cxx or not self.cxx.is_file():
            raise ValueError("Set --cxx or CXX to a C++20 g++ executable.")

    def toolchain(self):
        if not self.sdk:
            raise ValueError("Set --ps2dev or PS2DEV to the PS2DEV v2.0.0 root.")
        gcc = self.sdk / "ee/bin/mips64r5900el-ps2-elf-g++.exe"
        if not gcc.is_file() or sha(gcc) != self.manifest["compiler"]:
            raise ValueError(f"Reference EE compiler checksum mismatch: {gcc}")
        if self.ee_runtime:
            candidates = [Path(self.ee_runtime)]
        else:
            candidates = [gcc.parent, REPO / ".tyrax-tools/msys64/mingw32/bin"]
            if self.cxx:
                candidates.append(self.cxx.parent.parent.parent / "mingw32/bin")
            candidates.extend(Path(d) for d in os.get_exec_path() if d)
        runtime = next((p for p in candidates if ee_runtime_files(p)), None)
        if runtime is None:
            raise ValueError("Set --ee-runtime or TYRAX_EE_RUNTIME to MinGW32/bin with i686 libisl-23.dll and libmpc-3.dll.")
        os.environ["TYRAX_EE_RUNTIME"] = str(runtime.resolve())


    def emulator(self):
        self.compiler()
        for var in ("TYRAX_PCSX2", "TYRAX_PCSX2_INI"):
            if not os.environ.get(var) or not Path(os.environ[var]).is_file():
                raise ValueError(f"Set {var} to an existing file.")
        if sha(Path(os.environ["TYRAX_PCSX2"])) != self.manifest["pcsx2"]:
            raise ValueError("Install the reference PCSX2 build identified by fixtures/inputs.json.")

    def build(self, label, overlay, expected=None):
        self.toolchain()
        build = self.w / ("build-" + label)
        preserve_partial(build)
        elf = build / "bin/t2m.elf"
        if not (build / "manifest.json").is_file():
            call("quiet/build_fixture.py", "--repo", REPO, "--kit", self.kit, "--library", self.library,
                 "--project", "s2", "--src", overlay, "--out", build, "--ps2dev", self.sdk)
        result = read(build / "manifest.json")
        if sha(elf) != result["elf_sha256"] or sha(elf.with_suffix(".elf.sym")) != result["symbols_sha256"]:
            raise ValueError(f"Build receipt does not match ELF and symbols: {build}")
        if expected and result["elf_sha256"] != expected:
            raise ValueError(f"{label} should build to {expected}, got {result['elf_sha256']}")
        return elf

    def timing_elf(self, arm):
        return self.build(arm, self.w / ("light-final" if arm == "final" else "matched-S2b"), GUEST_ELFS[arm])

    def fixtures(self, step, arm):
        self.compiler()
        call("stage4/fixtures4.py", step, "--arm", arm, "--repo", REPO, "--kit", self.kit,
             "--pack", self.pack, "--stage3", self.s3, "--work", self.w, "--cxx", self.cxx,
             "--lib", self.library, "--control", self.controls / "S2b")

    def cases(self, elf, plan, dest):
        self.emulator()
        call("stage2study/run_cases.py", "--repo", REPO, "--stage1", self.kit, "--pack", self.pack,
             "--elf", elf, "--plan", plan, "--out", dest, "--strip", 1)

    def smoke(self):
        plan = self.w / "smoke-plan.json"
        write(plan, [{"name": "central-smoke", "route": 0, "frames": 180}])
        dest = self.w / "smoke"
        self.cases(self.timing_elf("final"), plan, dest)
        case = dest / "central-smoke"
        receipt = read(case / "guest/run.json")
        if any(receipt["payloads"][name]["sha256"] != sha(self.pack / name) for name in ("QINDEX.BIN", "QGEOM.BIN")):
            raise ValueError("The smoke-test disc contains the wrong terrain.")
        with gzip.open(case / "guest/frames.csv.gz", "rt") as f:
            frames = list(csv.DictReader(f))
        reads = sum(int(r["q_realReads"]) for r in frames)
        if len(frames) != 180 or reads == 0 or receipt["hostfs"]:
            raise ValueError("Incomplete optical smoke replay")
        call("stage4/metrics.py", case, self.results / "smoke")
        print(f"Verified {len(frames)} frames, {reads} optical reads, ELF {receipt['embedded_elf']['sha256']}.")

    def host(self):
        self.fixtures("host", "final")

    def controls_build(self):
        for arm, expected in self.manifest["protectedBuilds"].items():
            self.build("protected-" + arm, self.w / ("overlay-" + arm), expected)

    def profile(self):
        self.emulator()
        plan = self.inputs / "plans/hot.json"
        base = self.build("protected-S3b", self.w / "overlay-S3b", self.manifest["protectedBuilds"]["S3b"])
        probe = self.build("profile-S3b", self.w / "profile-S3b", GUEST_ELFS["profile-S3b"])
        self.cases(base, plan, self.w / "baseline-hot")
        self.cases(probe, plan, self.w / "profile-runs")
        host = self.w / "host/profile-base"
        call("stage3/host.py", "--overlay", self.w / "overlay-S3b", "--index", self.pack / "QINDEX.BIN",
             "--witness", self.s3 / "stability/Q2/witness.json", "--cxx", self.cxx, "--out", host)
        call("stage4/host_profile.py", "--work", self.w, "--overlay", self.w / "profile-S3b", "--host", host,
             "--index", self.pack / "QINDEX.BIN", "--fixture", EXPERIMENT / "stage3/host_fixture.cpp", "--cxx", self.cxx)
        self.post("profile", "final")

    def cold(self, arm):
        self.emulator()
        call("stage3/replay_stage3.py", "--repo", REPO, "--stage1", self.kit, "--pack", self.pack,
             "--elf", self.timing_elf(arm), "--out", self.w / "matched" / arm, "--full")
        self.post("cold", arm)

    def rich(self, arm):
        self.cases(self.timing_elf(arm), self.inputs / "plans/rich.json", self.w / "runs" / arm)
        self.post("rich", arm)

    def film(self, arm):
        self.toolchain()
        build = self.w / ("build-film-" + arm)
        preserve_partial(build)
        if not (build / "manifest.json").is_file():
            self.fixtures("film-build", arm)
        self.cases(build / "bin/t2m.elf", self.s3 / "plans/film3.json", self.w / "film" / arm)
        self.post("film", arm)

    def diagnostics(self, remaining=False):
        elf = self.timing_elf("final")
        runs = self.w / "runs/final"
        plan = self.inputs / "plans/final-pilot.json"
        if remaining:
            cases = [c for c in read(plan) if c["name"] in ("hot-legacy", "delayed-fault")]
            plan = self.w / "remaining-plan.json"
            write(plan, cases)
        self.cases(elf, plan, runs)
        hot = ("hot-legacy",) if remaining else ("hot-central", "hot-legacy")
        for name in hot:
            call("stage4/metrics.py", runs / name, self.results / "pilot" / name)
        fault = runs / "delayed-fault"
        call("stage2runtime/audit_stream.py", fault, EXPERIMENT / "regular/regular_patterns.hpp")
        call("stage4/validation4.py", "fault", EXPERIMENT, fault, self.results / "pilot/fault.json")
        if not remaining:
            followup = self.w / "fault-recovery-plan.json"
            write(followup, [{"name":"fault-recovery", "frames":1200, "route":1, "rich":1,
                              "delay":5, "fail":4, "crc":6}])
            self.cases(elf, followup, runs)
            call("stage2runtime/audit_stream.py", runs/"fault-recovery", EXPERIMENT / "regular/regular_patterns.hpp")
            call("stage4/validation4.py", "fault", EXPERIMENT, runs/"fault-recovery", self.results/"pilot/fault-recovery.json")
        if not remaining:
            call("stage4/validation4.py", "progress", EXPERIMENT, runs / "stop-resume", self.pack / "QINDEX.BIN",
                 self.results / "pilot/restart-120.json")
        hold = self.w / "stop-light-plan.json"
        write(hold, [{"name": "stop-light", "frames": 2040, "speed": 40, "paced": True, "rich": 0}])
        self.cases(elf, hold, runs)
        call("stage4/validation4.py", "terminal", EXPERIMENT, runs / "stop-light", self.results / "pilot/stop-light.json")

    def restart(self):
        runs = self.w / "runs/final"
        extended = self.w / "light-restart-extra"
        if not extended.exists():
            call("stage4/validation4.py", "extend", self.w / "light-final", extended)
        long_elf = self.build("restart-extra", extended)
        plan = self.w / "restart-extra-plan.json"
        write(plan, [{"name": "restart-extra", "rich": 1, "paced": True, "speed": 40, "frames": 2400}])
        self.cases(long_elf, plan, runs)
        call("stage4/validation4.py", "progress", EXPERIMENT, runs / "restart-extra", self.pack / "QINDEX.BIN",
             self.results / "pilot/restart-480.json")

    def q2(self):
        host = self.w / "host/Q2"
        call("stage3/host.py", "--overlay", self.controls / "Q2", "--index", self.pack / "QINDEX.BIN",
             "--witness", self.s3 / "stability/Q2/witness.json", "--cxx", self.cxx, "--out", host)
        old = read(host / "host.json")["0"]
        if old["last120Distinct"] != 2 or old["last120Changes"] != 119:
            raise ValueError("The fixed-camera historical Q2 cycle did not reproduce")
        guest = self.build("Q2", self.controls / "Q2")
        self.cases(guest, self.s3 / "plans/q2.json", self.w / "q2")
        case = self.w / "q2/q2-pace40/guest"
        with gzip.open(case / "frames.csv.gz", "rt") as f:
            rows = list(csv.DictReader(f))
        if len(rows) != 1500:
            raise ValueError("Incomplete Q2 optical control")
        write(self.results / "q2/receipt.json", read(case / "run.json"))

    def ram(self, arm):
        self.toolchain()
        self.emulator()
        preserve_partial(self.w / ("build-ram-" + arm))
        if not (self.w / ("build-ram-" + arm) / "manifest.json").is_file():
            self.fixtures("ram-build", arm)
        self.fixtures("ram-run", arm)

    def game(self, arm):
        self.toolchain()
        self.emulator()
        self.fixtures("game-run", arm)
        call("stage4/validation4.py", "game", self.w / "game" / arm, self.results / "game" / arm)

    def helpers(self):
        self.compiler()
        out = self.w / "helpers"
        out.mkdir(exist_ok=True)
        call(self.kit / "offline/scripts/build_helpers.py", self.kit / "reference_native/repro/camera", out,
             "--compiler", self.cxx)
        with (self.kit / "reference_native/game/measured/t2m.elf").open("rb") as f:
            f.seek(3472824)
            heights = f.read(513 * 513 * 4)
        if len(heights) != 513 * 513 * 4:
            raise ValueError("Native A height table is incomplete")
        (out / "embedded-A.f32").write_bytes(heights)
        return out

    def post(self, phase, arm):
        if phase == "cold":
            root = self.w / "matched" / arm
            call("stage4/aggregate4.py", self.results, "--arm", arm, "--matched", root.parent)
        elif phase == "profile":
            for case in read(self.inputs / "plans/hot.json"):
                name = case["name"]
                call("stage4/read_profile.py", self.w / "profile-runs" / name / "guest/payload.bin",
                     self.results / "profile" / name)
            call("stage4/read_profile.py", self.w / "host-profile/restore.csv.probe", self.results / "profile/host")
            call("stage4/overhead.py", self.w, self.results / "profile")
        elif phase in ("rich", "film"):
            call("stage4/study.py", phase, "--arm", arm, "--kit", self.kit, "--stage3", self.s3,
                 "--work", self.w, "--out", self.results, "--helpers", self.helpers(), "--pack", self.pack)
        else:
            ram = self.w / "ram" / arm
            symbols = self.w / ("build-ram-" + arm) / "bin/t2m.elf.sym"
            nm = os.environ.get("NM") or self.sdk / "ee/bin/mips64r5900el-ps2-elf-nm.exe"
            call(self.w / ("ramkit-" + arm) / "stage2ram/ledger.py", "--runs", ram / "runs", "--elf", symbols,
                 "--out", ram / "ledger", "--slots", 64, "--nm", nm)
            call("stage3/ram_report.py", ram / "runs", ram / "ledger", symbols)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "host", "build", "controls", "smoke", "profile", "cold",
                                          "rich", "film", "q2", "diagnostics", "remaining", "restart", "ram", "game", "post", "all"))
    parser.add_argument("--work", type=Path, required=True, help="dedicated scratch directory outside this checkout")
    parser.add_argument("--arm", choices=("final", "S2b", "both"), default="both")
    parser.add_argument("--phase", choices=("cold", "profile", "rich", "film", "ram"), help="raw data to postprocess")
    parser.add_argument("--cxx", default=os.environ.get("CXX") or shutil.which("g++"))
    for name, env in (("ps2dev", "PS2DEV"), ("pcsx2", "TYRAX_PCSX2"), ("ini", "TYRAX_PCSX2_INI"),
                      ("nm", "NM"), ("zstd", "ZSTD_DLL"), ("ee-runtime", "TYRAX_EE_RUNTIME")):
        parser.add_argument("--" + name, type=Path, default=os.environ.get(env))
    a = parser.parse_args()
    if a.work.resolve().is_relative_to(REPO):
        parser.error("--work must be outside the checkout")
    if a.action == "post" and not a.phase:
        parser.error("post requires --phase")
    run = Experiment(a)
    run.prepare()
    if a.action == "prepare":
        print(f"Verified {len(run.manifest['files'])} input files; overlays are in {run.w}")
    elif a.action in ("host", "smoke", "profile", "q2", "diagnostics", "restart"):
        getattr(run, a.action)()
    elif a.action == "remaining":
        run.diagnostics(remaining=True)
    elif a.action == "controls":
        run.controls_build()
    elif a.action == "all":
        run.controls_build()
        run.host()
        run.smoke()
        run.profile()
        run.q2()
        run.diagnostics()
        run.restart()
        for arm in ("S2b", "final"):
            run.cold(arm)
            run.rich(arm)
            run.film(arm)
        run.ram("final")
        run.game("final")
    else:
        arms = ("S2b", "final") if a.arm == "both" else (a.arm,)
        if a.action in ("ram", "game") and a.arm == "both":
            arms = ("final",)
        if a.action == "post" and a.phase == "profile":
            arms = ("final",)
        for arm in arms:
            if a.action == "build":
                run.timing_elf(arm)
            elif a.action == "post":
                run.post(a.phase, arm)
            else:
                getattr(run, a.action)(arm)


if __name__ == "__main__":
    main()
