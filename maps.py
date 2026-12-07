"""maps.py - Arenas: identidade visual própria desenhada por código.

Cada arena define: paleta do céu, silhuetas de fundo (prédios, árvores,
castelo, vulcão, arquibancada), cores do chão e trilha musical.
O cenário é desenhado no canvas do widget de combate (retrô, sem imagens).
"""
import math

from kivy.graphics import Color, Rectangle, Line

ARENAS = [
    {
        "id": "city", "name": "Cidade Neon",
        "desc": "Telhados sob letreiros piscantes.",
        "music": "city",
        "sky_top": (0.05, 0.05, 0.15), "sky_bottom": (0.35, 0.15, 0.30),
        "ground": (0.12, 0.12, 0.16), "ground_line": (0.30, 0.30, 0.40),
        "far": (0.10, 0.10, 0.22), "near": (0.06, 0.06, 0.12),
        "accent": (1.0, 0.7, 0.2),
        "style": "city",
    },
    {
        "id": "forest", "name": "Floresta Antiga",
        "desc": "Espíritos antigos observam cada golpe.",
        "music": "forest",
        "sky_top": (0.10, 0.22, 0.18), "sky_bottom": (0.45, 0.55, 0.30),
        "ground": (0.16, 0.22, 0.12), "ground_line": (0.35, 0.45, 0.25),
        "far": (0.08, 0.18, 0.12), "near": (0.05, 0.12, 0.07),
        "accent": (0.4, 0.9, 0.5),
        "style": "forest",
    },
    {
        "id": "castle", "name": "Castelo Sombrio",
        "desc": "Salão de pedra do Grão-Mestre Otto.",
        "music": "castle",
        "sky_top": (0.06, 0.05, 0.10), "sky_bottom": (0.18, 0.14, 0.22),
        "ground": (0.14, 0.12, 0.16), "ground_line": (0.30, 0.26, 0.34),
        "far": (0.10, 0.08, 0.14), "near": (0.05, 0.04, 0.08),
        "accent": (0.8, 0.6, 0.9),
        "style": "castle",
    },
    {
        "id": "volcano", "name": "Cratera do Vulcão",
        "desc": "Lava viva e cinzas no ar.",
        "music": "volcano",
        "sky_top": (0.10, 0.03, 0.02), "sky_bottom": (0.55, 0.15, 0.05),
        "ground": (0.16, 0.08, 0.06), "ground_line": (0.45, 0.15, 0.08),
        "far": (0.12, 0.05, 0.04), "near": (0.06, 0.02, 0.02),
        "accent": (1.0, 0.35, 0.1),
        "style": "volcano",
    },
    {
        "id": "masters", "name": "Arena Masters",
        "desc": "O palco sagrado dos Mestres. Casa de OMEGA.",
        "music": "masters",
        "sky_top": (0.02, 0.04, 0.10), "sky_bottom": (0.15, 0.25, 0.45),
        "ground": (0.18, 0.14, 0.24), "ground_line": (0.55, 0.45, 0.75),
        "far": (0.08, 0.10, 0.20), "near": (0.04, 0.05, 0.12),
        "accent": (0.5, 0.8, 1.0),
        "style": "masters",
    },
    {
        "id": "beach", "name": "Praia do Pôr do Sol",
        "desc": "Areia quente, mar calmo e palmeiras.",
        "music": "beach",
        "sky_top": (0.25, 0.15, 0.35), "sky_bottom": (0.95, 0.55, 0.25),
        "ground": (0.85, 0.70, 0.45), "ground_line": (0.95, 0.85, 0.60),
        "far": (0.10, 0.30, 0.45), "near": (0.06, 0.20, 0.32),
        "accent": (1.0, 0.85, 0.30),
        "style": "beach",
    },
    {
        "id": "graveyard", "name": "Cemitério Neblinoso",
        "desc": "Lápides antigas na neblina da meia-noite.",
        "music": "graveyard",
        "sky_top": (0.03, 0.04, 0.07), "sky_bottom": (0.10, 0.14, 0.12),
        "ground": (0.10, 0.12, 0.10), "ground_line": (0.24, 0.28, 0.24),
        "far": (0.07, 0.09, 0.08), "near": (0.04, 0.05, 0.05),
        "accent": (0.55, 0.85, 0.60),
        "style": "graveyard",
    },
    {
        "id": "space", "name": "Estação Orbital",
        "desc": "Gravidade reduzida entre as estrelas.",
        "music": "space",
        "sky_top": (0.01, 0.01, 0.04), "sky_bottom": (0.05, 0.05, 0.12),
        "ground": (0.12, 0.12, 0.18), "ground_line": (0.35, 0.40, 0.55),
        "far": (0.08, 0.08, 0.16), "near": (0.04, 0.04, 0.10),
        "accent": (0.45, 0.85, 1.0),
        "style": "space",
        "gravity_mul": 0.55,
    },
]

ARENA_BY_ID = {a["id"]: a for a in ARENAS}


def get_arena(arena_id):
    return ARENA_BY_ID.get(arena_id, ARENAS[0])


def draw_background(widget, arena, w, h, t=0.0):
    """Desenha o cenário no canvas do widget (chamado a cada frame barato)."""
    canvas = widget.canvas
    canvas.clear()
    with canvas:
        # céu em faixas horizontais (gradiente retrô)
        bands = 10
        for i in range(bands):
            f = i / (bands - 1)
            r = arena["sky_top"][0] * (1 - f) + arena["sky_bottom"][0] * f
            g = arena["sky_top"][1] * (1 - f) + arena["sky_bottom"][1] * f
            b = arena["sky_top"][2] * (1 - f) + arena["sky_bottom"][2] * f
            Color(r, g, b)
            band_h = h / bands
            Rectangle(pos=(0, h - (i + 1) * band_h), size=(w, band_h + 1))

        style = arena["style"]
        gy = h * 0.16  # linha do chão

        if style == "city":
            _city_skyline(canvas, w, gy, arena, t)
        elif style == "forest":
            _forest(canvas, w, gy, arena, t)
        elif style == "castle":
            _castle(canvas, w, gy, arena, t)
        elif style == "volcano":
            _volcano(canvas, w, gy, arena, t)
        elif style == "masters":
            _masters_arena(canvas, w, gy, h, arena, t)
        elif style == "beach":
            _beach(canvas, w, gy, arena, t)
        elif style == "graveyard":
            _graveyard(canvas, w, gy, arena, t)
        elif style == "space":
            _space(canvas, w, gy, h, arena, t)

        # chão
        Color(*arena["ground"])
        Rectangle(pos=(0, 0), size=(w, gy))
        Color(*arena["ground_line"])
        Rectangle(pos=(0, gy - 4), size=(w, 4))


def _city_skyline(canvas, w, gy, arena, t):
    Color(*arena["far"])
    x = 0
    seed = 3
    while x < w:
        bw = 40 + (seed * 37 % 50)
        bh = gy * (0.35 + (seed * 53 % 60) / 100)
        Rectangle(pos=(x, gy), size=(bw, bh))
        # janelas piscando
        Color(*arena["accent"])
        for wy in range(int(gy * 0.15), int(bh) - 10, 22):
            if (seed + wy) % 3 == 0:
                blink = (math.sin(t * 2 + x + wy) > 0)
                if blink:
                    Rectangle(pos=(x + 8, gy + wy), size=(8, 8))
        seed += 1
        x += bw + 12
        Color(*arena["far"])


def _forest(canvas, w, gy, arena, t):
    for layer, col, scale in ((arena["far"], arena["far"], 1.0),
                              (arena["near"], arena["near"], 1.4)):
        Color(*col)
        x = 0
        i = 0
        while x < w:
            th = gy * (0.5 + (i * 41 % 40) / 100) * scale
            tw = 26 * scale
            Rectangle(pos=(x + 6, gy), size=(tw, th))          # tronco
            Rectangle(pos=(x - 10 * scale, gy + th * 0.55),     # copa
                      size=(tw + 40 * scale, th * 0.5))
            x += 70 * scale
            i += 1


def _castle(canvas, w, gy, arena, t):
    Color(*arena["far"])
    # muralha
    Rectangle(pos=(0, gy), size=(w, gy * 0.5))
    # torres
    for tx in (w * 0.1, w * 0.45, w * 0.8):
        th = gy * 0.9
        Rectangle(pos=(tx, gy), size=(60, th))
        Color(*arena["near"])
        Rectangle(pos=(tx - 8, gy + th), size=(76, 26))   # ameias
        Color(*arena["accent"])
        blink = (math.sin(t * 3 + tx) > 0)                 # tocha
        if blink:
            Rectangle(pos=(tx + 24, gy + th * 0.5), size=(10, 14))
        Color(*arena["far"])


def _volcano(canvas, w, gy, arena, t):
    import math
    Color(*arena["far"])
    # montanha central
    tri = []
    for i in range(24):
        f = i / 23
        tri.append((w * 0.5 - w * 0.35 * (1 - abs(f - 0.5) * 2),
                    gy + gy * (0.9 - abs(f - 0.5) * 1.6)))
    Color(*arena["far"])
    for i in range(len(tri) - 1):
        Line(points=[tri[i][0], tri[i][1], tri[i + 1][0], tri[i + 1][1]],
             width=14)
    # brilho de lava pulsando
    pulse = 0.5 + 0.5 * math.sin(t * 2.2)
    Color(1.0 * pulse + 0.3, 0.25 * pulse, 0.05)
    Rectangle(pos=(w * 0.5 - 30, gy + gy * 0.82), size=(60, 14))
    Color(*arena["accent"])
    for lx in range(0, int(w), 90):                       # rios de lava
        Rectangle(pos=(lx, gy + 6), size=(46, 5))


def _beach(canvas, w, gy, arena, t):
    # sol baixo no horizonte
    Color(1.0, 0.75, 0.35)
    r = gy * 0.28
    Rectangle(pos=(w * 0.5 - r, gy - r * 0.4), size=(2 * r, 1.6 * r))
    # mar com brilho ondulando
    Color(*arena["far"])
    Rectangle(pos=(0, gy), size=(w, gy * 0.35))
    Color(*arena["accent"])
    for lx in range(0, int(w), 60):
        if math.sin(t * 1.5 + lx * 0.05) > 0.2:
            Rectangle(pos=(lx, gy + gy * 0.12), size=(30, 4))
    # palmeiras
    for px, s in ((w * 0.12, 1.0), (w * 0.85, 1.25)):
        Color(*arena["near"])
        th = gy * 0.7 * s
        Rectangle(pos=(px, gy), size=(10 * s, th))
        Color(0.15, 0.45, 0.20)
        for ang in (-0.6, -0.2, 0.2, 0.6):
            Line(points=[px + 5 * s, gy + th,
                         px + 5 * s + math.sin(ang) * 46 * s,
                         gy + th + math.cos(ang) * 26 * s], width=6)


def _graveyard(canvas, w, gy, arena, t):
    for i, lx in enumerate(range(30, int(w) - 40, 130)):
        hgt = 34 + (i * 29 % 22)
        Color(*arena["far"])
        Rectangle(pos=(lx, gy), size=(26, hgt))
        Color(*arena["near"])
        Rectangle(pos=(lx + 4, gy + hgt - 8), size=(18, 8))
        Color(*arena["accent"])
        if math.sin(t + i) > 0.6:
            Rectangle(pos=(lx + 8, gy + hgt + 6), size=(10, 10))
    Color(*arena["near"])
    for tx in (w * 0.2, w * 0.75):                     # árvores mortas
        Rectangle(pos=(tx, gy), size=(12, gy * 0.85))
        Line(points=[tx + 6, gy + gy * 0.85, tx - 26, gy + gy * 1.05],
             width=4)
        Line(points=[tx + 6, gy + gy * 0.7, tx + 34, gy + gy * 0.95],
             width=4)
    for k in range(3):                                 # neblina em camadas
        drift = (t * (8 + 6 * k)) % (w + 200) - 100
        Color(0.75, 0.80, 0.78, 0.10)
        Rectangle(pos=(drift - 100, gy - 10 + 26 * k), size=(300, 30))


def _space(canvas, w, gy, h, arena, t):
    for i in range(90):                                # estrelas cintilando
        if math.sin(t * 2 + i) > -0.2:
            Color(*arena["accent"]) if i % 7 == 0 else \
                Color(0.9, 0.9, 1.0)
            Rectangle(pos=((i * 173) % int(w),
                           gy + (i * 97) % int(h * 0.7)), size=(3, 3))
    Color(0.55, 0.30, 0.15)                            # planeta
    px, py, pr = w * 0.78, gy + h * 0.45, 46
    for row in range(-pr, pr, 8):
        half = int((pr * pr - row * row) ** 0.5)
        Rectangle(pos=(px - half, py + row), size=(2 * half, 8))
    Color(*arena["accent"])
    Rectangle(pos=(px - pr, py + 8), size=(2 * pr, 5))


def _masters_arena(canvas, w, gy, h, arena, t):
    import math
    Color(*arena["far"])
    Rectangle(pos=(0, gy), size=(w, h * 0.30))            # arquibancada
    # torcida (pixel heads piscando)
    Color(*arena["accent"])
    for row in range(3):
        y = gy + 24 + row * 22
        for x in range(0, int(w), 34):
            wave = math.sin(t * 4 + x * 0.05 + row) > 0
            if wave:
                Rectangle(pos=(x, y), size=(8, 8))
    Color(*arena["near"])
    Rectangle(pos=(0, gy), size=(w, 18))                  # borda do ringue
    Color(*arena["accent"])
    for x in range(0, int(w), 120):                       # refletores
        Line(points=[x, gy, x + 40, gy + 90], width=2)
