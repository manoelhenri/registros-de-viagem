"""Pastelzinho, estilo B ("Programa de auditório"), escolhido pelo dono em 3/12/2026.

Uso: python3 arte/quem-sabe-sobe/pastelzinho_b.py <pose> <saida.png> [amostras] [largura] [altura]
Poses: apresentando | vitoria | close | quadro
  quadro: um quadro do teste de animação (pulinho de comemoração em 12 quadros); o instante sai
  da variável QSS_T (0 a 1). Com QSS_SPRITE=1 o fundo sai transparente e sem cenário (sprite).

Feltro costurado, olhos de boneco de TV, sobrancelhas de feltro, braços e pernas de arame, luvas.
Bocas e olhos são peças trocáveis (como no stop-motion de substituição): a pose escolhe quais.
"""
import math
import os
import random
import sys

import bpy  # noqa: I001
import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(__file__))
import kit  # noqa: E402
from pecas import Pastel, tubo, bolhas, olho_pintado  # noqa: E402

args = [a for a in sys.argv if not a.endswith(".py")]
POSE = next((a for a in args if a in ("apresentando", "vitoria", "close", "quadro")), "apresentando")
SPRITE = os.environ.get("QSS_SPRITE") == "1" or POSE == "quadro"
T = float(os.environ.get("QSS_T", "0"))
# Ações do elenco (as mesmas do elenco.py): com QSS_ACAO, o Pastelzinho usa o esqueleto do "quadro"
# (pulo, amassa, braços e joelho por chaves) com chaves próprias de cada ação.
ACAO = os.environ.get("QSS_ACAO")
if ACAO:
    POSE = "quadro"
saida = next((a for a in args if a.endswith(".png")), f"/tmp/pastel_b_{POSE}.png")
numeros = [a for a in args if a.isdigit()]
AMOSTRAS = int(numeros[0]) if numeros else 64
LARG = int(numeros[1]) if len(numeros) > 1 else 1000
ALT = int(numeros[2]) if len(numeros) > 2 else 1250
rnd = random.Random(11)
kit.limpar()

# ---------------------------------------------------------------- cenário (o mesmo das propostas)
if not SPRITE:
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
    bpy.context.object.scale = (40, 40, 1)
    bpy.context.object.data.materials.append(kit.papel("#4A3366", "chao"))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 6, 6), rotation=(math.radians(90), 0, 0))
    bpy.context.object.scale = (40, 14, 1)
    bpy.context.object.data.materials.append(kit.papel("#3B2952", "parede"))
    bpy.ops.mesh.primitive_cylinder_add(radius=1.9, depth=0.16, vertices=96, location=(0, 0, 0.08))
    tablado = bpy.context.object
    kit.suavizar(tablado, 1, 0.03)
    tablado.data.materials.append(kit.madeira_pintada("#57C6D5", "tablado", desgaste=0.12))
PISO = 0.16
cenario = set(bpy.data.objects)

FELTRO = kit.feltro("#F2B53A", "feltro_pastel")
LINHA = kit.feltro("#7A4A12", "linha_costura")
MARROM = kit.feltro("#5A3416", "feltro_marrom")
BOCA = kit.feltro("#5B1020", "feltro_boca")
LINGUA = kit.feltro("#E86A7E", "feltro_lingua")
ARAME = kit.metal_pintado("#2B2438", "arame")
LUVA = kit.feltro("#FFFFFF", "luva")
BOTA = kit.plastico("#C0392B", "bota")
CHAPEU = kit.feltro("#FBF8F2", "feltro_chapeu")


# ---------------------------------------------------------------- peças novas
def chapeu_feltro(base, raio, alto=1.0, cai=0.12):
    """Toque de feltro: faixa reta, copa estufada com pregas e caída para um lado (pano mole)."""
    perfil = [(0.0, 0.0), (1.0, 0.0), (1.0, 0.42), (1.05, 0.48), (1.25, 0.62), (1.38, 0.85),
              (1.36, 1.1), (1.18, 1.3), (0.8, 1.42), (0.0, 1.46)]
    me = bpy.data.meshes.new("chapeu")
    bm = bmesh.new()
    vs = [bm.verts.new((r * raio, 0, z * raio * (alto if z > 0.45 else 1))) for r, z in perfil]
    for a, b in zip(vs, vs[1:]):
        bm.edges.new((a, b))
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("chapeu", me)
    bpy.context.collection.objects.link(ob)
    sc = ob.modifiers.new("torno", "SCREW")
    sc.steps = 128
    sc.render_steps = 128
    sc.use_merge_vertices = True
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier="torno")
    topo_faixa = 0.45 * raio
    altura = 1.46 * raio * alto
    for v in ob.data.vertices:
        if v.co.z > topo_faixa:
            t = (v.co.z - topo_faixa) / (altura - topo_faixa)
            ang = math.atan2(v.co.y, v.co.x)
            # pregas irregulares (o feltro não franze igual)
            k = 1 + 0.07 * math.sin(t * math.pi) * (math.cos(ang * 9) + 0.35 * math.cos(ang * 4 + 1.3))
            v.co.x *= k
            v.co.y *= k
            v.co.x += cai * raio * t * t * 2.2  # copa caída para a direita
            v.co.z -= cai * raio * t * t * 0.6
    kit.suavizar(ob, 2, 0.0)
    kit.imperfeicao(ob, 0.015, 0.8)
    ob.data.materials.append(CHAPEU)
    ob.location = base
    # costura da faixa
    n = 40
    pts = [Vector((base[0] + math.cos(2 * math.pi * i / n) * raio * 1.01, base[1] + math.sin(2 * math.pi * i / n) * raio * 1.01, base[2] + topo_faixa * 0.85)) for i in range(n + 1)]
    for i in range(0, n, 2):
        tubo(f"ponto_chapeu_{i}", [pts[i], (pts[i] + pts[i + 1]) / 2, pts[i + 1]], [0.008, 0.009, 0.008], LINHA, 3)
    return ob


def remenda_superficie(nome, pastel, contorno, sobe, material, espessura=0.025, afasta=0.006):
    """Peça plana de feltro colada na frente do corpo, seguindo a curvatura (boca, remendo)."""
    bm = bmesh.new()
    vs = []
    for x, z in contorno:
        q, n = pastel.frente(x, z)
        vs.append(bm.verts.new(q + n * afasta + Vector((0, 0, sobe))))
    face = bm.faces.new(vs)
    bmesh.ops.triangulate(bm, faces=[face])
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(ob)
    sol = ob.modifiers.new("espessura", "SOLIDIFY")
    sol.thickness = espessura
    sol.offset = 1.0
    kit.suavizar(ob, 2, 0.0)
    ob.data.materials.append(material)
    return ob


def boca_aberta(pastel, cz, largura, altura, sobe, sorriso=0.05, n=24):
    """Boca aberta em D: lábio de cima quase reto (com sorriso) e arco embaixo; língua de feltro."""
    contorno = []
    for i in range(n + 1):  # lábio de cima, da esquerda para a direita
        t = i / n
        x = (t - 0.5) * largura
        contorno.append((x, cz + sorriso * (2 * t - 1) ** 2))
    for i in range(1, n):  # arco de baixo, da direita para a esquerda
        t = i / n
        a = math.pi * t
        contorno.append((math.cos(a) * largura / 2, cz - math.sin(a) * altura))
    remenda_superficie("boca", pastel, contorno, sobe, BOCA)
    lingua = [(math.cos(2 * math.pi * i / n) * largura * 0.24, cz - altura * 0.66 + math.sin(2 * math.pi * i / n) * altura * 0.22) for i in range(n)]
    remenda_superficie("lingua", pastel, lingua, sobe, LINGUA, 0.02, 0.02)
    # fileira de dentes de cima: tira de feltro branco logo abaixo do lábio, seguindo o sorriso
    dentes = []
    for k in range(9):
        t = k / 8
        x = (t - 0.5) * largura * 0.62
        dentes.append((x, cz - 0.012 + sorriso * (2 * (0.5 + (t - 0.5) * 0.62) - 1) ** 2))
    for k in range(8, -1, -1):
        t = k / 8
        x = (t - 0.5) * largura * 0.58
        dentes.append((x, cz - 0.07 + sorriso * (2 * (0.5 + (t - 0.5) * 0.58) - 1) ** 2))
    remenda_superficie("dentes", pastel, dentes, sobe, kit.feltro("#FFFDF6", "dente"), 0.02, 0.02)


def olhos_felizes(pastel, sobe):
    """Olhos de alegria: dois arcos de feltro escuro (peças trocadas no lugar dos olhos)."""
    escuro = kit.feltro("#2B1B2E", "feltro_escuro")
    for lado in (-1, 1):
        pts = []
        for i in range(7):
            t = i / 6
            x = lado * 0.27 + (t - 0.5) * 0.3
            z = 0.6 + 0.1 * math.sin(math.pi * t)
            q, n = pastel.frente(x, z)
            pts.append(q + n * 0.02 + Vector((0, 0, sobe)))
        tubo(f"olho_feliz_{lado}", pts, [0.03, 0.04, 0.045, 0.045, 0.045, 0.04, 0.03], escuro)


def sobrancelhas(pastel, sobe, alturas=(0.0, 0.08), levanta=0.0, triste=False):
    for lado, alt in zip((-1, 1), alturas):
        pts = []
        for t in (0.0, 0.5, 1.0):
            x = lado * (0.12 + 0.3 * t)
            z = 0.9 + alt + levanta + 0.08 * math.sin(math.pi * t) - 0.04 * t
            if triste:  # ponta de dentro sobe, de fora desce
                z += 0.08 * (1 - t) - 0.05 * t
            q, nn = pastel.frente(x, z)
            pts.append(q + nn * 0.03 + Vector((0, 0, sobe)))
        tubo(f"sobrancelha_{lado}", pts, [0.035, 0.05, 0.03], MARROM)


def costura_aba(pastel, sobe):
    n = 34
    for i in range(n):
        th = math.radians(12) + (math.pi - math.radians(24)) * i / (n - 1)
        q = pastel.ponto(0.9, th, 1)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.016, depth=0.07, vertices=10)
        s = bpy.context.object
        s.location = (q.x, q.y - 0.012, q.z + sobe)
        s.rotation_euler = (0, math.pi / 2 - th + math.radians(90), 0)
        s.data.materials.append(LINHA)


def luva(nome, centro, dedos, abertura=1.0):
    """Luva de feltro: palma, polegar e dedos em cápsulas (em pé ou abertos em leque)."""
    c = Vector(centro)
    els = [("ELLIPSOID", tuple(c), 0.22, (1.0, 0.7, 1.0))]
    if dedos == "aponta":
        els.append(("CAPSULE", (c.x + 0.02, c.y, c.z + 0.2), 0.055, (0.12, 0.1, 0.1)))
    else:
        for k in range(4):
            ang = (k - 1.5) * 0.28 * abertura
            els.append(("CAPSULE", (c.x + math.sin(ang) * 0.16, c.y - 0.02, c.z + math.cos(ang) * 0.16), 0.045, (0.08, 0.1, 0.1)))
    els.append(("BALL", (c.x + 0.13, c.y - 0.03, c.z + 0.03), 0.06, None))
    return bolhas(nome, els, LUVA, 0.02)


def confete(centro, raio, quantos=70):
    cores = ["#FF4FA3", "#1FD1C1", "#FFBE0B", "#8338EC", "#83C98A", "#EF765F"]
    mats = [kit.papel(c, f"confete_{c}") for c in cores]
    for i in range(quantos):
        bpy.ops.mesh.primitive_plane_add(size=1)
        o = bpy.context.object
        o.scale = (rnd.uniform(0.04, 0.07), rnd.uniform(0.09, 0.14), 1)
        ang = rnd.uniform(0, 2 * math.pi)
        r = raio * math.sqrt(rnd.random())
        o.location = (centro[0] + math.cos(ang) * r, centro[1] - abs(math.sin(ang)) * r * 0.6 - 0.2, centro[2] + rnd.uniform(-0.4, 1.6))
        o.rotation_euler = (rnd.uniform(0, 6.3), rnd.uniform(0, 6.3), rnd.uniform(0, 6.3))
        sol = o.modifiers.new("e", "SOLIDIFY")
        sol.thickness = 0.004
        o.data.materials.append(mats[i % len(mats)])


# ---------------------------------------------------------------- montagem por pose
p = Pastel(a=0.88, b=1.42, c=0.26, espessura=0.36, aba=0.12, ondas=13, garfo=0)

# Pulinho de comemoração: chaves (instante, pulo, achata, braços, joelho). Achata > 0 amassa,
# < 0 estica (squash and stretch). Entre as chaves, interpolação suave.
CHAVES = [(0.0, 0.0, 0.0, 0.1, 0.0), (0.17, 0.0, 0.13, 0.0, 0.65), (0.33, 0.28, -0.09, 0.75, 0.1),
          (0.5, 0.5, -0.04, 1.0, 0.35), (0.67, 0.3, 0.0, 0.9, 0.2), (0.83, 0.0, 0.15, 0.4, 0.75), (1.0, 0.0, 0.0, 0.1, 0.0)]


CHAVES_ACAO = {
    # agacha, pulo alto, cai amassando e abre os braços
    "entrada": [(0.0, 0.0, 0.0, 0.2, 0.0), (0.22, 0.0, 0.16, 0.0, 0.8), (0.42, 0.8, -0.1, 1.0, 0.1), (0.6, 0.0, 0.16, 0.7, 0.8),
                (0.75, 0.0, -0.03, 0.55, 0.1), (1.0, 0.0, 0.0, 0.5, 0.0)],
    "acertou": [(0.0, 0.0, 0.05, 0.3, 0.3), (0.5, 0.2, -0.05, 1.0, 0.1), (1.0, 0.0, 0.05, 0.3, 0.3)],
    "errou": [(0.0, 0.0, 0.12, 0.0, 0.2), (0.5, 0.0, 0.16, 0.05, 0.25), (1.0, 0.0, 0.12, 0.0, 0.2)],
    "vitoria": CHAVES,
    "sabotado": [(0.0, 0.0, 0.08, 0.85, 0.2), (0.25, 0.0, 0.12, 0.65, 0.25), (0.5, 0.0, 0.08, 0.85, 0.2), (0.75, 0.0, 0.12, 0.65, 0.25), (1.0, 0.0, 0.08, 0.85, 0.2)],
    # celebração própria: pula girando no ar, e o chapéu de cozinheiro voa
    "celebra": [(0.0, 0.0, 0.0, 0.4, 0.0), (0.2, 0.0, 0.15, 0.2, 0.7), (0.5, 0.9, -0.1, 1.0, 0.1), (0.8, 0.0, 0.15, 0.8, 0.7), (1.0, 0.0, 0.0, 0.4, 0.0)],
}
if ACAO:
    CHAVES = CHAVES_ACAO[ACAO]


def no_instante(t):
    for a, b in zip(CHAVES, CHAVES[1:]):
        if a[0] <= t <= b[0]:
            u = (t - a[0]) / (b[0] - a[0])
            u = u * u * (3 - 2 * u)
            return [x + (y - x) * u for x, y in zip(a[1:], b[1:])]
    return list(CHAVES[0][1:])


PULO, ACHATA, BRACOS, JOELHO = no_instante(min(T, 1.0) if ACAO == "entrada" else T % 1.0) if POSE == "quadro" else (0, 0, 0, 0)
pulo = 0.45 if POSE == "vitoria" else (PULO - ACHATA * 0.35 if POSE == "quadro" else 0.0)
sobe = PISO + 1.05 + pulo
corpo = p.malha("pastel_B")
corpo.data.materials.append(FELTRO)
corpo.location.z = sobe
costura_aba(p, sobe)

if POSE == "quadro":
    antes = set(bpy.data.objects)
    no_ar = PULO > 0.12
    if ACAO in ("errou", "sabotado"):  # cara triste: olha para o chão, sobrancelha de preocupado, boquinha em "o"
        for nome, x, z in (("olho_e", -0.27, 0.62), ("olho_d", 0.27, 0.62)):
            o = olho_pintado(nome, p, x, z, 0.17, 0.18, olhar=(0.0, -0.35))
            o.location.z += sobe
        sobrancelhas(p, sobe, (0.0, 0.0), levanta=0.0, triste=True)
        boca_aberta(p, 0.38, 0.16, 0.08, sobe, sorriso=-0.04)
    elif no_ar or ACAO in ("acertou", "celebra"):
        olhos_felizes(p, sobe)
        sobrancelhas(p, sobe, (0.06, 0.06), levanta=0.05)
        boca_aberta(p, 0.36, 0.5, 0.34, sobe, sorriso=0.07)
    else:
        for nome, x, z in (("olho_e", -0.27, 0.62), ("olho_d", 0.27, 0.62)):
            o = olho_pintado(nome, p, x, z, 0.17, 0.22 * (1 - ACHATA), olhar=(0.0, -0.05))
            o.location.z += sobe
        sobrancelhas(p, sobe, levanta=-0.04 * ACHATA / 0.15)
        boca_aberta(p, 0.36, 0.42, 0.18 + 0.1 * BRACOS, sobe)
    voa = 0.9 * PULO if ACAO == "celebra" else 0.0  # na comemoração o chapéu sobe mais que ele
    chapeu_feltro((0.04, 0.0, sobe + 1.33 + voa), 0.3, alto=1.4, cai=0.12 + 0.1 * PULO)
    # amassa e estica o corpo com tudo o que está colado nele (pivô na base do corpo)
    base = sobe - 0.26
    bpy.ops.object.empty_add(location=(0, 0, base))
    piv = bpy.context.object
    for o in set(bpy.data.objects) - antes:
        if o is not piv and o.parent is None:
            o.parent = piv
            o.matrix_parent_inverse = piv.matrix_world.inverted()
    for o in [corpo] + [o for o in bpy.data.objects if o.name.startswith("Cylinder")]:
        if o.parent is None and o not in cenario:
            o.parent = piv
            o.matrix_parent_inverse = piv.matrix_world.inverted()
    piv.scale = (1 + ACHATA * 0.6, 1 + ACHATA * 0.6, 1 - ACHATA)
    if ACAO == "celebra":  # uma volta inteira no ar
        piv.rotation_euler.z = 2 * math.pi * min(1.0, max(0.0, (T - 0.2) / 0.6))
    alt_corpo = lambda z: base + (z - base) * (1 - ACHATA)  # noqa: E731
    for lado in (-1, 1):
        ombro = Vector((lado * 0.74 * (1 + ACHATA * 0.6), 0.0, alt_corpo(sobe + 0.5)))
        # braços: de caídos ao lado (0) até o V lá em cima (1)
        ang = math.radians(-40 + 115 * BRACOS)
        cot = ombro + Vector((lado * math.cos(ang) * 0.45, -0.06, math.sin(ang) * 0.45))
        fim = cot + Vector((lado * math.cos(ang + 0.25) * 0.5, -0.06, math.sin(ang + 0.25) * 0.5))
        tubo(f"braco_{lado}", [ombro, cot, fim], [0.03, 0.03, 0.03], ARAME)
        luva(f"mao_{lado}", fim + Vector((lado * 0.05, 0, 0.1)), "aberta", 1.0 + 0.5 * BRACOS)
        quadril = Vector((lado * 0.25, 0, alt_corpo(sobe - 0.2)))
        pe = Vector((lado * 0.33, 0.0, PISO + 0.08 + PULO * 0.55))
        meio = (quadril + pe) / 2 + Vector((lado * 0.22 * JOELHO, -0.15 * JOELHO, 0))
        tubo(f"perna_{lado}", [quadril, meio, pe], [0.03, 0.03, 0.03], ARAME)
        bolhas(f"bota_{lado}", [("ELLIPSOID", (pe.x + lado * 0.03, pe.y - 0.1, pe.z), 0.17, (0.9, 1.5, 0.55))], BOTA)
elif POSE == "vitoria":
    olhos_felizes(p, sobe)
    sobrancelhas(p, sobe, (0.06, 0.06), levanta=0.05)
    boca_aberta(p, 0.36, 0.5, 0.34, sobe, sorriso=0.07)
    for lado in (-1, 1):  # braços em V
        fim = Vector((lado * 1.3, -0.12, sobe + 1.55))
        tubo(f"braco_{lado}", [Vector((lado * 0.74, 0.0, sobe + 0.5)), Vector((lado * 1.12, -0.06, sobe + 0.95)), fim], [0.03, 0.03, 0.03], ARAME)
        luva(f"mao_{lado}", fim + Vector((0, 0, 0.12)), "aberta", 1.5)
        joelho = Vector((lado * 0.5, -0.2, sobe - 0.62))
        pe = Vector((lado * 0.3, 0.08, sobe - 0.95))
        tubo(f"perna_{lado}", [Vector((lado * 0.25, 0, sobe - 0.2)), joelho, pe], [0.03, 0.03, 0.03], ARAME)
        bolhas(f"bota_{lado}", [("ELLIPSOID", (pe.x + lado * 0.02, pe.y - 0.1, pe.z), 0.17, (0.9, 1.5, 0.55))], BOTA)
    chapeu_feltro((0.04, 0.0, sobe + 1.33), 0.3, alto=1.4, cai=0.2)
    confete((0, 0, sobe), 2.0)
else:
    for nome, x, z in (("olho_e", -0.27, 0.62), ("olho_d", 0.27, 0.62)):
        o = olho_pintado(nome, p, x, z, 0.17, 0.22, olhar=(0.22, -0.12))
        o.location.z += sobe
    sobrancelhas(p, sobe)
    boca_aberta(p, 0.36, 0.42, 0.24, sobe)
    for lado in (-1, 1):
        tubo(f"perna_{lado}", [Vector((lado * 0.25, 0, sobe - 0.2)), Vector((lado * 0.3, 0.02, PISO + 0.45)), Vector((lado * 0.33, 0, PISO + 0.08))], [0.03, 0.03, 0.03], ARAME)
        bolhas(f"bota_{lado}", [("ELLIPSOID", (lado * 0.36, -0.1, PISO + 0.08), 0.17, (0.9, 1.5, 0.55))], BOTA)
    tubo("braco_e", [Vector((-0.74, 0.0, sobe + 0.5)), Vector((-1.1, -0.05, sobe + 0.75)), Vector((-1.2, -0.1, sobe + 1.1))], [0.03, 0.03, 0.03], ARAME)
    tubo("braco_d", [Vector((0.74, 0.0, sobe + 0.45)), Vector((1.05, -0.12, sobe + 0.25)), Vector((0.72, -0.45, sobe + 0.3))], [0.03, 0.03, 0.03], ARAME)
    luva("mao_e", (-1.21, -0.12, sobe + 1.25), "aponta")
    luva("mao_d", (0.62, -0.5, sobe + 0.34), "aberta")
    chapeu_feltro((0.04, 0.0, sobe + 1.33), 0.3, alto=1.4, cai=0.12)

# inclina o boneco inteiro na vitória (pivô nos pés)
if POSE == "vitoria":
    bpy.ops.object.empty_add(location=(0, 0, PISO))
    piv = bpy.context.object
    for o in list(bpy.data.objects):
        if o not in cenario and o is not piv and o.parent is None and not o.name.startswith("Plane"):
            o.parent = piv
            o.matrix_parent_inverse = piv.matrix_world.inverted()
    piv.rotation_euler = (0, math.radians(-7), math.radians(-6))

kit.luz_estudio()
kit.mundo("#2A1F3D", 0.25)
bpy.context.scene.view_settings.exposure = -0.15
if SPRITE and ACAO:  # mesmo quadro das animações do elenco.py, para todos terem a mesma escala
    kit.camera(local=(-2.4, -9.4, 2.9), alvo=(0, 0, 2.6), lente=58)
elif SPRITE:
    # câmera fixa para todos os quadros e sprites (mesmo enquadramento = sprites alinhados)
    kit.camera(local=(-2.6, -7.4, 2.5), alvo=(0, 0, 1.75), lente=50)
elif POSE == "close":
    kit.camera(local=(-0.75, -3.3, sobe + 1.05), alvo=(-0.12, -0.3, sobe + 0.72), lente=85, foco=3.15, abertura=4)
elif POSE == "vitoria":
    kit.camera(local=(-2.6, -7.6, sobe + 0.95), alvo=(0, 0, sobe + 0.35), lente=55, foco=8.0, abertura=6.5)
else:
    meio = (sobe + 2.4) * 0.47
    kit.camera(local=(-2.6, -7.4, meio + 1.3), alvo=(0, 0, meio), lente=62, foco=7.9, abertura=6.5)
kit.render(saida, LARG, ALT, AMOSTRAS, transparente=SPRITE)
print("ok", saida)
