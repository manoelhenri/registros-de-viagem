"""Elenco do Quem Sabe, Sobe! no estilo B ("Programa de auditório"): cinco jogadores.

Uso: python3 arte/quem-sabe-sobe/elenco.py <jandir|bibi|caju|rainha|dj> <saida.png> [amostras] [largura] [altura]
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
QUEM = next((a for a in args if a in ("jandir", "bibi", "caju", "rainha", "dj")), "jandir")
saida = next((a for a in args if a.endswith(".png")), f"/tmp/{QUEM}.png")
numeros = [a for a in args if a.isdigit()]
AMOSTRAS = int(numeros[0]) if numeros else 64
LARG = int(numeros[1]) if len(numeros) > 1 else 1000
ALT = int(numeros[2]) if len(numeros) > 2 else 1250
SPRITE = os.environ.get("QSS_SPRITE") == "1"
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
def olho(c, r, olhar=(0.12, -0.08), achata=1.0):
    """Olho de boneco: bola branca brilhante, pupila grande achatada e ponto de luz."""
    c = V(c)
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
    """Boca aberta de boneco: cavidade escura afundada, língua e dentes de cima."""
    c = V(c)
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
    tubo("sobrancelha", [V(p) for p in pts], list(r), mat)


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


def braco(ombro, cotovelo, mao, dedos="aberta", abertura=1.0, raio=0.03):
    tubo("braco", [V(ombro), V(cotovelo), V(mao)], [raio] * 3, ARAME)
    return luva(V(mao) + V((0, 0, 0.08)), dedos, abertura)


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
    """Alto e magro, barriga redonda, cabeça pequena, bigodão, óculos de arame. Aponta confiante."""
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
    braco((-0.44, 0, 2.3), (-0.72, -0.1, 2.5), (-0.78, -0.18, 2.98), "aponta")
    braco((0.44, 0, 2.3), (0.72, -0.28, 1.95), (0.32, -0.72, 1.62), "aberta", 0.6)
    return 3.4


# ---------------------------------------------------------------- Dona Bibi
def bibi():
    """Baixa e larga, penteado enorme, joias de plástico. Mão na testa: dramática."""
    vestido = kit.feltro("#2DC653", "vestido_bibi")
    pele = kit.feltro("#F2B8A0", "pele_bibi")
    cabelo = kit.feltro("#B9A7D8", "cabelo_bibi")
    corpo("corpo", [("ELLIPSOID", (0, 0, 1.05), 0.72, (1.25, 0.95, 1.0)),
                     ("ELLIPSOID", (0, 0, 1.6), 0.5, (1.25, 0.9, 0.6))], vestido, 0.03)
    costura([(-0.85, -0.25, 0.75), (-0.4, -0.62, 0.62), (0.0, -0.7, 0.6), (0.4, -0.62, 0.62), (0.85, -0.25, 0.75)], "#14612A")
    # bolinhas do vestido (feltro aplicado)
    for k in range(9):
        a = rnd.uniform(-1.0, 1.0)
        z = rnd.uniform(0.75, 1.5)
        corpo("bolinha", [("ELLIPSOID", (math.sin(a) * 0.75, -math.cos(a) * 0.62, z), 0.07, (1, 0.3, 1))], kit.feltro("#FFFDF6", "bolinha"), 0.012)
    corpo("cabeca", [("ELLIPSOID", (0, -0.05, 2.1), 0.45, (1.0, 0.92, 0.95)),
                      ("ELLIPSOID", (0, -0.05, 1.8), 0.2, (1.1, 1.0, 1.0))], pele, 0.02)
    # penteado enorme: colmeia de metaballs subindo, com cachos na base
    els = [("ELLIPSOID", (0, 0.22, 2.95), 0.46, (1.0, 0.95, 1.35)), ("BALL", (0.05, 0.25, 3.45), 0.34, None)]
    for k in range(9):
        a = k / 9 * 2 * math.pi
        els.append(("BALL", (math.cos(a) * 0.4, 0.22 + math.sin(a) * 0.26, 2.5 + 0.06 * math.sin(3 * a)), 0.15, None))
    corpo("penteado", els, cabelo, 0.03)
    # flor de plástico no penteado
    rosa = kit.plastico("#FF4FA3", "flor_plastico")
    for k in range(5):
        a = k / 5 * 2 * math.pi
        corpo("petala", [("ELLIPSOID", (0.36 + math.cos(a) * 0.09, -0.12, 3.0 + math.sin(a) * 0.09), 0.08, (1, 0.5, 1))], rosa, 0.01)
    corpo("miolo", [("BALL", (0.36, -0.17, 3.0), 0.05, None)], kit.plastico("#FFBE0B", "miolo"), 0.01)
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
        tubo("labio", [V((-0.12, -0.45, 1.94 + 0.03 * lado)), V((0, -0.48, 1.94 + 0.07 * lado)), V((0.12, -0.45, 1.94 + 0.03 * lado))], [0.025, 0.035, 0.025], kit.feltro("#C8102E", "batom"))
    # colar de pérolas
    for k in range(15):
        a = math.pi * (0.15 + 0.7 * k / 14)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, location=(math.cos(a) * 0.4, -0.35 - math.sin(a) * 0.18, 1.72 - math.sin(a) * 0.12), segments=16, ring_count=12)
        bpy.context.object.data.materials.append(kit.plastico("#FFF4DF", "perola"))
    sapato = kit.plastico("#8338EC", "sapato_bibi")
    for lado in (-1, 1):
        perna((lado * 0.3, 0, 0.45), (lado * 0.34, -0.03, 0.3), (lado * 0.35, 0, PISO + 0.07), sapato, (0.9, 1.3, 0.55), tam=0.15)
    # mão direita na testa, esquerda aberta para o lado (desmaio fingido)
    braco((-0.75, 0, 1.55), (-0.85, -0.45, 2.05), (-0.3, -0.62, 2.32), "aberta", 0.5)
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
        linha = []
        for i in range(17):
            t = i / 16
            x = (t - 0.5) * (1.1 + j * 0.07)
            y = 0.42 + 0.05 * math.sin(t * 9 + j * 0.5) + j * 0.02 + 0.25 * (t - 0.5) ** 2
            linha.append(b.verts.new((x + 0.08 * math.sin(j * 0.5), y, z)))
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
    corpo("cabeca", [("ELLIPSOID", (0, -0.02, 2.65), 0.4, (0.95, 0.9, 1.05)),
                      ("ELLIPSOID", (0, -0.02, 2.33), 0.17, (1.1, 1, 1.4))], pele, 0.02)
    # topete gigante: três ondas de massinha penteadas para cima e para a frente
    for k, (dx, r) in enumerate(((-0.18, 0.2), (0.0, 0.24), (0.18, 0.2))):
        tubo("topete", [V((dx, 0.15, 2.85)), V((dx * 1.1, -0.1, 3.3)), V((dx * 0.8, -0.45, 3.55)), V((dx * 0.5, -0.62, 3.35))],
             [r * 0.8, r * 1.1, r, r * 0.45], topete, 8)
    corpo("cabelo_lado", [("ELLIPSOID", (0, 0.12, 2.82), 0.42, (1.05, 0.9, 0.7))], topete, 0.03)
    # óculos de acrílico rosa
    lente = kit.acrilico("#FF4FA3", "oculos_dj")
    for lado in (-1, 1):
        olho((lado * 0.14, -0.3, 2.7), 0.1, (0.0, -0.05))
        bpy.ops.mesh.primitive_cylinder_add(radius=0.15, depth=0.04, location=(lado * 0.15, -0.42, 2.71), vertices=6)
        g = bpy.context.object
        g.rotation_euler = (math.radians(90), 0, math.radians(30))
        kit.suavizar(g, 1, 0.01)
        g.data.materials.append(lente)
    bpy.ops.mesh.primitive_cube_add(location=(0, -0.43, 2.74))
    p = bpy.context.object
    p.scale = (0.05, 0.02, 0.02)
    p.data.materials.append(lente)
    boca((0, -0.33, 2.47), 0.13, 0.08)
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
    braco((-0.95, 0, 2.05), (-1.15, -0.15, 2.45), (-1.0, -0.2, 2.95), "aponta")
    braco((0.95, 0, 2.05), (1.0, -0.4, 1.7), (0.55, -0.62, 1.68), "aberta", 0.7)
    return 3.6


altura = {"jandir": jandir, "bibi": bibi, "caju": caju, "rainha": rainha, "dj": dj}[QUEM]()

kit.luz_estudio()
kit.mundo("#2A1F3D", 0.25)
bpy.context.scene.view_settings.exposure = -0.15
if SPRITE:
    kit.camera(local=(-2.6, -7.4, 2.5), alvo=(0, 0, 1.75), lente=50)
else:
    meio = altura * 0.5
    kit.camera(local=(-2.4, -7.6, meio + 1.0), alvo=(0, 0, meio), lente=55, foco=7.9, abertura=6.5)
kit.render(saida, LARG, ALT, AMOSTRAS, transparente=SPRITE)
print("ok", saida)
