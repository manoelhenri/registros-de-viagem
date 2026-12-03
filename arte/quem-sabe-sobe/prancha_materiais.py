"""Prancha de materiais: oito amostras em duas fileiras sobre uma bancada, com a luz única do jogo.

Uso: python3 arte/quem-sabe-sobe/prancha_materiais.py <saida.png>
Gera <saida.png> (render) e <saida>-rotulada.png (com o nome de cada material embaixo).
"""
import math
import os
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, os.path.dirname(__file__))
import kit  # noqa: E402

saida = sys.argv[-1] if sys.argv[-1].endswith(".png") else "/tmp/prancha_materiais.png"
kit.limpar()

# Chão e parede de estúdio, ameixa escuro para as cores saltarem
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
chao = bpy.context.object
chao.scale = (30, 30, 1)
chao.data.materials.append(kit.papel("#4A3366", "chao_ameixa"))
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 5, 6), rotation=(math.radians(90), 0, 0))
parede = bpy.context.object
parede.scale = (30, 12, 1)
parede.data.materials.append(kit.papel("#3B2952", "parede_ameixa"))

# Bancada de madeira pintada (turquesa gasta)
bpy.ops.mesh.primitive_cube_add(location=(0, 0.1, 0.25))
banca = bpy.context.object
banca.scale = (4.4, 2.1, 0.25)
bpy.ops.object.transform_apply(scale=True)
kit.suavizar(banca, 1, 0.06)
banca.data.materials.append(kit.madeira_pintada("#57C6D5", "bancada_turquesa", desgaste=0.25))

TOPO = 0.5
COLUNAS = (-2.85, -0.95, 0.95, 2.85)
FILAS = (0.95, -0.75)  # fundo, frente
amostras = []  # (objeto de referência, rótulo)


def lugar(i):
    return COLUNAS[i % 4], FILAS[i // 4]


def ativo():
    return bpy.context.object


# 1. Madeira pintada: tabuinha de porta em pé, rosa gasto
x, y = lugar(0)
bpy.ops.mesh.primitive_cube_add(location=(x, y, TOPO + 0.65))
o = ativo()
o.scale = (0.5, 0.09, 0.65)
bpy.ops.object.transform_apply(scale=True)
kit.suavizar(o, 1, 0.03)
o.rotation_euler = (0, 0, math.radians(14))
o.data.materials.append(kit.madeira_pintada("#EF78A4", "porta_rosa", desgaste=0.11))
amostras.append((o, "madeira pintada"))

# 2. Feltro: almofadinha lavanda
x, y = lugar(1)
bpy.ops.mesh.primitive_cube_add(location=(x, y, TOPO + 0.24))
o = ativo()
o.scale = (0.55, 0.5, 0.24)
bpy.ops.object.transform_apply(scale=True)
kit.suavizar(o, 3, 0.14)
kit.imperfeicao(o, 0.05, 0.6)
o.rotation_euler = (0, 0, math.radians(-8))
o.data.materials.append(kit.feltro("#9D87D7", "feltro_lavanda"))
amostras.append((o, "feltro"))

# 3. Papelão: caixinha
x, y = lugar(2)
bpy.ops.mesh.primitive_cube_add(location=(x, y, TOPO + 0.36))
o = ativo()
o.scale = (0.45, 0.36, 0.36)
bpy.ops.object.transform_apply(scale=True)
kit.suavizar(o, 1, 0.012)
o.rotation_euler = (0, 0, math.radians(-18))
o.data.materials.append(kit.papelao())
amostras.append((o, "papelão"))

# 4. Papel colorido: cartão dobrado em tenda, amarelo
x, y = lugar(3)
for lado, ang in ((-1, 62), (1, 118)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x, y + lado * 0.2, TOPO + 0.36), rotation=(math.radians(ang), 0, math.radians(12)))
    o = ativo()
    o.scale = (0.9, 0.8, 1)
    sol = o.modifiers.new("espessura", "SOLIDIFY")
    sol.thickness = 0.012
    o.data.materials.append(kit.papel("#F5C951", "papel_amarelo"))
amostras.append((o, "papel"))

# 5. Massinha com digitais: bolota coral amassada
x, y = lugar(4)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.46, location=(x, y, TOPO + 0.36), segments=64, ring_count=40)
o = ativo()
o.scale = (1.12, 1.0, 0.8)
kit.imperfeicao(o, 0.1, 0.45)
for p in o.data.polygons:
    p.use_smooth = True
o.data.materials.append(kit.massinha("#EF765F", "massinha_coral"))
amostras.append((o, "massinha"))

# 6. Plástico de brinquedo: cubo menta arredondado
x, y = lugar(5)
bpy.ops.mesh.primitive_cube_add(location=(x, y, TOPO + 0.36))
o = ativo()
o.scale = (0.36, 0.36, 0.36)
bpy.ops.object.transform_apply(scale=True)
kit.suavizar(o, 3, 0.11)
o.rotation_euler = (0, 0, math.radians(28))
o.data.materials.append(kit.plastico("#83C98A", "plastico_menta"))
amostras.append((o, "plástico"))

# 7. Metal pintado: latinha dourada
x, y = lugar(6)
bpy.ops.mesh.primitive_cylinder_add(radius=0.32, depth=0.74, location=(x, y, TOPO + 0.37), vertices=64)
o = ativo()
kit.suavizar(o, 1, 0.02)
o.data.materials.append(kit.metal_pintado("#C9A24D", "lata_dourada"))
amostras.append((o, "metal pintado"))

# 8. Lâmpada de letreiro: bocal de metal + bulbo aceso
x, y = lugar(7)
bpy.ops.mesh.primitive_cylinder_add(radius=0.15, depth=0.26, location=(x, y, TOPO + 0.13), vertices=32)
o = ativo()
o.data.materials.append(kit.metal_pintado("#342D48", "bocal"))
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.25, location=(x, y, TOPO + 0.47), segments=32, ring_count=24)
o = ativo()
o.scale = (1, 1, 1.25)
for p in o.data.polygons:
    p.use_smooth = True
o.data.materials.append(kit.lampada())
amostras.append((o, "lâmpada de letreiro"))

kit.luz_estudio()
kit.mundo("#2A1F3D", 0.25)
bpy.context.scene.view_settings.exposure = -0.2
cam = kit.camera(local=(0, -7.4, 7.2), alvo=(0, 0.15, 0.45), lente=40, foco=10.2, abertura=11)
LARG, ALT = 1600, 1000
if not os.environ.get("SO_ROTULOS"):
    kit.render(saida, LARG, ALT, 64)
else:
    bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = LARG, ALT

# Rótulos: posição de cada amostra na imagem, calculada pela câmera
try:
    from PIL import Image, ImageDraw, ImageFont

    cena = bpy.context.scene
    bpy.context.view_layer.update()
    img = Image.open(saida).convert("RGB")
    d = ImageDraw.Draw(img)
    fonte = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
    for obj, rotulo in amostras:
        # centro da caixa envolvente no mundo (a origem do objeto pode ter mudado no chanfro)
        cantos = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        base = sum(cantos, Vector()) / 8
        fundo = base.y > 0
        if fundo:  # fileira de trás: rótulo acima da peça
            base.z = max(c.z for c in cantos) + 0.12
        else:  # fileira da frente: rótulo na bancada, à frente da peça
            base.z = TOPO
            base.y -= 0.7
        co = world_to_camera_view(cena, cam, base)
        px, py = co.x * LARG, (1 - co.y) * ALT - (40 if fundo else 0)
        w = d.textlength(rotulo, font=fonte)
        d.rounded_rectangle((px - w / 2 - 12, py - 4, px + w / 2 + 12, py + 34), 16, fill=(30, 20, 45))
        d.text((px - w / 2, py), rotulo, font=fonte, fill=(255, 244, 223))
    img.save(saida.replace(".png", "-rotulada.png"))
except Exception as erro:  # rótulo é extra: o render já está salvo
    print("rotulos:", erro)
print("ok", saida)
