"""Escalação do elenco: os sprites transparentes lado a lado num fundo claro de estúdio, e o teste
de silhueta (todos em preto sobre creme).

Uso: python3 arte/quem-sabe-sobe/escalacao.py <pasta_dos_sprites> <saida.png> [silhueta.png]
A pasta tem um PNG transparente por personagem (QSS_SPRITE=1 no elenco.py e no clovis.py).
O fundo segue o benchmark (4/12/2026): pastel claro, chão creme e purpurina dourada, longe do
roxo escuro de estúdio noturno da primeira rodada.
"""
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

pasta, saida = sys.argv[1], sys.argv[2]
silhueta = sys.argv[3] if len(sys.argv) > 3 else None
ORDEM = ["jandir", "bibi", "pastelzinho", "caju", "clovis", "rainha", "dj", "zeca", "faisca"]
W, H = 2600, 1100
CHAO = 900
rnd = random.Random(7)


def recorta(im):
    caixa = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
    return im.crop(caixa)


sprites = []
for nome in ORDEM:
    caminho = os.path.join(pasta, f"{nome}.png")
    if os.path.exists(caminho):
        sprites.append((nome, recorta(Image.open(caminho).convert("RGBA"))))

# fundo: degradê lilás para rosa, chão creme, faixa de lâmpadas e purpurina dourada
fundo = Image.new("RGB", (W, H))
d = ImageDraw.Draw(fundo)
for y in range(CHAO):
    t = y / CHAO
    cor = tuple(int(a + (b - a) * t) for a, b in zip((206, 196, 245), (255, 214, 228)))
    d.line([(0, y), (W, y)], fill=cor)
for y in range(CHAO, H):
    t = (y - CHAO) / (H - CHAO)
    cor = tuple(int(a + (b - a) * t) for a, b in zip((255, 240, 214), (246, 226, 190)))
    d.line([(0, y), (W, y)], fill=cor)
d.rectangle((0, CHAO - 8, W, CHAO + 4), fill=(214, 170, 74))
for x in range(30, W, 60):
    d.ellipse((x - 9, 40 - 9, x + 9, 40 + 9), fill=(255, 236, 160), outline=(214, 170, 74), width=3)
brilho = Image.new("RGBA", (W, H), (0, 0, 0, 0))
db = ImageDraw.Draw(brilho)
for _ in range(900):
    x, y = rnd.uniform(0, W), rnd.uniform(70, CHAO - 20)
    r = rnd.choice((1.5, 2, 2.5, 3.5))
    db.ellipse((x - r, y - r, x + r, y + r), fill=(240, 196, 90, rnd.randint(70, 190)))
fundo = Image.alpha_composite(fundo.convert("RGBA"), brilho)

# escala comum: o mais alto ocupa 78% da altura até o chão
alto = max(s.height for _, s in sprites)
escala = (CHAO - 40) * 0.82 / alto
larguras = [int(s.width * escala) for _, s in sprites]
folga = (W - sum(larguras)) / (len(sprites) + 1)
x = folga
sombras = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ds = ImageDraw.Draw(sombras)
posicoes = []
for (nome, s), lw in zip(sprites, larguras):
    lh = int(s.height * escala)
    im = s.resize((lw, lh), Image.LANCZOS)
    base = CHAO + 60
    ds.ellipse((x + lw * 0.12, base - 22, x + lw * 0.88, base + 22), fill=(120, 80, 60, 110))
    posicoes.append((im, int(x), base - lh))
    x += lw + folga
fundo = Image.alpha_composite(fundo, sombras.filter(ImageFilter.GaussianBlur(14)))
for im, px, py in posicoes:
    fundo.alpha_composite(im, (px, py))
fundo.convert("RGB").save(saida, quality=92)
print("ok", saida, [n for n, _ in sprites])

if silhueta:
    creme = Image.new("RGBA", (W, H), (250, 240, 222, 255))
    for im, px, py in posicoes:
        preto = Image.new("RGBA", im.size, (24, 16, 30, 255))
        preto.putalpha(im.getchannel("A").point(lambda a: 255 if a > 100 else 0))
        creme.alpha_composite(preto, (px, py))
    creme.convert("RGB").save(silhueta, quality=92)
    print("ok", silhueta)
