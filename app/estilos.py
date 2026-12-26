import os
from pathlib import Path

from PIL import ImageFont

FONTS = {
    "Segoe UI": "segoeuib.ttf",
    "Arial": "arialbd.ttf",
    "Arial Black": "ariblk.ttf",
    "Calibri": "calibrib.ttf",
}
for name, file in {
    "Georgia": "georgiab.ttf",
    "Cambria": "cambriab.ttf",
    "Tahoma": "tahomabd.ttf",
    "Verdana": "verdanab.ttf",
    "Trebuchet MS": "trebucbd.ttf",
    "Consolas": "consolab.ttf",
}.items():
    if (Path(os.environ["WINDIR"]) / "Fonts" / file).is_file():
        FONTS[name] = file
PRESETS = {
    "Podcast": ("Segoe UI", "#68F2CF", 88),
    "Gaming": ("Arial Black", "#FFE35D", 84),
    "Educativo": ("Calibri", "#95CDFF", 90),
}


def clock(ms):
    t = round(ms / 10)
    return f"{t // 360000:01}:{t // 6000 % 60:02}:{t // 100 % 60:02}.{t % 100:02}"


def write_ass(folder, cues, style=None, canvas=(1080, 1920)):
    W, H = canvas
    name, color, size, y, animate, upper = style or (*PRESETS["Podcast"], 1420, True, False)
    y = min(H - 135, max(120, round(y * H / 1920)))
    bgr = color[5:7] + color[3:5] + color[1:3]
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Main,{name},{size},&H00FFFFFF,&H00FFFFFF,&H0018100B,&H88000000,-1,0,0,0,100,100,0,0,1,5,3,5,0,0,0,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    for start, end, words in cues:
        texts = [w.strip().replace("{", "(").replace("}", ")").replace("\\", "") for _, w in words]
        if upper:
            texts = [w.upper() for w in texts]
        font = ImageFont.truetype(str(Path(os.environ["WINDIR"]) / "Fonts" / FONTS[name]), size)
        width = lambda a: font.getlength(" ".join(a))
        split = len(words)
        if width(texts) > W * 0.8 and split > 1:
            split = min(range(1, split), key=lambda i: max(width(texts[:i]), width(texts[i:])))
        fs = min(size, int(size * W * 0.81 / max(1, width(texts[:split]), width(texts[split:]))))
        for i, (a, _) in enumerate(words):
            b = words[i + 1][0] if i + 1 < len(words) else end
            if b <= a:
                continue
            tags = r"{\pos(540,Y)\fsSIZE}".replace("SIZE", str(fs)).replace("Y", str(y))
            if animate:
                tags = (
                    tags.replace(
                        r"\pos(540," + str(y) + ")",
                        r"\move(540," + str(y + 14) + ",540," + str(y) + ",0,105)",
                    )
                    if i == 0
                    else tags
                )
                if i == 0:
                    tags += r"{\fad(55,0)}"
                if b == end:
                    tags += r"{\fad(0,55)}"
            tags = (
                tags.replace("(540,", f"({W // 2},").replace(
                    ",540," + str(y) + ",0,105)", f",{W // 2},{y},0,105)"
                )
                if W != 1080
                else tags
            )
            body = ""
            for j, t in enumerate(texts):
                body += r"\N" if j == split else " " if j else ""
                body += r"{\c&H" + (bgr if i == j else "FFFFFF") + "&}" + t
            header += f"Dialogue: 0,{clock(a)},{clock(b)},Main,,0,0,0,,{tags}{body}\n"
    (folder / "clip.ass").write_text(header, encoding="utf-8-sig")
