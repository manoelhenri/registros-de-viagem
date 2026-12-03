"""Narração do Clóvis com o Kokoro (modelo aberto de voz, Apache 2.0), local e sem serviço pago.

Uso: python3 voz_kokoro.py "<texto>" saida.wav [voz] [velocidade]
Vozes pt-BR: pm_santa, pm_alex (masculinas), pf_dora (feminina).
Dependências: pip install kokoro-onnx soundfile; arquivos do modelo (kokoro-v1.0.onnx e
voices-v1.0.bin) baixados das releases do GitHub thewh1teagle/kokoro-onnx (model-files-v1.0).
O caminho dos arquivos vem da variável KOKORO_DIR (padrão: pasta atual).
"""
import os
import sys

import soundfile as sf
from kokoro_onnx import Kokoro

texto, saida = sys.argv[1], sys.argv[2]
voz = sys.argv[3] if len(sys.argv) > 3 else "pm_santa"
vel = float(sys.argv[4]) if len(sys.argv) > 4 else 1.05
pasta = os.environ.get("KOKORO_DIR", ".")
k = Kokoro(os.path.join(pasta, "kokoro-v1.0.onnx"), os.path.join(pasta, "voices-v1.0.bin"))
amostras, taxa = k.create(texto, voice=voz, speed=vel, lang="pt-br")
sf.write(saida, amostras, taxa)
print("ok", saida, round(len(amostras) / taxa, 2), "s")
