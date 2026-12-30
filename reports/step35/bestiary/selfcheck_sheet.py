"""Ход 35, пересборка: лист самопроверки значков — каждый значок в боксе 68 px с ключом и описанием вида."""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ICONS = os.path.join(ROOT, "bestiary_icons")
ROWS = [
    ("zombie", "Зомби", "Идёт прямо на игрока, особых приёмов нет"),
    ("shield", "Щитоносец", "Щит спереди: урон ×0.3, в спину ×1.5"),
    ("spitter", "Плевун", "Держит дистанцию 210–330 px, стреляет (урон 20)"),
    ("toxic", "Отравитель", "Держит 280–380 px, плюёт кислотой, лужа на месте игрока"),
    ("tank", "Танк", "Медленный и живучий"),
    ("buffer", "Раздуватель", "Держится позади; каждые 2.5 с бафф до 3 союзникам в 160 px"),
    ("bomber", "Взрыватель", "Бежит на игрока, фитиль 0.55 с, взрыв r 95 урон 26"),
    ("burrower", "Рыхлитель", "Под землёй, выпрыгивает из-под ног"),
    ("collector", "Сборщик", "Крадёт предметы с пола, урона не наносит"),
    ("wasp", "Веспа", "Пикирует с воздуха по пунктиру"),
    ("sprinter", "Спринтер (змея)", "Быстрый; пока игрок дальше 90 px — зигзагом"),
    ("resonator", "Резонатор", "Ускоряет соседей (не менялся)"),
    ("boss_6", "Костолом (босс, не менялся)", "Босс уровня 6 (значок не менялся)"),
]
BOX = 68
ROWH = 96
W = 900
im = Image.new("RGB", (W, 40 + ROWH * len(ROWS)), (24, 28, 38))
d = ImageDraw.Draw(im)
font = ImageFont.truetype(os.path.join(ROOT, "tests", "fixtures", "fonts", "Arimo-Bold.ttf"), 18)
small = ImageFont.truetype(os.path.join(ROOT, "tests", "fixtures", "fonts", "Arimo-Bold.ttf"), 15)
d.text((12, 10), "ключ — название — описание из bestiary.py (значок = описание)", fill=(230, 230, 230), font=small)
for i, (key, name, desc) in enumerate(ROWS):
    y = 40 + i * ROWH
    d.rectangle((8, y + 4, W - 8, y + ROWH - 6), outline=(70, 80, 100))
    ic = Image.open(os.path.join(ICONS, f"{key}.png")).convert("RGBA")
    ic.thumbnail((BOX, BOX), Image.LANCZOS)
    bg = Image.new("RGBA", (BOX, BOX), (40, 46, 60, 255))
    bg.alpha_composite(ic, ((BOX - ic.width) // 2, (BOX - ic.height) // 2))
    im.paste(bg.convert("RGB"), (20, y + 12))
    d.text((110, y + 12), f"{key} · {name}", fill=(255, 220, 140), font=font)
    d.text((110, y + 44), desc, fill=(200, 210, 225), font=small)
im.save(os.path.join(HERE, "previews", "selfcheck_icons.png"))
print("saved", len(ROWS))
