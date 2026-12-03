"""Identidade sonora do Quem Sabe, Sobe!: instrumentos de brinquedo sintetizados (nada gravado).

Uso: python3 identidade.py <pasta_saida>

Gera WAVs (44,1 kHz, mono) com a vinheta e os efeitos principais, e o "murmúrio" do Clóvis:
uma fala sem palavras que segue as sílabas e a entonação da frase da legenda.
Instrumentos: xilofone de brinquedo, pianinho de brinquedo, kazoo, palmas, apito de êmbolo e
bloco de madeira. Tudo por síntese aditiva/FM e ruído filtrado, com numpy.
"""
import math
import os
import re
import sys
import wave

import numpy as np

TAXA = 44100
pasta = sys.argv[1] if len(sys.argv) > 1 else "/tmp/som"
os.makedirs(pasta, exist_ok=True)
rng = np.random.default_rng(7)


def t(seg):
    return np.arange(int(seg * TAXA)) / TAXA


def nota(n):
    """Número MIDI para Hz."""
    return 440.0 * 2 ** ((n - 69) / 12)


def env(dur, ataque=0.003, queda=0.3):
    x = t(dur)
    a = np.clip(x / ataque, 0, 1)
    return a * np.exp(-x / queda)


def xilofone(n, dur=0.6, vol=0.5):
    f = nota(n)
    x = t(dur)
    s = np.zeros_like(x)
    for parcial, amp, queda in ((1.0, 1.0, 0.35), (3.93, 0.35, 0.08), (9.2, 0.15, 0.03)):
        s += amp * np.sin(2 * np.pi * f * parcial * x) * np.exp(-x / queda)
    s += 0.25 * rng.standard_normal(len(x)) * np.exp(-x / 0.004)  # batida da baqueta
    return vol * s * np.clip(x / 0.001, 0, 1)


def pianinho(n, dur=0.8, vol=0.4):
    """Piano de brinquedo: palheta de metal, FM com sino e desafinação leve."""
    f = nota(n) * (1 + rng.uniform(-0.004, 0.004))
    x = t(dur)
    mod = 2.2 * np.exp(-x / 0.15) * np.sin(2 * np.pi * f * 3.5 * x)
    s = np.sin(2 * np.pi * f * x + mod) * env(dur, 0.002, 0.45)
    return vol * s


def kazoo(n_ini, n_fim, dur, vol=0.35, vibrato=6.0):
    """Kazoo: dente de serra com zumbido (formantes de membrana) e vibrato."""
    x = t(dur)
    f = nota(n_ini) * (nota(n_fim) / nota(n_ini)) ** (x / dur)
    f = f * (1 + 0.012 * np.sin(2 * np.pi * vibrato * x))
    fase = 2 * np.pi * np.cumsum(f) / TAXA
    s = 2 * ((fase / (2 * np.pi)) % 1) - 1
    s = s + 0.3 * np.sign(np.sin(fase * 2))  # zumbido
    s = filtro_passa_banda(s, 900, 0.7) + 0.6 * filtro_passa_banda(s, 2400, 0.9)
    e = np.clip(x / 0.03, 0, 1) * np.clip((dur - x) / 0.05, 0, 1)
    return vol * normaliza(s) * e


def palma(vol=0.5):
    x = t(0.18)
    s = np.zeros_like(x)
    for atraso in (0.0, 0.008, 0.017):  # várias mãos: rajadas curtas defasadas
        i = int(atraso * TAXA)
        r = rng.standard_normal(len(x) - i) * np.exp(-np.arange(len(x) - i) / TAXA / 0.02)
        s[i:] += r
    return vol * normaliza(filtro_passa_banda(s, 1500, 1.2))


def apito(n_ini, n_fim, dur, vol=0.35):
    """Apito de êmbolo (slide whistle): seno puro com glissando e um pouco de sopro."""
    x = t(dur)
    curva = (1 - np.cos(np.pi * x / dur)) / 2
    f = nota(n_ini) + (nota(n_fim) - nota(n_ini)) * curva
    fase = 2 * np.pi * np.cumsum(f) / TAXA
    s = np.sin(fase) + 0.05 * rng.standard_normal(len(x))
    e = np.clip(x / 0.02, 0, 1) * np.clip((dur - x) / 0.04, 0, 1)
    return vol * s * e


def bloco(n=72, vol=0.5):
    """Bloco de madeira: ruído curto num filtro ressonante estreito."""
    x = t(0.15)
    s = rng.standard_normal(len(x)) * np.exp(-x / 0.004)
    return vol * normaliza(filtro_passa_banda(s, nota(n), 12)) * np.exp(-x / 0.05)


def gosma(dur=0.7, vol=0.45):
    """Sabotagem de gosma: ruído grave com filtro que desce (splash pegajoso)."""
    x = t(dur)
    s = rng.standard_normal(len(x))
    out = np.zeros_like(s)
    bloco_n = 512
    for i in range(0, len(s), bloco_n):
        fc = 1800 * (1 - i / len(s)) ** 2 + 150
        out[i:i + bloco_n] = filtro_passa_banda(s[i:i + bloco_n + 0], fc, 3)[:len(s[i:i + bloco_n])]
    bolhas = np.zeros_like(x)
    for k in range(7):
        i = int(rng.uniform(0.1, 0.9) * len(x))
        n = int(0.04 * TAXA)
        if i + n < len(x):
            xx = np.arange(n) / TAXA
            bolhas[i:i + n] += np.sin(2 * np.pi * (300 + 900 * xx / 0.04) * xx) * np.exp(-xx / 0.012)
    return vol * normaliza(out * np.exp(-x / 0.35) + 0.5 * bolhas)


def filtro_passa_banda(s, fc, q):
    """Biquad passa-banda (RBJ) aplicado amostra a amostra (rápido o bastante para clipes curtos)."""
    w0 = 2 * math.pi * fc / TAXA
    alfa = math.sin(w0) / (2 * q)
    b0, b1, b2 = alfa, 0.0, -alfa
    a0, a1, a2 = 1 + alfa, -2 * math.cos(w0), 1 - alfa
    b0, b1, b2, a1, a2 = b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0
    y = np.zeros_like(s)
    x1 = x2 = y1 = y2 = 0.0
    for i, xi in enumerate(s):
        yi = b0 * xi + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
        y[i] = yi
        x2, x1, y2, y1 = x1, xi, y1, yi
    return y


def normaliza(s, pico=1.0):
    m = np.max(np.abs(s)) or 1.0
    return s * (pico / m)


def suaviza_pontas(som, ms_fim=25):
    """Rampa curta no começo e no fim: corte seco de som vira estalo (clique)."""
    som = som.copy()
    n = min(len(som) // 2, int(ms_fim / 1000 * TAXA))
    som[-n:] *= np.linspace(1, 0, n) ** 2
    n0 = min(len(som) // 2, int(0.001 * TAXA))
    som[:n0] *= np.linspace(0, 1, n0)
    return som


def mix(trilhas, dur):
    out = np.zeros(int(dur * TAXA))
    for inicio, som in trilhas:
        som = suaviza_pontas(som)
        i = int(inicio * TAXA)
        n = min(len(som), len(out) - i)
        out[i:i + n] += som[:n]
    return out


def salvar(nome, s):
    s = normaliza(s, 0.89)
    # leve "sala": duas reflexões curtas, como estúdio pequeno
    eco = np.zeros_like(s)
    for atraso, g in ((0.031, 0.18), (0.057, 0.1)):
        i = int(atraso * TAXA)
        eco[i:] += g * s[:-i]
    s = normaliza(s + eco, 0.89)
    caminho = os.path.join(pasta, nome + ".wav")
    with wave.open(caminho, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TAXA)
        w.writeframes((s * 32767).astype(np.int16).tobytes())
    print("ok", caminho, round(len(s) / TAXA, 2), "s")


# ---------------------------------------------------------------- vinheta (abertura)
# Motivo de quatro notas que sobe (Quem-Sa-be-SO-be!), em Dó maior, repetido um tom acima.
BPM = 132
batida = 60 / BPM
trilhas = []
motivo = [60, 64, 67, 72]
for rep, base in enumerate((0, 2)):
    for k, n in enumerate(motivo):
        inicio = rep * 2 * batida + k * batida / 2
        trilhas.append((inicio, xilofone(n + base, 0.7, 0.55)))
    for k, n in enumerate((48, 55)):
        trilhas.append((rep * 2 * batida + k * batida, pianinho(n + base, 0.9, 0.3)))
# resposta do kazoo e palmas no contratempo
trilhas.append((4 * batida, kazoo(67, 72, 1.3 * batida, 0.4)))
for k in range(4):
    trilhas.append((4 * batida + k * batida / 2 + batida / 4, palma(0.35)))
# fecho: apito sobe ("Sobe!") e acorde no pianinho
trilhas.append((6 * batida, apito(60, 84, 0.55, 0.4)))
for n in (60, 64, 67, 72, 76):
    trilhas.append((6 * batida + 0.55, pianinho(n, 1.4, 0.28)))
trilhas.append((6 * batida + 0.55, xilofone(84, 1.0, 0.5)))
salvar("vinheta", mix(trilhas, 6 * batida + 2.1))

# ---------------------------------------------------------------- efeitos
salvar("acertou", mix([(0, xilofone(72)), (0.09, xilofone(76)), (0.18, xilofone(79)), (0.27, xilofone(84, 0.9))], 1.2))
salvar("errou", mix([(0, kazoo(62, 61, 0.28)), (0.3, kazoo(61, 60, 0.28)), (0.6, kazoo(60, 55, 0.75, vibrato=9))], 1.45))
salvar("porta_abre", mix([(0, bloco(76)), (0.08, bloco(71)), (0.2, apito(55, 79, 0.5, 0.3)), (0.62, pianinho(79, 0.8)), (0.62, pianinho(84, 0.8))], 1.5))
salvar("sabotagem_gosma", mix([(0, gosma())], 0.8))
salvar("sobe_degrau", mix([(0, bloco(79, 0.4)), (0.05, pianinho(72, 0.5)), (0.12, pianinho(79, 0.6))], 0.8))
fanfarra = [(0, kazoo(67, 67, 0.18)), (0.2, kazoo(67, 67, 0.18)), (0.4, kazoo(67, 67, 0.18)), (0.6, kazoo(72, 72, 0.8))]
fanfarra += [(0.6 + k * 0.11, palma(0.4)) for k in range(10)]
fanfarra += [(0.6, xilofone(n, 1.2, 0.35)) for n in (72, 76, 79)]
salvar("vitoria", mix(fanfarra, 2.2))


# ---------------------------------------------------------------- murmúrio do Clóvis
VOGAIS = {"a": (800, 1250), "e": (480, 2050), "i": (300, 2350), "o": (500, 900), "u": (330, 800)}


def silabas(frase):
    """Separação simples em sílabas para dar ritmo (não precisa ser gramatical)."""
    sem = frase.lower()
    for a, b in (("á", "a"), ("à", "a"), ("ã", "a"), ("â", "a"), ("é", "e"), ("ê", "e"), ("í", "i"), ("ó", "o"),
                 ("ô", "o"), ("õ", "o"), ("ú", "u"), ("ç", "s")):
        sem = sem.replace(a, b)
    saida = []
    for palavra in re.findall(r"[a-z]+|[!?.,]", sem):
        if palavra in "!?.,":
            saida.append(palavra)
            continue
        saida.extend(re.findall(r"[^aeiou]*[aeiou]+(?:[^aeiou]*$)?", palavra) or [palavra])
    return saida


def murmurio(frase, f0=150.0, vol=0.6):
    """Fala de boneco: cada sílaba vira um "blá" com a vogal certa e a entonação da frase."""
    sil = silabas(frase)
    partes = []
    n_sil = sum(1 for s in sil if s not in "!?.,")
    k = 0
    for s in sil:
        if s in "!?.,":
            partes.append(np.zeros(int((0.22 if s in ".!?" else 0.12) * TAXA)))  # pausa
            continue
        k += 1
        v = next((c for c in s if c in VOGAIS), "a")
        dur = 0.085 + 0.025 * len(s) + rng.uniform(-0.01, 0.015)
        x = t(dur)
        pos = k / max(1, n_sil)
        # entonação: sobe no começo, cai no fim; exclamação termina subindo
        alvo = f0 * (1.0 + 0.18 * math.sin(pos * math.pi) + (0.25 * pos if frase.strip().endswith("!") else -0.12 * pos))
        f = alvo * (1 + 0.04 * np.sin(2 * np.pi * 5.5 * x))
        fase = 2 * np.pi * np.cumsum(f) / TAXA
        fonte = sum(np.sin(h * fase) / h for h in range(1, 18))  # pulso glotal aproximado
        f1, f2 = VOGAIS[v]
        voz = filtro_passa_banda(fonte, f1, 4) + 0.7 * filtro_passa_banda(fonte, f2, 6)
        e = np.clip(x / 0.012, 0, 1) * np.clip((dur - x) / 0.02, 0, 1)
        sil_som = voz * e
        if s[0] not in "aeiou":  # consoante: estalo de ruído curto
            n = int(0.018 * TAXA)
            sil_som[:n] += 0.6 * rng.standard_normal(n) * np.exp(-np.arange(n) / TAXA / 0.006) * np.max(np.abs(voz))
        partes.append(suaviza_pontas(sil_som, 12))
    return vol * normaliza(np.concatenate(partes))


salvar("clovis_murmurio", murmurio("Boa noite, auditório! Está começando o Quem Sabe, Sobe!"))
