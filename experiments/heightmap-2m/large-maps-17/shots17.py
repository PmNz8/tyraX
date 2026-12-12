"""Allow asynchronous PCSX2 screenshots to finish after the final PAD sample."""
from pathlib import Path
import json
import sys
import time
from PIL import Image
from bake17 import sha, save


def decoded(path):
    try:
        # A partial PNG can have a valid header and usable leading rows.
        with path.open('rb') as f:
            if f.seek(0,2)<12:return False
            f.seek(-12,2)
            if f.read()!=b'\0\0\0\0IEND\xaeB\x60\x82':return False
        with Image.open(path) as im:im.verify()
        with Image.open(path) as im:im.load()
        return True
    except (OSError,ValueError,SyntaxError):
        return False


def drain(proc,keyboard,folder):
    # The archived native driver terminates its isolated process immediately.
    # Release the pending F8 key in that same window after the final input.
    # This happens outside the route and does not change virtual guest clocks.
    expected=sum(int(s[2]) for s in keyboard.shots)
    if not expected:return
    if keyboard.down:
        h,pressed=keyboard.down
        delay=max(0.,.07-(time.monotonic()-pressed))
        if delay:time.sleep(delay)
        if proc.poll() is None and h in [x[0] for x in keyboard.find(proc.pid)]:
            scan=keyboard.api.MapVirtualKeyW(0x77,0)
            keyboard.api.PostMessageW(h,0x101,0x77,1|(scan<<16)|(3<<30))
        keyboard.down=None
    start=time.monotonic()
    while proc.poll() is None and time.monotonic()-start<10:
        files=list(folder.rglob('*.png'))
        if len(files)>=expected and all(decoded(p) for p in files):
            print('Native frames finished',len(files),'after PAD',round(time.monotonic()-start,3),flush=True)
            return
        time.sleep(.15)
    print('Native write deadline',expected,flush=True)


def with_drain(code):
    finish='            p.terminate();p.wait(timeout=15)'
    assert code.count(finish)==1
    return code.replace(finish,'''            try:
                if complete:drain(p,kbd,data/"PCSX2/Snapshots")
            finally:
                if p.poll() is None:
                    p.terminate();p.wait(timeout=15)''')


def audit(results,save_as=None):
    rows={}
    for folder,name in [('native','captures.json'),('tour17','frames.json')]:
        root=results/folder
        src=root/name
        if not src.is_file():continue
        groups=json.loads(src.read_bytes())
        complete=[]
        incomplete=[]
        for r in groups['saved']:
            p=root/r['name']
            assert p.parent==root and sha(p)==r['sha256']
            (complete if decoded(p) else incomplete).append(p.name)
        rows[folder]=dict(requests=len(groups['requested']),saved=len(groups['saved']),
                          valid=len(complete),truncated=incomplete,index=sha(src))
    assert rows
    if save_as:save(Path(save_as),rows)
    return rows


if __name__=='__main__':
    print(audit(Path(sys.argv[1]),*sys.argv[2:]))
