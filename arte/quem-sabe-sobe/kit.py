"""Kit de arte do Quem Sabe, Sobe! 2.0 para o Blender (rodar com o módulo bpy).

Tudo o que aparece no jogo sai destes materiais, desta luz e desta câmera, para que
personagens, cenários e objetos pareçam da mesma maquete. Ver docs/QSS-2-ARTE.md.
"""
import math
import bpy

# Paleta da bíblia de arte (sRGB). Use duas ou três por cena, nunca todas.
PALETA = {
    "turquesa": "#57C6D5", "rosa": "#EF78A4", "amarelo": "#F5C951", "menta": "#83C98A",
    "lavanda": "#9D87D7", "creme": "#FFF4DF", "dourado": "#C9A24D", "berinjela": "#342D48",
    "coral": "#EF765F", "madeira": "#9A6A43", "papelao": "#B98B5E",
}


def rgb(hex_, a=1.0):
    """Hex sRGB para a cor linear que o Blender usa."""
    h = hex_.lstrip("#")
    def lin(c):
        c = int(c, 16) / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(h[0:2]), lin(h[2:4]), lin(h[4:6]), a)


def limpar():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _novo(nome):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nt = m.node_tree
    return m, nt, nt.nodes["Principled BSDF"]


def _ruido(nt, escala, detalhe=8, aspereza=0.6):
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = escala
    n.inputs["Detail"].default_value = detalhe
    n.inputs["Roughness"].default_value = aspereza
    return n


def _relevo(nt, b, altura_out, forca, distancia=0.02):
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = forca
    bump.inputs["Distance"].default_value = distancia
    nt.links.new(altura_out, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return bump


def massinha(cor, nome="massinha", digitais=True):
    """Massinha de modelar: fosca, com poros e marcas de dedo."""
    m, nt, b = _novo(nome)
    b.inputs["Base Color"].default_value = rgb(cor)
    b.inputs["Roughness"].default_value = 0.72
    b.inputs["Subsurface Weight"].default_value = 0.12
    b.inputs["Subsurface Radius"].default_value = (0.4, 0.2, 0.1)
    poros = _ruido(nt, 120, 4)
    if digitais:
        # marcas de dedo: anéis de onda deformados por ruído, bem rasos
        onda = nt.nodes.new("ShaderNodeTexWave")
        onda.wave_type = "RINGS"
        onda.inputs["Scale"].default_value = 18
        onda.inputs["Distortion"].default_value = 7
        mix = nt.nodes.new("ShaderNodeMath")
        mix.operation = "ADD"
        nt.links.new(poros.outputs["Fac"], mix.inputs[0])
        escala = nt.nodes.new("ShaderNodeMath")
        escala.operation = "MULTIPLY"
        escala.inputs[1].default_value = 0.35
        nt.links.new(onda.outputs["Fac"], escala.inputs[0])
        nt.links.new(escala.outputs[0], mix.inputs[1])
        _relevo(nt, b, mix.outputs[0], 0.22, 0.01)
    else:
        _relevo(nt, b, poros.outputs["Fac"], 0.18, 0.01)
    return m


def madeira_pintada(cor, nome="madeira_pintada", desgaste=0.25):
    """Madeira com tinta gasta: a madeira aparece nas bordas e nos riscos."""
    m, nt, b = _novo(nome)
    veio = nt.nodes.new("ShaderNodeTexWave")
    veio.wave_type = "BANDS"
    veio.bands_direction = "Y"  # veio correndo ao longo do comprimento
    veio.inputs["Scale"].default_value = 16
    veio.inputs["Distortion"].default_value = 2.5
    veio.inputs["Detail"].default_value = 6
    rampa = nt.nodes.new("ShaderNodeValToRGB")
    rampa.color_ramp.elements[0].color = rgb("#6E4527")
    rampa.color_ramp.elements[1].color = rgb("#B07F52")
    nt.links.new(veio.outputs["Fac"], rampa.inputs["Fac"])
    # desgaste nas quinas: diferença entre a normal arredondada (Bevel) e a normal real, mais ruído
    coord = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(coord.outputs["Object"], veio.inputs["Vector"])
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    # AO "por dentro" fica escuro nas quinas convexas: é ali que a tinta gasta
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inside = True
    ao.only_local = True
    ao.samples = 8
    ao.inputs["Distance"].default_value = desgaste
    quina = nt.nodes.new("ShaderNodeMath")
    quina.operation = "SUBTRACT"
    quina.inputs[0].default_value = 1.0
    nt.links.new(ao.outputs["AO"], quina.inputs[1])
    ruido = _ruido(nt, 7, 14, 0.7)
    nt.links.new(coord.outputs["Object"], ruido.inputs["Vector"])
    centro = nt.nodes.new("ShaderNodeMath")
    centro.operation = "SUBTRACT"
    centro.inputs[1].default_value = 0.5
    nt.links.new(ruido.outputs["Fac"], centro.inputs[0])
    meio = nt.nodes.new("ShaderNodeMath")
    meio.operation = "MULTIPLY"
    meio.inputs[1].default_value = 0.45
    nt.links.new(centro.outputs[0], meio.inputs[0])
    soma = nt.nodes.new("ShaderNodeMath")
    soma.operation = "ADD"
    nt.links.new(quina.outputs[0], soma.inputs[0])
    nt.links.new(meio.outputs[0], soma.inputs[1])
    desg = nt.nodes.new("ShaderNodeValToRGB")
    desg.color_ramp.elements[0].position = 0.31
    desg.color_ramp.elements[1].position = 0.335
    nt.links.new(soma.outputs[0], desg.inputs["Fac"])
    mistura = nt.nodes.new("ShaderNodeMix")
    mistura.data_type = "RGBA"
    tom = nt.nodes.new("ShaderNodeMix")
    tom.data_type = "RGBA"
    tom.inputs[6].default_value = rgb(cor)
    escuro = rgb(cor)
    tom.inputs[7].default_value = (escuro[0] * 0.78, escuro[1] * 0.78, escuro[2] * 0.82, 1)
    manchas = _ruido(nt, 2.5, 4, 0.5)
    nt.links.new(coord.outputs["Object"], manchas.inputs["Vector"])
    fator = nt.nodes.new("ShaderNodeMath")
    fator.operation = "MULTIPLY"
    fator.inputs[1].default_value = 0.6
    nt.links.new(manchas.outputs["Fac"], fator.inputs[0])
    nt.links.new(fator.outputs[0], tom.inputs[0])
    nt.links.new(tom.outputs[2], mistura.inputs[6])
    nt.links.new(desg.outputs["Color"], mistura.inputs[0])
    nt.links.new(rampa.outputs["Color"], mistura.inputs[7])
    nt.links.new(mistura.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.55
    # marca de pincel na tinta
    pincel = nt.nodes.new("ShaderNodeTexWave")
    pincel.inputs["Scale"].default_value = 60
    pincel.inputs["Distortion"].default_value = 3
    _relevo(nt, b, pincel.outputs["Fac"], 0.08, 0.005)
    return m


def feltro(cor, nome="feltro"):
    """Feltro: fibras finas, brilho aveludado nas bordas."""
    m, nt, b = _novo(nome)
    # tufos: a cor varia em manchas pequenas, como feltro prensado
    tufos = _ruido(nt, 28, 10, 0.75)
    tom = nt.nodes.new("ShaderNodeValToRGB")
    c = rgb(cor)
    tom.color_ramp.elements[0].color = (c[0] * 0.72, c[1] * 0.72, c[2] * 0.75, 1)
    tom.color_ramp.elements[1].color = (min(1, c[0] * 1.12), min(1, c[1] * 1.12), min(1, c[2] * 1.1), 1)
    nt.links.new(tufos.outputs["Fac"], tom.inputs["Fac"])
    nt.links.new(tom.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 1.0
    b.inputs["Sheen Weight"].default_value = 1.0
    b.inputs["Sheen Roughness"].default_value = 0.3
    b.inputs["Sheen Tint"].default_value = (1, 1, 1, 1)
    # fibras em duas escalas: tufos médios e penugem fina (aparece no close)
    fibras = _ruido(nt, 140, 16, 0.85)
    penugem = _ruido(nt, 900, 4, 0.9)
    soma = nt.nodes.new("ShaderNodeMath")
    soma.operation = "MULTIPLY_ADD"
    nt.links.new(penugem.outputs["Fac"], soma.inputs[0])
    soma.inputs[1].default_value = 0.7
    nt.links.new(fibras.outputs["Fac"], soma.inputs[2])
    _relevo(nt, b, soma.outputs[0], 0.75, 0.008)
    return m


def papelao(nome="papelao"):
    """Papelão: marrom, fibras e leve ondulação."""
    m, nt, b = _novo(nome)
    cor = _ruido(nt, 30, 6)
    rampa = nt.nodes.new("ShaderNodeValToRGB")
    rampa.color_ramp.elements[0].color = rgb("#A47A4E")
    rampa.color_ramp.elements[1].color = rgb("#C49A6C")
    nt.links.new(cor.outputs["Fac"], rampa.inputs["Fac"])
    nt.links.new(rampa.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.9
    fibras = _ruido(nt, 250, 12)
    _relevo(nt, b, fibras.outputs["Fac"], 0.2, 0.004)
    return m


def papel(cor, nome="papel"):
    m, nt, b = _novo(nome)
    b.inputs["Base Color"].default_value = rgb(cor)
    b.inputs["Roughness"].default_value = 0.85
    fibras = _ruido(nt, 300, 10)
    _relevo(nt, b, fibras.outputs["Fac"], 0.08, 0.003)
    return m


def plastico(cor, nome="plastico"):
    """Plástico de brinquedo: liso, brilho de verniz."""
    m, nt, b = _novo(nome)
    b.inputs["Base Color"].default_value = rgb(cor)
    b.inputs["Roughness"].default_value = 0.25
    b.inputs["Coat Weight"].default_value = 0.6
    b.inputs["Coat Roughness"].default_value = 0.08
    return m


def metal_pintado(cor, nome="metal_pintado"):
    m, nt, b = _novo(nome)
    b.inputs["Base Color"].default_value = rgb(cor)
    b.inputs["Metallic"].default_value = 0.85
    b.inputs["Roughness"].default_value = 0.35
    riscos = nt.nodes.new("ShaderNodeTexWave")
    riscos.inputs["Scale"].default_value = 90
    riscos.inputs["Distortion"].default_value = 1.5
    _relevo(nt, b, riscos.outputs["Fac"], 0.05, 0.003)
    return m


def lampada(cor="#FFD98A", forca=6.0, nome="lampada"):
    m, nt, b = _novo(nome)
    b.inputs["Base Color"].default_value = rgb(cor)
    b.inputs["Emission Color"].default_value = rgb(cor)
    b.inputs["Emission Strength"].default_value = forca
    b.inputs["Roughness"].default_value = 0.2
    return m


def suavizar(obj, nivel=2, chanfro=0.0):
    """Arredonda a peça como modelada à mão."""
    if chanfro:
        bev = obj.modifiers.new("chanfro", "BEVEL")
        bev.width = chanfro
        bev.segments = 3
    sub = obj.modifiers.new("subdiv", "SUBSURF")
    sub.levels = nivel
    sub.render_levels = nivel
    for p in obj.data.polygons:
        p.use_smooth = True


def imperfeicao(obj, forca=0.02, escala=1.5, semente=0):
    """Tira a perfeição de máquina: deslocamento suave por ruído."""
    tex = bpy.data.textures.new(f"imp_{obj.name}", "CLOUDS")
    tex.noise_scale = escala
    disp = obj.modifiers.new("imperfeicao", "DISPLACE")
    disp.texture = tex
    disp.strength = forca
    disp.mid_level = 0.5
    tex.noise_basis = "BLENDER_ORIGINAL"
    obj.location.z += 0  # mantém a posição; a semente muda pelo nome da textura
    return disp


def luz_estudio(intensidade=1.0):
    """A luz única de todas as cenas: chave à esquerda e acima, contraluz quente, preenchimento frio."""
    def area(nome, loc, rot, energia, tamanho, cor):
        bpy.ops.object.light_add(type="AREA", location=loc)
        l = bpy.context.object
        l.name = nome
        l.data.energy = energia * intensidade
        l.data.size = tamanho
        l.data.color = cor
        l.rotation_euler = tuple(math.radians(a) for a in rot)
        return l
    area("chave", (-4.5, -4.0, 6.0), (50, 0, -48), 1400, 4.0, (1.0, 0.96, 0.9))
    area("contraluz", (4.0, 3.5, 4.0), (-62, 0, 140), 700, 2.0, (1.0, 0.78, 0.55))
    area("preenchimento", (3.0, -5.0, 1.5), (80, 0, 30), 160, 5.0, (0.75, 0.85, 1.0))


def camera(local=(0, -7.5, 2.4), alvo=(0, 0, 1.0), lente=50, foco=None, abertura=4.0):
    bpy.ops.object.camera_add(location=local)
    cam = bpy.context.object
    bpy.context.scene.camera = cam
    cam.data.lens = lente
    from mathutils import Vector
    direcao = Vector(alvo) - Vector(local)
    dist = direcao.length
    # a câmera olha para -Z com o +Y para cima
    cam.rotation_euler = direcao.to_track_quat("-Z", "Y").to_euler()
    if foco is not None:
        cam.data.dof.use_dof = True
        cam.data.dof.focus_distance = foco or dist
        cam.data.dof.aperture_fstop = abertura
    return cam


def mundo(cor="#FFF4DF", forca=0.25):
    w = bpy.data.worlds.new("mundo")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = rgb(cor)
    bg.inputs["Strength"].default_value = forca


def render(caminho, largura=1280, altura=720, amostras=96, transparente=False):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = amostras
    sc.cycles.use_denoising = True
    sc.render.resolution_x = largura
    sc.render.resolution_y = altura
    sc.render.film_transparent = transparente
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.filepath = caminho
    bpy.ops.render.render(write_still=True)


def lantejoulas(cor, cor2=None, nome="lantejoulas", escala=70):
    """Lantejoulas de papel metalizado: cada célula do Voronoi é uma lantejoula com tom e brilho próprios."""
    m, nt, b = _novo(nome)
    coord = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = escala
    nt.links.new(coord.outputs["Object"], vor.inputs["Vector"])
    # tom: mistura entre as duas cores pelo sorteio da célula
    tom = nt.nodes.new("ShaderNodeMix")
    tom.data_type = "RGBA"
    tom.inputs[6].default_value = rgb(cor)
    tom.inputs[7].default_value = rgb(cor2 or cor)
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(vor.outputs["Color"], sep.inputs["Color"])
    pot = nt.nodes.new("ShaderNodeMath")
    pot.operation = "POWER"
    pot.inputs[1].default_value = 3.0
    nt.links.new(sep.outputs[0], pot.inputs[0])
    nt.links.new(pot.outputs[0], tom.inputs[0])
    nt.links.new(tom.outputs[2], b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 0.85
    # cada lantejoula pega a luz de um jeito: aspereza sorteada por célula
    rug = nt.nodes.new("ShaderNodeMapRange")
    rug.inputs["To Min"].default_value = 0.12
    rug.inputs["To Max"].default_value = 0.5
    nt.links.new(sep.outputs[1], rug.inputs["Value"])
    nt.links.new(rug.outputs["Result"], b.inputs["Roughness"])
    # relevo: bordinha de cada disco + inclinação sorteada
    soma = nt.nodes.new("ShaderNodeMath")
    soma.operation = "MULTIPLY_ADD"
    nt.links.new(sep.outputs[2], soma.inputs[0])
    soma.inputs[1].default_value = 0.4
    nt.links.new(vor.outputs["Distance"], soma.inputs[2])
    _relevo(nt, b, soma.outputs[0], 0.5, 0.01)
    return m


def tecido_estampado(fundo, motivo, nome="estampa", escala=9):
    """Tecido de camisa estampada: folhas/flores sorteadas (células de Voronoi) sobre a cor de fundo."""
    m, nt, b = _novo(nome)
    coord = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = escala
    vor.inputs["Randomness"].default_value = 0.85
    nt.links.new(coord.outputs["Object"], vor.inputs["Vector"])
    forma = nt.nodes.new("ShaderNodeValToRGB")  # mancha arredondada no centro de cada célula
    forma.color_ramp.elements[0].position = 0.22
    forma.color_ramp.elements[0].color = (1, 1, 1, 1)
    forma.color_ramp.elements[1].position = 0.3
    forma.color_ramp.elements[1].color = (0, 0, 0, 1)
    nt.links.new(vor.outputs["Distance"], forma.inputs["Fac"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = rgb(fundo)
    mix.inputs[7].default_value = rgb(motivo)
    nt.links.new(forma.outputs["Color"], mix.inputs[0])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.92
    b.inputs["Sheen Weight"].default_value = 0.5
    trama = _ruido(nt, 500, 4, 0.8)
    _relevo(nt, b, trama.outputs["Fac"], 0.25, 0.004)
    return m


def acrilico(cor, nome="acrilico"):
    """Acrílico colorido translúcido (óculos de DJ, joias de plástico)."""
    m, nt, b = _novo(nome)
    b.inputs["Base Color"].default_value = rgb(cor)
    b.inputs["Roughness"].default_value = 0.06
    b.inputs["Transmission Weight"].default_value = 0.75
    b.inputs["IOR"].default_value = 1.49
    return m


def papel_aluminio(nome="aluminio"):
    """Papel-alumínio amassado: metal claro com vincos irregulares."""
    m, nt, b = _novo(nome)
    b.inputs["Base Color"].default_value = rgb("#D8DCE3")
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.22
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 18
    rug = _ruido(nt, 30, 6, 0.6)
    soma = nt.nodes.new("ShaderNodeMath")
    soma.operation = "MULTIPLY_ADD"
    nt.links.new(rug.outputs["Fac"], soma.inputs[0])
    soma.inputs[1].default_value = 0.6
    nt.links.new(vor.outputs["Distance"], soma.inputs[2])
    _relevo(nt, b, soma.outputs[0], 0.7, 0.02)
    return m


def vidro(cor="#F4FBFF", nome="vidro"):
    m, nt, b = _novo(nome)
    b.inputs["Base Color"].default_value = rgb(cor)
    b.inputs["Roughness"].default_value = 0.02
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = 1.45
    return m


def xadrez_veludo(fundo, linha, escuro, nome="xadrez", escala=6.0):
    """Veludo xadrez (tartan): duas grades de listras cruzadas sobre o fundo, com brilho de veludo."""
    m, nt, b = _novo(nome)
    coord = nt.nodes.new("ShaderNodeTexCoord")
    mapa = nt.nodes.new("ShaderNodeMapping")
    mapa.inputs["Scale"].default_value = (escala, escala, escala)
    nt.links.new(coord.outputs["Object"], mapa.inputs["Vector"])
    cor = None
    for eixo, quem in (("X", 0), ("Z", 1)):
        onda = nt.nodes.new("ShaderNodeTexWave")
        onda.wave_type = "BANDS"
        onda.bands_direction = eixo
        onda.inputs["Distortion"].default_value = 0.0
        onda.inputs["Scale"].default_value = 1.0
        nt.links.new(mapa.outputs["Vector"], onda.inputs["Vector"])
        cr = nt.nodes.new("ShaderNodeValToRGB")
        cr.color_ramp.interpolation = "CONSTANT"
        cr.color_ramp.elements[0].color = (0, 0, 0, 1)
        cr.color_ramp.elements[1].position = 0.93
        cr.color_ramp.elements[1].color = (1, 1, 1, 1)
        nt.links.new(onda.outputs["Fac"], cr.inputs["Fac"])
        if cor is None:
            cor = cr
        else:
            soma = nt.nodes.new("ShaderNodeMath")
            soma.operation = "MAXIMUM"
            nt.links.new(cor.outputs["Color"], soma.inputs[0])
            nt.links.new(cr.outputs["Color"], soma.inputs[1])
            cor = soma
    # listras escuras mais largas defasadas, para o xadrez ter duas cores de linha
    escura = nt.nodes.new("ShaderNodeTexChecker")
    escura.inputs["Scale"].default_value = escala * 0.5
    nt.links.new(coord.outputs["Object"], escura.inputs["Vector"])
    mix1 = nt.nodes.new("ShaderNodeMix")
    mix1.data_type = "RGBA"
    mix1.inputs[6].default_value = rgb(fundo)
    mix1.inputs[7].default_value = rgb(escuro)
    nt.links.new(escura.outputs["Fac"], mix1.inputs[0])
    fator = nt.nodes.new("ShaderNodeMath")
    fator.operation = "MULTIPLY"
    fator.inputs[1].default_value = 0.45
    nt.links.new(escura.outputs["Fac"], fator.inputs[0])
    nt.links.new(fator.outputs[0], mix1.inputs[0])
    mix2 = nt.nodes.new("ShaderNodeMix")
    mix2.data_type = "RGBA"
    nt.links.new(mix1.outputs[2], mix2.inputs[6])
    mix2.inputs[7].default_value = rgb(linha)
    out = cor.outputs[0] if hasattr(cor.outputs[0], "name") else cor.outputs["Color"]
    nt.links.new(out, mix2.inputs[0])
    nt.links.new(mix2.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.85
    b.inputs["Sheen Weight"].default_value = 0.35
    b.inputs["Sheen Roughness"].default_value = 0.4
    pelo = _ruido(nt, 600, 4, 0.8)
    _relevo(nt, b, pelo.outputs["Fac"], 0.2, 0.004)
    return m
