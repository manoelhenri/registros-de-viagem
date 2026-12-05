"""Elenco do Quem Sabe, Sobe! no estilo B ("Programa de auditório"): cinco jogadores.

Uso: python3 arte/quem-sabe-sobe/elenco.py <jandir|bibi|caju|rainha|dj|zeca|faisca> <saida.png> [amostras] [largura] [altura]
Com QSS_SPRITE=1 o fundo sai transparente e sem cenário.

Regras do estilo (docs/QSS-2-ARTE.md): feltro com costura, olhos de boneco, sobrancelhas de
feltro, membros de arame com luvas brancas, acessórios de outros materiais. Cada um tem silhueta
própria (reconhecível só pela sombra) e a cor de identidade do jogo (COR_PERSONAGEM em regras.js).
Todos de frente para -y, pés no tablado (z = PISO).
"""
import math
import os
import random
import sys

import bpy  # noqa: I001
from mathutils import Vector

sys.path.insert(0, os.path.dirname(__file__))
import kit  # noqa: E402
from pecas import tubo, bolhas  # noqa: E402

args = [a for a in sys.argv if not a.endswith(".py")]
QUEM = next((a for a in args if a in ("jandir", "bibi", "caju", "rainha", "dj", "zeca", "faisca")), "jandir")
saida = next((a for a in args if a.endswith(".png")), f"/tmp/{QUEM}.png")
numeros = [a for a in args if a.isdigit()]
AMOSTRAS = int(numeros[0]) if numeros else 64
LARG = int(numeros[1]) if len(numeros) > 1 else 1000
ALT = int(numeros[2]) if len(numeros) > 2 else 1250
SPRITE = os.environ.get("QSS_SPRITE") == "1"
# Animação: QSS_ACAO escolhe o movimento e QSS_T (0 a 1) o instante dele.
#   parado   pose de referência de cada um
#   entrada  agacha, pula, cai amassando e acena (entrada no camarim)
#   vitoria  pulinhos com os dois braços para cima (repete)
#   acertou  soco no ar com um braço (repete)
#   errou    murcha, braços caídos, cara triste (repete)
#   sabotado treme com as mãos na cabeça (o efeito da carta vem por cima, na interface)
#   celebra  comemoração própria de cada personagem no pódio (repete)
ACAO = os.environ.get("QSS_ACAO", "parado")
T = float(os.environ.get("QSS_T", "0"))
rnd = random.Random(23)
kit.limpar()
V = Vector
PISO = 0.16

if not SPRITE:
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
    bpy.context.object.scale = (40, 40, 1)
    bpy.context.object.data.materials.append(kit.papel("#4A3366", "chao"))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 6, 6), rotation=(math.radians(90), 0, 0))
    bpy.context.object.scale = (40, 14, 1)
    bpy.context.object.data.materials.append(kit.papel("#3B2952", "parede"))
    bpy.ops.mesh.primitive_cylinder_add(radius=1.9, depth=0.16, vertices=96, location=(0, 0, 0.08))
    t = bpy.context.object
    kit.suavizar(t, 1, 0.03)
    t.data.materials.append(kit.madeira_pintada("#57C6D5", "tablado", desgaste=0.12))

ARAME = kit.metal_pintado("#2B2438", "arame")
LUVA = kit.feltro("#FFFFFF", "luva")
ESCURO = kit.feltro("#2B0E1A", "boca_dentro")
LINGUA = kit.feltro("#E86A7E", "lingua")
DENTE = kit.feltro("#FFFDF6", "dente")
BRANCO_OLHO = kit.plastico("#FFFDF6", "olho_branco")
PUPILA = kit.plastico("#1E1424", "pupila")
BRILHO = kit.lampada("#FFFFFF", 2.0, "brilho_olho")


# ---------------------------------------------------------------- peças comuns
# Superfície visível de uma metaball = 0,575 x raio (limiar 0,6, medido no Blender 5.3).
# corpo() recebe as medidas desejadas (raio x tamanho = semieixo de verdade) e compensa.
METABALL = 1 / 0.575


def corpo(nome, elementos, material, resolucao=0.03):
    els = [(t, c, r * METABALL if t in ("BALL", "ELLIPSOID") else r, e) for t, c, r, e in elementos]
    return bolhas(nome, els, material, resolucao)
TRISTE = ACAO in ("errou", "sabotado")
ALEGRE = ACAO in ("acertou", "vitoria", "celebra")


def olho(c, r, olhar=(0.12, -0.08), achata=1.0):
    """Olho de boneco: bola branca brilhante, pupila grande achatada e ponto de luz."""
    c = V(c)
    if TRISTE:  # olha para o chão, pálpebra mais baixa
        olhar, achata = (olhar[0] * 0.3, -0.35), achata * 0.85
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=c, segments=40, ring_count=28)
    o = bpy.context.object
    o.scale = (1, 0.8, achata)
    for f in o.data.polygons:
        f.use_smooth = True
    o.data.materials.append(BRANCO_OLHO)
    d = V((olhar[0], -1, olhar[1])).normalized()
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r * 0.5, location=c + d * r * 0.68, segments=24, ring_count=16)
    p = bpy.context.object
    p.scale = (1, 0.45, achata)
    p.rotation_euler = d.to_track_quat("-Y", "Z").to_euler()
    p.data.materials.append(PUPILA)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r * 0.12, location=c + d * r * 0.86 + V((r * 0.2, 0, r * 0.22)), segments=12, ring_count=8)
    bpy.context.object.data.materials.append(BRILHO)


def boca(c, larg, alt, lingua=True, dentes=True):
    """Boca aberta de boneco: cavidade escura afundada, língua e dentes de cima.
    Na ação "errou" vira um bico triste (arco para baixo); nas comemorações abre mais."""
    c = V(c)
    if TRISTE:
        tubo("boca_triste", [c + V((-larg * 0.75, 0.01, -alt * 0.35)), c + V((0, -0.02, alt * 0.15)), c + V((larg * 0.75, 0.01, -alt * 0.35))],
             [0.016 + larg * 0.08] * 3, ESCURO)
        return
    if ALEGRE:
        alt *= 1.45
    bolhas("boca", [("ELLIPSOID", tuple(c), larg, (1.0, 0.45, alt / larg))], ESCURO, 0.015)
    if lingua:
        bolhas("lingua", [("ELLIPSOID", tuple(c + V((0, -0.04, -alt * 0.35))), larg * 0.45, (1.0, 0.6, 0.45))], LINGUA, 0.012)
    if dentes:
        bpy.ops.mesh.primitive_cube_add(location=c + V((0, -larg * 0.32, alt * 0.42)))
        d = bpy.context.object
        d.scale = (larg * 0.55, 0.03, alt * 0.12)
        bpy.ops.object.transform_apply(scale=True)
        kit.suavizar(d, 2, 0.015)
        d.data.materials.append(DENTE)


def sobrancelha(pts, mat, r=(0.03, 0.045, 0.028)):
    pts = [V(p) for p in pts]
    if TRISTE:  # ponta de dentro sobe, de fora desce: cara de preocupado
        dentro = 0 if abs(pts[0].x) < abs(pts[-1].x) else -1
        fora = -1 - dentro
        pts[dentro] = pts[dentro] + V((0, 0, 0.06))
        pts[fora] = pts[fora] + V((0, 0, -0.03))
    elif ALEGRE:
        pts = [q + V((0, 0, 0.04)) for q in pts]
    tubo("sobrancelha", pts, list(r), mat)


def luva(c, dedos="aberta", abertura=1.0, escala=1.0):
    c = V(c)
    s = escala
    els = [("ELLIPSOID", tuple(c), 0.19 * s, (1.0, 0.7, 1.0))]
    if dedos == "aponta":
        els.append(("CAPSULE", (c.x + 0.02 * s, c.y, c.z + 0.18 * s), 0.05 * s, (0.11 * s, 0.09, 0.09)))
    elif dedos == "punho":
        els.append(("ELLIPSOID", (c.x, c.y - 0.04, c.z + 0.04), 0.14 * s, (1.1, 0.9, 0.7)))
    else:
        for k in range(4):
            ang = (k - 1.5) * 0.28 * abertura
            els.append(("CAPSULE", (c.x + math.sin(ang) * 0.14 * s, c.y - 0.02, c.z + math.cos(ang) * 0.14 * s), 0.04 * s, (0.07 * s, 0.09, 0.09)))
    els.append(("BALL", (c.x + 0.11 * s, c.y - 0.03, c.z + 0.03 * s), 0.055 * s, None))
    return bolhas("luva", els, LUVA, 0.018)


def _onda(t, vezes=1.0):
    return math.sin(2 * math.pi * t * vezes)


def pose_do_braco(ombro, cotovelo, mao, dedos, abertura):
    """Troca a pose de referência do braço pela da ação. O lado sai do sinal do ombro (x)."""
    o = V(ombro)
    lado = 1 if o.x >= 0 else -1
    tam = ((V(cotovelo) - o).length + (V(mao) - V(cotovelo)).length) / 1.05

    def em(dx, dy, dz):
        return o + V((lado * dx, dy, dz)) * tam

    if ACAO == "vitoria":
        w = _onda(T + (0.25 if lado > 0 else 0))
        return em(0.28, -0.05, 0.38), em(0.42 + 0.08 * w, -0.12, 0.85), "punho", 1.0
    if ACAO == "acertou":
        if lado > 0:  # soco no ar
            sobe = 0.5 + 0.5 * math.sin(math.pi * T)
            return em(0.32, -0.1, 0.1 + 0.3 * sobe), em(0.22, -0.2, 0.35 + 0.5 * sobe), "punho", 1.0
        return em(0.35, -0.05, -0.15), em(0.3, -0.25, -0.35), "punho", 1.0
    if ACAO == "errou":
        balanca = 0.05 * _onda(T)
        return em(0.22, 0.02, -0.4), em(0.3 + balanca, -0.06, -0.78), "aberta", 0.4
    if ACAO == "entrada":
        if T < 0.25:  # agachado, braços para trás
            return em(0.3, 0.15, -0.25), em(0.45, 0.35, -0.45), "aberta", 1.2
        if T < 0.7:  # no ar, braços para cima
            return em(0.3, -0.05, 0.4), em(0.5, -0.1, 0.85), "aberta", 1.4
        if lado > 0:  # aceno
            w = _onda((T - 0.7) / 0.3, 1.5)
            return em(0.4, -0.08, 0.3), em(0.42 + 0.15 * w, -0.15, 0.78), "aberta", 1.4
        return em(0.3, -0.05, -0.3), em(0.42, -0.15, -0.55), "aberta", 1.0
    if ACAO == "sabotado":  # mãos na cabeça, se protegendo, tremendo
        w = _onda(T, 3)
        return em(0.38, -0.3, 0.25), em(0.15 + 0.05 * w, -0.5, 0.62), "aberta", 1.3
    if ACAO == "celebra":
        r = celebracao_braco(lado, em)
        if r:
            return r
    return V(cotovelo), V(mao), dedos, abertura


def celebracao_braco(lado, em):
    """Braços da comemoração própria de cada personagem (None = mantém a pose de referência)."""
    w, w2 = _onda(T), _onda(T, 2)
    if QUEM == "jandir":  # gira no lugar com o punho para cima; a outra mão segue no bigode
        return (em(0.25, -0.05, 0.4), em(0.3, -0.1, 0.9), "punho", 1.0) if lado > 0 else None
    if QUEM == "bibi":  # rebolado com as duas mãos abanando lá em cima
        return em(0.35, -0.05, 0.3), em(0.55 + 0.12 * (w2 if lado > 0 else -w2), -0.12, 0.75), "aberta", 1.4
    if QUEM == "caju":  # continência de capitã, a outra mão na cintura
        if lado > 0:
            return em(0.45, -0.3, 0.3), em(0.12, -0.45, 0.62), "aberta", 0.4
        return None
    if QUEM == "rainha":  # samba: braços alternando rápido, um em cima e outro embaixo
        cima = (w2 > 0) == (lado > 0)
        return (em(0.35, -0.05, 0.35), em(0.5, -0.1, 0.85), "aberta", 1.3) if cima else (em(0.35, -0.05, -0.1), em(0.55, -0.2, -0.3), "aberta", 1.0)
    if QUEM == "dj":  # um braço arranha o disco na frente do peito, o outro aponta para o alto
        if lado > 0:
            return em(0.35, -0.35, -0.05), em(0.05 + 0.18 * _onda(T, 4), -0.65, 0.0), "aberta", 0.6
        return em(0.25, -0.05, 0.45), em(0.3, -0.1, 0.95), "aponta", 1.0
    if QUEM == "zeca":  # decolagem: braços esticados juntos para cima, como um foguete
        return em(0.3, -0.12, 0.45), em(0.32, -0.18, 1.0), "aponta", 1.0
    if QUEM == "faisca":  # soco no ar comemorando a descoberta (a outra mão segura a lâmpada)
        sobe = 0.5 + 0.5 * math.sin(2 * math.pi * T * 2)
        return em(0.32, -0.1, 0.1 + 0.3 * sobe), em(0.22, -0.2, 0.35 + 0.5 * sobe), "punho", 1.0
    return None


def celebracao_corpo():
    """Corpo inteiro na comemoração própria: (z, escala_xy, escala_z, giro_y, giro_z)."""
    w, w2, w4 = _onda(T), _onda(T, 2), _onda(T, 4)
    if QUEM == "jandir":  # uma volta inteira no lugar, com pulinho
        return 0.25 * abs(math.sin(math.pi * T)), 1.0, 1.0, 0.0, 2 * math.pi * T
    if QUEM == "bibi":
        return 0.05 * abs(w2), 1.0, 1.0, 0.1 * w2, 0.35 * w2
    if QUEM == "caju":  # estufa o peito
        estufa = 0.5 + 0.5 * w
        return 0.0, 1 + 0.08 * estufa, 1 + 0.04 * estufa, 0.0, 0.0
    if QUEM == "rainha":  # quatro passinhos de samba por volta
        return 0.18 * abs(w4), 1.0, 1.0, 0.08 * w4, 0.25 * w2
    if QUEM == "dj":  # balança a cabeça na batida
        return 0.06 * abs(w4), 1.0, 1 - 0.03 * abs(w4), 0.05 * w4, 0.0
    if QUEM == "zeca":  # agacha, decola, volta
        if T < 0.25:
            u = math.sin(math.pi * T / 0.25 * 0.5)
            return 0.0, 1 + 0.1 * u, 1 - 0.18 * u, 0.0, 0.0
        if T < 0.85:
            u = (T - 0.25) / 0.6
            return 1.7 * math.sin(math.pi * u), 0.9, 1.15, 0.0, 0.4 * math.sin(2 * math.pi * u)
        u = math.sin(math.pi * (T - 0.85) / 0.15)
        return 0.0, 1 + 0.1 * u, 1 - 0.12 * u, 0.0, 0.0
    if QUEM == "faisca":  # pulinhos de eureca
        return 0.3 * abs(w2), 1.0, 1 + 0.04 * abs(w2), 0.0, 0.1 * w
    return 0.0, 1.0, 1.0, 0.0, 0.0


def braco(ombro, cotovelo, mao, dedos="aberta", abertura=1.0, raio=0.03, segura=False):
    """Braço de arame com luva. `segura=True` mantém a pose de referência (a mão está segurando algo)."""
    if not segura:
        cotovelo, mao, dedos, abertura = pose_do_braco(ombro, cotovelo, mao, dedos, abertura)
    tubo("braco", [V(ombro), V(cotovelo), V(mao)], [raio] * 3, ARAME)
    return luva(V(mao) + V((0, 0, 0.08)), dedos, abertura)


def corpo_inteiro():
    """Pulo, amassa-e-estica e balanço do corpo todo na ação escolhida: (z, escala_xy, escala_z, giro_y, giro_z)."""
    if ACAO == "vitoria":
        pulo = abs(math.sin(math.pi * 2 * T))
        return 0.35 * pulo, 1 - 0.04 * pulo, 1 + 0.06 * pulo, 0.0, 0.12 * _onda(T)
    if ACAO == "celebra":
        return celebracao_corpo()
    if ACAO == "sabotado":  # treme e encolhe
        return 0.0, 1.03, 0.94, 0.07 * _onda(T, 3), 0.12 * _onda(T, 2)
    if ACAO == "acertou":
        sobe = math.sin(math.pi * T)
        return 0.12 * sobe, 1.0, 1 + 0.04 * sobe, 0.0, 0.0
    if ACAO == "errou":
        return 0.0, 1.04, 0.92, 0.06 * _onda(T, 2), 0.0
    if ACAO == "entrada":
        if T < 0.25:
            u = math.sin(math.pi * T / 0.25 * 0.5)
            return 0.0, 1 + 0.1 * u, 1 - 0.16 * u, 0.0, 0.0
        if T < 0.6:
            u = (T - 0.25) / 0.35
            return 1.35 * math.sin(math.pi * u), 0.93, 1.12, 0.0, 0.25 * (1 - u)
        if T < 0.75:
            u = math.sin(math.pi * (T - 0.6) / 0.15)
            return 0.0, 1 + 0.12 * u, 1 - 0.14 * u, 0.0, 0.0
        return 0.0, 1.0, 1.0, 0.0, 0.0
    return 0.0, 1.0, 1.0, 0.0, 0.0


def perna(quadril, joelho, pe, sapato_mat, sapato=(0.9, 1.5, 0.55), raio=0.03, tam=0.17):
    tubo("perna", [V(quadril), V(joelho), V(pe)], [raio] * 3, ARAME)
    bolhas("sapato", [("ELLIPSOID", (pe[0], pe[1] - 0.09, PISO + 0.07), tam, sapato)], sapato_mat, 0.02)


def costura(pts, cor="#3B2A1A"):
    """Pontos de linha ao longo de um caminho (costura aparente do feltro)."""
    mat = kit.feltro(cor, "linha")
    pts = [V(p) for p in pts]
    for a, b in zip(pts, pts[1:]):
        n = max(1, int((b - a).length / 0.07))
        for k in range(n):
            if k % 2:
                continue
            p0 = a + (b - a) * (k / n)
            p1 = a + (b - a) * ((k + 0.6) / n)
            tubo("ponto", [p0, (p0 + p1) / 2, p1], [0.009, 0.01, 0.009], mat, 3)


# ---------------------------------------------------------------- Seu Jandir
def jandir():
    """Alto e magro, barriga redonda, cabeça pequena, bigodão, óculos de arame. Ajeita o bigode, todo prosa."""
    camisa = kit.tecido_estampado("#3A86FF", "#FFD166", "camisa_jandir", 11)
    pele = kit.feltro("#C98B5E", "pele_jandir")
    grisalho = kit.feltro("#D9D4CC", "grisalho")
    corpo("tronco", [("ELLIPSOID", (0, 0, 1.85), 0.5, (0.75, 0.6, 1.35)),
                      ("ELLIPSOID", (0, -0.14, 1.5), 0.52, (0.95, 0.95, 0.85)),
                      ("ELLIPSOID", (0, 0, 2.4), 0.36, (1.25, 0.75, 0.5))], camisa, 0.03)
    costura([(0, -0.37, 2.42), (0.02, -0.55, 1.9), (0.0, -0.62, 1.45), (0.0, -0.45, 1.08)], "#1F3F8A")
    # gola branca
    for lado in (-1, 1):
        corpo("gola", [("ELLIPSOID", (lado * 0.12, -0.27, 2.55), 0.14, (1.0, 0.35, 0.6))], kit.feltro("#FBF8F2", "gola"), 0.015)
    corpo("cabeca", [("ELLIPSOID", (0, -0.02, 2.95), 0.4, (0.95, 0.9, 1.0)),
                      ("ELLIPSOID", (0, -0.02, 2.62), 0.18, (0.9, 0.9, 1.4))], pele, 0.02)
    corpo("nariz", [("ELLIPSOID", (0, -0.4, 2.9), 0.13, (0.9, 1.0, 1.1))], kit.feltro("#B5714A", "nariz_jandir"), 0.012)
    for lado in (-1, 1):
        olho((lado * 0.14, -0.3, 3.04), 0.1, (lado * -0.05 + 0.1, -0.05))
        # óculos de arame
        bpy.ops.mesh.primitive_torus_add(major_radius=0.13, minor_radius=0.012, location=(lado * 0.14, -0.38, 3.03))
        a = bpy.context.object
        a.rotation_euler = (math.radians(90), 0, 0)
        a.data.materials.append(ARAME)
        tubo("haste", [V((lado * 0.27, -0.36, 3.04)), V((lado * 0.33, -0.15, 3.06)), V((lado * 0.34, 0.08, 3.0))], [0.01] * 3, ARAME, 3)
        # bigodão que enrola na ponta
        tubo("bigode", [V((lado * 0.02, -0.43, 2.82)), V((lado * 0.16, -0.42, 2.79)), V((lado * 0.29, -0.34, 2.81)), V((lado * 0.33, -0.3, 2.9))],
             [0.05, 0.065, 0.045, 0.025], grisalho)
        corpo("costeleta", [("ELLIPSOID", (lado * 0.36, -0.02, 3.0), 0.14, (0.6, 1.0, 1.1))], grisalho, 0.02)
        sobrancelha([(lado * 0.07, -0.38, 3.18 + (0.04 if lado > 0 else 0)), (lado * 0.15, -0.38, 3.22 + (0.05 if lado > 0 else 0)), (lado * 0.24, -0.34, 3.19)], grisalho)
    tubo("ponte", [V((-0.02, -0.4, 3.05)), V((0, -0.42, 3.07)), V((0.02, -0.4, 3.05))], [0.01] * 3, ARAME, 3)
    boca((0, -0.33, 2.7), 0.13, 0.09)
    sapato = kit.massinha("#6B3E1F", "sapato_jandir")
    for lado in (-1, 1):
        perna((lado * 0.16, 0, 1.15), (lado * 0.2, -0.02, 0.65), (lado * 0.2, 0, PISO + 0.07), sapato, (0.8, 1.6, 0.5))
    # uma mão torce a ponta do bigode, a outra descansa na barriga
    braco((-0.44, 0, 2.3), (-0.82, -0.3, 2.45), (-0.42, -0.5, 2.74), "punho")
    braco((0.44, 0, 2.3), (0.72, -0.28, 1.95), (0.32, -0.72, 1.62), "aberta", 0.6)
    return 3.4


# ---------------------------------------------------------------- Dona Bibi
def bibi():
    """Baixa e larga, penteado enorme, joias de plástico. Mão na testa: dramática."""
    vestido = kit.feltro("#2DC653", "vestido_bibi")
    pele = kit.feltro("#F2B8A0", "pele_bibi")
    cabelo = kit.feltro("#C8442B", "cabelo_bibi")
    corpo("corpo", [("ELLIPSOID", (0, 0, 1.05), 0.72, (1.25, 0.95, 1.0)),
                     ("ELLIPSOID", (0, 0, 1.6), 0.5, (1.25, 0.9, 0.6))], vestido, 0.03)
    # costura na barra, colada na superfície do vestido
    pts = []
    for k in range(9):
        th = -1.15 + 2.3 * k / 8
        f = math.sqrt(1 - ((0.68 - 1.05) / 0.72) ** 2) * 1.01
        pts.append((0.9 * f * math.sin(th), -0.684 * f * math.cos(th), 0.68))
    costura(pts, "#14612A")
    # bolinhas do vestido (feltro aplicado), também na superfície
    for k in range(9):
        th = rnd.uniform(-1.0, 1.0)
        z = rnd.uniform(0.75, 1.45)
        f = math.sqrt(max(0.0, 1 - ((z - 1.05) / 0.72) ** 2))
        corpo("bolinha", [("ELLIPSOID", (0.9 * f * math.sin(th), -0.69 * f * math.cos(th), z), 0.07, (1, 0.3, 1))], kit.feltro("#FFFDF6", "bolinha"), 0.012)
    corpo("cabeca", [("ELLIPSOID", (0, -0.05, 2.1), 0.45, (1.0, 0.92, 0.95)),
                      ("ELLIPSOID", (0, -0.05, 1.8), 0.2, (1.1, 1.0, 1.0))], pele, 0.02)
    # recém-saída do salão: cabelo ruivo cheio de bobes, lenço estampado amarrado em cima
    corpo("cabelo", [("ELLIPSOID", (0, 0.04, 2.42), 0.48, (1.08, 0.98, 0.72))], cabelo, 0.03)
    lenco = kit.tecido_estampado("#FF4FA3", "#FFF4DF", "lenco_bibi", 14)
    corpo("lenco", [("ELLIPSOID", (0, 0.12, 2.5), 0.5, (1.08, 0.92, 0.72))], lenco, 0.03)
    corpo("no_lenco", [("ELLIPSOID", (-0.12, -0.18, 2.86), 0.13, (1.2, 0.6, 0.8)),
                        ("ELLIPSOID", (0.12, -0.18, 2.86), 0.13, (1.2, 0.6, 0.8)),
                        ("BALL", (0, -0.2, 2.84), 0.07, None)], lenco, 0.015)
    cores = ["#1FD1C1", "#FFBE0B", "#9D87D7", "#1FD1C1", "#FFBE0B"]
    for k in range(5):  # bobes de plástico saindo na frente do lenço
        x = (k - 2) * 0.17
        z = 2.5 + 0.06 * (2 - abs(k - 2))
        bpy.ops.mesh.primitive_cylinder_add(radius=0.065, depth=0.2, location=(x, -0.36 + 0.03 * abs(k - 2), z), vertices=24)
        bb = bpy.context.object
        bb.rotation_euler = (0, math.radians(90), math.radians(8 * (k - 2)))
        kit.suavizar(bb, 1, 0.015)
        bb.data.materials.append(kit.plastico(cores[k], f"bobe_{k}"))
    for lado in (-1, 1):
        olho((lado * 0.15, -0.36, 2.18), 0.11, (0.0, 0.25), 0.85)  # olhando para o céu: drama
        sobrancelha([(lado * 0.07, -0.42, 2.34), (lado * 0.16, -0.43, 2.4), (lado * 0.26, -0.38, 2.36)], cabelo)
        # cílios: três risquinhos
        for k in range(3):
            x = lado * (0.12 + 0.05 * k)
            tubo("cilio", [V((x, -0.45, 2.27)), V((x + lado * 0.02, -0.47, 2.31))], [0.008, 0.006], PUPILA, 3)
        # brinco de pérola
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=(lado * 0.44, -0.1, 1.9), segments=24, ring_count=16)
        bpy.context.object.data.materials.append(kit.plastico("#FFF4DF", "perola"))
    corpo("nariz", [("ELLIPSOID", (0, -0.47, 2.07), 0.08, (1, 1, 1))], kit.feltro("#E8A28A", "nariz_bibi"), 0.01)
    boca((0, -0.38, 1.92), 0.13, 0.11, dentes=False)
    for lado in (-1, 1):  # batom: lábios de feltro vermelho em volta
        if TRISTE:  # bico triste: os dois lábios em arco para baixo
            z = 1.92 + 0.025 * lado
            pts = [V((-0.11, -0.45, z - 0.04)), V((0, -0.48, z + 0.02)), V((0.11, -0.45, z - 0.04))]
        else:
            pts = [V((-0.12, -0.45, 1.94 + 0.03 * lado)), V((0, -0.48, 1.94 + 0.07 * lado)), V((0.12, -0.45, 1.94 + 0.03 * lado))]
        tubo("labio", pts, [0.025, 0.035, 0.025], kit.feltro("#C8102E", "batom"))
    # colar de pérolas
    for k in range(15):
        a = math.pi * (0.15 + 0.7 * k / 14)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, location=(math.cos(a) * 0.4, -0.35 - math.sin(a) * 0.18, 1.72 - math.sin(a) * 0.12), segments=16, ring_count=12)
        bpy.context.object.data.materials.append(kit.plastico("#FFF4DF", "perola"))
    sapato = kit.plastico("#8338EC", "sapato_bibi")
    for lado in (-1, 1):
        perna((lado * 0.3, 0, 0.45), (lado * 0.34, -0.03, 0.3), (lado * 0.35, 0, PISO + 0.07), sapato, (0.9, 1.3, 0.55), tam=0.15)
    # mão direita na testa, esquerda aberta para o lado (desmaio fingido)
    braco((-0.75, 0, 1.55), (-1.12, -0.1, 1.35), (-0.92, -0.38, 1.12), "punho")  # mão na cintura
    braco((0.75, 0, 1.55), (1.15, -0.1, 1.75), (1.45, -0.15, 2.05), "aberta", 1.4)
    return 3.7


# ---------------------------------------------------------------- Capitã Caju
def caju():
    """Um caju em pé, peito estufado, quepe de papelão e capa de pano. Mãos na cintura: heroína."""
    fruta = kit.feltro("#FB5607", "caju_fruta")
    castanha = kit.feltro("#9C6B3F", "castanha")
    # corpo de caju: pera invertida (mais larga em cima), com o peito estufado
    corpo("corpo", [("ELLIPSOID", (0, 0, 1.75), 0.62, (1.0, 0.9, 0.95)),
                     ("ELLIPSOID", (0, -0.12, 1.65), 0.5, (0.95, 0.9, 0.8)),
                     ("ELLIPSOID", (0, 0, 1.15), 0.44, (0.85, 0.82, 0.9)),
                     ("ELLIPSOID", (0, 0, 0.82), 0.3, (0.8, 0.8, 0.8))], fruta, 0.03)
    # castanha em cima, como topete torto embaixo do quepe
    corpo("castanha", [("ELLIPSOID", (0.12, 0.05, 2.35), 0.32, (1.25, 0.8, 0.6)),
                        ("ELLIPSOID", (-0.12, 0.05, 2.42), 0.25, (1.0, 0.8, 0.55))], castanha, 0.02)
    # quepe de papelão: copa, faixa e aba, com estrela de papel
    bpy.ops.mesh.primitive_cylinder_add(radius=0.42, depth=0.22, location=(0, 0.0, 2.44), vertices=48)
    q = bpy.context.object
    q.scale = (1.0, 0.95, 1)
    kit.suavizar(q, 1, 0.03)
    q.data.materials.append(kit.papelao())
    bpy.ops.mesh.primitive_cylinder_add(radius=0.46, depth=0.06, location=(0, 0.0, 2.57), vertices=48)
    topo = bpy.context.object
    kit.suavizar(topo, 1, 0.02)
    topo.data.materials.append(kit.papelao())
    bpy.ops.mesh.primitive_cylinder_add(radius=0.3, depth=0.03, location=(0, -0.38, 2.34), vertices=48)
    aba = bpy.context.object
    aba.scale = (1.0, 0.55, 1)
    aba.rotation_euler.x = math.radians(-12)
    kit.suavizar(aba, 1, 0.01)
    aba.data.materials.append(kit.papelao())
    pts = []
    for k in range(10):
        a = math.pi / 2 + k * math.pi / 5
        r = 0.11 if k % 2 == 0 else 0.05
        pts.append((math.cos(a) * r, math.sin(a) * r))
    import bmesh
    me = bpy.data.meshes.new("estrela")
    bm = bmesh.new()
    bm.faces.new([bm.verts.new((x, -0.44, 2.45 + z)) for x, z in pts])
    bm.to_mesh(me)
    bm.free()
    e = bpy.data.objects.new("estrela", me)
    bpy.context.collection.objects.link(e)
    sol = e.modifiers.new("e", "SOLIDIFY")
    sol.thickness = 0.015
    e.data.materials.append(kit.papel("#FFBE0B", "estrela_papel"))
    # rosto
    for lado in (-1, 1):
        olho((lado * 0.2, -0.5, 1.98), 0.12, (lado * 0.05, 0.0))
        sobrancelha([(lado * 0.08, -0.58, 2.13), (lado * 0.2, -0.6, 2.16 - 0.03 * lado), (lado * 0.32, -0.54, 2.12)], castanha, (0.035, 0.05, 0.03))
    boca((0, -0.55, 1.72), 0.16, 0.08, lingua=False)
    # capa de pano vermelha nas costas, ondulada
    capa = kit.feltro("#E63946", "capa")
    import bmesh as bm2
    me = bpy.data.meshes.new("capa")
    b = bm2.new()
    grade = []
    for j in range(13):
        z = 2.2 - j * 0.12
        raio = 0.62 + j * 0.04  # abre para baixo
        linha = []
        for i in range(17):
            fi = -1.3 + 2.6 * i / 16  # envolve as costas de um ombro ao outro
            dobra = 0.06 * math.sin(fi * 7 + j * 0.3) * (j / 12)
            x = (raio + dobra) * math.sin(fi) + 0.1 * math.sin(j * 0.45) * (j / 12)  # o vento puxa para o lado
            y = (raio + dobra) * math.cos(fi) * 0.75 + 0.05
            linha.append(b.verts.new((x, y, z)))
        grade.append(linha)
    for j in range(12):
        for i in range(16):
            b.faces.new([grade[j][i], grade[j][i + 1], grade[j + 1][i + 1], grade[j + 1][i]])
    b.to_mesh(me)
    b.free()
    c = bpy.data.objects.new("capa", me)
    bpy.context.collection.objects.link(c)
    s = c.modifiers.new("e", "SOLIDIFY")
    s.thickness = 0.025
    kit.suavizar(c, 1)
    c.data.materials.append(capa)
    sapato = kit.massinha("#2B2438", "bota_caju")
    for lado in (-1, 1):
        perna((lado * 0.15, 0, 0.62), (lado * 0.3, -0.05, 0.4), (lado * 0.35, 0, PISO + 0.07), sapato, (0.9, 1.4, 0.7), tam=0.17)
        # mãos na cintura: cotovelo para fora, punho na cintura
        braco((lado * 0.6, 0, 1.75), (lado * 0.98, 0.05, 1.45), (lado * 0.52, -0.25, 1.2), "punho")
    return 3.1


# ---------------------------------------------------------------- Rainha da Micareta
def rainha():
    """Média, plumas enormes na cabeça, top de lantejoulas e saia de franja. Sempre dançando."""
    pele = kit.feltro("#8A5A3C", "pele_rainha")
    top = kit.lantejoulas("#E63946", "#FFBE0B", "top_rainha", 45)
    saia = kit.feltro("#FFBE0B", "saia_rainha")
    corpo("tronco", [("ELLIPSOID", (0, 0, 1.55), 0.42, (1.0, 0.8, 1.05)),
                      ("ELLIPSOID", (0, 0, 1.12), 0.4, (1.05, 0.85, 0.6))], pele, 0.025)
    corpo("top", [("ELLIPSOID", (0, -0.03, 1.72), 0.44, (1.05, 0.85, 0.45))], top, 0.02)
    # saia de franja: muitos fios de feltro em volta do quadril
    for k in range(46):
        a = k / 46 * 2 * math.pi
        x, y = math.cos(a) * 0.42, math.sin(a) * 0.36
        if y > 0.3:
            continue
        balanço = 0.12 * math.sin(a * 3 + 1)
        tubo("franja", [V((x, y, 1.18)), V((x * 1.12 + balanço * 0.4, y * 1.1, 0.95)), V((x * 1.2 + balanço, y * 1.15, 0.72))],
             [0.028, 0.022, 0.018], saia, 3)
    corpo("cinto", [("ELLIPSOID", (0, 0, 1.18), 0.45, (1.0, 0.85, 0.2))], kit.lantejoulas("#C9A24D", "#FFF4DF", "cinto", 60), 0.02)
    corpo("cabeca", [("ELLIPSOID", (0, -0.03, 2.28), 0.38, (0.95, 0.9, 1.05)),
                      ("ELLIPSOID", (0, -0.03, 1.98), 0.15, (1, 1, 1.4))], pele, 0.02)
    # cabelo black em volta da cabeça
    corpo("cabelo", [("ELLIPSOID", (0, 0.12, 2.42), 0.5, (1.15, 0.9, 0.95))], kit.feltro("#2A1A14", "cabelo_rainha"), 0.03)
    # coroa de plumas: leque de plumas coloridas atrás da cabeça
    cores = ["#E63946", "#FF4FA3", "#FFBE0B", "#1FD1C1", "#8338EC", "#83C98A"]
    for k in range(13):
        a = math.radians(-70 + k * (140 / 12))
        comp = 1.05 + 0.25 * math.cos(a * 1.5)
        base = V((math.sin(a) * 0.22, 0.2, 2.6))
        ponta = base + V((math.sin(a) * comp, 0.12, math.cos(a) * comp))
        meio = (base + ponta) / 2 + V((0, -0.05, 0))
        tubo("pluma", [base, meio, ponta], [0.03, 0.11, 0.05], kit.feltro(cores[k % len(cores)], f"pluma_{k}"), 6)
    # tiara de lantejoulas
    bpy.ops.mesh.primitive_torus_add(major_radius=0.36, minor_radius=0.04, location=(0, 0.02, 2.55))
    ti = bpy.context.object
    ti.rotation_euler.x = math.radians(-20)
    ti.data.materials.append(kit.lantejoulas("#C9A24D", "#FFF4DF", "tiara", 70))
    for lado in (-1, 1):
        olho((lado * 0.14, -0.3, 2.34), 0.1, (lado * 0.1 + 0.15, -0.05))
        sobrancelha([(lado * 0.06, -0.36, 2.48), (lado * 0.14, -0.37, 2.52), (lado * 0.23, -0.32, 2.48)], kit.feltro("#2A1A14", "sobr_rainha"))
        corpo("brinco", [("ELLIPSOID", (lado * 0.38, -0.05, 2.1), 0.08, (0.8, 0.4, 1.6))], kit.acrilico("#FF4FA3", "brinco_acrilico"), 0.01)
    boca((0, -0.32, 2.12), 0.14, 0.1)
    sapato = kit.plastico("#FFBE0B", "sandalia")
    # dançando: quadril para um lado, um joelho dobrado
    perna((-0.16, 0, 0.95), (-0.22, -0.05, 0.55), (-0.25, 0, PISO + 0.07), sapato, (0.8, 1.4, 0.55), tam=0.15)
    perna((0.16, 0, 0.95), (0.42, -0.25, 0.62), (0.3, 0.05, PISO + 0.22), sapato, (0.8, 1.4, 0.55), tam=0.15)
    braco((-0.42, 0, 1.85), (-0.82, -0.1, 2.15), (-0.95, -0.12, 2.65), "aberta", 1.3)
    braco((0.42, 0, 1.85), (0.78, -0.1, 1.6), (0.55, -0.3, 1.25), "aberta", 0.8)
    return 3.8


# ---------------------------------------------------------------- DJ Brega
def dj():
    """Topete gigante, ombros largos, óculos de acrílico e fone de plástico no pescoço."""
    pele = kit.feltro("#A8714A", "pele_dj")
    jaqueta = kit.feltro("#8338EC", "jaqueta_dj")
    topete = kit.massinha("#1A1020", "topete_dj")
    topete.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.28
    corpo("tronco", [("ELLIPSOID", (0, 0, 1.55), 0.55, (1.0, 0.75, 1.1)),
                      ("ELLIPSOID", (0, 0, 2.0), 0.6, (1.65, 0.8, 0.55))], jaqueta, 0.03)
    for lado in (-1, 1):  # ombreiras largas
        corpo("ombreira", [("ELLIPSOID", (lado * 0.85, 0, 2.08), 0.3, (1.2, 1.0, 0.6))], jaqueta, 0.02)
        costura([(lado * 0.62, -0.36, 2.25), (lado * 0.95, -0.25, 2.15), (lado * 1.12, -0.05, 2.05)], "#3B1A6E")
    corpo("camiseta", [("ELLIPSOID", (0, -0.36, 1.8), 0.28, (0.8, 0.4, 1.4))], kit.feltro("#FFBE0B", "camiseta_dj"), 0.02)
    # corrente dourada
    for k in range(13):
        a = math.pi * (0.1 + 0.8 * k / 12)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.035, minor_radius=0.012, location=(math.cos(a) * 0.26, -0.43 - math.sin(a) * 0.05, 2.05 - math.sin(a) * 0.32))
        el = bpy.context.object
        el.rotation_euler = (math.radians(90), 0, a + (math.pi / 2 if k % 2 else 0))
        el.data.materials.append(kit.metal_pintado("#E0B84A", "ouro"))
    corpo("cabeca", [("ELLIPSOID", (0, -0.02, 2.68), 0.47, (0.95, 0.9, 1.05)),
                      ("ELLIPSOID", (0, -0.02, 2.33), 0.17, (1.1, 1, 1.4))], pele, 0.02)
    # topete gigante: três ondas de massinha penteadas para cima e para a frente
    for k, (dx, r) in enumerate(((-0.18, 0.2), (0.0, 0.24), (0.18, 0.2))):
        tubo("topete", [V((dx, 0.15, 2.85)), V((dx * 1.1, -0.1, 3.3)), V((dx * 0.8, -0.45, 3.55)), V((dx * 0.5, -0.62, 3.35))],
             [r * 0.8, r * 1.1, r, r * 0.45], topete, 8)
    corpo("cabelo_lado", [("ELLIPSOID", (0, 0.12, 2.82), 0.42, (1.05, 0.9, 0.7))], topete, 0.03)
    # óculos de acrílico rosa
    lente = kit.acrilico("#FF4FA3", "oculos_dj")
    for lado in (-1, 1):
        olho((lado * 0.17, -0.36, 2.74), 0.13, (0.0, -0.05))
        bpy.ops.mesh.primitive_cylinder_add(radius=0.18, depth=0.04, location=(lado * 0.18, -0.5, 2.75), vertices=6)
        g = bpy.context.object
        g.rotation_euler = (math.radians(90), 0, math.radians(30))
        kit.suavizar(g, 1, 0.01)
        g.data.materials.append(lente)
    bpy.ops.mesh.primitive_cube_add(location=(0, -0.51, 2.78))
    p = bpy.context.object
    p.scale = (0.05, 0.02, 0.02)
    p.data.materials.append(lente)
    boca((0, -0.38, 2.44), 0.18, 0.11)
    # fone de plástico vermelho no pescoço
    vermelho = kit.plastico("#E63946", "fone")
    tubo("arco_fone", [V((-0.3, 0.05, 2.25)), V((0, 0.25, 2.18)), V((0.3, 0.05, 2.25))], [0.035] * 3, vermelho)
    for lado in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.14, depth=0.09, location=(lado * 0.3, -0.12, 2.2), vertices=40)
        f = bpy.context.object
        f.rotation_euler = (0, math.radians(90), 0)
        kit.suavizar(f, 1, 0.03)
        f.data.materials.append(vermelho)
    sapato = kit.plastico("#FFFDF6", "tenis")
    for lado in (-1, 1):
        perna((lado * 0.2, 0, 1.0), (lado * 0.28, -0.03, 0.55), (lado * 0.33, 0, PISO + 0.07), sapato, (1.0, 1.6, 0.6), tam=0.18)
    # uma mão para cima com o dedo apontando, a outra "arranhando o disco" no ar
    # "scratch" no ar: uma mão segura o fone na orelha, a outra arranha um disco invisível
    braco((-0.95, 0, 2.05), (-1.25, -0.25, 2.0), (-1.4, -0.62, 2.12), "aponta")  # aponta para quem está na sala
    braco((0.95, 0, 2.05), (1.05, -0.5, 1.8), (0.4, -0.75, 1.85), "aberta", 1.2)
    return 3.6


# ---------------------------------------------------------------- Zeca Foguete
def zeca():
    """Astronauta de fundo de quintal: corpo pequeno, aquário de verdade como capacete (com um
    peixinho dentro), roupa de papel-alumínio, mangueiras de canudo e foguete de garrafa PET.
    Flutua desajeitado: inclinado, uma perna no ar, braços abertos se equilibrando."""
    aluminio = kit.papel_aluminio("roupa_zeca")
    pele = kit.feltro("#7A4B2E", "pele_zeca")
    turquesa = kit.plastico("#1FD1C1", "canudo_turquesa")
    branco = kit.plastico("#FFFDF6", "plastico_branco")
    corpo("traje", [("ELLIPSOID", (0, 0, 1.05), 0.42, (1.0, 0.85, 1.15)),
                    ("ELLIPSOID", (0, 0, 0.72), 0.34, (1.05, 0.9, 0.6))], aluminio, 0.025)
    # fita adesiva prateada nas emendas
    costura([(-0.38, -0.28, 1.3), (0, -0.4, 1.28), (0.38, -0.28, 1.3)], "#8A8F99")
    # painel de botões de tampinha no peito
    for k, cor in enumerate(("#E63946", "#FFBE0B", "#1FD1C1")):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.055, depth=0.04, location=(-0.12 + k * 0.12, -0.42, 1.08), vertices=24)
        t = bpy.context.object
        t.rotation_euler = (math.radians(90), 0, 0)
        kit.suavizar(t, 1, 0.01)
        t.data.materials.append(kit.plastico(cor, f"tampinha_{k}"))
    corpo("cabeca", [("ELLIPSOID", (0, -0.02, 1.78), 0.3, (0.95, 0.92, 1.0))], pele, 0.02)
    corpo("cabelo", [("ELLIPSOID", (0, 0.05, 1.98), 0.24, (1.1, 0.95, 0.55))], kit.feltro("#1A1020", "cabelo_zeca"), 0.02)
    for lado in (-1, 1):
        olho((lado * 0.11, -0.25, 1.83), 0.085, (lado * 0.2, 0.15))  # olhos atrás do peixe
        sobrancelha([(lado * 0.05, -0.29, 1.95), (lado * 0.11, -0.3, 1.99), (lado * 0.17, -0.27, 1.96)], kit.feltro("#1A1020", "sobr_zeca"), (0.02, 0.028, 0.018))
    boca((0, -0.27, 1.66), 0.08, 0.07)
    # o aquário: bola de vidro com gola de plástico e um peixinho nadando lá dentro
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=(0, -0.02, 1.8), segments=64, ring_count=40)
    aq = bpy.context.object
    for f in aq.data.polygons:
        f.use_smooth = True
    aq.data.materials.append(kit.vidro())
    bpy.ops.mesh.primitive_torus_add(major_radius=0.33, minor_radius=0.06, location=(0, -0.02, 1.34))
    bpy.context.object.data.materials.append(branco)
    peixe = kit.plastico("#FF7A1A", "peixinho")
    corpo("peixe", [("ELLIPSOID", (0.24, -0.25, 2.05), 0.07, (1.4, 0.6, 0.9))], peixe, 0.008)
    corpo("rabo", [("ELLIPSOID", (0.34, -0.22, 2.07), 0.045, (0.5, 0.3, 1.3))], peixe, 0.008)
    # foguete de garrafa PET nas costas, com aletas de papelão
    pet = kit.acrilico("#7FD8A8", "garrafa_pet")
    for lado in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.13, depth=0.62, location=(lado * 0.16, 0.42, 1.1), vertices=32)
        g = bpy.context.object
        kit.suavizar(g, 2, 0.04)
        g.data.materials.append(pet)
        bpy.ops.mesh.primitive_cone_add(radius1=0.13, radius2=0.04, depth=0.2, location=(lado * 0.16, 0.42, 1.5), vertices=32)
        bpy.context.object.data.materials.append(pet)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.045, depth=0.06, location=(lado * 0.16, 0.42, 1.62), vertices=16)
        bpy.context.object.data.materials.append(kit.plastico("#E63946", "tampa_pet"))
        bpy.ops.mesh.primitive_cube_add(location=(lado * 0.34, 0.44, 0.88))
        al = bpy.context.object
        al.scale = (0.1, 0.015, 0.14)
        al.data.materials.append(kit.papelao())
    # mangueiras de canudo dobrável do foguete até a gola
    for lado in (-1, 1):
        tubo("canudo", [V((lado * 0.16, 0.36, 1.45)), V((lado * 0.42, 0.1, 1.5)), V((lado * 0.38, -0.12, 1.36))], [0.035] * 3, turquesa, 6)
    bota = kit.plastico("#FFFDF6", "bota_zeca")
    # flutuando: perna esquerda dobrada para trás, direita esticada
    perna((-0.13, 0, 0.5), (-0.2, -0.05, 0.32), (-0.2, 0, PISO + 0.07), bota, (1.0, 1.4, 0.8), tam=0.15)
    tubo("perna", [V((0.13, 0, 0.5)), V((0.3, 0.15, 0.42)), V((0.36, 0.32, 0.6))], [0.03] * 3, ARAME)
    corpo("bota_no_ar", [("ELLIPSOID", (0.38, 0.38, 0.6), 0.15, (0.8, 1.0, 1.3))], bota, 0.02)
    braco((-0.36, 0, 1.2), (-0.7, -0.05, 1.3), (-0.95, -0.08, 1.45), "aberta", 1.3)
    braco((0.36, 0, 1.2), (0.7, -0.05, 1.15), (0.98, -0.1, 1.25), "aberta", 1.3)
    return 2.5


# ---------------------------------------------------------------- Professora Faísca
def faisca():
    """Alta, cabelo arrepiado de choque, jaleco comprido, óculos de proteção na testa e uma
    engenhoca de lata, pilhas e fita crepe que solta faísca. Mão na cintura, orgulhosa."""
    jaleco = kit.feltro("#F7F4EE", "jaleco")
    pele = kit.feltro("#E0A47A", "pele_faisca")
    rosa = kit.feltro("#FF4FA3", "camisa_faisca")
    corpo("jaleco", [("ELLIPSOID", (0, 0, 1.5), 0.42, (0.95, 0.78, 1.25)),
                     ("ELLIPSOID", (0, 0, 2.08), 0.4, (1.15, 0.8, 0.5)),
                     ("ELLIPSOID", (0, 0, 1.02), 0.4, (1.18, 0.92, 0.38))], jaleco, 0.03)
    corpo("camisa", [("ELLIPSOID", (0, -0.3, 1.9), 0.15, (0.75, 0.3, 1.5))], rosa, 0.02)
    for lado in (-1, 1):  # lapelas do jaleco abertas em V
        tubo("lapela", [V((lado * 0.2, -0.3, 2.2)), V((lado * 0.1, -0.36, 1.92)), V((lado * 0.03, -0.38, 1.65))], [0.05, 0.045, 0.02], jaleco, 4)
    costura([(0.03, -0.38, 1.6), (0.05, -0.42, 1.2), (0.03, -0.38, 0.9)], "#B8B2A6")
    # bolsos com lápis e chave de fenda
    for lado in (-1, 1):
        corpo("bolso", [("ELLIPSOID", (lado * 0.26, -0.36, 1.3), 0.11, (1.0, 0.25, 0.9))], jaleco, 0.015)
    tubo("lapis", [V((0.23, -0.38, 1.36)), V((0.25, -0.39, 1.54))], [0.02, 0.012], kit.plastico("#FFBE0B", "lapis"), 4)
    tubo("chave", [V((0.3, -0.38, 1.36)), V((0.32, -0.38, 1.51))], [0.018, 0.012], kit.plastico("#E63946", "cabo_chave"), 4)
    corpo("cabeca", [("ELLIPSOID", (0, -0.02, 2.62), 0.36, (0.92, 0.9, 1.05)),
                      ("ELLIPSOID", (0, -0.02, 2.32), 0.14, (1, 1, 1.4))], pele, 0.02)
    # cabelo arrepiado: mechas de feltro em todas as direções
    cabelo = kit.feltro("#EDE9F7", "cabelo_faisca")
    corpo("base_cabelo", [("ELLIPSOID", (0, 0.08, 2.8), 0.36, (1.05, 0.95, 0.65))], cabelo, 0.02)
    for k in range(17):
        a = math.radians(-100 + k * 12.5)
        r = 0.3
        base = V((math.sin(a) * r * 0.9, 0.08 + rnd.uniform(-0.05, 0.1), 2.78 + math.cos(a) * r * 0.5))
        dirr = V((math.sin(a), rnd.uniform(-0.2, 0.3), math.cos(a) * 1.2 + 0.2)).normalized()
        comp = rnd.uniform(0.32, 0.52)
        ponta = base + dirr * comp
        meio = (base + ponta) / 2 + V((rnd.uniform(-0.05, 0.05), 0, rnd.uniform(-0.03, 0.05)))
        tubo("mecha", [base, meio, ponta], [0.08, 0.05, 0.012], cabelo, 5)
    # óculos de proteção na testa
    latao = kit.metal_pintado("#C9A24D", "latao")
    for lado in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.1, depth=0.07, location=(lado * 0.12, -0.32, 2.88), vertices=32)
        o = bpy.context.object
        o.rotation_euler = (math.radians(70), 0, 0)
        kit.suavizar(o, 1, 0.01)
        o.data.materials.append(latao)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.075, depth=0.02, location=(lado * 0.12, -0.355, 2.9), vertices=32)
        lente = bpy.context.object
        lente.rotation_euler = (math.radians(70), 0, 0)
        lente.data.materials.append(kit.acrilico("#1FD1C1", "lente_faisca"))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.37, minor_radius=0.025, location=(0, -0.02, 2.86))
    bpy.context.object.data.materials.append(rosa)
    for lado in (-1, 1):
        olho((lado * 0.13, -0.29, 2.66), 0.1, (0.15, 0.05))
        sobrancelha([(lado * 0.05, -0.34, 2.78), (lado * 0.13, -0.35, 2.81 + 0.03 * lado), (lado * 0.22, -0.31, 2.78)], cabelo, (0.025, 0.035, 0.022))
    corpo("nariz", [("ELLIPSOID", (0, -0.36, 2.58), 0.07, (0.8, 1.2, 1.0))], kit.feltro("#C98B62", "nariz_faisca"), 0.01)
    boca((0.02, -0.29, 2.44), 0.12, 0.08)
    sapato = kit.massinha("#2B2438", "sapato_faisca")
    for lado in (-1, 1):
        perna((lado * 0.16, 0, 0.9), (lado * 0.2, -0.03, 0.5), (lado * 0.22, 0, PISO + 0.07), sapato, (0.8, 1.5, 0.5), tam=0.15)
    # engenhoca: lata com antena, pilhas presas com fita e uma lâmpada soltando faísca
    mao = V((-0.95, -0.3, 2.35))
    braco((-0.42, 0, 2.05), (-0.82, -0.15, 2.0), mao, "aberta", 0.6, segura=True)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.14, depth=0.24, location=mao + V((0, 0, 0.32)), vertices=32)
    lata = bpy.context.object
    kit.suavizar(lata, 1, 0.01)
    lata.data.materials.append(kit.metal_pintado("#B9B4C8", "lata_engenhoca"))
    for k, cor in enumerate(("#E63946", "#2B2438")):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.04, depth=0.2, location=mao + V((0.15, -0.04 + k * 0.08, 0.32)), vertices=16)
        p = bpy.context.object
        p.data.materials.append(kit.plastico(cor, f"pilha_{k}"))
    bpy.ops.mesh.primitive_cylinder_add(radius=0.145, depth=0.05, location=mao + V((0, 0, 0.3)), vertices=32)
    bpy.context.object.data.materials.append(kit.papel("#F2E3B3", "fita_crepe"))
    tubo("antena", [mao + V((0.03, 0, 0.44)), mao + V((0.12, -0.02, 0.62)), mao + V((0.05, 0, 0.8))], [0.012] * 3, ARAME, 3)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.06, location=mao + V((0.05, 0, 0.84)), segments=16, ring_count=12)
    bpy.context.object.data.materials.append(kit.lampada("#FFE08A", 25.0, "faisca_luz"))
    for k in range(6):  # faíscas: estrelinhas de papel em volta da lâmpada
        a = k / 6 * 2 * math.pi
        corpo("faisca", [("ELLIPSOID", tuple(mao + V((0.05 + math.cos(a) * 0.17, -0.05, 0.84 + math.sin(a) * 0.17))), 0.025, (1.0, 0.3, 2.2))],
              kit.lampada("#FFF4B0", 8.0, "faisca_papel"), 0.006)
    braco((0.42, 0, 2.05), (0.75, 0.05, 1.7), (0.42, -0.22, 1.45), "punho")
    return 3.3


antes = set(bpy.data.objects)
altura = {"jandir": jandir, "bibi": bibi, "caju": caju, "rainha": rainha, "dj": dj, "zeca": zeca, "faisca": faisca}[QUEM]()
# o corpo inteiro fica preso a um pivô no chão, que pula, amassa e balança conforme a ação
bpy.ops.object.empty_add(location=(0, 0, PISO))
pivo = bpy.context.object
for o in set(bpy.data.objects) - antes:
    if o is not pivo and o.parent is None:
        o.parent = pivo
        o.matrix_parent_inverse = pivo.matrix_world.inverted()
z, sxy, sz, gy, gz = corpo_inteiro()
pivo.location.z += z
# o Zeca foi modelado pequeno demais perto dos outros (escalação de 4/12): cresce 25% inteiro
tamanho = {"zeca": 1.25}.get(QUEM, 1.0)
pivo.scale = (sxy * tamanho, sxy * tamanho, sz * tamanho)
pivo.rotation_euler = (0, gy, gz)

kit.luz_estudio()
kit.mundo("#2A1F3D", 0.25)
bpy.context.scene.view_settings.exposure = -0.15
if SPRITE and ACAO != "parado":  # quadro fixo com folga para o pulo e os braços para cima
    kit.camera(local=(-2.4, -9.4, 2.9), alvo=(0, 0, 2.6), lente=58)
elif SPRITE:
    kit.camera(local=(-2.6, -7.4, 2.5), alvo=(0, 0, 1.75), lente=50)
else:
    meio = altura * 0.5
    kit.camera(local=(-2.4, -7.6, meio + 1.0), alvo=(0, 0, meio), lente=55, foco=7.9, abertura=6.5)
kit.render(saida, LARG, ALT, AMOSTRAS, transparente=SPRITE)
print("ok", saida)
