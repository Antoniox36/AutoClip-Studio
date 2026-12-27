import datetime
import json
from pathlib import Path

from PIL import Image

from recursos import STATE as ROOT

LOG = ROOT / "exportaciones09.json"


def record(files):
    try:
        past = json.loads(LOG.read_text(encoding="utf8")) if LOG.exists() else []
        now = datetime.datetime.now().strftime("%d/%m/%Y  %H:%M")
        past = [[now, str(Path(f).resolve())] for f in files] + past
        LOG.write_text(json.dumps(past[:120], ensure_ascii=False), encoding="utf8")
    except (ValueError, OSError):
        return False
    return True


def decorate(vf, folder, visual, length, still=False):
    logo, corner, opacity, transition, look = visual
    if look == 1:
        vf += ",eq=contrast=1.07:saturation=1.18"
    if look == 2:
        vf += ",hue=s=0,eq=contrast=1.1"
    if look == 3:
        vf += ",colorbalance=rm=0.07:bm=-0.06"
    if logo:
        with Image.open(logo) as image:
            im = image.convert("RGBA")
            im.thumbnail((175, 110), Image.Resampling.LANCZOS)
            im.putalpha(im.getchannel("A").point(lambda x: round(x * opacity / 100)))
            im.save(Path(folder) / "marca.png")
        pos = ["52:74", "W-w-52:74", "52:H-h-144", "W-w-52:H-h-144"][corner]
        vf += (
            "[mainstamp];movie=marca.png,format=rgba[logostamp];[mainstamp][logostamp]overlay="
            + pos
            + ":eof_action=repeat"
        )
    if not still and transition:
        fade = min(0.42, length / 3)
        col = "white" if transition == 2 else "black"
        vf += f",fade=in:st=0:d={fade}:color={col},fade=out:st={length - fade}:d={fade}:color={col}"
    return vf
