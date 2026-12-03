"""Pastelzinho: três propostas de estilo para aprovação (complemento 1 do planejamento).

Uso: python3 arte/quem-sabe-sobe/pastelzinho.py <A|B|C> <saida.png> [amostras] [largura] [altura]

O corpo é modelado por malha, não montado com primitivas: uma meia-lua com a dobra embaixo,
estufada no meio (perfil elíptico), com aba fina na borda de cima, ondulação das dobras e as
marcas do garfo. As três propostas usam a mesma luz, a mesma câmera e o mesmo fundo, para a
comparação ser justa.
  A "Feira":                  massa frita de verdade, olhos de botão, boca de feltro, bracinhos de massinha.
  B "Programa de auditório":  feltro costurado, pernas de arame, luvas, sobrancelhas grandes.
  C "Brinquedo de lata":      madeira pintada, rosto numa placa pintada, braços de mola, base torneada.
"""
import math
import os
import random
import sys

import bpy  # noqa: I001  (bpy antes do bmesh: o bmesh só existe depois dele)
import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(__file__))
import kit  # noqa: E402

args = [a for a in sys.argv if not a.endswith(".py")]
VARIANTE = next((a for a in args if a in ("A", "B", "C")), "A")
saida = next((a for a in args if a.endswith(".png")), f"/tmp/pastel_{VARIANTE}.png")
numeros = [a for a in args if a.isdigit()]
AMOSTRAS = int(numeros[0]) if numeros else 64
LARG = int(numeros[1]) if len(numeros) > 1 else 1000
ALT = int(numeros[2]) if len(numeros) > 2 else 1250

rnd = random.Random(7)
kit.limpar()


def suave(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- corpo
class Pastel:
    """Meia-lua em pé: largura 2a, altura b acima do centro, c abaixo (a dobra)."""

    def __init__(self, a, b, c, espessura, aba=0.13, ondas=11, garfo=46, assimetria=0.03):
        self.a, self.b, self.c, self.t = a, b, c, espessura
        self.aba, self.ondas, self.garfo, self.assim = aba, ondas, garfo, assimetria
        self.fase = [rnd.uniform(0, 6.28) for _ in range(4)]

    def crimpa(self, th):
        """1 na borda de cima (onde há aba e garfo), 0 na dobra de baixo."""
        return suave(0.08, 0.32, math.sin(th)) if 0 < th < math.pi else 0.0

    def ponto(self, u, th, lado):
        fc = self.crimpa(th)
        borda = suave(0.82, 1.0, u)
        # ondulação da borda de cima (a massa fechada com os dedos) e leve assimetria
        r = u * (1 + fc * borda * 0.035 * math.cos(self.ondas * th + self.fase[0]))
        r *= 1 + self.assim * math.sin(2 * th + self.fase[1]) * u
        x = self.a * r * math.cos(th)
        z = (self.b if math.sin(th) >= 0 else self.c) * r * math.sin(th)
        # espessura: estufado (elipse) até a aba; a aba afina até zero na borda
        inicio_aba = 1 - self.aba * fc
        ue = u / inicio_aba
        estufado = self.t * math.sqrt(max(0.0, 1 - ue * ue)) if ue < 1 else 0.0
        aba = fc * self.t * 0.14 * math.sqrt(max(0.0, min(1.0, (1 - u) / (self.aba * fc + 1e-6))))
        if u > inicio_aba:
            # marcas do garfo: sulcos radiais na aba
            sulco = max(0.0, math.cos(self.garfo * th)) ** 10
            aba *= 1 - 0.55 * sulco
        y = max(estufado, aba)
        # o pastel cede um pouco embaixo e pende para um lado (feito à mão)
        y *= 1 + 0.06 * math.sin(th * 3 + self.fase[2]) * u
        return Vector((x, -lado * y, z))  # lado 1 = frente, voltada para -y (câmera)

    def malha(self, nome, M=160, K=34):
        bm = bmesh.new()
        u_attr = bm.verts.layers.float.new("borda")  # antes dos vértices: criar camada depois invalida as referências
        grade = {}
        for lado in (1, -1):
            centro = bm.verts.new(self.ponto(0.0, 0, lado))
            grade[(lado, 0)] = [centro] * M
            for j in range(1, K + 1):
                u = j / K
                anel = []
                for i in range(M):
                    th = 2 * math.pi * i / M
                    if j == K and lado == -1:
                        anel.append(grade[(1, K)][i])  # as duas faces se encontram na borda
                    else:
                        anel.append(bm.verts.new(self.ponto(u, th, lado)))
                grade[(lado, j)] = anel
        for lado in (1, -1):
            for j in range(K + 1):
                for v in grade[(lado, j)]:
                    if v.is_valid:
                        v[u_attr] = j / K
        for lado in (1, -1):
            for j in range(K):
                a0, a1 = grade[(lado, j)], grade[(lado, j + 1)]
                for i in range(M):
                    i2 = (i + 1) % M
                    if j == 0:
                        vs = [a0[i], a1[i], a1[i2]]
                    else:
                        vs = [a0[i], a1[i], a1[i2], a0[i2]]
                    if lado == -1:
                        vs.reverse()
                    try:
                        bm.faces.new(vs)
                    except ValueError:
                        pass
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(nome)
        bm.to_mesh(me)
        bm.free()
        # copia o atributo para um atributo de ponto que o shader lê
        me.attributes.new("borda_u", "FLOAT", "POINT")
        for v, dado in zip(me.vertices, me.attributes["borda"].data):
            me.attributes["borda_u"].data[v.index].value = dado.value
        obj = bpy.data.objects.new(nome, me)
        bpy.context.collection.objects.link(obj)
        for p in me.polygons:
            p.use_smooth = True
        sub = obj.modifiers.new("subdiv", "SUBSURF")
        sub.levels = 1
        sub.render_levels = 2
        return obj

    def frente(self, x, z):
        """Ponto da superfície da frente sobre (x, z) — para pôr olhos e boca."""
        th = math.atan2(z / (self.b if z >= 0 else self.c), x / self.a)
        if th < 0:
            th += 2 * math.pi
        lo, hi = 0.0, 1.0
        alvo = math.hypot(x, z)
        for _ in range(40):
            mid = (lo + hi) / 2
            p = self.ponto(mid, th, 1)
            if math.hypot(p.x, p.z) < alvo:
                lo = mid
            else:
                hi = mid
        p = self.ponto(lo, th, 1)
        # normal aproximada por diferenças
        e = 0.01
        px = self.frente_y(x + e, z) if abs(x) < self.a * 0.9 else p.y
        pz = self.frente_y(x, z + e) if z < self.b * 0.9 else p.y
        n = Vector(((px - p.y) / e, -1.0, (pz - p.y) / e)).normalized()
        return p, n

    def frente_y(self, x, z):
        th = math.atan2(z / (self.b if z >= 0 else self.c), x / self.a)
        if th < 0:
            th += 2 * math.pi
        lo, hi = 0.0, 1.0
        alvo = math.hypot(x, z)
        for _ in range(30):
            mid = (lo + hi) / 2
            p = self.ponto(mid, th, 1)
            if math.hypot(p.x, p.z) < alvo:
                lo = mid
            else:
                hi = mid
        return self.ponto(lo, th, 1).y


def massa_frita(nome, cor_meio="#F0B43C", cor_borda="#B8651C"):
    """Massa de pastel frita: dourada, mais escura na aba, bolhas e brilho de óleo."""
    m, nt, b = kit._novo(nome)
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "borda_u"
    rampa = nt.nodes.new("ShaderNodeValToRGB")
    rampa.color_ramp.elements[0].position = 0.55
    rampa.color_ramp.elements[0].color = kit.rgb(cor_meio)
    rampa.color_ramp.elements[1].position = 0.97
    rampa.color_ramp.elements[1].color = kit.rgb(cor_borda)
    # manchas de fritura
    manchas = kit._ruido(nt, 6, 6, 0.6)
    soma = nt.nodes.new("ShaderNodeMath")
    soma.operation = "MULTIPLY_ADD"
    nt.links.new(manchas.outputs["Fac"], soma.inputs[0])
    soma.inputs[1].default_value = 0.25
    nt.links.new(attr.outputs["Fac"], soma.inputs[2])
    nt.links.new(soma.outputs[0], rampa.inputs["Fac"])
    nt.links.new(rampa.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.38
    b.inputs["Coat Weight"].default_value = 0.25
    b.inputs["Coat Roughness"].default_value = 0.2
    b.inputs["Subsurface Weight"].default_value = 0.08
    # bolhas: Voronoi invertido vira bolinha estufada
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 26
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "POWER"
    inv.inputs[1].default_value = 0.6
    nt.links.new(vor.outputs["Distance"], inv.inputs[0])
    fino = kit._ruido(nt, 90, 4)
    mix = nt.nodes.new("ShaderNodeMath")
    mix.operation = "MULTIPLY_ADD"
    nt.links.new(fino.outputs["Fac"], mix.inputs[0])
    mix.inputs[1].default_value = 0.3
    nt.links.new(inv.outputs[0], mix.inputs[2])
    kit._relevo(nt, b, mix.outputs[0], -0.35, 0.02)
    return m


# ---------------------------------------------------------------- peças
def tubo(nome, pontos, raios, material, resolucao=6):
    """Tubo orgânico por curva (braço, perna, sobrancelha), com raio variando."""
    cu = bpy.data.curves.new(nome, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 1.0
    cu.bevel_resolution = resolucao
    cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pontos) - 1)
    for bp, p, r in zip(sp.bezier_points, pontos, raios):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
        bp.radius = r
    obj = bpy.data.objects.new(nome, cu)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    return obj


def bolhas(nome, elementos, material, resolucao=0.03):
    """Forma orgânica por metaballs: chapéu fofo, mão, sapato."""
    mb = bpy.data.metaballs.new(nome)
    mb.resolution = resolucao
    mb.render_resolution = resolucao * 0.6
    for tipo, co, raio, escala in elementos:
        el = mb.elements.new()
        el.type = tipo
        el.co = co
        el.radius = raio
        if tipo in ("ELLIPSOID", "CAPSULE"):
            el.size_x, el.size_y, el.size_z = escala
        if tipo == "CAPSULE":  # a cápsula nasce deitada no eixo X: dedo em pé
            el.rotation = (0.7071, 0.0, 0.7071, 0.0)
    obj = bpy.data.objects.new(nome, mb)
    bpy.context.collection.objects.link(obj)
    mb.materials.append(material)
    return obj


def no_rosto(obj, pastel, x, z, afundar=0.0):
    p, n = pastel.frente(x, z)
    obj.location = p - n * afundar
    obj.rotation_euler = n.to_track_quat("Z", "Y").to_euler()
    return obj


def disco(nome, raio, espessura, material, vertices=48):
    bpy.ops.mesh.primitive_cylinder_add(radius=raio, depth=espessura, vertices=vertices)
    o = bpy.context.object
    o.name = nome
    o.data.materials.append(material)
    kit.suavizar(o, 1, espessura * 0.35)
    return o


def olho_botao(nome, pastel, x, z, raio, cor="#2B1B2E"):
    """Botão costurado: disco com borda, quatro furos e linha em X."""
    mat = kit.plastico(cor, "botao")
    o = disco(nome, raio, raio * 0.35, mat)
    o.scale = (1, 1, 1)
    furos = []
    for dx, dz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        f = disco(nome + "_furo", raio * 0.14, raio * 0.6, kit.plastico("#120a14", "furo"))
        f.location = (dx * raio * 0.28, dz * raio * 0.28, raio * 0.12)
        f.parent = o
        furos.append(f)
    linha = kit.feltro("#F3E6D0", "linha")
    for a, b in (((-1, -1), (1, 1)), ((1, -1), (-1, 1))):
        t = tubo(nome + "_linha", [Vector((a[0] * raio * 0.28, a[1] * raio * 0.28, raio * 0.2)),
                                   Vector((0, 0, raio * 0.28)),
                                   Vector((b[0] * raio * 0.28, b[1] * raio * 0.28, raio * 0.2))],
                 [0.022, 0.026, 0.022], linha)
        t.parent = o
    no_rosto(o, pastel, x, z, -raio * 0.12)
    return o


def olho_pintado(nome, pastel, x, z, rx, rz, olhar=(0.25, -0.1)):
    """Olho de boneco de TV: oval branco brilhante com pupila grande, levemente saltado."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=48, ring_count=32)
    o = bpy.context.object
    o.name = nome
    o.scale = (rx, rz, rx * 0.45)
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.materials.append(kit.plastico("#FFFDF6", "olho_branco"))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=32, ring_count=24)
    pu = bpy.context.object
    pu.scale = (0.52, 0.52, 0.45)  # em unidades do olho (o filho herda a escala do pai)
    for p in pu.data.polygons:
        p.use_smooth = True
    pu.data.materials.append(kit.plastico("#1E1424", "pupila"))
    pu.parent = o
    pu.location = (olhar[0], olhar[1], 0.8)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=16, ring_count=12)
    br = bpy.context.object
    br.scale = (0.13, 0.13 * rx / rz, 0.13)
    br.data.materials.append(kit.lampada("#FFFFFF", 2.0, "brilho_olho"))
    br.parent = o
    br.location = (olhar[0] + 0.2, olhar[1] + 0.22, 1.0)
    no_rosto(o, pastel, x, z, rx * 0.12)
    return o


def boca_arco(nome, pastel, centro_z, largura, altura, material, raio=0.045, n=9):
    """Sorriso como tubo que segue a superfície da frente."""
    pts, rs = [], []
    for i in range(n):
        t = i / (n - 1)
        x = (t - 0.5) * largura
        z = centro_z - altura * math.sin(math.pi * t)
        p, nrm = pastel.frente(x, z)
        pts.append(p + nrm * 0.005)
        rs.append(raio * (0.55 + 0.45 * math.sin(math.pi * t)))
    return tubo(nome, pts, rs, material)


def chapeu_toque(nome, base, raio, material_faixa, material_topo, alto=1.0):
    """Chapéu de cozinheiro: faixa franzida + topo fofo de metaballs."""
    bpy.ops.mesh.primitive_cylinder_add(radius=raio, depth=raio * 0.5, vertices=64, location=base)
    faixa = bpy.context.object
    faixa.name = nome + "_faixa"
    me = faixa.data
    for v in me.vertices:  # franzido
        ang = math.atan2(v.co.y, v.co.x)
        k = 1 + 0.03 * math.cos(ang * 18)
        v.co.x *= k
        v.co.y *= k
    kit.suavizar(faixa, 2, 0.02)
    faixa.data.materials.append(material_faixa)
    els = []
    topo = base[2] + raio * 0.2
    for i in range(6):
        a = i / 6 * 2 * math.pi
        els.append(("BALL", (base[0] + math.cos(a) * raio * 0.55, base[1] + math.sin(a) * raio * 0.55, topo + raio * 0.55 * alto), raio * 0.7, None))
    els.append(("BALL", (base[0], base[1], topo + raio * 0.85 * alto), raio * 0.8, None))
    els.append(("ELLIPSOID", (base[0], base[1], topo + raio * 0.1), raio * 1.0, (1.0, 1.0, 0.5)))
    fofo = bolhas(nome + "_topo", els, material_topo, 0.025)
    return faixa, fofo


# ---------------------------------------------------------------- cenário (igual para as três)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
chao = bpy.context.object
chao.scale = (40, 40, 1)
chao.data.materials.append(kit.papel("#4A3366", "chao"))
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 6, 6), rotation=(math.radians(90), 0, 0))
parede = bpy.context.object
parede.scale = (40, 14, 1)
parede.data.materials.append(kit.papel("#3B2952", "parede"))
# tablado redondo de madeira pintada (o "X" de marcação de palco)
bpy.ops.mesh.primitive_cylinder_add(radius=1.9, depth=0.16, vertices=96, location=(0, 0, 0.08))
tablado = bpy.context.object
kit.suavizar(tablado, 1, 0.03)
tablado.data.materials.append(kit.madeira_pintada("#57C6D5", "tablado", desgaste=0.12))

PISO = 0.16


# ---------------------------------------------------------------- variantes
def variante_a():
    """Feira: atarracado, massa frita, botões, boca de feltro, membros de massinha."""
    p = Pastel(a=1.0, b=1.12, c=0.3, espessura=0.42, aba=0.14, ondas=10, garfo=44)
    corpo = p.malha("pastel_A")
    corpo.data.materials.append(massa_frita("massa_A"))
    sobe = PISO + 0.62
    corpo.location.z = sobe
    corpo.rotation_euler.x = math.radians(-4)  # inclinado para trás, peito estufado
    pele = kit.massinha("#E9A436", "massinha_pastel")
    preto = kit.massinha("#2B1B2E", "massinha_escura", digitais=False)
    # olhos de botão (um um pouco maior: costurado à mão)
    for nome, x, z, r in (("olho_e", -0.33, 0.42, 0.15), ("olho_d", 0.31, 0.45, 0.135)):
        o = olho_botao(nome, p, x, z, r)
        o.location.z += sobe
    # boca de feltro vermelho com dentinho
    boca = boca_arco("boca_A", p, 0.16, 0.5, 0.16, kit.feltro("#8E1F2C", "boca_feltro"), 0.06)
    boca.location.z += sobe
    # bochechas de massinha rosa
    for x in (-0.55, 0.55):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11, segments=32, ring_count=16)
        bo = bpy.context.object
        bo.scale = (1, 1, 0.35)
        for f in bo.data.polygons:
            f.use_smooth = True
        bo.data.materials.append(kit.massinha("#F28C8C", "bochecha"))
        no_rosto(bo, p, x, 0.2, 0.02)
        bo.location.z += sobe
    # braços de massinha: um acenando, outro na cintura
    tubo("braco_e", [Vector((-0.86, 0.0, sobe + 0.38)), Vector((-1.2, -0.05, sobe + 0.5)), Vector((-1.32, -0.1, sobe + 0.85))],
         [0.11, 0.1, 0.09], pele)
    bolhas("mao_e", [("BALL", (-1.33, -0.12, sobe + 0.98), 0.15, None), ("BALL", (-1.2, -0.16, sobe + 0.92), 0.08, None)], pele)
    tubo("braco_d", [Vector((0.88, 0.0, sobe + 0.3)), Vector((1.2, -0.08, sobe + 0.18)), Vector((1.05, -0.25, sobe + 0.0))],
         [0.11, 0.1, 0.09], pele)
    bolhas("mao_d", [("BALL", (0.98, -0.28, sobe - 0.05), 0.14, None)], pele)
    # pernas curtas e sapatos de massinha vermelha
    sapato = kit.massinha("#C0392B", "sapato")
    for lado in (-1, 1):
        tubo(f"perna_{lado}", [Vector((lado * 0.35, 0.02, sobe - 0.22)), Vector((lado * 0.4, 0.0, PISO + 0.2)), Vector((lado * 0.42, -0.02, PISO + 0.1))], [0.12, 0.11, 0.1], pele)
        bolhas(f"sapato_{lado}", [("ELLIPSOID", (lado * 0.44, -0.12, PISO + 0.08), 0.2, (0.8, 1.3, 0.5))], sapato)
    chapeu_toque("chapeu_A", (0.06, 0.0, sobe + 1.06), 0.34, kit.feltro("#F4EFE6", "faixa"), kit.feltro("#FBF8F2", "chapeu"))
    return sobe + 2.0


def variante_b():
    """Auditório: mais alto, feltro costurado, pernas de arame, luvas, sobrancelhas grandes."""
    p = Pastel(a=0.88, b=1.42, c=0.26, espessura=0.36, aba=0.12, ondas=13, garfo=0)
    corpo = p.malha("pastel_B")
    fel = kit.feltro("#F2B53A", "feltro_pastel")
    corpo.data.materials.append(fel)
    sobe = PISO + 1.05
    corpo.location.z = sobe
    # costura aparente na aba (pontos de linha marrom)
    linha = kit.feltro("#7A4A12", "linha_costura")
    n = 34
    for i in range(n):
        th = math.radians(12) + (math.pi - math.radians(24)) * i / (n - 1)
        q = p.ponto(0.9, th, 1)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.016, depth=0.07, vertices=10)
        s = bpy.context.object
        s.location = (q.x, q.y - 0.012, q.z + sobe)
        s.rotation_euler = (0, math.pi / 2 - th + math.radians(90), 0)
        s.data.materials.append(linha)
    for nome, x, z in (("olho_e", -0.27, 0.62), ("olho_d", 0.27, 0.62)):
        o = olho_pintado(nome, p, x, z, 0.17, 0.22, olhar=(0.22, -0.12))
        o.location.z += sobe
    # sobrancelhas de feltro marrom, uma arqueada (cara de "eu sei a resposta")
    marrom = kit.feltro("#5A3416", "sobrancelha")
    for lado, alt in ((-1, 0.0), (1, 0.08)):
        pts = []
        for t in (0.0, 0.5, 1.0):
            x = lado * (0.12 + 0.3 * t)
            z = 0.9 + alt + 0.08 * math.sin(math.pi * t) - 0.04 * t
            q, nn = p.frente(x, z)
            pts.append(q + nn * 0.03 + Vector((0, 0, sobe)))
        sb = tubo(f"sobrancelha_{lado}", pts, [0.035, 0.05, 0.03], marrom)
    # boca aberta de feltro: tubo grosso escuro + língua
    boca = boca_arco("boca_B", p, 0.3, 0.42, 0.2, kit.feltro("#5B1020", "boca_b"), 0.075)
    boca.location.z += sobe
    # pernas de arame e luvas brancas grandes
    arame = kit.metal_pintado("#2B2438", "arame")
    luva = kit.feltro("#FFFFFF", "luva")
    for lado in (-1, 1):
        tubo(f"perna_{lado}", [Vector((lado * 0.25, 0, sobe - 0.2)), Vector((lado * 0.3, 0.02, PISO + 0.45)), Vector((lado * 0.33, 0, PISO + 0.08))], [0.03, 0.03, 0.03], arame)
        bolhas(f"bota_{lado}", [("ELLIPSOID", (lado * 0.36, -0.1, PISO + 0.08), 0.17, (0.9, 1.5, 0.55))], kit.plastico("#C0392B", "bota"))
    # braço esquerdo apontando para cima (pose de apresentação), direito no peito
    tubo("braco_e", [Vector((-0.74, 0.0, sobe + 0.5)), Vector((-1.1, -0.05, sobe + 0.75)), Vector((-1.2, -0.1, sobe + 1.1))], [0.03, 0.03, 0.03], arame)
    tubo("braco_d", [Vector((0.74, 0.0, sobe + 0.45)), Vector((1.05, -0.12, sobe + 0.25)), Vector((0.72, -0.45, sobe + 0.3))], [0.03, 0.03, 0.03], arame)
    for nome, c, dedos in (("mao_e", Vector((-1.21, -0.12, sobe + 1.25)), "aponta"), ("mao_d", Vector((0.62, -0.5, sobe + 0.34)), "aberta")):
        els = [("ELLIPSOID", tuple(c), 0.22, (1.0, 0.7, 1.0))]
        if dedos == "aponta":
            els.append(("CAPSULE", (c.x + 0.02, c.y, c.z + 0.2), 0.055, (0.12, 0.1, 0.1)))
        else:
            for k in range(4):
                els.append(("CAPSULE", (c.x - 0.12 + k * 0.08, c.y - 0.02, c.z + 0.14), 0.045, (0.08, 0.1, 0.1)))
        els.append(("BALL", (c.x + 0.13, c.y - 0.03, c.z + 0.03), 0.06, None))
        bolhas(nome, els, luva, 0.02)
    chapeu_toque("chapeu_B", (0.04, 0.0, sobe + 1.36), 0.3, kit.feltro("#F4EFE6", "faixa"), kit.feltro("#FBF8F2", "chapeu"), alto=1.5)
    return sobe + 2.4


def rosto_pintado(caminho, tam=1024):
    """Rosto pintado à mão para a placa da proposta C (a placa troca por expressão)."""
    from PIL import Image, ImageDraw, ImageFilter
    img = Image.new("RGB", (tam, tam), (247, 236, 214))
    d = ImageDraw.Draw(img)
    s = tam / 100

    def el(x, y, rx, ry, cor):
        d.ellipse(((x - rx) * s, (y - ry) * s, (x + rx) * s, (y + ry) * s), fill=cor)

    for cx in (32, 68):
        el(cx, 40, 11, 14, (35, 25, 40))
        el(cx + 3, 36, 3.5, 4, (247, 236, 214))
    el(22, 62, 8, 4.5, (236, 140, 140))
    el(78, 62, 8, 4.5, (236, 140, 140))
    d.chord((30 * s, 48 * s, 70 * s, 80 * s), 0, 180, fill=(120, 30, 45))
    d.chord((40 * s, 66 * s, 60 * s, 80 * s), 200, 340, fill=(240, 120, 140))
    d.rectangle((33 * s, 63 * s, 67 * s, 66 * s), fill=(247, 236, 214))
    img = img.filter(ImageFilter.GaussianBlur(1.2))  # tinta, não vetor
    img.save(caminho)


def variante_c():
    """Brinquedo de lata: corpo de madeira pintada, placa de expressão, braços de mola, base torneada."""
    p = Pastel(a=1.02, b=1.0, c=0.3, espessura=0.24, aba=0.16, ondas=9, garfo=38, assimetria=0.015)
    corpo = p.malha("pastel_C")
    corpo.data.materials.append(kit.madeira_pintada("#F0B43C", "madeira_pastel", desgaste=0.08))
    sobe = PISO + 1.1
    corpo.location.z = sobe
    # base torneada (perfil girado) em madeira pintada vermelha
    perfil = [(0.0, 0.0), (0.62, 0.0), (0.64, 0.06), (0.56, 0.1), (0.5, 0.16), (0.3, 0.2), (0.2, 0.28), (0.18, 0.36), (0.24, 0.4), (0.0, 0.4)]
    me = bpy.data.meshes.new("base")
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0, z)) for r, z in perfil]
    for a, b in zip(vs, vs[1:]):
        bm.edges.new((a, b))
    bm.to_mesh(me)
    bm.free()
    base = bpy.data.objects.new("base", me)
    bpy.context.collection.objects.link(base)
    sc = base.modifiers.new("torno", "SCREW")
    sc.steps = 64
    sc.render_steps = 64
    sc.use_merge_vertices = True
    base.location.z = PISO
    kit.suavizar(base, 2, 0.0)
    base.data.materials.append(kit.madeira_pintada("#D8453A", "base_vermelha", desgaste=0.05))
    # mola do pescoço entre a base e o corpo
    metal = kit.metal_pintado("#B9B4C8", "mola")

    def mola(nome, ini, fim, raio, voltas, fio):
        ini, fim = Vector(ini), Vector(fim)
        eixo = fim - ini
        q = eixo.to_track_quat("Z", "Y")
        pts, rs = [], []
        n = voltas * 12
        for i in range(n + 1):
            t = i / n
            ang = t * voltas * 2 * math.pi
            local = Vector((math.cos(ang) * raio, math.sin(ang) * raio, t * eixo.length))
            pts.append(ini + q @ local)
            rs.append(fio)
        cu = bpy.data.curves.new(nome, "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = 1.0
        cu.bevel_resolution = 4
        sp = cu.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for pt, co, r in zip(sp.points, pts, rs):
            pt.co = (co.x, co.y, co.z, 1)
            pt.radius = r
        sp.use_smooth = True
        ob = bpy.data.objects.new(nome, cu)
        bpy.context.collection.objects.link(ob)
        ob.data.materials.append(metal)
        return ob

    mola("pescoco", (0, 0, PISO + 0.4), (0, 0, sobe - 0.25), 0.12, 7, 0.022)
    mola("braco_e", (-0.95, 0, sobe + 0.15), (-1.45, -0.1, sobe + 0.75), 0.07, 8, 0.016)
    mola("braco_d", (0.95, 0, sobe + 0.1), (1.35, -0.15, sobe - 0.35), 0.07, 7, 0.016)
    contas = kit.madeira_pintada("#2E86C1", "contas", desgaste=0.04)
    for c in ((-1.5, -0.12, sobe + 0.86), (1.4, -0.17, sobe - 0.46)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.13, location=c, segments=32, ring_count=20)
        cb = bpy.context.object
        for f in cb.data.polygons:
            f.use_smooth = True
        cb.data.materials.append(contas)
    # placa de expressão: retângulo arredondado de madeira com o rosto pintado
    tex = os.path.join(os.path.dirname(saida) or ".", "rosto_C.png")
    rosto_pintado(tex)
    bpy.ops.mesh.primitive_plane_add(size=1)
    placa = bpy.context.object
    placa.name = "placa"
    placa.scale = (0.82, 0.62, 1)
    bpy.ops.object.transform_apply(scale=True)
    sol = placa.modifiers.new("espessura", "SOLIDIFY")
    sol.thickness = 0.04
    bev = placa.modifiers.new("chanfro", "BEVEL")
    bev.width = 0.06
    bev.segments = 4
    bev.affect = "VERTICES"
    m, nt, b = kit._novo("placa_rosto")
    img = nt.nodes.new("ShaderNodeTexImage")
    img.image = bpy.data.images.load(tex)
    nt.links.new(img.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.42
    b.inputs["Coat Weight"].default_value = 0.4
    placa.data.materials.append(m)
    pp, nn = p.frente(0.0, 0.35)
    placa.location = pp + nn * 0.02 + Vector((0, 0, sobe))
    placa.rotation_euler = nn.to_track_quat("Z", "Y").to_euler()
    # pinos da placa
    for dx in (-0.36, 0.36):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.035, segments=16, ring_count=10)
        pino = bpy.context.object
        pino.parent = placa
        pino.location = (dx, 0.24, 0.04)
        pino.data.materials.append(kit.metal_pintado("#C9A24D", "pino"))
    # chapéu de lata torneado com pregas
    perfil = [(0.0, 0.0), (0.3, 0.0), (0.31, 0.16), (0.36, 0.22), (0.44, 0.36), (0.45, 0.48), (0.38, 0.58), (0.2, 0.62), (0.0, 0.63)]
    me = bpy.data.meshes.new("chapeu_C")
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0, z)) for r, z in perfil]
    for a, b2 in zip(vs, vs[1:]):
        bm.edges.new((a, b2))
    bm.to_mesh(me)
    bm.free()
    ch = bpy.data.objects.new("chapeu_C", me)
    bpy.context.collection.objects.link(ch)
    sc = ch.modifiers.new("torno", "SCREW")
    sc.steps = 96
    sc.render_steps = 96
    sc.use_merge_vertices = True
    bpy.context.view_layer.objects.active = ch
    bpy.ops.object.modifier_apply(modifier="torno")
    for v in ch.data.vertices:
        if v.co.z > 0.2:
            ang = math.atan2(v.co.y, v.co.x)
            k = 1 + 0.06 * math.cos(ang * 10) * min(1, (v.co.z - 0.2) / 0.2)
            v.co.x *= k
            v.co.y *= k
    kit.suavizar(ch, 2, 0.0)
    ch.data.materials.append(kit.plastico("#F4EFE6", "esmalte_branco"))
    ch.location = (0.06, 0.0, sobe + 0.92)
    ch.rotation_euler = (0, math.radians(8), 0)
    return sobe + 1.9


altura = {"A": variante_a, "B": variante_b, "C": variante_c}[VARIANTE]()

kit.luz_estudio()
kit.mundo("#2A1F3D", 0.25)
bpy.context.scene.view_settings.exposure = -0.15
meio = altura * 0.47
kit.camera(local=(-2.6, -7.4, meio + 1.3), alvo=(0, 0, meio), lente=62, foco=7.9, abertura=6.5)
kit.render(saida, LARG, ALT, AMOSTRAS)
print("ok", saida)
