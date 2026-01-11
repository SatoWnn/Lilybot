import os
import random

# BASE_PATH apuntando correctamente (esto funciona sin importar desde dónde ejecutes)
BASE_PATH = os.path.join(os.path.dirname(__file__), "..", "characters")
BASE_PATH = os.path.abspath(BASE_PATH)

RARITIES = {
    "C": 60,   # 60%
    "R": 25,   # 25%
    "SR": 10,  # 10%
    "SSR": 4,  # 4%
    "UR": 1    # 1%
}

def get_random_rarity():
    total = sum(RARITIES.values())
    rand = random.randint(1, total)
    count = 0
    for rarity, chance in RARITIES.items():
        count += chance
        if rand <= count:
            return rarity
    return "C"

def get_random_character():
    rarity = get_random_rarity()
    folder = os.path.join(BASE_PATH, rarity)

    if not os.path.exists(folder):
        print(f"❌ Carpeta no encontrada: {folder}")
        return None, None, None

    files = [
        f for f in os.listdir(folder)
        if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))
    ]

    if not files:
        print(f"❌ No hay imágenes en la carpeta: {folder}")
        return None, None, None

    selected = random.choice(files)
    name = os.path.splitext(selected)[0]
    path = os.path.join(folder, selected)
    return name, rarity, path
from PIL import Image

def create_collage(image_paths, cols=5, thumb_size=(300, 300)):
    """Crea un collage y retorna la ruta del archivo final"""
    if not image_paths:
        return None

    # miniatura
    images = []
    for p in image_paths:
        img = Image.open(p)
        img = img.resize(thumb_size)
        images.append(img)

    rows = (len(images) + cols - 1) // cols

    w = cols * thumb_size[0]
    h = rows * thumb_size[1]

    collage = Image.new("RGB", (w, h), (30, 30, 30))

    x = y = 0
    for img in images:
        collage.paste(img, (x, y))
        x += thumb_size[0]
        if x >= w:
            x = 0
            y += thumb_size[1]

    output_path = "collage.png"
    collage.save(output_path)
    return output_path
