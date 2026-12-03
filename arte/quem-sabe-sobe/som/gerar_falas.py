"""Gera os áudios das falas fixas do Clóvis (falas_clovis.json) com o Kokoro, voz escolhida pelo dono.

Uso: KOKORO_DIR=<pasta do modelo> python3 gerar_falas.py <pasta_saida>
Saída: um .mp3 por fala (clovis-<gatilho>-<n>.mp3) e falas.json com texto, arquivo e duração.
"""
import json
import os
import subprocess
import sys

import soundfile as sf
from kokoro_onnx import Kokoro

AQUI = os.path.dirname(os.path.abspath(__file__))
saida = sys.argv[1] if len(sys.argv) > 1 else "/tmp/falas"
os.makedirs(saida, exist_ok=True)
cfg = json.load(open(os.path.join(AQUI, "falas_clovis.json"), encoding="utf-8"))
pasta = os.environ.get("KOKORO_DIR", ".")
k = Kokoro(os.path.join(pasta, "kokoro-v1.0.onnx"), os.path.join(pasta, "voices-v1.0.bin"))
contagem, lista, total = {}, [], 0
for gatilho, texto in cfg["falas"]:
    contagem[gatilho] = contagem.get(gatilho, 0) + 1
    nome = f"clovis-{gatilho}-{contagem[gatilho]}"
    amostras, taxa = k.create(texto, voice=cfg["voz"], speed=cfg["velocidade"], lang="pt-br")
    wav = os.path.join(saida, nome + ".wav")
    sf.write(wav, amostras, taxa)
    mp3 = os.path.join(saida, nome + ".mp3")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", wav, "-ac", "1", "-b:a", "64k", mp3], check=True)
    os.remove(wav)
    tam = os.path.getsize(mp3)
    total += tam
    lista.append({"gatilho": gatilho, "texto": texto, "arquivo": nome + ".mp3", "duracao_s": round(len(amostras) / taxa, 2), "kb": round(tam / 1024, 1)})
json.dump({"voz": cfg["voz"], "falas": lista, "total_kb": round(total / 1024, 1)}, open(os.path.join(saida, "falas.json"), "w"), ensure_ascii=False, indent=1)
print("ok", len(lista), "falas,", round(total / 1024, 1), "KB")
