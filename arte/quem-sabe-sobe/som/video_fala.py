"""Vídeo de teste do Clóvis falando: quatro bocas trocadas a 12 qps, áudio da voz escolhida e legenda.

Uso: python3 video_fala.py <pasta_bocas> <saida.mp4> <audio1> "<texto1>" [<audio2> "<texto2>" ...]
A pasta das bocas tem boca_final_fechada.png, boca_final_A.png, boca_final_E.png e boca_final_O.png.
A legenda é desenhada por cima da imagem, como o navegador fará no jogo.
"""
import os
import subprocess
import sys
import tempfile
import textwrap

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sincronia import QPS, linha_do_tempo  # noqa: E402

pasta, saida = sys.argv[1], sys.argv[2]
pares = list(zip(sys.argv[3::2], sys.argv[4::2]))
PAUSA = 0.6
bocas = {b: Image.open(os.path.join(pasta, f"boca_final_{b}.png")).convert("RGB") for b in ("fechada", "A", "E", "O")}
W, H = bocas["A"].size
fonte = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", max(22, W // 26))
tmp = tempfile.mkdtemp()


def quadro(boca, legenda):
    im = bocas[boca].copy()
    if legenda:
        d = ImageDraw.Draw(im, "RGBA")
        linhas = textwrap.wrap(legenda, 30)
        alt = len(linhas) * int(fonte.size * 1.3) + 24
        y0 = H - alt - 28
        d.rounded_rectangle((24, y0, W - 24, y0 + alt), 18, fill=(20, 12, 32, 215))
        for i, l in enumerate(linhas):
            w = d.textlength(l, font=fonte)
            d.text(((W - w) / 2, y0 + 12 + i * int(fonte.size * 1.3)), l, font=fonte, fill=(255, 244, 223))
    return im


n = 0
audios = []
for audio, texto in pares:
    linha = linha_do_tempo(audio, texto)
    for b in linha:
        quadro(b, texto).save(os.path.join(tmp, f"q{n:05d}.png"))
        n += 1
    for _ in range(int(PAUSA * QPS)):
        quadro("fechada", "").save(os.path.join(tmp, f"q{n:05d}.png"))
        n += 1
    # áudio com a mesma duração do trecho de imagem (fala + pausa)
    dur = (len(linha) + int(PAUSA * QPS)) / QPS
    a = os.path.join(tmp, f"a{len(audios)}.wav")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", audio, "-af", f"apad,atrim=0:{dur}", "-ar", "44100", "-ac", "1", a], check=True)
    audios.append(a)
lista = os.path.join(tmp, "lista.txt")
with open(lista, "w") as f:
    f.writelines(f"file '{a}'\n" for a in audios)
audio_total = os.path.join(tmp, "audio.wav")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, audio_total], check=True)
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(QPS), "-i", os.path.join(tmp, "q%05d.png"), "-i", audio_total,
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "24",
                "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", saida], check=True)
print("ok", saida, n, "quadros")
