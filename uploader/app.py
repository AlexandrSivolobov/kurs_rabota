import io
import os
import random

import requests
from fastapi import FastAPI
from PIL import Image, ImageDraw

NODE_URL = os.getenv("NODE_URL", "http://localhost:8001")

app = FastAPI(title="uploader", description="Генерирует картинку и загружает её в ipfs-node")


def generate_image():
    """Рисуем картинку со случайными цветными кругами и возвращаем PNG-байты."""
    img = Image.new("RGB", (512, 512), "white")
    draw = ImageDraw.Draw(img)
    for _ in range(40):
        x, y, r = random.randint(0, 512), random.randint(0, 512), random.randint(10, 80)
        color = tuple(random.randint(0, 255) for _ in range(3))
        draw.ellipse([x - r, y - r, x + r, y + r], fill=color)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


@app.post("/upload", summary="Сгенерировать картинку и загрузить на ноду")
def upload():
    data = generate_image()
    r = requests.put(
        f"{NODE_URL}/files",
        files={"file": ("picture.png", data, "image/png")},
        timeout=60,
    )
    r.raise_for_status()
    return {"cid": r.json()["cid"], "size": len(data)}
