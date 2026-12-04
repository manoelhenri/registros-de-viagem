"""Corredor das portas: quatro portas de cenário (três temas e a Surpresa), primeira composição.

Uso: python3 arte/quem-sabe-sobe/corredor_portas.py <saida.png> [amostras] [largura] [altura]

Texto nunca vai na imagem: a plaquinha em cima de cada porta sai em branco e o navegador escreve
o nome do tema por cima. A Surpresa é uma cortina de veludo (feltro) no lugar da porta.
Gera também <saida>-placas.json com o retângulo de cada plaquinha na imagem (para o navegador).
"""
import json
import math
import os
import sys

import bpy  # noqa: I001
import bmesh
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, os.path.dirname(__file__))
import kit  # noqa: E402

args = [a for a in sys.argv if not a.endswith(".py")]
saida = next((a for a in args if a.endswith(".png")), "/tmp/corredor.png")
numeros = [a for a in args if a.isdigit()]
AMOSTRAS = int(numeros[0]) if numeros else 64
LARG = int(numeros[1]) if len(numeros) > 1 else 1920
ALT = int(numeros[2]) if len(numeros) > 2 else 1080
kit.limpar()

PAREDE_Y = 0.0


def contorno_arco(larg, alt, n=24):
    """Contorno de porta em arco (base reta, laterais e meio círculo), no plano XZ."""
    r = larg / 2
    pts = [(-r, 0.0)]
    pts.append((-r, alt - r))
    for i in range(1, n):
        a = math.pi - math.pi * i / n
        pts.append((math.cos(a) * r, alt - r + math.sin(a) * r))
    pts.append((r, alt - r))
    pts.append((r, 0.0))
    return pts


def placa_plana(nome, pts, y, esp, material, sub=2, chanfro=0.0):
    me = bpy.data.meshes.new(nome)
    bm = bmesh.new()
    bm.faces.new([bm.verts.new((x, y, z)) for x, z in pts])
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(ob)
    s = ob.modifiers.new("e", "SOLIDIFY")
    s.thickness = esp
    if chanfro:
        b = ob.modifiers.new("b", "BEVEL")
        b.width = chanfro
        b.segments = 3
        b.limit_method = "ANGLE"
    ob.data.materials.append(material)
    return ob


def moldura(nome, x0, larg, alt, y, grossura, prof, material):
    """Batente em arco: anel entre o contorno de fora e o de dentro."""
    fora = contorno_arco(larg + 2 * grossura, alt + grossura)
    dentro = contorno_arco(larg, alt)
    me = bpy.data.meshes.new(nome)
    bm = bmesh.new()
    vf = [bm.verts.new((x0 + x, y, z)) for x, z in fora]
    vd = [bm.verts.new((x0 + x, y, z)) for x, z in dentro]
    for i in range(len(vf) - 1):
        bm.faces.new([vf[i], vf[i + 1], vd[i + 1], vd[i]])
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(ob)
    s = ob.modifiers.new("e", "SOLIDIFY")
    s.thickness = prof
    b = ob.modifiers.new("b", "BEVEL")
    b.width = 0.025
    b.segments = 3
    b.limit_method = "ANGLE"
    ob.data.materials.append(material)
    return ob, fora


def caixa(nome, centro, escala, material, chanfro=0.02):
    bpy.ops.mesh.primitive_cube_add(location=centro)
    o = bpy.context.object
    o.name = nome
    o.scale = escala
    bpy.ops.object.transform_apply(scale=True)
    kit.suavizar(o, 1, chanfro)
    o.data.materials.append(material)
    return o


def cortina(nome, x0, larg, alt, y, material, dobras=7, profundidade=0.08, puxada=0.0, arco=None):
    """Cortina de feltro com dobras: plano subdividido e ondulado; a barra sobe um pouco no meio."""
    nx, nz = 120, 60
    me = bpy.data.meshes.new(nome)
    bm = bmesh.new()
    grade = []
    for j in range(nz + 1):
        z = alt * j / nz
        linha = []
        for i in range(nx + 1):
            t = i / nx
            x = x0 + (t - 0.5) * larg
            amp = profundidade * (0.6 + 0.4 * (1 - z / alt))
            yy = y - amp * math.sin(t * dobras * 2 * math.pi) - 0.02 * math.sin(t * 31 + z * 3)
            # amarrada: puxa o pano para o lado na metade de baixo
            xx = x + puxada * (1 - z / alt) ** 2 * math.sin(math.pi * t) * (1 if t > 0.5 else -1) * 0.0
            zz = min(z, arco(xx - x0)) if arco else z  # cortina cortada no formato do arco da porta
            linha.append(bm.verts.new((xx, yy, zz)))
        grade.append(linha)
    for j in range(nz):
        for i in range(nx):
            bm.faces.new([grade[j][i], grade[j][i + 1], grade[j + 1][i + 1], grade[j + 1][i]])
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(ob)
    for f in me.polygons:
        f.use_smooth = True
    s = ob.modifiers.new("e", "SOLIDIFY")
    s.thickness = 0.02
    ob.data.materials.append(material)
    return ob


# ---------------------------------------------------------------- materiais
PAREDE = kit.madeira_pintada("#B9A0EE", "parede_tabuas", desgaste=0.04)
BATENTE = kit.madeira_pintada("#F4EFE6", "batente_creme", desgaste=0.05)
DOURADO = kit.metal_pintado("#C9A24D", "dourado")
VELUDO = kit.feltro("#B3123E", "veludo")
VELUDO_FUNDO = kit.feltro("#6E0B2A", "veludo_fundo")
PLACA = kit.madeira_pintada("#FFF4DF", "placa_creme", desgaste=0.03)
LAMPADA = kit.lampada("#FFD98A", 9.0, "lampadas")

# chão: tabuado pintado em xadrez creme e berinjela, gasto
m, nt, b = kit._novo("chao_xadrez")
chk = nt.nodes.new("ShaderNodeTexChecker")
chk.inputs["Scale"].default_value = 9
chk.inputs["Color1"].default_value = kit.rgb("#F4EFE6")
chk.inputs["Color2"].default_value = kit.rgb("#F7B8CE")
nt.links.new(chk.outputs["Color"], b.inputs["Base Color"])
b.inputs["Roughness"].default_value = 0.42
risco = kit._ruido(nt, 40, 10, 0.7)
kit._relevo(nt, b, risco.outputs["Fac"], 0.12, 0.01)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -4, 0))
chao = bpy.context.object
chao.scale = (24, 12, 1)
chao.data.materials.append(m)

# parede de fundo
caixa("parede", (0, PAREDE_Y + 0.2, 3.5), (12, 0.2, 3.5), PAREDE, 0.01)
# rodapé e sanca douradas
caixa("rodape", (0, PAREDE_Y - 0.02, 0.12), (12, 0.08, 0.12), DOURADO)

# ---------------------------------------------------------------- portas
CORES = ["#1FD1C1", "#FF4FA3", "#FFBE0B"]
XS = [-3.45, -1.15, 1.15, 3.45]
LARG_P, ALT_P = 1.55, 3.0
placas = []
for k, x0 in enumerate(XS):
    batente, fora = moldura(f"batente_{k}", x0, LARG_P, ALT_P, PAREDE_Y - 0.02, 0.2, 0.18, BATENTE)
    # fileira de lâmpadas de letreiro acompanhando o arco de fora
    passo = 0
    for i in range(1, len(fora) - 1):
        a, b2 = Vector((fora[i - 1][0], fora[i - 1][1])), Vector((fora[i][0], fora[i][1]))
        passo += (b2 - a).length
        if fora[i][1] > 0.25 and passo >= 0.28:
            passo = 0
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.055, location=(x0 + fora[i][0] * 1.0, PAREDE_Y - 0.22, fora[i][1]), segments=16, ring_count=10)
            bpy.context.object.data.materials.append(LAMPADA)
    if k < 3:
        # folha da porta em madeira pintada, com almofadas em relevo e maçaneta dourada
        folha = placa_plana(f"folha_{k}", [(x0 + x, z) for x, z in contorno_arco(LARG_P, ALT_P)], PAREDE_Y - 0.05, 0.08,
                            kit.madeira_pintada(CORES[k], f"porta_{k}", desgaste=0.06), chanfro=0.015)
        for zc in (0.85, 2.05):
            caixa(f"almofada_{k}_{zc}", (x0, PAREDE_Y - 0.15, zc), (LARG_P * 0.36, 0.025, 0.42 if zc < 1 else 0.48),
                  kit.madeira_pintada(CORES[k], f"almofada_{k}_{zc}", desgaste=0.05), 0.03)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=(x0 + LARG_P * 0.36, PAREDE_Y - 0.2, 1.35), segments=24, ring_count=16)
        bpy.context.object.data.materials.append(DOURADO)
    else:
        # Surpresa: cortina de veludo com fundo escuro
        placa_plana("fundo_surpresa", [(x0 + x, z) for x, z in contorno_arco(LARG_P + 0.04, ALT_P + 0.02)], PAREDE_Y - 0.01, 0.02, VELUDO_FUNDO)
        r = LARG_P / 2
        cortina("cortina_surpresa", x0, LARG_P * 1.02, ALT_P, PAREDE_Y - 0.06, VELUDO, dobras=6, profundidade=0.06,
                arco=lambda dx: ALT_P - r + math.sqrt(max(0.0, r * r - dx * dx)) - 0.02)
    # plaquinha em branco (o navegador escreve o tema)
    pl = caixa(f"placa_{k}", (x0, PAREDE_Y - 0.12, ALT_P + 0.62), (0.78, 0.04, 0.2), PLACA, 0.05)
    placas.append(pl)

# cortinas de palco nas laterais e bambinela em cima
for lado in (-1, 1):
    cortina(f"cortina_lado_{lado}", lado * 5.7, 2.4, 6.5, -1.6, VELUDO, dobras=8, profundidade=0.14)
cortina("bambinela", 0, 14, 1.0, -1.7, VELUDO, dobras=22, profundidade=0.1).location.z = 5.0

# ---------------------------------------------------------------- luz: estúdio + um canhão em cada porta
kit.luz_estudio(1.0)
for x0 in XS:
    bpy.ops.object.light_add(type="SPOT", location=(x0, -5.5, 6.0))
    sp = bpy.context.object
    sp.data.energy = 900
    sp.data.spot_size = math.radians(24)
    sp.data.spot_blend = 0.35
    sp.data.color = (1.0, 0.9, 0.75)
    sp.rotation_euler = (Vector((x0, PAREDE_Y, 1.6)) - sp.location).to_track_quat("-Z", "Y").to_euler()
# claro e pastel, como no benchmark (4/12/2026): nada do roxo escuro da primeira versão
kit.mundo("#F6EEFF", 0.45)
bpy.context.scene.view_settings.exposure = -0.3
cam = kit.camera(local=(0, -10.5, 2.3), alvo=(0, 0, 2.45), lente=30, foco=10.5, abertura=11)
kit.render(saida, LARG, ALT, AMOSTRAS)

# retângulo das plaquinhas na imagem, para o navegador escrever o tema
cena = bpy.context.scene
bpy.context.view_layer.update()
rets = []
for pl in placas:
    cantos = [world_to_camera_view(cena, cam, pl.matrix_world @ Vector(c)) for c in pl.bound_box]
    xs = [c.x for c in cantos]
    ys = [1 - c.y for c in cantos]
    rets.append({"x": round(min(xs), 4), "y": round(min(ys), 4), "w": round(max(xs) - min(xs), 4), "h": round(max(ys) - min(ys), 4)})
with open(saida.replace(".png", "-placas.json"), "w") as f:
    json.dump({"imagem": os.path.basename(saida), "unidade": "fração da imagem", "placas": rets}, f, indent=1)
print("ok", saida)
