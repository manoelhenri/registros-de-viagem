"""Sincronia aproximada da boca do Clóvis com a fala (12 quadros por segundo).

Uso como módulo: linha_do_tempo(caminho_audio, texto) -> lista de bocas, uma por quadro de 1/12 s.
Uso direto:     python3 sincronia.py <audio> "<texto>"   (imprime o JSON da linha do tempo)

Como funciona: mede a energia do áudio em janelas de 1/12 s; janela com voz recebe a vogal da
sílaba que cai naquele trecho (as sílabas do texto são espalhadas, em ordem, pelos trechos com
voz); sem voz, boca fechada. Vogal A vira boca A; E e I viram E; O e U viram O. Sílaba longa
fecha no último quadro, como o boneco de TV que "bate" a boca a cada sílaba.
"""
import json
import re
import subprocess
import sys

import numpy as np

QPS = 12
TAXA = 16000


def ler_audio(caminho):
    bruto = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", caminho, "-ac", "1", "-ar", str(TAXA), "-f", "s16le", "-"],
                           capture_output=True, check=True).stdout
    return np.frombuffer(bruto, np.int16).astype(np.float32) / 32768


def silabas(frase):
    sem = frase.lower()
    for a, b in (("á", "a"), ("à", "a"), ("ã", "a"), ("â", "a"), ("é", "e"), ("ê", "e"), ("í", "i"), ("ó", "o"),
                 ("ô", "o"), ("õ", "o"), ("ú", "u"), ("ç", "s")):
        sem = sem.replace(a, b)
    out = []
    for palavra in re.findall(r"[a-z]+", sem):
        out.extend(re.findall(r"[^aeiou]*[aeiou]+(?:[^aeiou]*$)?", palavra) or [palavra])
    return out


def boca_da_vogal(sil):
    v = next((c for c in sil if c in "aeiou"), "a")
    return {"a": "A", "e": "E", "i": "E", "o": "O", "u": "O"}[v]


def linha_do_tempo(caminho, texto):
    x = ler_audio(caminho)
    passo = TAXA // QPS
    n = int(np.ceil(len(x) / passo))
    energia = np.array([np.sqrt(np.mean(x[i * passo:(i + 1) * passo] ** 2) + 1e-12) for i in range(n)])
    limiar = 0.18 * energia.max()
    voz = energia > limiar
    idx = np.flatnonzero(voz)
    sil = silabas(texto)
    bocas = ["fechada"] * n
    if len(idx) and sil:
        dono = [min(len(sil) - 1, int(k * len(sil) / len(idx))) for k in range(len(idx))]
        for k, (q, s) in enumerate(zip(idx, dono)):
            bocas[q] = boca_da_vogal(sil[s])
        # fecha no último quadro de sílabas com 3 quadros ou mais
        inicio = 0
        for k in range(1, len(dono) + 1):
            if k == len(dono) or dono[k] != dono[inicio]:
                if k - inicio >= 3:
                    bocas[idx[k - 1]] = "fechada"
                inicio = k
    return bocas


if __name__ == "__main__":
    b = linha_do_tempo(sys.argv[1], sys.argv[2])
    print(json.dumps({"qps": QPS, "bocas": b}, ensure_ascii=False))
