from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent
ICON_PATH = BASE_DIR / "app_icon.ico"
FACE_PATH = BASE_DIR / "face.png"

ICON_SIZE = 256
FACE_SIZE = 480

BACKGROUND = (2, 14, 24, 255)
ACCENT = (0, 212, 255, 255)
TEXT = (248, 248, 255, 255)

font_path = None
try:
    from PIL import ImageFont
    font_path = ImageFont.load_default()
except Exception:
    font_path = None

# Create a modern gradient icon with text.
icon = Image.new("RGBA", (ICON_SIZE, ICON_SIZE), BACKGROUND)
d = ImageDraw.Draw(icon)
for i in range(ICON_SIZE):
    blend = i / ICON_SIZE
    color = (
        int(BACKGROUND[0] * (1 - blend) + ACCENT[0] * blend),
        int(BACKGROUND[1] * (1 - blend) + ACCENT[1] * blend),
        int(BACKGROUND[2] * (1 - blend) + ACCENT[2] * blend),
        255,
    )
    d.line([(0, i), (ICON_SIZE, i)], fill=color)

radius = ICON_SIZE // 2 - 24
cx = cy = ICON_SIZE // 2
for r in range(radius, radius - 18, -1):
    alpha = int(180 * ((radius - r) / 18 + 0.2))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 255, 255, alpha))

text = "M39"
try:
    font = ImageFont.truetype("arial.ttf", 92)
except Exception:
    font = ImageFont.load_default()
text_bbox = d.textbbox((0, 0), text, font=font)
text_w = text_bbox[2] - text_bbox[0]
text_h = text_bbox[3] - text_bbox[1]
d.text(
    ((ICON_SIZE - text_w) / 2, (ICON_SIZE - text_h) / 2 - 10),
    text, font=font, fill=TEXT,
)
icon.save(ICON_PATH, format="ICO", sizes=[(256, 256), (128, 128), (64, 64)])
print(f"Generated icon: {ICON_PATH}")

# Create a face placeholder image.
face = Image.new("RGBA", (FACE_SIZE, FACE_SIZE), BACKGROUND)
d = ImageDraw.Draw(face)
for i in range(FACE_SIZE):
    blend = i / FACE_SIZE
    color = (
        int(BACKGROUND[0] * (1 - blend) + ACCENT[0] * blend),
        int(BACKGROUND[1] * (1 - blend) + ACCENT[1] * blend),
        int(BACKGROUND[2] * (1 - blend) + ACCENT[2] * blend),
        255,
    )
    d.line([(0, FACE_SIZE - i), (FACE_SIZE, FACE_SIZE - i)], fill=color)

orb_radius = FACE_SIZE // 4
orb_x = FACE_SIZE // 2
orb_y = FACE_SIZE // 2 - 20
for r in range(orb_radius, 0, -1):
    alpha = int(200 * (r / orb_radius))
    d.ellipse(
        (orb_x - r, orb_y - r, orb_x + r, orb_y + r),
        fill=(32, 144, 255, alpha), outline=None,
    )

mouth_y = orb_y + 64
d.arc(
    (orb_x - 44, mouth_y - 24, orb_x + 44, mouth_y + 24),
    start=210, end=330, fill=TEXT, width=8,
)

eyes_y = orb_y - 36
for ex in (-40, 40):
    d.ellipse((orb_x + ex - 12, eyes_y - 12, orb_x + ex + 12, eyes_y + 12), fill=TEXT)

face.save(FACE_PATH, format="PNG")
print(f"Generated face image: {FACE_PATH}")
