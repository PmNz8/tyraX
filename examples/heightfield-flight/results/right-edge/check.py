"""Test the LOD1 right-edge coverage of a GS framebuffer at the recorded pose."""
import argparse
import json
from pathlib import Path
from PIL import Image

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image",type=Path)
    parser.add_argument("--density",choices=(3,4),type=int,default=3,
                        help="Split scale in quarters (3 = 0.75x and 4 = 1x)")
    args=parser.parse_args()
    fixture=Path(__file__).with_name(f"lod1-{args.density}.json")
    data=json.loads(fixture.read_text())
    with Image.open(args.image) as image:
        image=image.convert("RGB")
        if list(image.size)!=data["framebuffer"]: parser.error("Expected the original 448 x 448 GS framebuffer")
        missing=[(x,y) for x,y,_ in data["ground_pixels"] if list(image.getpixel((x,y)))==data["clear_rgb"]]
    print(f"{len(missing)} of {len(data['ground_pixels'])} geometric ground pixels contain the clear color")
    raise SystemExit(bool(missing))

if __name__=="__main__":
    main()
