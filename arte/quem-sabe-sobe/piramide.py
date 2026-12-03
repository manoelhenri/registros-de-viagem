"""Pirâmide da final: primeira composição (cenário sem personagens).

Uso: python3 arte/quem-sabe-sobe/piramide.py <saida.png> [amostras] [largura] [altura]

Dez degraus de madeira pintada subindo para o fundo, com lâmpadas de letreiro na quina, uma
estrela dourada no topo e um céu de papelão pintado com nuvens de feltro. Os personagens não
estão na cena: são sprites que o navegador põe em cima. Gera <saida>-degraus.json com, para cada
degrau, a linha do piso na imagem (onde os pés dos sprites pousam) e a escala aparente.
"""
import json
import math
import os
import random
import sys

import bpy  # noqa: I001
import bmesh
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, os.path.dirname(__file__))
import kit  # noqa: E402
from pecas import bolhas  # noqa: E402

args = [a for a in sys.argv if not a.endswith(".py")]
saida = next((a for a in args if a.endswith(".png")), "/tmp/piramide.png")
numeros = [a for a in args if a.isdigit()]
AMOSTRAS = int(numeros[0]) if numeros else 64
LARG = int(numeros[1]) if len(numeros) > 1 else 1920
ALT = int(numeros[2]) if len(numeros) > 2 else 1080
rnd = random.Random(3)
kit.limpar()

DEGRAUS = 10
ALTURA_D = 0.36
FUNDO_D = 0.78  # piso fundo o bastante para o boneco caber de pé e aparecer
CORES = ["#1FD1C1", "#FF4FA3", "#FFBE0B", "#9D87D7", "#83C98A", "#EF765F"]
LAMPADA = kit.lampada("#FFD98A", 8.0, "lampadas")

# ---------------------------------------------------------------- céu de papelão pintado
m, nt, b = kit._novo("ceu_pintado")
coord = nt.nodes.new("ShaderNodeTexCoord")
grad = nt.nodes.new("ShaderNodeTexGradient")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(coord.outputs["Generated"], sep.inputs["Vector"])
rampa = nt.nodes.new("ShaderNodeValToRGB")
rampa.color_ramp.elements[0].color = kit.rgb("#F2A65A")
rampa.color_ramp.elements[0].position = 0.05
rampa.color_ramp.elements[1].color = kit.rgb("#2B2A6B")
rampa.color_ramp.elements[1].position = 0.75
mid = rampa.color_ramp.elements.new(0.35)
mid.color = kit.rgb("#C2567A")
pincel = kit._ruido(nt, 3, 6, 0.6)
soma = nt.nodes.new("ShaderNodeMath")
soma.operation = "MULTIPLY_ADD"
nt.links.new(pincel.outputs["Fac"], soma.inputs[0])
soma.inputs[1].default_value = 0.08
nt.links.new(sep.outputs["Y"], soma.inputs[2])
nt.links.new(soma.outputs[0], rampa.inputs["Fac"])
nt.links.new(rampa.outputs["Color"], b.inputs["Base Color"])
b.inputs["Roughness"].default_value = 0.9
papelao = kit._ruido(nt, 60, 8)
kit._relevo(nt, b, papelao.outputs["Fac"], 0.15, 0.01)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 12, 6), rotation=(math.radians(90), 0, 0))
ceu = bpy.context.object
ceu.scale = (40, 14, 1)
ceu.data.materials.append(m)
# estrelas de papel penduradas
for i in range(26):
    pts = []
    r1, r2 = rnd.uniform(0.08, 0.16), 0.0
    r2 = r1 * 0.45
    for k in range(10):
        a = math.pi / 2 + k * math.pi / 5
        r = r1 if k % 2 == 0 else r2
        pts.append((math.cos(a) * r, 0, math.sin(a) * r))
    me = bpy.data.meshes.new("estrelinha")
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(p) for p in pts])
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("estrelinha", me)
    bpy.context.collection.objects.link(o)
    o.location = (rnd.uniform(-9, 9), rnd.uniform(9, 11.5), rnd.uniform(5.5, 11))
    o.rotation_euler = (0, rnd.uniform(-0.4, 0.4), 0)
    s = o.modifiers.new("e", "SOLIDIFY")
    s.thickness = 0.015
    o.data.materials.append(kit.papel("#FFE08A", "estrela_papel"))
# nuvens de feltro
NUVEM = kit.feltro("#FFF4DF", "nuvem")
for cx, cy, cz, esc in ((-7.5, 9.5, 5.2, 1.3), (7.8, 9.2, 6.4, 1.1), (-4.0, 10.5, 8.6, 0.9), (4.5, 10.2, 9.4, 1.0)):
    els = [("ELLIPSOID", (cx, cy, cz), 0.9 * esc, (2.2, 0.8, 0.7))]
    for k in range(5):
        els.append(("BALL", (cx + (k - 2) * 0.75 * esc, cy, cz + rnd.uniform(0.2, 0.6) * esc), rnd.uniform(0.55, 0.8) * esc, None))
    bolhas("nuvem", els, NUVEM, 0.08)

# ---------------------------------------------------------------- chão do palco
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
chao = bpy.context.object
chao.scale = (40, 30, 1)
chao.data.materials.append(kit.madeira_pintada("#2B2438", "chao_palco", desgaste=0.02))

# ---------------------------------------------------------------- degraus
degraus = []
for i in range(DEGRAUS):
    larg = 8.2 - 0.62 * i
    z = ALTURA_D * (i + 1)
    y = FUNDO_D * i
    bpy.ops.mesh.primitive_cube_add(location=(0, y + FUNDO_D * 4, z / 2))
    d = bpy.context.object
    d.name = f"degrau_{i + 1}"
    d.scale = (larg / 2, FUNDO_D * 4.5, z / 2)  # bloco maciço: cada degrau vai até o fundo
    bpy.ops.object.transform_apply(scale=True)
    kit.suavizar(d, 1, 0.03)
    cor = CORES[i % len(CORES)]
    d.data.materials.append(kit.madeira_pintada(cor, f"degrau_{i}", desgaste=0.12))
    # lâmpadas na quina da frente, um degrau sim, outro não
    if i % 2 == 0:
        n = int(larg / 0.42)
        for k in range(n + 1):
            x = -larg / 2 + 0.1 + (larg - 0.2) * k / n
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, location=(x, y - FUNDO_D * 0.5 - 0.03, z - 0.06), segments=16, ring_count=10)
            bpy.context.object.data.materials.append(LAMPADA)
    degraus.append({"n": i + 1, "y": y, "z": z, "larg": larg})  # meio do piso do degrau

# topo: pedestal e estrela dourada
topo = degraus[-1]
bpy.ops.mesh.primitive_cylinder_add(radius=0.55, depth=0.35, location=(0, topo["y"] + 0.3, topo["z"] + 0.175), vertices=8)
ped = bpy.context.object
kit.suavizar(ped, 1, 0.03)
ped.data.materials.append(kit.madeira_pintada("#F4EFE6", "pedestal", desgaste=0.06))
pts = []
for k in range(10):
    a = math.pi / 2 + k * math.pi / 5
    r = 0.85 if k % 2 == 0 else 0.38
    pts.append((math.cos(a) * r, 0, math.sin(a) * r))
me = bpy.data.meshes.new("estrela")
bm = bmesh.new()
bm.faces.new([bm.verts.new(p) for p in pts])
bm.to_mesh(me)
bm.free()
estrela = bpy.data.objects.new("estrela", me)
bpy.context.collection.objects.link(estrela)
s = estrela.modifiers.new("e", "SOLIDIFY")
s.thickness = 0.22
s.offset = 0
bv = estrela.modifiers.new("b", "BEVEL")
bv.width = 0.06
bv.segments = 4
estrela.location = (0, topo["y"] + 0.3, topo["z"] + 0.35 + 0.85)
estrela.data.materials.append(kit.metal_pintado("#E0B84A", "estrela_dourada"))
bpy.ops.object.light_add(type="POINT", location=(0, topo["y"] - 0.4, topo["z"] + 1.2))
brilho = bpy.context.object
brilho.data.energy = 120
brilho.data.color = (1.0, 0.85, 0.5)

# ---------------------------------------------------------------- luz e câmera
kit.luz_estudio(0.9)
for x in (-6, 6):
    bpy.ops.object.light_add(type="SPOT", location=(x, -6, 7))
    sp = bpy.context.object
    sp.data.energy = 1500
    sp.data.spot_size = math.radians(40)
    sp.data.spot_blend = 0.5
    sp.data.color = (1.0, 0.85, 0.7)
    sp.rotation_euler = (Vector((0, 3, 2)) - sp.location).to_track_quat("-Z", "Y").to_euler()
kit.mundo("#1E1530", 0.2)
bpy.context.scene.view_settings.exposure = -0.25
# câmera acima da base: o piso de cada degrau precisa aparecer (é onde os bonecos ficam)
cam = kit.camera(local=(0, -10.5, 4.4), alvo=(0, 3.4, 2.75), lente=36, foco=13, abertura=11)
kit.render(saida, LARG, ALT, AMOSTRAS)

# linha de pouso de cada degrau na imagem (para os sprites)
cena = bpy.context.scene
bpy.context.view_layer.update()
saidas = []
for d in degraus:
    e = world_to_camera_view(cena, cam, Vector((-d["larg"] / 2 + 0.3, d["y"], d["z"])))
    dd = world_to_camera_view(cena, cam, Vector((d["larg"] / 2 - 0.3, d["y"], d["z"])))
    um = world_to_camera_view(cena, cam, Vector((0, d["y"], d["z"] + 1.0)))
    meio = world_to_camera_view(cena, cam, Vector((0, d["y"], d["z"])))
    saidas.append({"degrau": d["n"], "x0": round(e.x, 4), "x1": round(dd.x, 4), "y": round(1 - meio.y, 4),
                   "metro_px": round((um.y - meio.y) * ALT, 1)})
with open(saida.replace(".png", "-degraus.json"), "w") as f:
    json.dump({"imagem": os.path.basename(saida), "largura": LARG, "altura": ALT,
               "nota": "x e y em fração da imagem; metro_px = quantos pixels mede 1 unidade de altura nesse degrau",
               "degraus": saidas}, f, indent=1)
print("ok", saida)
