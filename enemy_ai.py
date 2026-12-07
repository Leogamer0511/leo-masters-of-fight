"""enemy_ai.py - IA dos oponentes: 4 dificuldades + personalidade por classe.

A IA decide com base em: distância, vida própria e do oponente, energia,
estado do jogador (atacando/vulnerável) e fase do combate (chefões).

Dificuldades:
  easy   - reage devagar, ataca pouco, quase não defende
  normal - persegue, ataca no alcance, defende/esquiva às vezes, usa especial
  hard   - combos, contra-ataques, esquivas estratégicas
  boss   - fases de combate, combos elaborados, especiais constantes
"""
import random

PERSONALITY = {
    "guerreiro": {"keep_dist": 90, "aggr": 0.75, "evade": 0.15},
    "ninja": {"keep_dist": 130, "aggr": 0.6, "evade": 0.5},
    "mago": {"keep_dist": 360, "aggr": 0.45, "evade": 0.35},
    "robo": {"keep_dist": 100, "aggr": 0.5, "evade": 0.1},
    "dragao": {"keep_dist": 100, "aggr": 0.9, "evade": 0.2},
    "lutador": {"keep_dist": 70, "aggr": 0.85, "evade": 0.2},
    "zumbi": {"keep_dist": 80, "aggr": 0.55, "evade": 0.05},
    "anjo": {"keep_dist": 240, "aggr": 0.6, "evade": 0.3},
}

DIFFICULTY = {
    "easy": {"interval": 0.55, "aggr": 0.35, "block": 0.08, "dash": 0.05,
             "special": 0.15, "combo": 0.0, "punish": 0.05},
    "normal": {"interval": 0.32, "aggr": 0.6, "block": 0.25, "dash": 0.15,
               "special": 0.45, "combo": 0.2, "punish": 0.25},
    "hard": {"interval": 0.18, "aggr": 0.8, "block": 0.4, "dash": 0.3,
             "special": 0.65, "combo": 0.55, "punish": 0.55},
    "boss": {"interval": 0.12, "aggr": 0.95, "block": 0.45, "dash": 0.35,
             "special": 0.8, "combo": 0.75, "punish": 0.7},
}


class AIBrain:
    """Controla um Fighter via dicionário de entrada (mesmo formato humano)."""

    def __init__(self, difficulty, char_def, boss=False):
        self.difficulty = "boss" if boss else difficulty
        self.cfg = dict(DIFFICULTY[self.difficulty])
        self.persona = PERSONALITY[char_def["cls"]]
        self.char_def = char_def
        self.boss = boss
        self.t = 0.0
        self.move = 0
        self.want_attack = False
        self.want_special = False
        self.want_block = False
        self.want_dash = False
        self.want_jump = False
        self.phase = 1
        self.opp_history = []
        self.special_mul = 1.0

    # ------------------------------------------------------------- fases

    def update_phases(self, me, opp):
        self.observe(me, opp)

    def observe(self, me, opp):
        """Atualiza fase do chefão e histórico do oponente."""
        self.opp_history.append({"state": opp.state, "hurt": opp.hurt_time,
                                 "dist": abs(opp.x - me.x)})
        if len(self.opp_history) > 60:
            self.opp_history.pop(0)
        if self.boss:
            frac = me.hp / me.max_hp
            new_phase = 1 if frac > 0.66 else 2 if frac > 0.33 else 3
            if new_phase != self.phase:
                self.phase = new_phase
                self._apply_phase(me)

    def _apply_phase(self, me):
        """Chefão muda de estratégia conforme a vida."""
        if self.phase == 2:
            self.cfg["interval"] *= 0.8
            self.cfg["aggr"] = min(1.0, self.cfg["aggr"] + 0.1)
            self.cfg["special"] = min(1.0, self.cfg["special"] + 0.15)
            self.special_mul = 1.15
            me.power *= 1.15
        elif self.phase == 3:
            self.cfg["interval"] *= 0.7
            self.cfg["aggr"] = 1.0
            self.cfg["special"] = 1.0
            self.cfg["combo"] = 0.9
            self.cfg["block"] = 0.3
            self.special_mul = 1.3
            me.power *= 1.13
            me.dash_cd_time *= 0.6   # chefão acelera o dash na fase final

    # ------------------------------------------------------------- decisões

    def think(self, me, opp, dt):
        """Retorna o dicionário de entrada para o Fighter deste frame."""
        self.t += dt
        inp = {"left": self.move < 0, "right": self.move > 0,
               "jump": self.want_jump, "dash": self.want_dash,
               "attack": self.want_attack, "special": self.want_special,
               "block": self.want_block}
        # ações são "bordas": consome após um frame de uso
        self.want_attack = self.want_special = False
        self.want_dash = self.want_jump = False

        if me.ko or opp.ko:
            self.move = 0
            self.want_block = False
            return inp

        if self.t < self.cfg["interval"]:
            self.want_block = self._holding_block(me, opp)
            return inp
        self.t = 0.0

        dist = abs(opp.x - me.x)
        direction = 1 if opp.x > me.x else -1
        keep = self.persona["keep_dist"]
        aggr = min(1.0, self.cfg["aggr"] * (1 + 0.35 * (self.phase - 1))
                   if self.boss else self.cfg["aggr"])
        low_hp = me.hp < me.max_hp * 0.3
        opp_attacking = opp.state in ("attack", "special") and \
            opp.attack_phase == "startup"
        opp_vulnerable = opp.hurt_time > 0 or not opp.on_ground

        # reação a golpe do jogador: defender ou esquivar
        if opp_attacking and dist < 200:
            r = random.random()
            if r < self.cfg["block"]:
                self.want_block = True
                self.move = 0
                return inp
            if r < self.cfg["block"] + self.cfg["dash"]:
                self.want_dash = True
                self.move = -direction   # esquiva para trás
                return inp

        # punir jogador vulnerável (contra-ataque / combo)
        if opp_vulnerable and dist < me.char["attack"]["range"] + 60:
            if random.random() < self.cfg["punish"] + self.cfg["combo"]:
                self.want_attack = True
                self.move = 0
                return inp

        # especial: se energia cheia e situação apropriada
        cost = me.char["special"]["cost"]
        if me.energy >= cost and random.random() < self.cfg["special"] * \
                (1.2 if low_hp else 1.0):
            sp = me.char["special"]
            if sp["projectile"] and dist < sp["range"]:
                self.want_special = True
                self.move = 0
                return inp
            if not sp["projectile"] and dist < sp["range"] * 0.9:
                self.want_special = True
                self.move = 0
                return inp

        # aproximar / recuar conforme personalidade
        if dist > keep + 40:
            self.move = direction
            self.want_block = False
            if self.persona["evade"] > 0.3 and dist > 260 and \
                    random.random() < self.cfg["dash"]:
                self.want_dash = True
        elif dist < keep * 0.55:
            if random.random() < self.persona["evade"] * 0.5:
                self.move = -direction
            elif random.random() < aggr:
                self.move = direction
                self.want_attack = True
            else:
                self.move = 0
        else:
            # no alcance: atacar conforme agressividade
            self.move = 0
            if random.random() < aggr:
                self.want_attack = True
            elif random.random() < self.cfg["block"] * 0.5:
                self.want_block = True
            else:
                self.move = random.choice((-1, 0, 1))

        # ninja/esquivas ocasionais mesmo fora de perigo
        if random.random() < self.cfg["dash"] * 0.3:
            self.want_dash = True
        if low_hp and random.random() < self.cfg["dash"] * 0.4:
            self.move = -direction   # recupera distância com vida baixa

        self.want_block = self._holding_block(me, opp)
        return inp

    def _holding_block(self, me, opp):
        if not me.on_ground:
            return False
        dist = abs(opp.x - me.x)
        if opp.state in ("attack", "special") and dist < 180:
            return random.random() < self.cfg["block"] * 2
        return self.want_block
