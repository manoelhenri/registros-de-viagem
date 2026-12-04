"""Vídeo de conferência das animações: o elenco inteiro lado a lado, ação por ação, a 12 qps.

Uso: python3 arte/quem-sabe-sobe/rolo_elenco.py <pasta_das_folhas> <saida.mp4>
A pasta é a saída do animar_elenco.py (folhas WebP + folhas.json).
"""
import json
import os
import random
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

pasta, saida = sys.argv[1], sys.argv[2]
d = json.load(open(os.path.join(pasta, "folhas.json")))
ELENCO = ["jandir", "bibi", "pastelzinho", "caju", "rainha", "dj", "zeca", "faisca"]
ELENCO = [q for q in ELENCO if f"{q}-entrada" in d]
W, H, CHAO, ESC, PES = 1920, 1080, 900, 1.15, 436
SEQ = [("entrada", 18, "Entrada no camarim"), (None, 8, "Entrada no camarim"), ("acertou", 16, "Acertou"),
       ("errou", 24, "Errou"), ("vitoria", 24, "Vitória"), ("celebra", 48, "Comemoração própria de cada um")]
fonte = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 44)
folhas = {}


def quadro(q, acao, i):
    k = f"{q}-{acao}"
    if k not in folhas:
        folhas[k] = Image.open(os.path.join(pasta, k + ".webp")).convert("RGBA")
    m = d[k]
    i %= m["quadros"]
    return folhas[k].crop((i * m["w"], 0, (i + 1) * m["w"], m["h"])), m


fundo = Image.new("RGBA", (W, H))
g = ImageDraw.Draw(fundo)
for y in range(H):
    t = min(1, y / CHAO)
    g.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip((207, 196, 245), (255, 214, 228))) if y < CHAO else (255, 240, 214))
g.rectangle((0, CHAO - 6, W, CHAO + 4), fill=(214, 170, 74))
r = random.Random(3)
for _ in range(500):
    x, y, s = r.uniform(0, W), r.uniform(0, CHAO - 20), r.choice((1.5, 2, 3))
    g.ellipse((x - s, y - s, x + s, y + s), fill=(232, 184, 74))

tmp = tempfile.mkdtemp()
n = 0
for acao, quantos, titulo in SEQ:
    for i in range(quantos):
        im = fundo.copy()
        dr = ImageDraw.Draw(im)
        tw = dr.textlength(titulo, font=fonte)
        dr.rounded_rectangle(((W - tw) / 2 - 30, 40, (W + tw) / 2 + 30, 120), 30, fill=(122, 21, 48))
        dr.text(((W - tw) / 2, 52), titulo, font=fonte, fill=(255, 244, 223))
        for j, q in enumerate(ELENCO):
            x = W * (j + 0.5) / len(ELENCO)
            f, m = quadro(q, "entrada", 17) if acao is None else quadro(q, acao, i)
            f = f.resize((int(m["w"] * ESC), int(m["h"] * ESC)), Image.LANCZOS)
            im.alpha_composite(f, (int(x - (m["quadroW"] / 2 - m["x"]) * ESC), int(CHAO + 40 - (PES - m["y"]) * ESC)))
        im.convert("RGB").save(os.path.join(tmp, f"q{n:04d}.png"))
        n += 1
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", "12", "-i", os.path.join(tmp, "q%04d.png"), "-c:v", "libx264",
                "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", "-r", "24", "-movflags", "+faststart", saida], check=True)
print("ok", saida, n, "quadros")
