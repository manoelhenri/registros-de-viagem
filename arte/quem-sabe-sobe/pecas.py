"""Peças compartilhadas dos personagens: corpo de pastel por malha, tubos, metaballs, olhos, bocas, chapéu.

Importado pelos scripts de personagem (pastelzinho.py, pastelzinho_b.py, clovis.py).
"""
import math
import random

import bpy  # noqa: I001  (bpy antes do bmesh)
import bmesh
from mathutils import Vector

import kit

rnd = random.Random(7)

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


