"""Clóvis Holofote, o apresentador, versão 1 (estilo B: boneco de programa de auditório).

Uso: python3 arte/quem-sabe-sobe/clovis.py <saida.png> [amostras] [largura] [altura]

Bonecão maior que os jogadores, atrás de um púlpito de madeira pintada: cabeça de feltro com
queixo largo e boca de boneco, nariz de bola, olhos de pingue-pongue com pálpebra, careca, bigode
fino, um canhão de luz de palco como chapéu (o "Holofote"), paletó de veludo xadrez, lenço de
pescoço e microfone de fio. (v3, 4/12/2026: sem topete, lantejoulas e gravata-borboleta, para não
somar com o apresentador do jogo de referência.)
Pose de abertura: "Boa noite, auditório!" (braço aberto, microfone na boca).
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
from pecas import tubo, bolhas  # noqa: E402

args = [a for a in sys.argv if not a.endswith(".py")]
saida = next((a for a in args if a.endswith(".png")), "/tmp/clovis.png")
numeros = [a for a in args if a.isdigit()]
AMOSTRAS = int(numeros[0]) if numeros else 64
LARG = int(numeros[1]) if len(numeros) > 1 else 1000
ALT = int(numeros[2]) if len(numeros) > 2 else 1250
rnd = random.Random(5)
kit.limpar()

SPRITE = os.environ.get("QSS_SPRITE") == "1"  # fundo transparente, sem cenário

# ---------------------------------------------------------------- cenário
if not SPRITE:
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
    bpy.context.object.scale = (40, 40, 1)
    bpy.context.object.data.materials.append(kit.papel("#4A3366", "chao"))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 6, 6), rotation=(math.radians(90), 0, 0))
    bpy.context.object.scale = (40, 14, 1)
    bpy.context.object.data.materials.append(kit.papel("#3B2952", "parede"))

PELE = kit.feltro("#F2A886", "feltro_pele")
PALETO = kit.xadrez_veludo("#9E1A3A", "#F2B53A", "#3A0D1E", "paleto", 5.0)
CAMISA = kit.feltro("#FBF8F2", "camisa")
GRAVATA = kit.feltro("#1FA9B8", "gravata")
TOPETE = kit.massinha("#2A1A14", "topete")
TOPETE.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.32  # massinha com brilho de gel
ESCURO = kit.feltro("#2B0E1A", "boca_dentro")

# ---------------------------------------------------------------- púlpito
perfil = [(0.0, 0.0), (0.95, 0.0), (0.95, 0.1), (0.82, 0.16), (0.7, 1.35), (0.85, 1.42), (0.88, 1.52), (0.0, 1.52)]
me = bpy.data.meshes.new("pulpito")
bm = bmesh.new()
vs = [bm.verts.new((r, 0, z)) for r, z in perfil]
for a, b in zip(vs, vs[1:]):
    bm.edges.new((a, b))
bm.to_mesh(me)
bm.free()
pulpito = bpy.data.objects.new("pulpito", me)
bpy.context.collection.objects.link(pulpito)
sc = pulpito.modifiers.new("torno", "SCREW")
sc.steps = 8  # octogonal, como móvel de cenário
sc.render_steps = 8
sc.use_merge_vertices = True
bev = pulpito.modifiers.new("chanfro", "BEVEL")
bev.width = 0.03
bev.segments = 3
pulpito.location = (0, -0.55, 0)
pulpito.rotation_euler.z = math.radians(22.5)
pulpito.data.materials.append(kit.madeira_pintada("#57C6D5", "pulpito", desgaste=0.1))
# faixa dourada e estrela de papel na frente
bpy.ops.mesh.primitive_torus_add(major_radius=0.69, minor_radius=0.045, location=(0, -0.55, 1.31), major_segments=64)
faixa = bpy.context.object
faixa.data.materials.append(kit.metal_pintado("#C9A24D", "faixa_dourada"))
estrela = []
for i in range(10):
    ang = math.pi / 2 + i * math.pi / 5
    r = 0.32 if i % 2 == 0 else 0.14
    estrela.append(Vector((math.cos(ang) * r, 0, math.sin(ang) * r)))
me = bpy.data.meshes.new("estrela")
bm = bmesh.new()
bm.faces.new([bm.verts.new(v) for v in estrela])
bm.to_mesh(me)
bm.free()
est = bpy.data.objects.new("estrela", me)
bpy.context.collection.objects.link(est)
sol = est.modifiers.new("e", "SOLIDIFY")
sol.thickness = 0.03
est.location = (0, -1.33, 0.75)
est.rotation_euler.z = 0
est.data.materials.append(kit.papel("#FFBE0B", "estrela_papel"))

# ---------------------------------------------------------------- corpo
OMBRO = 2.55
tronco = bolhas("tronco", [
    ("ELLIPSOID", (0, 0, 1.75), 0.75, (1.05, 0.75, 1.0)),
    ("ELLIPSOID", (0, 0, 2.25), 0.75, (1.3, 0.8, 0.8)),
    ("ELLIPSOID", (-0.62, 0, OMBRO - 0.08), 0.3, (1.0, 1.0, 0.8)),
    ("ELLIPSOID", (0.62, 0, OMBRO - 0.08), 0.3, (1.0, 1.0, 0.8)),
], PALETO, 0.04)
# peitilho branco em V e lapelas
def placa(nome, pontos, material, esp=0.03, frente=-0.6):
    me = bpy.data.meshes.new(nome)
    bm = bmesh.new()
    bm.faces.new([bm.verts.new((x, frente, z)) for x, z in pontos])
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(ob)
    s = ob.modifiers.new("e", "SOLIDIFY")
    s.thickness = esp
    kit.suavizar(ob, 2)
    ob.data.materials.append(material)
    return ob

placa("peitilho", [(-0.26, 2.62), (0.26, 2.62), (0.0, 1.85)], CAMISA, 0.03, -0.585)
for lado in (-1, 1):
    placa(f"lapela_{lado}", [(lado * 0.27, 2.64), (lado * 0.5, 2.5), (lado * 0.12, 1.8), (lado * 0.02, 1.86)], kit.feltro("#3A0D1E", f"lapela_{lado}"), 0.04, -0.61)
# gravata-borboleta de feltro
# lenço de pescoço estampado, estufado na gola aberta
bolhas("lenco", [("ELLIPSOID", (0, -0.62, 2.5), 0.3, (0.75, 0.45, 1.0)),
                 ("ELLIPSOID", (0.04, -0.66, 2.28), 0.22, (0.7, 0.45, 0.9))], kit.tecido_estampado("#FFBE0B", "#E63946", "lenco_clovis", 16), 0.02)

# ---------------------------------------------------------------- cabeça
CAB = Vector((0.0, -0.08, 3.42))
antes_da_cabeca = set(bpy.data.objects)
cabeca = bolhas("cabeca", [
    ("ELLIPSOID", tuple(CAB + Vector((0, 0, 0.12))), 0.7, (1.0, 0.9, 1.05)),     # crânio
    ("ELLIPSOID", tuple(CAB + Vector((0, -0.12, -0.32))), 0.62, (1.25, 0.95, 0.7)),  # queixão de apresentador
    ("BALL", tuple(CAB + Vector((-0.42, -0.25, -0.15))), 0.26, None),              # bochechas
    ("BALL", tuple(CAB + Vector((0.42, -0.25, -0.15))), 0.26, None),
    # pescoço na mesma malha da cabeça (sem emenda), descendo até dentro da gola
    ("ELLIPSOID", (0, -0.05, 2.82), 0.36, (1.05, 1.0, 1.15)),
], PELE, 0.03)
# boca trocável (substituição, como no stop-motion): fechada, A, E ou O, escolhida por QSS_BOCA.
BOCA = os.environ.get("QSS_BOCA", "A")
LINGUA = kit.feltro("#E86A7E", "lingua")
DENTE = kit.feltro("#FFFDF6", "dentes")


def barra_dentes(z, larg):
    bpy.ops.mesh.primitive_cube_add(location=CAB + Vector((0.03, -0.6, z)))
    d = bpy.context.object
    d.scale = (larg, 0.04, 0.04)
    bpy.ops.object.transform_apply(scale=True)
    kit.suavizar(d, 2, 0.02)
    d.data.materials.append(DENTE)


if BOCA == "A":  # aberta e alta: vogal A
    bolhas("boca", [("ELLIPSOID", tuple(CAB + Vector((0.03, -0.55, -0.36))), 0.42, (1.15, 0.5, 0.55))], ESCURO, 0.02)
    bolhas("lingua", [("ELLIPSOID", tuple(CAB + Vector((0, -0.62, -0.42))), 0.18, (1.1, 0.6, 0.35))], LINGUA, 0.015)
    barra_dentes(-0.29, 0.26)
elif BOCA == "E":  # larga e baixa, dentes de cima e de baixo: E e I
    bolhas("boca", [("ELLIPSOID", tuple(CAB + Vector((0.03, -0.55, -0.33))), 0.44, (1.3, 0.5, 0.3))], ESCURO, 0.02)
    barra_dentes(-0.285, 0.3)
    barra_dentes(-0.375, 0.24)
elif BOCA == "O":  # redonda: O e U
    bolhas("boca", [("ELLIPSOID", tuple(CAB + Vector((0.03, -0.56, -0.37))), 0.3, (0.7, 0.5, 0.75))], ESCURO, 0.02)
    bolhas("lingua", [("ELLIPSOID", tuple(CAB + Vector((0.03, -0.6, -0.45))), 0.1, (1.0, 0.6, 0.4))], LINGUA, 0.012)
else:  # fechada: só a linha da boca, um pouco sorridente
    tubo("boca_fechada", [CAB + Vector((-0.3, -0.6, -0.25)), CAB + Vector((0.03, -0.69, -0.33)), CAB + Vector((0.34, -0.6, -0.24))],
         [0.025, 0.035, 0.025], ESCURO)
# nariz de bola
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, location=CAB + Vector((0.02, -0.68, 0.02)), segments=48, ring_count=32)
nariz = bpy.context.object
nariz.scale = (1.1, 0.9, 0.95)
for f in nariz.data.polygons:
    f.use_smooth = True
nariz.data.materials.append(kit.feltro("#E0705A", "nariz"))


def olho_pingue_pongue(c, raio, palpebra=0.35, olhar=(0.15, -0.2)):
    """Bola de pingue-pongue com pupila de feltro e pálpebra de feltro cobrindo o topo."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=raio, location=c, segments=48, ring_count=32)
    o = bpy.context.object
    for f in o.data.polygons:
        f.use_smooth = True
    o.data.materials.append(kit.plastico("#FFFDF6", "pingue_pongue"))
    d = Vector((olhar[0], -1, olhar[1])).normalized()
    bpy.ops.mesh.primitive_cylinder_add(radius=raio * 0.42, depth=0.02, location=Vector(c) + d * raio * 0.99, vertices=40)
    pu = bpy.context.object
    pu.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    kit.suavizar(pu, 1, 0.005)
    pu.data.materials.append(kit.feltro("#1E1424", "pupila"))
    # pálpebra: casca de esfera cortada, um pouco maior que o olho
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=raio * 1.08)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    altura = raio * (1 - 2 * palpebra)
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, altura), plane_no=(0, 0.35, 1), clear_inner=True)
    me = bpy.data.meshes.new("palpebra")
    bm.to_mesh(me)
    bm.free()
    pa = bpy.data.objects.new("palpebra", me)
    bpy.context.collection.objects.link(pa)
    pa.location = c
    for f in me.polygons:
        f.use_smooth = True
    s = pa.modifiers.new("e", "SOLIDIFY")
    s.thickness = 0.03
    pa.data.materials.append(PELE)


for lado in (-1, 1):
    olho_pingue_pongue(CAB + Vector((lado * 0.24, -0.5, 0.3)), 0.17, 0.3 if lado < 0 else 0.36)
# sobrancelhas de feltro grosso, uma erguida (cara de "e a resposta é...")
for lado, ergue in ((-1, 0.0), (1, 0.08)):
    tubo(f"sobrancelha_{lado}", [CAB + Vector((lado * 0.1, -0.64, 0.47)), CAB + Vector((lado * 0.25, -0.64, 0.54 + ergue)), CAB + Vector((lado * 0.42, -0.57, 0.47 + ergue * 0.5))],
         [0.04, 0.055, 0.035], kit.feltro("#2A1A14", "sobrancelha_c"))
# orelhas
for lado in (-1, 1):
    bolhas(f"orelha_{lado}", [("ELLIPSOID", tuple(CAB + Vector((lado * 0.56, 0.02, 0.0))), 0.26, (0.5, 0.75, 1.0))], PELE, 0.02)
# bigode fino de galã
for lado in (-1, 1):
    tubo(f"bigode_{lado}", [CAB + Vector((lado * 0.03, -0.76, -0.17)), CAB + Vector((lado * 0.17, -0.72, -0.19)), CAB + Vector((lado * 0.3, -0.62, -0.12))],
         [0.04, 0.035, 0.015], kit.feltro("#2A1A14", "bigode_c"), 5)
# o "Holofote": canhão de luz de palco usado como chapéu, inclinado para a frente
PRETO = kit.metal_pintado("#1E1424", "canhao_preto")
DOURADO = kit.metal_pintado("#C9A24D", "canhao_dourado")
base_chapeu = CAB + Vector((0.0, 0.05, 0.6))
bpy.ops.mesh.primitive_cylinder_add(radius=0.3, depth=0.06, location=base_chapeu, vertices=48)
bpy.context.object.data.materials.append(DOURADO)
eixo = Vector((0.0, -0.85, 0.52)).normalized()
centro_lata = base_chapeu + Vector((0, 0, 0.32)) + eixo * 0.05
bpy.ops.mesh.primitive_cylinder_add(radius=0.27, depth=0.55, location=centro_lata, vertices=48)
lata = bpy.context.object
lata.rotation_euler = eixo.to_track_quat("Z", "Y").to_euler()
kit.suavizar(lata, 1, 0.02)
lata.data.materials.append(PRETO)
frente = centro_lata + eixo * 0.28
bpy.ops.mesh.primitive_torus_add(major_radius=0.27, minor_radius=0.035, location=frente)
aro = bpy.context.object
aro.rotation_euler = eixo.to_track_quat("Z", "Y").to_euler()
aro.data.materials.append(DOURADO)
bpy.ops.mesh.primitive_cylinder_add(radius=0.25, depth=0.02, location=frente, vertices=48)
lente = bpy.context.object
lente.rotation_euler = eixo.to_track_quat("Z", "Y").to_euler()
lente.data.materials.append(kit.lampada("#FFE6A8", 6.0, "lente_holofote"))
# alça (garfo) presa nas laterais da lata
for lado in (-1, 1):
    tubo(f"garfo_{lado}", [base_chapeu + Vector((lado * 0.22, 0.05, 0.02)), base_chapeu + Vector((lado * 0.33, 0.02, 0.2)), centro_lata + Vector((lado * 0.29, 0, 0))],
         [0.03] * 3, DOURADO, 4)

# cabeça 18% maior: tudo o que foi montado na cabeça fica preso a um pivô no centro dela
bpy.ops.object.empty_add(location=CAB)
pivo_cabeca = bpy.context.object
for o in set(bpy.data.objects) - antes_da_cabeca:
    if o is not pivo_cabeca and o.parent is None:
        o.parent = pivo_cabeca
        o.matrix_parent_inverse = pivo_cabeca.matrix_world.inverted()
pivo_cabeca.scale = (1.18, 1.18, 1.18)
pivo_cabeca.location.z -= 0.05

# ---------------------------------------------------------------- braços e mãos
MAO_PELE = PELE


def mao(nome, c, abertura=1.0, fechada=False):
    c = Vector(c)
    els = [("ELLIPSOID", tuple(c), 0.24, (1.0, 0.65, 1.0))]
    if not fechada:
        for k in range(4):
            ang = (k - 1.5) * 0.3 * abertura
            els.append(("CAPSULE", (c.x + math.sin(ang) * 0.2, c.y - 0.02, c.z + math.cos(ang) * 0.2), 0.055, (0.1, 0.1, 0.1)))
    els.append(("BALL", (c.x - 0.16, c.y - 0.05, c.z + 0.02), 0.075, None))
    return bolhas(nome, els, MAO_PELE, 0.02)


# braço livre (o esquerdo dele, à direita na tela): o gesto muda com QSS_GESTO; o braço do microfone e
# a cabeça ficam parados, então as quatro bocas servem para qualquer gesto (camadas por cima).
#   aceno     "Boa noite, auditório!" (padrão)
#   aponta    "Valendo!": aponta para a plateia
#   comemora  punho fechado lá no alto (virada, vitória)
#   espanto   mão aberta perto do rosto (sabotagem, ninguém acertou)
GESTO = os.environ.get("QSS_GESTO", "aceno")
BRACO_LIVRE = {
    "aceno": ([(1.25, -0.2, -0.15), (1.65, -0.35, 0.35)], (1.76, -0.4, 0.62), 1.4, False),
    "aponta": ([(1.2, -0.45, -0.05), (1.55, -1.0, 0.1)], (1.6, -1.25, 0.18), 0.5, False),
    "comemora": ([(1.1, -0.15, 0.35), (1.25, -0.2, 1.05)], (1.27, -0.22, 1.3), 1.0, True),
    "espanto": ([(1.15, -0.5, -0.35), (0.95, -0.85, 0.15)], (0.92, -0.92, 0.42), 1.5, False),
}[GESTO]
pts = [Vector((0.72, 0, OMBRO - 0.1))] + [Vector((x, y, OMBRO + z)) for x, y, z in BRACO_LIVRE[0]]
tubo("braco_aberto", pts, [0.2, 0.18, 0.15], PALETO, 8)
fim = pts[-1]
direcao = (fim - pts[-2]).normalized()
tubo("punho_aberto", [fim - direcao * 0.03, fim + direcao * 0.1], [0.17, 0.17], CAMISA, 6)
c_mao = Vector(BRACO_LIVRE[1])
c_mao.z += OMBRO
mao("mao_aberta", c_mao, BRACO_LIVRE[2], fechada=BRACO_LIVRE[3])
# braço direito segurando o microfone junto à boca
tubo("braco_mic", [Vector((-0.72, 0, OMBRO - 0.1)), Vector((-1.05, -0.45, OMBRO - 0.45)), Vector((-0.78, -0.95, OMBRO - 0.05))], [0.2, 0.18, 0.15], PALETO, 8)
tubo("punho_mic", [Vector((-0.8, -0.93, OMBRO - 0.08)), Vector((-0.75, -0.98, OMBRO + 0.02))], [0.17, 0.17], CAMISA, 6)
mao("mao_mic", (-0.7, -1.02, OMBRO + 0.13), fechada=True)
# microfone de plástico: cabo preto, anel dourado, globo de grade
mic_base = Vector((-0.72, -1.05, OMBRO + 0.0))
mic_topo = Vector((-0.5, -1.08, OMBRO + 0.42))  # na altura da boca, de lado: não cobre o rosto
tubo("mic_cabo", [mic_base, (mic_base + mic_topo) / 2, mic_topo], [0.06, 0.055, 0.05], kit.plastico("#1E1424", "mic_cabo"), 8)
tubo("mic_fio", [mic_base - (mic_topo - mic_base).normalized() * 0.05, mic_base + Vector((-0.15, -0.1, -0.5)), Vector((-0.6, -0.95, 1.25)), Vector((-0.2, -1.0, 1.45))],
     [0.018] * 4, kit.plastico("#1E1424", "mic_fio"), 4)
bpy.ops.mesh.primitive_torus_add(major_radius=0.07, minor_radius=0.02, location=mic_topo)
anel = bpy.context.object
anel.rotation_euler = (mic_topo - mic_base).to_track_quat("Z", "Y").to_euler()
anel.data.materials.append(kit.metal_pintado("#C9A24D", "mic_anel"))
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.13, location=mic_topo + (mic_topo - mic_base).normalized() * 0.12, segments=48, ring_count=32)
glob = bpy.context.object
for f in glob.data.polygons:
    f.use_smooth = True
gm, nt, gb = kit._novo("mic_grade")
gb.inputs["Base Color"].default_value = kit.rgb("#B9B4C8")
gb.inputs["Metallic"].default_value = 1.0
gb.inputs["Roughness"].default_value = 0.35
chk = nt.nodes.new("ShaderNodeTexChecker")
chk.inputs["Scale"].default_value = 90
kit._relevo(nt, gb, chk.outputs["Fac"], 0.4, 0.004)
glob.data.materials.append(gm)

# ---------------------------------------------------------------- luz de palco: um canhão por trás (ele é o "Holofote")
kit.luz_estudio()
bpy.ops.object.light_add(type="SPOT", location=(1.8, 3.5, 6.5))
canhao = bpy.context.object
canhao.data.energy = 2200
canhao.data.spot_size = math.radians(30)
canhao.data.spot_blend = 0.5
canhao.data.color = (1.0, 0.86, 0.6)
canhao.rotation_euler = (Vector((0, 0, 2.6)) - canhao.location).to_track_quat("-Z", "Y").to_euler()
kit.mundo("#2A1F3D", 0.25)
bpy.context.scene.view_settings.exposure = -0.2
kit.camera(local=(1.6, -7.8, 2.6), alvo=(0.15, -0.3, 2.45), lente=50, foco=7.9, abertura=7)
kit.render(saida, LARG, ALT, AMOSTRAS, transparente=SPRITE)
print("ok", saida)
