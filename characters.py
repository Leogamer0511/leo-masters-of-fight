"""characters.py - Personagens, classes, stats, golpes, skins, habilidades.

Classes: Guerreiro, Ninja, Mago, Robô, Dragão.
23 personagens (20 jogáveis + 3 chefões) + chefões da campanha (também lutáveis no VS).

Stats de combate (usados por combat.Fighter):
  hp       : vida máxima
  speed    : px/s de caminhada
  power    : multiplicador de dano
  defense  : multiplicador de redução de dano (0..0.4)
  energy   : energia especial máxima

Skins: normal, evoluída (nível 5), dourada (nível 10), lendária
(nível 15 + campanha completa). Sem aleatoriedade: o jogador vê exatamente
como desbloquear cada uma.
"""
from game_state import (character_data, has_skill, is_character_unlocked,
                        state)


def _hex(c):
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), 255)


def _palette(skin="normal", a="2E6FB7", b="1B3958", s="E8B58C", h="3A2A1A",
             w="B9C2CC", k="101418", e="F5F5F5", g="7FE3FF"):
    """Monta a paleta RGBA a partir de cores hex (por partes do corpo)."""
    A, B = _hex(a), _hex(b)
    if skin == "evolved":
        A = tuple(min(255, int(v * 1.25) + 15) for v in A[:3]) + (255,)
        B = tuple(min(255, int(v * 1.25)) for v in B[:3]) + (255,)
    elif skin == "gold":
        A = _hex("E8C34A")
        B = _hex("9A7318")
        w = "F5E08A"
    elif skin == "legendary":
        A = _hex("6C2BD9")
        B = _hex("2A0E5C")
        g = "FF6BF0"
        w = "F0F0FF"
    elif skin == "torneio":
        A = _hex("1C1C22")
        B = _hex("5A0E12")
        w = "B02020"
        g = "FF3B30"
    elif skin == "verao":
        A = _hex("1FB8A8")
        B = _hex("0E5E58")
        w = "FFE8B0"
        g = "7FFFE0"
    return {
        "K": _hex(k), "S": _hex(s), "H": _hex(h), "A": A, "B": B,
        "W": _hex(w), "E": _hex(e), "G": _hex(g),
    }


SKINS = ["normal", "evolved", "gold", "legendary", "torneio", "verao"]
SKIN_NAMES = {"normal": "Normal", "evolved": "Evoluída", "gold": "Dourada",
              "legendary": "Lendária", "torneio": "Torneio",
              "verao": "Verão"}

SKIN_UNLOCK = {
    "normal": ("Disponível", lambda cd: True),
    "evolved": ("Personagem nível 5", lambda cd: cd["level"] >= 5),
    "gold": ("Personagem nível 10", lambda cd: cd["level"] >= 10),
    "legendary": ("Nível 15 + Campanha completa",
                  lambda cd: cd["level"] >= 15 and
                  state()["campaign"].get("cleared", False)),
    "torneio": ("Vença um Torneio",
                lambda cd: state()["player"].get("tournament_wins",
                                                 0) >= 1),
    "verao": ("Melhor onda de Sobrevivência ≥ 5",
              lambda cd: state()["player"].get("survival_best", 0) >= 5),
}


def char_level_skin_unlock(char_id):
    cd = character_data(char_id)
    return {s: (SKIN_UNLOCK[s][0], SKIN_UNLOCK[s][1](cd)) for s in SKINS}


# Habilidades por classe — desbloqueiam no nível do personagem e são passivas.
CLASS_SKILLS = {
    "guerreiro": [
        {"id": "heavy", "name": "Golpe Pesado", "level": 2,
         "desc": "+15% de dano no ataque normal",
         "mods": {"attack_mul": 0.15}},
        {"id": "iron", "name": "Postura de Ferro", "level": 4,
         "desc": "+10% de defesa", "mods": {"defense_add": 0.10}},
        {"id": "rage", "name": "Fúria do Mestre", "level": 6,
         "desc": "+20% de dano e +20 de vida", "mods": {"power_mul": 0.20,
                                                        "hp_add": 20}},
    ],
    "ninja": [
        {"id": "swiftpaw", "name": "Pata Veloz", "level": 2,
         "desc": "+15% de velocidade", "mods": {"speed_mul": 0.15}},
        {"id": "shadow", "name": "Passo Sombrio", "level": 4,
         "desc": "Dash recarrega 30% mais rápido",
         "mods": {"dash_cd_mul": 0.30}},
        {"id": "mirage", "name": "Miragem", "level": 6,
         "desc": "+25% de velocidade e +15% de energia",
         "mods": {"speed_mul": 0.25, "energy_mul": 0.15}},
    ],
    "mago": [
        {"id": "focus", "name": "Foco Arcano", "level": 2,
         "desc": "+20% de ganho de energia", "mods": {"energy_gain_mul": 0.2}},
        {"id": "meteor", "name": "Meteoro", "level": 4,
         "desc": "+20% de dano especial", "mods": {"special_mul": 0.20}},
        {"id": "archmage", "name": "Arquimago", "level": 6,
         "desc": "+25% de dano especial e +30 de vida",
         "mods": {"special_mul": 0.25, "hp_add": 30}},
    ],
    "robo": [
        {"id": "plating", "name": "Blindagem", "level": 2,
         "desc": "+8% de defesa", "mods": {"defense_add": 0.08}},
        {"id": "core", "name": "Núcleo Estável", "level": 4,
         "desc": "+40 de vida", "mods": {"hp_add": 40}},
        {"id": "overdrive", "name": "Sobrecarga", "level": 6,
         "desc": "+15% de dano e +10% de defesa",
         "mods": {"attack_mul": 0.15, "defense_add": 0.10}},
    ],
    "dragao": [
        {"id": "scales", "name": "Escamas Duras", "level": 2,
         "desc": "+6% de defesa e +20 de vida",
         "mods": {"defense_add": 0.06, "hp_add": 20}},
        {"id": "breath", "name": "Hálito Feroz", "level": 4,
         "desc": "+15% de dano especial", "mods": {"special_mul": 0.15}},
        {"id": "elder", "name": "Dragão Ancião", "level": 6,
         "desc": "+15% de força e +40 de vida",
         "mods": {"power_mul": 0.15, "hp_add": 40}},
    ],
    "lutador": [
        {"id": "jab", "name": "Jab Rápido", "level": 2,
         "desc": "+15% de dano no ataque normal", "mods": {"attack_mul": 0.15}},
        {"id": "footwork", "name": "Jogo de Pés", "level": 4,
         "desc": "+18% de velocidade", "mods": {"speed_mul": 0.18}},
        {"id": "uppercut", "name": "Uppercut Devastador", "level": 6,
         "desc": "+25% de dano e dash mais rápido",
         "mods": {"power_mul": 0.25, "dash_cd_mul": 0.3}},
    ],
    "zumbi": [
        {"id": "carne", "name": "Carne Morta", "level": 2,
         "desc": "+40 de vida", "mods": {"hp_add": 40}},
        {"id": "pele", "name": "Pele Rígida", "level": 4,
         "desc": "+12% de defesa", "mods": {"defense_add": 0.12}},
        {"id": "fome", "name": "Fome Eterna", "level": 6,
         "desc": "+20% de dano e +30 de vida",
         "mods": {"power_mul": 0.20, "hp_add": 30}},
    ],
    "anjo": [
        {"id": "aurora", "name": "Aurora", "level": 2,
         "desc": "+25% de ganho de energia",
         "mods": {"energy_gain_mul": 0.25}},
        {"id": "bencao", "name": "Bênção Guardiã", "level": 4,
         "desc": "+10% de defesa", "mods": {"defense_add": 0.10}},
        {"id": "ascensao", "name": "Ascensão", "level": 6,
         "desc": "+20% de dano especial e +15 de energia",
         "mods": {"special_mul": 0.20, "energy_mul": 0.15}},
    ],
}


def active_mods(char_id):
    """Soma os mods das habilidades desbloqueadas do personagem."""
    from characters import CHARACTERS  # evita ciclo no import de módulo
    cdef = next(c for c in CHARACTERS if c["id"] == char_id)
    mods = {}
    for sk in CLASS_SKILLS[cdef["cls"]]:
        if has_skill(char_id, sk["id"]):
            for k, v in sk["mods"].items():
                mods[k] = mods.get(k, 0) + v
    return mods


def _char(id, name, cls, title, hp, speed, power, defense, energy,
          atk, spc, palette_raw, unlock, bio):
    return {
        "id": id, "name": name, "cls": cls, "title": title,
        "stats": {"hp": hp, "speed": speed, "power": power,
                  "defense": defense, "energy": energy},
        "attack": {
            "damage": atk[0], "range": atk[1], "startup": atk[2],
            "active": atk[3], "recovery": atk[4], "knockback": atk[5],
        },
        "special": {
            "name": spc[0], "damage": spc[1], "range": spc[2],
            "cost": spc[3], "startup": spc[4], "active": spc[5],
            "recovery": spc[6], "projectile": spc[7], "knockback": spc[8],
        },
        "palette_raw": palette_raw,
        "unlock": unlock,
        "bio": bio,
    }


def _unlock_free():
    return {"type": "free", "value": 0}


CHARACTERS = [
    # ------------------------------------------------------- GUERREIROS
    _char("garruk", "Garruk", "guerreiro", "O Punho de Ferro",
          120, 200, 1.0, 0.15, 100,
          (8, 95, 0.12, 0.10, 0.26, 140),
          ("Lâmina do Mestre", 18, 110, 40, 0.20, 0.12, 0.40, False, 220),
          dict(), _unlock_free(),
          "Equilibrado e direto. O primeiro Mestre que todo novato enfrenta."),
    _char("brenda", "Brenda", "guerreiro", "A Dota de Aço",
          130, 185, 1.05, 0.20, 95,
          (9, 90, 0.14, 0.10, 0.30, 150),
          ("Impacto Titânico", 20, 105, 45, 0.24, 0.12, 0.45, False, 260),
          dict(a="B04A3A", b="5A1E16", h="7A2A1A", s="F0C090"),
          {"type": "player_level", "value": 2},
          "Defesa sólida e golpes pesados de curto alcance."),
    _char("torvald", "Torvald", "guerreiro", "Sentinela do Norte",
          140, 170, 1.0, 0.28, 90,
          (8, 85, 0.15, 0.12, 0.34, 120),
          ("Muralha Viva", 17, 95, 50, 0.22, 0.14, 0.50, False, 180),
          dict(a="4A7A5A", b="22402C", h="C8C8C8", s="EDBB94"),
          {"type": "wins", "value": 3},
          "Lento, porém quase imóvel quando defende."),
    _char("kaira", "Kaira", "guerreiro", "Lâmina Dançante",
          110, 220, 1.05, 0.10, 105,
          (7, 100, 0.09, 0.08, 0.20, 130),
          ("Redemoinho", 16, 120, 40, 0.16, 0.10, 0.34, False, 240),
          dict(a="C77A2E", b="6A3A12", h="2A1A0E", s="D9A06C"),
          {"type": "character_level", "char": "garruk", "value": 3},
          "Guerreira ágil que transforma ritmo em vitória."),
    # ------------------------------------------------------------- NINJAS
    _char("shizu", "Shizu", "ninja", "Sombra do Vento",
          95, 265, 0.95, 0.08, 110,
          (6, 105, 0.08, 0.07, 0.16, 110),
          ("Corte Fantasma", 15, 115, 35, 0.14, 0.08, 0.28, False, 200),
          dict(a="2A2A3E", b="14141F", h="14141F", s="EBBE8E",
                   w="8A9AB5"),
          _unlock_free(),
          "Rápida e evasiva. Some antes de você reagir."),
    _char("hakuro", "Hakuro", "ninja", "Lâmina Silenciosa",
          100, 250, 1.0, 0.10, 105,
          (7, 100, 0.09, 0.08, 0.18, 120),
          ("Mil Cortes", 14, 110, 38, 0.12, 0.09, 0.30, False, 210),
          dict(a="5A2A4A", b="2A1020", h="101014", s="E4B58A"),
          {"type": "player_level", "value": 3},
          "Especialista em contra-ataques e esquivas."),
    _char("yumi", "Yumi", "ninja", "Flor da Noite",
          90, 280, 0.9, 0.06, 120,
          (6, 108, 0.07, 0.06, 0.14, 100),
          ("Chuva de Agulhas", 13, 150, 35, 0.12, 0.10, 0.26, True, 160),
          dict(a="8A3A5A", b="40182A", h="181018", s="F2C79E"),
          {"type": "character_level", "char": "shizu", "value": 3},
          "Ninja de longo alcance com agulhas energéticas."),
    _char("kenzo", "Kenzo", "ninja", "Punho Fantasma",
          105, 245, 1.05, 0.09, 110,
          (7, 102, 0.08, 0.08, 0.17, 125),
          ("Rajada Turbulenta", 16, 118, 36, 0.13, 0.08, 0.28, False, 220),
          dict(a="2E5A6E", b="16303C", h="101418", s="D9A878"),
          {"type": "campaign_stage", "value": 1},
          "Equilíbrio perfeito entre velocidade e dano."),
    # -------------------------------------------------------------- MAGOS
    _char("elara", "Elara", "mago", "Guardiã das Runas",
          85, 185, 1.15, 0.05, 130,
          (5, 130, 0.14, 0.08, 0.30, 90),
          ("Cometa Arcano", 24, 420, 45, 0.30, 0.10, 0.42, True, 200),
          dict(a="3A5AB5", b="1A2A5A", h="E8E4D8", s="F0C8A0",
                   w="B08CF0", g="7FD4FF"),
          _unlock_free(),
          "Prefere distância: projéteis arcanos devastadores."),
    _char("mordak", "Mordak", "mago", "O Corruptor",
          95, 170, 1.25, 0.08, 125,
          (6, 125, 0.16, 0.10, 0.34, 100),
          ("Prisão de Sombras", 26, 380, 50, 0.32, 0.12, 0.45, True, 220),
          dict(a="4A2A6E", b="20102E", h="181020", s="D9AE8C",
                   w="8A5AE8", g="C05AFF"),
          {"type": "player_level", "value": 4},
          "Magia sombria de alto dano, pouca mobilidade."),
    _char("lyra", "Lyra", "mago", "Voz da Tempestade",
          80, 195, 1.1, 0.04, 140,
          (5, 125, 0.12, 0.07, 0.26, 85),
          ("Trovão Duplo", 21, 440, 40, 0.26, 0.08, 0.36, True, 190),
          dict(a="2E7A6E", b="123A36", h="F0D98C", s="F2CDA6",
                   w="6FE8D8", g="A0FFE8"),
          {"type": "wins", "value": 6},
          "Conjura rápida; domina a arena com raios."),
    _char("vexis", "Vexis", "mago", "Olho do Abismo",
          90, 175, 1.2, 0.07, 135,
          (6, 128, 0.15, 0.09, 0.32, 95),
          ("Raio do Vazio", 27, 400, 48, 0.30, 0.10, 0.40, True, 230),
          dict(a="6E2A4A", b="30121E", h="101014", s="E0B090",
                   w="E85A8A", g="FF7AB0"),
          {"type": "campaign_stage", "value": 2},
          "Mago de elite com o especial mais doloroso do abismo."),
    # -------------------------------------------------------------- ROBÔS
    _char("unit7", "Unit-7", "robo", "Protetor Automático",
          135, 165, 1.0, 0.30, 95,
          (8, 88, 0.16, 0.12, 0.36, 130),
          ("Canhão de Plasma", 19, 380, 50, 0.28, 0.12, 0.44, True, 210),
          dict(a="5A7A8A", b="2A3A44", h="8A9AAA", s="8A9AAA",
                   w="E8B84A", e="7FE3FF", g="7FE3FF"),
          _unlock_free(),
          "Resistente e defensivo: feito para aguentar pancada."),
    _char("ironclad", "Ironclad", "robo", "Máquina de Guerra",
          155, 145, 1.05, 0.36, 85,
          (9, 80, 0.18, 0.14, 0.40, 150),
          ("Martelo Hidráulico", 22, 95, 55, 0.30, 0.14, 0.50, False, 250),
          dict(a="7A4A3A", b="3A221A", h="9A6A5A", s="9A6A5A",
                   w="C8C8C8", e="FF8A4A", g="FFB06B"),
          {"type": "player_level", "value": 5},
          "Blindagem pesada; cada passo treme o chão."),
    _char("volt", "Volt", "robo", "Circuito Vivo",
          110, 215, 1.0, 0.16, 120,
          (7, 96, 0.11, 0.09, 0.24, 120),
          ("Descarga Elétrica", 18, 400, 45, 0.24, 0.10, 0.36, True, 200),
          dict(a="3A6A8A", b="1A3040", h="5A8AAA", s="5A8AAA",
                   w="F0E84A", e="F0E84A", g="FFF07A"),
          {"type": "character_level", "char": "unit7", "value": 4},
          "Robô veloz que corre o campo com eletricidade."),
    _char("titan9", "Titan-9", "robo", "Última Linha",
          165, 135, 1.1, 0.40, 90,
          (10, 78, 0.20, 0.14, 0.44, 160),
          ("Núcleo Detonante", 24, 100, 55, 0.34, 0.16, 0.52, False, 280),
          dict(a="4A5A4A", b="222C22", h="6A7A6A", s="6A7A6A",
                   w="B04A3A", e="A0FF6A", g="B0FF8A"),
          {"type": "campaign_stage", "value": 3},
          "A fortaleza de aço. Derrube-o ou seja derrubado."),
    # ------------------------------------------------------------- DRAGÕES
    _char("ignis", "Ignis", "dragao", "Fôlego de Brasa",
          125, 190, 1.15, 0.14, 110,
          (9, 92, 0.15, 0.10, 0.30, 160),
          ("Jato Infernal", 23, 300, 48, 0.26, 0.14, 0.40, True, 240),
          dict(a="C84A2A", b="5A1A0E", h="8A2A12", s="E88A5A",
                   w="F0C04A", g="FFB06B"),
          _unlock_free(),
          "Ofensivo e poderoso; o hálito derrete defesas."),
    _char("glacius", "Glacius", "dragao", "Alma de Gelo",
          120, 200, 1.1, 0.16, 115,
          (9, 94, 0.14, 0.10, 0.28, 150),
          ("Sopro Congelante", 21, 320, 46, 0.24, 0.14, 0.38, True, 220),
          dict(a="4A8AC8", b="1A3A5A", h="8AC8E8", s="D8E8F0",
                   w="C8F0FF", g="A0E8FF"),
          {"type": "player_level", "value": 6},
          "Dragão glacial: calma letal e asas afiadas."),
    _char("furyx", "Furyx", "dragao", "Fúria Escarlate",
          135, 205, 1.2, 0.12, 115,
          (10, 96, 0.16, 0.11, 0.30, 175),
          ("Tempestade de Garras", 25, 115, 50, 0.24, 0.16, 0.42, False, 260),
          dict(a="8A2A3A", b="3A0E18", h="5A1A24", s="E89A7A",
                   w="F05A5A", g="FF8A8A"),
          {"type": "wins", "value": 10},
          "O dragão mais agressivo já registrado nos torneios."),
    _char("noxarion", "Noxarion", "dragao", "Dragão do Eclipse",
          140, 195, 1.25, 0.18, 120,
          (10, 94, 0.17, 0.12, 0.32, 180),
          ("Eclipse Devorador", 28, 340, 52, 0.28, 0.16, 0.46, True, 280),
          dict(a="3A2A5A", b="160E28", h="5A4A7A", s="B89AC8",
                   w="C05AFF", g="FF6BF0"),
          {"type": "campaign_stage", "value": 6},
          "Lenda alada que escurece o céu das arenas."),
    # ----------------------------------------------------------- LUTADORES
    _char("dante", "Dante", "lutador", "Punhos de Aço",
          105, 235, 0.95, 0.10, 105,
          (5, 80, 0.06, 0.06, 0.14, 90),
          ("Rajada de Golpes", 17, 90, 35, 0.14, 0.10, 0.30, False, 240),
          dict(a="B03030", b="30201A", h="1A1A1A", s="E8B58C",
               w="F0F0F0"),
          _unlock_free(),
          "Boxeador de combos curtos: jabs rápidos a queima-roupa."),
    _char("rocco", "Rocco", "lutador", "O Invicto",
          115, 220, 1.05, 0.14, 100,
          (6, 78, 0.08, 0.07, 0.16, 100),
          ("Gancho Demolidor", 19, 85, 40, 0.18, 0.10, 0.34, False, 280),
          dict(a="8A6A2A", b="3A2A14", h="2A1A0E", s="D9A06C",
               w="E8C34A"),
          {"type": "player_level", "value": 3},
          "Campeão invicto: troca de golpes como ninguém."),
    # ------------------------------------------------------------- ZUMBIS
    _char("grom", "Grom", "zumbi", "O Que Caminha",
          160, 135, 1.0, 0.28, 85,
          (10, 85, 0.20, 0.12, 0.38, 160),
          ("Mordida Amaldiçoada", 22, 95, 50, 0.26, 0.14, 0.55, False, 300),
          dict(a="5A6A4A", b="3A4032", h="4A5A3A", s="8FA07A",
               w="6A7A5A", e="FF4444"),
          _unlock_free(),
          "Vida enorme e passos lentos: chegue perto e não deixe escapar."),
    _char("morgana", "Morgana", "zumbi", "Noiva Pálida",
          145, 150, 1.1, 0.22, 95,
          (9, 90, 0.18, 0.11, 0.34, 150),
          ("Grito do Além", 20, 380, 48, 0.24, 0.12, 0.50, True, 160),
          dict(a="6A5A7A", b="2A2030", h="C8C8D8", s="B8C8A8",
               w="9A8AB5", g="C0A0FF"),
          {"type": "wins", "value": 6},
          "Sussurros que rasgam a alma de longe."),
    # --------------------------------------------------------------- ANJOS
    _char("seraph", "Seraph", "anjo", "A Luz Vigente",
          100, 215, 0.9, 0.12, 125,
          (7, 100, 0.10, 0.08, 0.22, 120),
          ("Luz Julgadora", 16, 420, 45, 0.22, 0.10, 0.40, True, 140),
          dict(a="F0E6C8", b="C8B880", h="F5EFA0", s="F0C8A0",
               w="FFFFFF", g="FFEE88"),
          _unlock_free(),
          "Energia abundante: defenda, carregue e julgue de longe."),
    _char("lumen", "Lumen", "anjo", "Guardião do Portal",
          110, 200, 1.0, 0.16, 115,
          (8, 105, 0.12, 0.09, 0.26, 130),
          ("Chama Celeste", 18, 400, 50, 0.26, 0.12, 0.44, True, 180),
          dict(a="D8E8F8", b="8AA8C8", h="F0F8FF", s="F0D8B8",
               w="E8F4FF", g="6FD4FF"),
          {"type": "campaign_stage", "value": 3},
          "Sentinela celestial entre o céu e a arena."),
    # ------------------------------------------------- CHEFÕES DA CAMPANHA
    _char("mestre_sombra", "Mestre Sombra", "ninja", "CHEFÃO: Fase 2",
          130, 260, 1.2, 0.15, 130,
          (8, 104, 0.10, 0.09, 0.20, 130),
          ("Dança das Mil Sombras", 20, 130, 40, 0.14, 0.10, 0.30, True, 200),
          dict(a="181820", b="08080C", h="000000", s="8A8A96",
                   w="5A5A6E", e="FF4A4A", g="FF4A4A"),
          {"type": "campaign_stage", "value": 1},
          "Rival de Shizu. Apare e desapareça nunca foi tão literal."),
    _char("grao_mestre", "Grão-Mestre Otto", "guerreiro", "CHEFÃO: Fase 4",
          150, 200, 1.2, 0.25, 110,
          (10, 96, 0.14, 0.11, 0.28, 170),
          ("Julgamento do Mestre", 24, 120, 45, 0.22, 0.12, 0.40, False, 260),
          dict(a="8A6A2A", b="4A3610", h="D8D8D8", s="E0B088",
                   w="F0D98C", g="FFD86B"),
          {"type": "campaign_stage", "value": 3},
          "Fundador da Arena Masters. Ninguém vence Otto há 20 anos."),
    _char("omega", "OMEGA", "robo", "CHEFÃO FINAL",
          180, 185, 1.3, 0.32, 140,
          (11, 90, 0.16, 0.13, 0.34, 180),
          ("Aniquilação Total", 30, 380, 55, 0.28, 0.14, 0.48, True, 300),
          dict(a="2A2A2E", b="101014", h="4A4A52", s="4A4A52",
                   w="FF3A3A", e="FF3A3A", g="FF3A3A"),
          {"type": "campaign_stage", "value": 7},
          "A máquina definitiva. Fases múltiplas. Estratégia mutável."),
]


def get_character(char_id):
    for c in CHARACTERS:
        if c["id"] == char_id:
            return c
    raise KeyError("Personagem desconhecido: %s" % char_id)


def character_palette(char_def, skin="normal"):
    """Paleta efetiva (RGBA) do personagem com a skin escolhida."""
    return _palette(skin, **char_def["palette_raw"])


def is_unlocked(char_def):
    return is_character_unlocked(char_def)


def skills_of(char_def):
    return CLASS_SKILLS[char_def["cls"]]


def skill_available(char_id, skill):
    """Habilidade desbloqueável quando o personagem atinge o nível."""
    return character_data(char_id)["level"] >= skill["level"]
