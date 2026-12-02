"""Labelled contact sheet for the style approval: rows A/B/C, columns neutral / warm / game / Do Your Job reference.
  REF=/path/Do_Your_Job.mp4 python3 projects/complainer/style_sheet.py  -> projects/complainer/style/StyleTest_contact_sheet.png"""
import os, subprocess
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "style")
ROWS = [("A", "Outside the hotel, daylight", 120), ("B", "Inside the lobby", 92), ("C", "Medium close-up", 84)]   # reference times (s)
COLS = [("shtf_neutral", "1  Clean neutral daylight"), ("shtf_warm", "2  Soft warm daylight"), ("shtf_game", "3  Saturated game daylight")]
W, H, PAD, HEAD, LAB = 540, 960, 16, 70, 80
font = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", s)
sheet = Image.new("RGB", (PAD + 4 * (W + PAD), HEAD + 3 * (H + LAB + PAD)), (24, 24, 26)); dr = ImageDraw.Draw(sheet)
dr.text((PAD, 18), "Shift Hits the Fan: visual style test (same cameras, characters, geometry; only lighting differs)", fill="white", font=font(26))
for r, (key, title, t) in enumerate(ROWS):
    y = HEAD + r * (H + LAB + PAD)
    ref = os.path.join(D, f"ref_{key}.png")
    if not os.path.exists(ref):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", os.environ["REF"], "-frames:v", "1", ref], check=True)
    for c, (look, label) in enumerate(COLS + [("ref", f"Do Your Job ({t} s)")]):
        p = ref if look == "ref" else os.path.join(D, f"{key}_{look}.png")
        x = PAD + c * (W + PAD)
        if os.path.exists(p): sheet.paste(Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS), (x, y + LAB))
        if c == 0: dr.text((x, y + 6), f"{key}: {title}", fill=(255, 210, 120), font=font(26))
        dr.text((x, y + 44), label if look == "ref" else f"{key}{c + 1}  {label[3:]}", fill="white", font=font(22))
out = os.path.join(D, "StyleTest_contact_sheet.png"); sheet.save(out); print(out)
