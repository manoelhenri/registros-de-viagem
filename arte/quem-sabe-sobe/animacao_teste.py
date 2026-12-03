"""Teste de animação (complemento 7): um pulinho completo do Pastelzinho, medido de ponta a ponta.

Uso: python3 arte/quem-sabe-sobe/animacao_teste.py <pasta_saida> [quadros] [amostras] [largura] [altura]

1. Renderiza os quadros (12 por segundo) com fundo transparente, medindo o tempo de cada um.
2. Corta todos pelo mesmo retângulo (a união do que aparece em algum quadro), para os pés não
   "pularem" de um quadro para outro, e monta a folha de sprites em grade.
3. Salva em WebP (com perda, alfa) e PNG, e escreve o manifesto JSON (quadros, duração, pé,
   tamanhos) e o relatório de custo (tempo, arquivo, memória decodificada).
"""
import json
import math
import os
import subprocess
import sys
import time

from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
pasta = sys.argv[1] if len(sys.argv) > 1 else "/tmp/anim"
QUADROS = int(sys.argv[2]) if len(sys.argv) > 2 else 12
AMOSTRAS = int(sys.argv[3]) if len(sys.argv) > 3 else 32
LARG = int(sys.argv[4]) if len(sys.argv) > 4 else 450
ALT = int(sys.argv[5]) if len(sys.argv) > 5 else 600
QPS = 12
os.makedirs(pasta, exist_ok=True)

# 1. render
tempos = []
for i in range(QUADROS):
    caminho = os.path.join(pasta, f"q{i:02d}.png")
    ini = time.time()
    env = dict(os.environ, QSS_T=str(i / QUADROS))
    r = subprocess.run([sys.executable, os.path.join(AQUI, "pastelzinho_b.py"), "quadro", caminho, str(AMOSTRAS), str(LARG), str(ALT)],
                       env=env, capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(caminho):
        print(r.stdout[-2000:], r.stderr[-2000:])
        sys.exit(1)
    tempos.append(round(time.time() - ini, 1))
    print(f"quadro {i + 1}/{QUADROS}: {tempos[-1]} s", flush=True)

# 2. corte comum e folha
imgs = [Image.open(os.path.join(pasta, f"q{i:02d}.png")).convert("RGBA") for i in range(QUADROS)]
caixa = None
for im in imgs:
    b = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
    if b:
        caixa = b if caixa is None else (min(caixa[0], b[0]), min(caixa[1], b[1]), max(caixa[2], b[2]), max(caixa[3], b[3]))
m = 4
caixa = (max(0, caixa[0] - m), max(0, caixa[1] - m), min(LARG, caixa[2] + m), min(ALT, caixa[3] + m))
cortes = [im.crop(caixa) for im in imgs]
qw, qh = cortes[0].size
colunas = math.ceil(math.sqrt(QUADROS))
linhas = math.ceil(QUADROS / colunas)
folha = Image.new("RGBA", (qw * colunas, qh * linhas), (0, 0, 0, 0))
quadros = []
for i, c in enumerate(cortes):
    x, y = (i % colunas) * qw, (i // colunas) * qh
    folha.paste(c, (x, y))
    quadros.append({"x": x, "y": y, "w": qw, "h": qh})
webp = os.path.join(pasta, "pastelzinho-pulinho.webp")
png = os.path.join(pasta, "pastelzinho-pulinho.png")
folha.save(webp, "WEBP", quality=82, method=6)
folha.save(png, optimize=True)

# pé: a base dos pés no quadro parado (o 1º), centro horizontal do conteúdo
a0 = cortes[0].getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
pe = {"x": round((a0[0] + a0[2]) / 2), "y": a0[3]}
manifesto = {
    "nome": "pastelzinho-pulinho", "personagem": "pastel", "qps": QPS, "repete": True,
    "folha": os.path.basename(webp), "quadros": quadros, "pe": pe,
    "origem": "arte/quem-sabe-sobe/pastelzinho_b.py (Blender, gerado por script)", "licenca": "própria",
}
with open(os.path.join(pasta, "pastelzinho-pulinho.json"), "w") as f:
    json.dump(manifesto, f, indent=1, ensure_ascii=False)

relatorio = {
    "quadros": QUADROS, "qps": QPS, "duracao_s": round(QUADROS / QPS, 2),
    "render": {"amostras": AMOSTRAS, "tamanho_render": [LARG, ALT], "tempo_por_quadro_s": tempos,
               "tempo_total_s": round(sum(tempos), 1), "media_s": round(sum(tempos) / len(tempos), 1)},
    "folha": {"tamanho_px": list(folha.size), "quadro_px": [qw, qh],
              "webp_kb": round(os.path.getsize(webp) / 1024, 1), "png_kb": round(os.path.getsize(png) / 1024, 1),
              "memoria_decodificada_mb": round(folha.size[0] * folha.size[1] * 4 / 1024 / 1024, 2)},
}
with open(os.path.join(pasta, "relatorio.json"), "w") as f:
    json.dump(relatorio, f, indent=1, ensure_ascii=False)
print(json.dumps(relatorio, ensure_ascii=False))
