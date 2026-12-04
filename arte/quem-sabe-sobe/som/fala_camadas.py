"""Vídeo do Clóvis falando montado como no jogo: gesto de fundo + boca recortada por cima.

Uso: python3 fala_camadas.py <pasta_camadas> <saida.mp4> <gesto> <audio> "<texto>" [<gesto> <audio> "<texto>" ...]
A pasta de camadas é a saída de clovis_camadas.py (gesto-*.webp, boca-*.webp, camadas.json).
A boca de cada quadro vem da mesma linha do tempo do jogo (sincronia.py, 12 qps).
"""
import json
import os
import subprocess
import sys
import tempfile
import textwrap

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sincronia import QPS, linha_do_tempo  # noqa: E402

pasta, saida = sys.argv[1], sys.argv[2]
trios = list(zip(sys.argv[3::3], sys.argv[4::3], sys.argv[5::3]))
cam = json.load(open(os.path.join(pasta, "camadas.json")))
W, H = cam["tamanho"]
fundo = Image.new("RGBA", (W, H), (255, 222, 234, 255))
gestos = {g: Image.open(os.path.join(pasta, a)).convert("RGBA") for g, a in cam["gestos"].items()}
bocas = {b: (Image.open(os.path.join(pasta, c["arquivo"])).convert("RGBA"), (c["x"], c["y"])) for b, c in cam["bocas"].items()}
fonte = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", max(20, W // 28))
tmp = tempfile.mkdtemp()
PAUSA = 0.6


def quadro(gesto, boca, legenda):
    im = fundo.copy()
    im.alpha_composite(gestos[gesto])
    camada, pos = bocas[boca]
    im.alpha_composite(camada, pos)
    if legenda:
        d = ImageDraw.Draw(im)
        linhas = textwrap.wrap(legenda, 28)
        alt = len(linhas) * int(fonte.size * 1.3) + 20
        y0 = H - alt - 20
        d.rounded_rectangle((20, y0, W - 20, y0 + alt), 16, fill=(122, 21, 48, 230))
        for i, l in enumerate(linhas):
            w = d.textlength(l, font=fonte)
            d.text(((W - w) / 2, y0 + 10 + i * int(fonte.size * 1.3)), l, font=fonte, fill=(255, 244, 223))
    return im.convert("RGB")


n, audios = 0, []
for gesto, audio, texto in trios:
    linha = linha_do_tempo(audio, texto)
    pausa = ["fechada"] * int(PAUSA * QPS)
    for k, b in enumerate(linha + pausa):
        quadro(gesto, b, texto if k < len(linha) else "").save(os.path.join(tmp, f"q{n:05d}.png"))  # legenda só durante a fala
        n += 1
    dur = (len(linha) + int(PAUSA * QPS)) / QPS
    a = os.path.join(tmp, f"a{len(audios)}.wav")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", audio, "-af", f"apad,atrim=0:{dur}", "-ar", "44100", "-ac", "1", a], check=True)
    audios.append(a)
with open(os.path.join(tmp, "lista.txt"), "w") as f:
    f.writelines(f"file '{a}'\n" for a in audios)
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "lista.txt"), os.path.join(tmp, "audio.wav")], check=True)
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(QPS), "-i", os.path.join(tmp, "q%05d.png"), "-i", os.path.join(tmp, "audio.wav"),
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "24",
                "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", saida], check=True)
print("ok", saida, n, "quadros")
