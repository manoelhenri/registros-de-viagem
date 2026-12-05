"""Camadas do Clóvis para o jogo: um sprite por gesto (boca fechada) e as bocas como recortes
pequenos que vão por cima, no mesmo lugar, em qualquer gesto (a cabeça não mexe entre gestos).

Uso: python3 arte/quem-sabe-sobe/clovis_camadas.py <pasta_renders> <pasta_saida>
A pasta de renders tem gesto-<aceno|aponta|comemora|espanto>.png (QSS_BOCA=fechada) e
boca-<A|E|O>.png (gesto aceno), todos com QSS_SPRITE=1 e o mesmo tamanho.
Saída: gesto-*.webp, boca-*.webp, camadas.json (onde cada boca entra) e um teste de emenda
(comemora + boca A) para conferir a olho que o recorte não aparece.
"""
import json
import os
import sys

from PIL import Image, ImageChops, ImageFilter

entrada, saida = sys.argv[1], sys.argv[2]
os.makedirs(saida, exist_ok=True)
GESTOS = ["aceno", "aponta", "comemora", "espanto"]
base = Image.open(os.path.join(entrada, "gesto-aceno.png")).convert("RGBA")
indice = {"tamanho": base.size, "gestos": {}, "bocas": {}}

for g in GESTOS:
    im = Image.open(os.path.join(entrada, f"gesto-{g}.png")).convert("RGBA")
    im.save(os.path.join(saida, f"gesto-{g}.webp"), quality=85, method=6)
    indice["gestos"][g] = f"gesto-{g}.webp"

# a caixa da boca é onde alguma vogal difere da boca fechada (com folga), igual para as três
caixa = None
for b in ("A", "E", "O"):
    im = Image.open(os.path.join(entrada, f"boca-{b}.png")).convert("RGBA")
    # desfoca antes do limiar: o ruído do render deixa pontinhos soltos pela imagem toda, a boca não
    dif = ImageChops.difference(im, base).convert("L").filter(ImageFilter.GaussianBlur(4)).point(lambda v: 255 if v > 30 else 0)
    bb = dif.getbbox()
    caixa = bb if caixa is None else (min(caixa[0], bb[0]), min(caixa[1], bb[1]), max(caixa[2], bb[2]), max(caixa[3], bb[3]))
x0, y0, x1, y1 = caixa[0] - 6, caixa[1] - 6, caixa[2] + 6, caixa[3] + 6
for b in ("fechada", "A", "E", "O"):
    arq = "gesto-aceno.png" if b == "fechada" else f"boca-{b}.png"
    rec = Image.open(os.path.join(entrada, arq)).convert("RGBA").crop((x0, y0, x1, y1))
    rec.save(os.path.join(saida, f"boca-{b}.webp"), quality=90, method=6)
    indice["bocas"][b] = {"arquivo": f"boca-{b}.webp", "x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0}

json.dump(indice, open(os.path.join(saida, "camadas.json"), "w"), indent=1)
teste = Image.open(os.path.join(entrada, "gesto-comemora.png")).convert("RGBA")
teste.alpha_composite(Image.open(os.path.join(saida, "boca-A.webp")).convert("RGBA"), (x0, y0))
fundo = Image.new("RGBA", teste.size, (250, 236, 240, 255))
fundo.alpha_composite(teste)
fundo.convert("RGB").save(os.path.join(saida, "teste-emenda.png"))
area = (x1 - x0) * (y1 - y0) / (base.size[0] * base.size[1])
print("ok", saida, "boca", (x0, y0, x1, y1), f"{area:.1%} da imagem")

# Versão para o jogo (static-jogos/quem-sabe-sobe/arte2/): os gestos recortados pela mesma caixa,
# as quatro bocas numa fileira (fechada, A, E, O) para o CSS trocar com steps() enquanto ele fala,
# e o módulo clovis.js com as medidas. Uso: ... clovis_camadas.py <renders> <saida> <pasta_do_jogo>
if len(sys.argv) > 3:
    jogo = sys.argv[3]
    gs = {g: Image.open(os.path.join(entrada, f"gesto-{g}.png")).convert("RGBA") for g in GESTOS}
    u = None
    for im in gs.values():
        b = im.getchannel("A").point(lambda a: 255 if a > 4 else 0).getbbox()
        u = b if u is None else (min(u[0], b[0]), min(u[1], b[1]), max(u[2], b[2]), max(u[3], b[3]))
    for g, im in gs.items():
        im.crop(u).save(os.path.join(jogo, f"clovis-{g}.webp"), quality=85, method=6)
    bw, bh = x1 - x0, y1 - y0
    fileira = Image.new("RGBA", (bw * 4, bh), (0, 0, 0, 0))
    for i, b in enumerate(("fechada", "A", "E", "O")):
        fileira.alpha_composite(Image.open(os.path.join(saida, f"boca-{b}.webp")).convert("RGBA"), (i * bw, 0))
    fileira.save(os.path.join(jogo, "clovis-bocas.webp"), quality=90, method=6)
    medidas = {"w": u[2] - u[0], "h": u[3] - u[1], "boca": {"x": x0 - u[0], "y": y0 - u[1], "w": bw, "h": bh}, "gestos": GESTOS}
    with open(os.path.join(jogo, "clovis.js"), "w") as f:
        f.write("// Gerado por arte/quem-sabe-sobe/clovis_camadas.py: medidas das camadas do Clóvis.\n")
        f.write("export const CLOVIS = " + json.dumps(medidas, separators=(",", ":")) + ";\n")
    print("ok jogo", jogo, medidas)
