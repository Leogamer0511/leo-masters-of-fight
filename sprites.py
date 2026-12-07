"""sprites.py - Sprites pixel-art gerados por código (sem arquivos externos).

Cada personagem é definido por um mapa de pixels (strings) + paleta de cores.
As poses (idle, andar, ataque, especial, dano, defesa) são transformações do
mapa base, convertidas em texturas Kivy e cacheadas.

Chaves de pixel:
  '.' transparente | 'K' contorno | 'S' pele  | 'H' cabelo/elmo
  'A' roupa principal | 'B' roupa secundária | 'W' arma/detalhe
  'E' olhos | 'G' brilho especial
"""
from kivy.core.image import Texture

BASE_HUMANOID = [
    "....KKKK....",
    "...KHHHHK...",
    "..KHHHHHHK..",
    "..KSESSESK..",
    "..KSSSSSSK..",
    "...KSSSSK...",
    "..KAAAAAAK..",
    ".KAAAAAAAAK.",
    "KABAAAAAABAK",
    "KABKAAAAKBAK",
    ".KKAAWWAAKK.",
    "..KAAWWAAK..",
    "..KBK..KBK..",
    "..KBK..KBK..",
    ".KBBK..KBBK.",
    ".KKK....KKK.",
]

BASE_NINJA = [
    "....KKKK....",
    "...KHHHHK...",
    "..KHHHHHHK..",
    "..KSSEESSK..",
    "..KSSSSSSK..",
    "...KSSSSK...",
    "...KAAAAAK..",
    "..KAAAAAAAK.",
    "KAAAAAAAAAAK",
    "KAAKAAAAKAAK",
    "..KAAAAAAK..",
    "..KAAAAAAK..",
    "..KBK..KBK..",
    "..KBK..KBK..",
    ".KBBK..KBBK.",
    ".KKK....KKK.",
]

BASE_MAGE = [
    ".....KGK....",
    "....KGGGK...",
    "...KKGGGKK..",
    "..KHHHHHHK..",
    "..KSSEESSK..",
    "..KSSSSSSK..",
    "...KAAAAAK..",
    ".KWAAAAAAWK.",
    ".KAAAAAAAAK.",
    "..KAAAAAAK..",
    "..KAAAAAAK..",
    "..KAAAAAAK..",
    ".KBBBBBBBBK.",
    ".KBBK..KBBK.",
    ".KBK....KBK.",
    ".KKK....KKK.",
]

BASE_ROBOT = [
    "...KKKKKK...",
    "..KHHHHHHK..",
    "..KHEEEHEK..",
    "..KHEEEHEK..",
    "..KHHHHHHK..",
    "...KKKKKK...",
    "..KAAAAAAK..",
    ".KAAAAAAAAK.",
    "KAKAAAAAAKAK",
    "KAKAWAAWAKAK",
    ".KKAAAAAAKK.",
    "..KAAAAAAK..",
    "..KAAK.KAAK.",
    "..KBBK.KBBK.",
    ".KBBBK.KBBK.",
    ".KKKK...KKK.",
]

BASE_DRAGON = [
    "W...KKKK...W",
    "WW.KHHHHK.WW",
    "WWKHHHHHHKWW",
    ".WKSESSESKW.",
    "..KSSSSSSK..",
    "..KAKKKKAK..",
    ".KAAAAAAAAK.",
    "KAAAAAAAAAAK",
    "KABAAAAAAABK",
    "KABKAAAAKBAK",
    ".KKAAWWAAKK.",
    "..KAAWWAAK..",
    "..KBK..KBK..",
    "..KBK..KBK..",
    ".KBBK..KBBK.",
    "KKKK....KKKK",
]

BASE_BOXER = [
    "....KKKK....",
    "...KHHHHK...",
    "...KHHHHK...",
    "...KSSSSK...",
    "...KSEESK...",
    "...KSSSSK...",
    "....KAAK....",
    ".KWAAAAAAWK.",
    "KWAAAAAAAAWK",
    ".KWAAAAAAWK.",
    "..KAAAAAAK..",
    "..KAAAAAAK..",
    "..KBBBBBBK..",
    "..KBB..BBK..",
    "..KBK..KBK..",
    "..KKK..KKK..",
]

BASE_ZOMBIE = [
    "...KKKKK....",
    "..KHHHHHK...",
    "..KHHHHHK...",
    "..KSSSSSK...",
    "..KSEESEK...",
    "..KSSSSSK...",
    "...KAAAK....",
    ".KWAAAAAK...",
    ".KAAAAAAK...",
    ".KAAAAAK....",
    ".KAAAAAK....",
    ".KAAAAAK....",
    ".KBBBBK.....",
    ".KBBKBK.....",
    ".KBK.KBK....",
    ".KKK.KKK....",
]

BASE_ANGEL = [
    "....GGGG....",
    "...KHHHHK...",
    "...KHHHHK...",
    "...KSSSSK...",
    "...KSEESK...",
    "...KSSSSK...",
    ".WWKAAAKWW..",
    "WWKAAAAAKWW.",
    "WWKAAAAAKWW.",
    ".WWKAAAKWW..",
    "...KAAAK....",
    "...KAAAK....",
    "...KBBBK....",
    "...KBKBK....",
    "...KBKBK....",
    "..KKK.KKK...",
]

CLASS_BASE = {
    "guerreiro": BASE_HUMANOID,
    "ninja": BASE_NINJA,
    "mago": BASE_MAGE,
    "robo": BASE_ROBOT,
    "dragao": BASE_DRAGON,
    "lutador": BASE_BOXER,
    "zumbi": BASE_ZOMBIE,
    "anjo": BASE_ANGEL,
}


def _pose_attack(rows):
    """Estende a 'arma' W para frente (pose de golpe)."""
    return [r.replace("WW", "WWWWWW") if "WW" in r else r for r in rows]


def _pose_special(rows):
    """Brilho especial no topo do corpo."""
    out = []
    for i, r in enumerate(rows):
        if i < 3:
            r = r.replace("K", "G", 2)
        out.append(r)
    return out


def _pose_hurt(rows):
    """Cabeça inclinada para trás."""
    return [("." + r[:-1]) if i < 5 else r for i, r in enumerate(rows)]


def _pose_block(rows):
    """Braço à frente em guarda."""
    out = []
    for r in rows:
        if len(r) > 9 and "AA" in r:
            r = r[:9] + "W" + r[9:]
        out.append(r)
    return out


def _pose_walk(rows, step):
    """Pernas alternadas."""
    return [(r[1:] + ".") if (i >= 12 and step) else
            ("." + r[:-1]) if (i >= 12 and not step) else r
            for i, r in enumerate(rows)]


POSES = {
    "idle": lambda r: r,
    "walk1": lambda r: _pose_walk(r, 1),
    "walk2": lambda r: _pose_walk(r, 0),
    "attack": _pose_attack,
    "special": _pose_special,
    "hurt": _pose_hurt,
    "block": _pose_block,
}


def normalize_width(rows):
    w = max(len(r) for r in rows)
    return [r.ljust(w, ".") for r in rows]


def build_rgba(rows, palette):
    """Converte mapa + paleta em bytes RGBA."""
    rows = normalize_width(rows)
    w, h = len(rows[0]), len(rows)
    buf = bytearray(w * h * 4)
    for y, line in enumerate(rows):
        for x, ch in enumerate(line):
            color = palette.get(ch)
            if not color:
                continue
            i = (y * w + x) * 4
            buf[i:i + 4] = bytes(color)
    return bytes(buf), w, h


_texture_cache = {}


def get_texture(map_rows, palette, pose="idle", scale=6):
    """Retorna (Texture, width_px, height_px) — cacheado."""
    fn = POSES.get(pose)
    rows = normalize_width(fn(map_rows) if fn else map_rows)
    key = (id(map_rows), tuple(sorted(palette.items())), pose, scale)
    cached = _texture_cache.get(key)
    if cached:
        return cached
    data, w, h = build_rgba(rows, palette)
    texture = Texture.create(size=(w, h), colorfmt="rgba")
    texture.blit_buffer(data, colorfmt="rgba", bufferfmt="ubyte")
    texture.mag_filter = "nearest"   # pixels nítidos (retrô)
    texture.min_filter = "nearest"
    result = (texture, w * scale, h * scale)
    _texture_cache[key] = result
    return result


def clear_cache():
    _texture_cache.clear()
