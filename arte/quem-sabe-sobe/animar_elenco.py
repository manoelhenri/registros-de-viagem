"""Renderiza as animações do elenco quadro a quadro (12 qps) e monta as folhas de sprite.

Uso: python3 arte/quem-sabe-sobe/animar_elenco.py <pasta_saida> [personagens...] [--acoes=entrada,vitoria]
     [--amostras=16] [--tamanho=360x480]

Para cada personagem e ação: <pasta>/<quem>/<acao>/q00.png..., a folha <pasta>/<quem>-<acao>.webp
(quadros lado a lado, fundo transparente, para o jogo desenhar no canvas) e uma prévia em GIF.
Quadros já renderizados não são refeitos, então dá para interromper e continuar.
"""
import json
import os
import subprocess
import sys

from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
QPS = 12
QUADROS = {"entrada": 18, "vitoria": 12, "acertou": 8, "errou": 12, "celebra": 24, "sabotado": 12}
TODOS = ["jandir", "bibi", "pastelzinho", "caju", "rainha", "dj", "zeca", "faisca"]

pasta = sys.argv[1]
opcoes = dict(a[2:].split("=", 1) for a in sys.argv[2:] if a.startswith("--"))
quem = [a for a in sys.argv[2:] if not a.startswith("--")] or TODOS
acoes = opcoes.get("acoes", ",".join(QUADROS)).split(",")
amostras = opcoes.get("amostras", "16")
larg, alt = opcoes.get("tamanho", "360x480").split("x")

indice = {}
for q in quem:
    for acao in acoes:
        n = QUADROS[acao]
        dest = os.path.join(pasta, q, acao)
        os.makedirs(dest, exist_ok=True)
        quadros = []
        for i in range(n):
            arq = os.path.join(dest, f"q{i:02d}.png")
            if not os.path.exists(arq):
                # entrada não repete: vai de 0 a 1; as outras repetem, então o último quadro não repete o primeiro
                t = i / (n - 1) if acao == "entrada" else i / n
                amb = dict(os.environ, QSS_SPRITE="1", QSS_ACAO=acao, QSS_T=f"{t:.4f}")
                cmd = [os.path.join(AQUI, "pastelzinho_b.py"), "quadro"] if q == "pastelzinho" else [os.path.join(AQUI, "elenco.py"), q]
                r = subprocess.run([sys.executable] + cmd + [arq, amostras, larg, alt],
                                   env=amb, capture_output=True, text=True)
                if not os.path.exists(arq):
                    print("ERRO", q, acao, i, r.stdout[-400:], r.stderr[-400:], flush=True)
                    sys.exit(1)
            quadros.append(Image.open(arq).convert("RGBA"))
        # recorta todos os quadros pela mesma caixa (a união do que aparece em algum quadro):
        # a folha fica menor na memória da TV e o boneco não pula de lugar entre um quadro e outro
        caixa = None
        for im in quadros:
            b = im.getchannel("A").point(lambda a: 255 if a > 4 else 0).getbbox()
            if b:
                caixa = b if caixa is None else (min(caixa[0], b[0]), min(caixa[1], b[1]), max(caixa[2], b[2]), max(caixa[3], b[3]))
        x0, y0, x1, y1 = max(0, caixa[0] - 2), max(0, caixa[1] - 2), min(quadros[0].width, caixa[2] + 2), min(quadros[0].height, caixa[3] + 2)
        quadros = [im.crop((x0, y0, x1, y1)) for im in quadros]
        w, h = quadros[0].size
        folha = Image.new("RGBA", (w * n, h), (0, 0, 0, 0))
        for i, im in enumerate(quadros):
            folha.alpha_composite(im, (i * w, 0))
        folha.save(os.path.join(pasta, f"{q}-{acao}.webp"), quality=82, method=6)
        # onde o recorte fica dentro do quadro inteiro (para alinhar os pés de todas as ações)
        indice[f"{q}-{acao}"] = {"w": w, "h": h, "x": x0, "y": y0, "quadros": n, "quadroW": int(larg), "quadroH": int(alt)}
        fundo = [Image.alpha_composite(Image.new("RGBA", (w, h), (250, 236, 240, 255)), im).convert("P", palette=Image.ADAPTIVE)
                 for im in quadros]
        fundo[0].save(os.path.join(pasta, f"{q}-{acao}.gif"), save_all=True, append_images=fundo[1:],
                      duration=round(1000 / QPS), loop=0, disposal=2)
        print("ok", q, acao, n, "quadros", flush=True)

arq_indice = os.path.join(pasta, "folhas.json")
antigo = json.load(open(arq_indice)) if os.path.exists(arq_indice) else {}
antigo.update(indice)
json.dump(antigo, open(arq_indice, "w"), indent=1, sort_keys=True)
# a mesma coisa como módulo JS, para o jogo importar sem esperar um fetch (static-jogos/quem-sabe-sobe/arte2/)
with open(os.path.join(pasta, "folhas.js"), "w") as f:
    f.write("// Gerado por arte/quem-sabe-sobe/animar_elenco.py: recorte de cada folha de sprite.\n")
    f.write("export const FOLHAS = " + json.dumps(antigo, sort_keys=True, separators=(",", ":")) + ";\n")
print("ok índice", arq_indice, flush=True)
