"""combat.py - Sistema de combate 1x1: física, colisões, combos, KO, HUD.

Controles:
  PC (teclado):  A/D ou setas = mover | W/seta cima/espaço = pular
                 J ou Z = ataque | K ou X = especial | L ou C = dash
                 S ou seta baixo = defender | ESC = pausa
  Android: joystick virtual à esquerda + botões à direita.

Regras reais de dano: alcance (range), tempo de preparo (startup), janela
ativa (active), recarga (recovery). Defesa reduz dano a 15%. Energia
especial é ganha acertando e apanhando golpes. Empate no tempo: quem tem
mais vida vence.
"""
from kivy.clock import Clock
from kivy.graphics import Color, Rectangle, PushMatrix, PopMatrix, Rotate
from kivy.metrics import dp
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.uix.widget import Widget

import maps
from audio import audio
from characters import get_character, character_palette, active_mods
from game_state import character_data
from sprites import get_texture, CLASS_BASE

GRAVITY = 2200.0
JUMP_VY = 820.0
ROUND_TIME = 90
BLOCK_FACTOR = 0.15
SPRITE_H_FRAC = 0.30
BODY_HALF = 30.0


class PixelSprite(Widget):
    """Sprite pixelado com espelhamento, tint de dano e rotação (KO)."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.texture = None
        self.flip = False
        self.rotation = 0
        self.tint = (1, 1, 1, 1)
        self.size_hint = (None, None)

    def redraw(self):
        self.canvas.clear()
        if not self.texture:
            return
        u, v = self.texture.uvpos
        uw, vh = self.texture.uvsize
        u2, v2 = u + uw, v + vh
        tc = ([u2, v, u, v, u, v2, u2, v2] if self.flip
              else [u, v, u2, v, u2, v2, u, v2])
        with self.canvas:
            Color(*self.tint)
            if self.rotation:
                PushMatrix()
                Rotate(angle=self.rotation,
                       origin=(self.center_x, self.y))
                Rectangle(texture=self.texture, pos=self.pos,
                          size=self.size, tex_coords=tc)
                PopMatrix()
            else:
                Rectangle(texture=self.texture, pos=self.pos,
                          size=self.size, tex_coords=tc)


class Fighter:
    """Lógica de um lutador: estados, física, golpes, energia e combos."""

    def __init__(self, char_def, x, facing, char_id=None, is_player=False,
                 skin=None, boss=False):
        self.char = char_def
        self.char_id = char_id or char_def["id"]
        self.is_player = is_player
        self.boss = boss
        cd = character_data(self.char_id)
        mods = active_mods(self.char_id)
        lvl = cd["level"]

        self.max_hp = char_def["stats"]["hp"] + (lvl - 1) * 4 + \
            int(mods.get("hp_add", 0))
        self.max_energy = int(char_def["stats"]["energy"] *
                              (1 + mods.get("energy_mul", 0)))
        self.speed = char_def["stats"]["speed"] * \
            (1 + mods.get("speed_mul", 0))
        self.power = (char_def["stats"]["power"] *
                      (1 + (lvl - 1) * 0.02) *
                      (1 + mods.get("power_mul", 0)) *
                      (1 + mods.get("attack_mul", 0)))
        self.defense = min(0.45, char_def["stats"]["defense"] +
                           mods.get("defense_add", 0))
        self.energy_gain = 1.0 + mods.get("energy_gain_mul", 0)
        self.special_mul = 1.0 + mods.get("special_mul", 0)
        self.dash_cd_time = 0.9 * (1 - mods.get("dash_cd_mul", 0))

        self.hp = float(self.max_hp)
        self.energy = 30.0
        self.x = float(x)
        self.y = 0.0
        self.vx = 0.0
        self.vy = 0.0
        self.facing = facing
        self.state = "idle"
        self.state_time = 0.0
        self.on_ground = True
        self.gravity_mul = 1.0
        self.blocking = False
        self.attack = None
        self.attack_phase = ""
        self.hit_done = False
        self.is_special = False
        self.combo = 0
        self.combo_timer = 0.0
        self.combo_max = 0
        self.hurt_time = 0.0
        self.dash_time = 0.0
        self.dash_cd = 0.0
        self.ko = False
        self.skin = skin or cd.get("skin", "normal")
        self.palette = character_palette(char_def, self.skin)
        self.walk_frame = 0
        self.walk_timer = 0.0
        self.view = None
        self.last_hit_by = None

    # ------------------------------------------------------------- helpers

    @property
    def half_w(self):
        return BODY_HALF

    def pose(self):
        if self.ko:
            return "hurt"
        if self.state in ("attack", "special"):
            return "special" if self.is_special else "attack"
        if self.state == "hurt":
            return "hurt"
        if self.state == "dash":
            return "walk1"
        if self.blocking:
            return "block"
        if self.state == "jump":
            return "idle"
        if self.state == "walk":
            return "walk1" if self.walk_frame else "walk2"
        return "idle"

    def special_cost(self):
        return self.char["special"]["cost"]

    def can_act(self):
        return (not self.ko and self.hurt_time <= 0 and
                self.state not in ("attack", "special"))

    def take_damage(self, dmg, knockback, from_dir):
        """Aplica dano respeitando defesa/estado. (dano_real, defendido)"""
        if self.ko:
            return 0.0, False
        defended = (self.blocking and self.on_ground and
                    ((from_dir > 0 and self.facing < 0) or
                     (from_dir < 0 and self.facing > 0)))
        real = dmg
        if defended:
            real = dmg * BLOCK_FACTOR
        real = max(1.0, round(real * (1.0 - self.defense)))
        self.hp = max(0.0, self.hp - real)
        self.energy = min(self.max_energy,
                          self.energy + 6 * self.energy_gain)
        self.vx = knockback * from_dir
        self.combo = 0
        if defended:
            audio.play_sfx("block")
            self.vx *= 0.5
        else:
            audio.play_sfx("heavy" if dmg >= 12 else "hit")
            self.state = "hurt"
            self.hurt_time = 0.32 if dmg < 14 else 0.45
            self.attack = None
            self.blocking = False
        if self.hp <= 0:
            self.ko = True
            self.state = "ko"
            audio.play_sfx("ko")
        return real, defended

    # -------------------------------------------------------------- update

    def update(self, dt, opponent, arena_w, inp):
        self.state_time += dt
        self.combo_timer = max(0.0, self.combo_timer - dt)
        if self.combo_timer <= 0 and self.combo:
            self.combo_max = max(self.combo_max, self.combo)
            self.combo = 0
        self.dash_cd = max(0.0, self.dash_cd - dt)

        if self.hurt_time > 0:
            self.hurt_time -= dt
            if self.hurt_time <= 0 and not self.ko:
                self.state = "idle"

        # física vertical
        if not self.on_ground or self.vy > 0:
            self.vy -= GRAVITY * self.gravity_mul * dt
            self.y += self.vy * dt
            if self.y <= 0:
                self.y = 0
                self.vy = 0
                self.on_ground = True
                if self.state == "jump":
                    self.state = "idle"

        if self.ko:
            self.state = "ko"
            self._integrate(dt, arena_w)
            return

        if self.state in ("attack", "special"):
            self._update_attack(dt, opponent)
            self._integrate(dt, arena_w)
            return

        if self.hurt_time > 0:
            self._integrate(dt, arena_w)
            return

        if self.state == "dash":
            self.dash_time -= dt
            self.vx = self.facing * 560
            if self.dash_time <= 0:
                self.state = "idle"
            self._integrate(dt, arena_w)
            return

        self.blocking = bool(inp.get("block")) and self.on_ground
        if self.blocking:
            self.vx = 0
            self._integrate(dt, arena_w)
            return

        self.energy = min(self.max_energy, self.energy + 4 * dt)

        if inp.get("special") and self.energy >= self.special_cost():
            self._start_attack(special=True)
        elif inp.get("attack"):
            self._start_attack(special=False)
        elif inp.get("dash") and self.dash_cd <= 0 and self.on_ground:
            self.state = "dash"
            self.dash_time = 0.18
            self.dash_cd = self.dash_cd_time
            audio.play_sfx("dash")
        elif inp.get("jump") and self.on_ground:
            self.vy = JUMP_VY
            self.on_ground = False
            self.state = "jump"
            audio.play_sfx("jump")
        else:
            move = (1 if inp.get("right") else 0) - \
                   (1 if inp.get("left") else 0)
            if move != 0:
                if self.on_ground:
                    self.state = "walk"
                    self.walk_timer += dt
                    if self.walk_timer > 0.12:
                        self.walk_timer = 0
                        self.walk_frame = 1 - self.walk_frame
                self.vx = move * self.speed * \
                    (1 if self.on_ground else 0.8)
            else:
                if self.on_ground:
                    self.state = "idle"
                self.vx = 0

        if self.state in ("idle", "walk") and self.on_ground and \
                abs(opponent.x - self.x) > 8:
            self.facing = 1 if opponent.x > self.x else -1

        self._integrate(dt, arena_w)

    def _integrate(self, dt, arena_w):
        self.x += self.vx * dt
        if self.state == "hurt":
            self.vx *= 0.86
        elif self.state == "dash":
            self.vx *= 0.97
        else:
            self.vx = 0
        self.x = max(40.0, min(arena_w - 40.0, self.x))

    def _start_attack(self, special):
        data = self.char["special"] if special else self.char["attack"]
        self.state = "special" if special else "attack"
        self.state_time = 0
        self.attack = dict(data)
        self.attack_phase = "startup"
        self.is_special = special
        self.hit_done = False
        if special:
            self.energy -= self.special_cost()
            audio.play_sfx("special")

    def _update_attack(self, dt, opponent):
        atk = self.attack
        if self.attack_phase == "startup":
            self.vx = 0
            if self.state_time >= atk["startup"]:
                self.attack_phase = "active"
                self.state_time = 0
                if self.is_special and atk.get("projectile") and self.view:
                    self.view.spawn_projectile(self, atk)
                    self.hit_done = True
        elif self.attack_phase == "active":
            if not self.hit_done and not atk.get("projectile"):
                self.resolve_hit(opponent, atk)
            if self.state_time >= atk["active"]:
                self.attack_phase = "recovery"
                self.state_time = 0
        else:
            if self.state_time >= atk["recovery"]:
                self.state = "idle"
                self.attack = None

    def resolve_hit(self, opponent, atk):
        """Aplica dano se houver alcance/altura. Retorna (real, def) ou None."""
        dx = opponent.x - self.x
        adx = abs(dx)
        height_ok = ((self.y - opponent.y) < 70 and
                     (opponent.y - self.y) < 90)
        if (adx > atk["range"] + self.half_w + opponent.half_w or
                not height_ok or opponent.ko):
            return None
        self.hit_done = True
        dmg = atk["damage"] * self.power
        if self.is_special:
            dmg *= self.special_mul
        real, defended = opponent.take_damage(
            dmg, atk["knockback"], 1 if dx >= 0 else -1)
        self.energy = min(self.max_energy,
                          self.energy + 10 * self.energy_gain)
        if not defended:
            self.combo += 1
            self.combo_timer = 1.1
            self.combo_max = max(self.combo_max, self.combo)
        if self.view:
            self.view.on_damage(self, opponent, real, defended)
        return real, defended


class FightView(Widget):
    """Área do combate: cenário, sprites, HUD, entrada e loop do round."""

    def __init__(self, p1_id, p2_id, arena_id, difficulty, finish_callback,
                 boss=False, p2_name=None, p1_hp_frac=None, **kw):
        super().__init__(**kw)
        from kivy.core.window import Window
        self.char1 = get_character(p1_id)
        self.char2 = get_character(p2_id)
        self.arena = maps.get_arena(arena_id)
        self.difficulty = difficulty
        self.finish_callback = finish_callback
        self.is_boss_fight = boss
        self.paused = False
        self.finished = False
        self.time_left = float(ROUND_TIME)
        self.phase_time = 0.0
        self.round_stage = "intro"
        self.winner = None
        self.projectiles = []
        self.specials_landed = 0
        self.floaters = []
        self.hold = {}
        self.buffer = {}
        self.keys = set()
        self.joy_touch = None
        self.joy_origin = (0, 0)

        self.f1 = Fighter(self.char1, 200, 1, is_player=True)
        if p1_hp_frac is not None:
            # modos com vida compartilhada (sobrevivência/boss rush)
            self.f1.hp = max(1.0, self.f1.max_hp * min(1.0, p1_hp_frac))
        self.f2 = Fighter(self.char2, 900, -1, char_id=p2_id, boss=boss)
        gm = self.arena.get("gravity_mul", 1.0)
        self.f1.gravity_mul = gm
        self.f2.gravity_mul = gm
        if p2_name:
            self.p2_label = p2_name
        self.f1.view = self
        self.f2.view = self

        from enemy_ai import AIBrain
        self.brain = AIBrain(difficulty, self.char2, boss=boss)

        self.spr1 = PixelSprite()
        self.spr2 = PixelSprite()
        self.add_widget(self.spr1)
        self.add_widget(self.spr2)

        self.hud1 = self._label(dp(18), halign="left")
        self.hud2 = self._label(dp(18), halign="right")
        self.timer_label = self._label(dp(26))
        self.announce = self._label(dp(48))
        self.combo_label = self._label(dp(20), (1, 0.85, 0.3, 1),
                                       halign="left")
        for wdg in (self.hud1, self.hud2, self.timer_label, self.announce,
                    self.combo_label):
            self.add_widget(wdg)

        self._make_controls()

        try:
            self._keyboard = Window.request_keyboard(self._kb_closed, self)
            if self._keyboard:
                self._keyboard.bind(on_key_down=self._on_key_down,
                                    on_key_up=self._on_key_up)
        except Exception:
            self._keyboard = None

        self._upd = Clock.schedule_interval(self.update, 1 / 60)
        audio.play_music(self.arena["music"])

    # ------------------------------------------------------------- UI aux

    def _label(self, size, color=(1, 1, 1, 1), halign="center"):
        lbl = Label(font_size=size, bold=True, color=color, halign=halign)
        lbl.bind(size=lambda i, s: setattr(i, "text_size", s))
        return lbl

    def _make_controls(self):
        self.btn_attack = self._ctrl("ATK", "attack")
        self.btn_special = self._ctrl("ESP", "special")
        self.btn_jump = self._ctrl("PULO", "jump")
        self.btn_dash = self._ctrl("DASH", "dash")
        self.btn_block = self._ctrl("DEF", "block", hold=True)
        self.btn_pause = Button(text="||", size_hint=(None, None),
                                size=(dp(44), dp(44)), font_size=dp(18))
        self.btn_pause.bind(on_press=lambda *a: self.toggle_pause())
        for b in (self.btn_attack, self.btn_special, self.btn_jump,
                  self.btn_dash, self.btn_block, self.btn_pause):
            self.add_widget(b)
        self.layout_controls()

    def _ctrl(self, text, action, hold=False):
        btn = Button(text=text, size_hint=(None, None),
                     size=(dp(62), dp(62)), font_size=dp(12),
                     background_normal="",
                     background_color=(0.15, 0.15, 0.28, 0.85))
        if hold:
            btn.bind(on_touch_down=self._hold_down(action),
                     on_touch_up=self._hold_up(action))
        else:
            btn.bind(on_press=lambda inst, a=action: self.buffer.__setitem__(
                a, True))
        return btn

    def _hold_down(self, action):
        def handler(inst, touch):
            if inst.collide_point(*touch.pos):
                self.hold[action] = True
                return True
            return False
        return handler

    def _hold_up(self, action):
        def handler(inst, touch):
            self.hold[action] = False
            return False
        return handler

    def toggle_pause(self):
        if self.finished:
            return
        self.paused = not self.paused
        audio.play_sfx("click")
        self.parent.show_pause(self.paused) if self.parent else None

    def _kb_closed(self):
        self._keyboard = None

    def _on_key_down(self, keyboard, keycode, text, modifiers):
        self.keys.add(keycode[1])
        if keycode[1] == "escape":
            self.toggle_pause()

    def _on_key_up(self, keyboard, keycode):
        self.keys.discard(keycode[1])

    # ------------------------------------------------------------ entrada

    def on_touch_down(self, touch):
        if super().on_touch_down(touch):
            return True
        # joystick virtual: zona esquerda inferior da tela
        if touch.x < self.width * 0.45 and touch.y < self.height * 0.45:
            self.joy_touch = touch
            self.joy_origin = (touch.x, touch.y)
            return True
        return False

    def on_touch_move(self, touch):
        if touch is self.joy_touch:
            dx = touch.x - self.joy_origin[0]
            self.hold["left"] = dx < -dp(18)
            self.hold["right"] = dx > dp(18)
            return True
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        if touch is self.joy_touch:
            self.joy_touch = None
            self.hold["left"] = False
            self.hold["right"] = False
            return True
        return super().on_touch_up(touch)

    def _input_player(self):
        if self.round_stage != "fight" or self.f1.ko:
            return {}
        k = self.keys
        buf, self.buffer = self.buffer, {}
        return {
            "left": "a" in k or "left" in k or self.hold.get("left", False),
            "right": "d" in k or "right" in k or self.hold.get("right",
                                                               False),
            "jump": "w" in k or "up" in k or "space" in k or
                    buf.get("jump", False),
            "dash": "l" in k or "c" in k or buf.get("dash", False),
            "attack": "j" in k or "z" in k or buf.get("attack", False),
            "special": "k" in k or "x" in k or buf.get("special", False),
            "block": "s" in k or "down" in k or self.hold.get("block",
                                                              False),
        }

    def _input_ai(self):
        if self.round_stage != "fight" or self.f2.ko:
            return {}
        return self.brain.think(self.f2, self.f1, 1 / 60)

    # ------------------------------------------------------------- golpes

    def spawn_projectile(self, owner, atk):
        color = owner.palette.get("G", (255, 220, 120, 255))
        dmg = atk["damage"] * owner.power
        if owner.is_special:
            dmg *= owner.special_mul
        self.projectiles.append({
            "x": owner.x + owner.facing * 44,
            "y": owner.y + 60,
            "vx": owner.facing * 620,
            "dmg": dmg,
            "owner": owner,
            "kb": atk["knockback"],
            "color": color,
        })
        audio.play_sfx("projectile")

    def on_damage(self, attacker, defender, real, defended):
        """Apresentação do dano aplicado por golpe corpo-a-corpo."""
        if attacker.is_special and attacker is self.f1:
            self.specials_landed += 1
        gy = self.height * 0.16
        self._floater(defender.x, gy + defender.y + 130,
                      ("%d DEF" % real) if defended else str(int(real)))

    # -------------------------------------------------------------- loop

    def update(self, dt):
        dt = min(dt, 1 / 30)
        if self.paused or self.finished:
            return
        self.phase_time += dt
        self._update_floaters(dt)

        if self.round_stage == "intro":
            stages = [(1.0, "3"), (2.0, "2"), (3.0, "1")]
            for limit, text in stages:
                if self.phase_time < limit:
                    if self.announce.text != text:
                        self.announce.text = text
                        audio.play_sfx("count")
                    break
            else:
                self.announce.text = "LUTEM!"
                self.round_stage = "fight"
                self.phase_time = 0
                Clock.schedule_once(lambda *a: setattr(
                    self.announce, "text", ""), 0.7)
            self._draw()
            return

        if self.round_stage == "fight":
            self.time_left = max(0.0, self.time_left - dt)

        inp1 = self._input_player()
        inp2 = self._input_ai()

        self.f1.update(dt, self.f2, self.width, inp1)
        self.f2.update(dt, self.f1, self.width, inp2)
        self._separate_bodies()
        self._update_projectiles(dt)

        if self.round_stage == "fight":
            self.brain.observe(self.f2, self.f1)
            self._check_round_end()
        self._draw()

    def _separate_bodies(self):
        f1, f2 = self.f1, self.f2
        dx = f2.x - f1.x
        adx = abs(dx)
        if adx < BODY_HALF * 2 and not (f1.state == "dash" or
                                        f2.state == "dash") and not f1.ko \
                and not f2.ko:
            push = (BODY_HALF * 2 - adx) / 2 + 0.5
            s = 1 if dx >= 0 else -1
            f1.x = max(40, min(self.width - 40, f1.x - push * s))
            f2.x = max(40, min(self.width - 40, f2.x + push * s))

    def _check_round_end(self):
        if self.f1.hp <= 0 or self.f2.hp <= 0:
            self.round_stage = "ko"
            self.phase_time = 0
            self.winner = 1 if self.f2.hp <= 0 else 2
            self.announce.text = "K.O.!"
            Clock.schedule_once(self._finish, 1.8)
        elif self.time_left <= 0:
            self.round_stage = "ko"
            if self.f1.hp == self.f2.hp:
                self.winner = None
                self.announce.text = "EMPATE!"
            else:
                self.winner = 1 if self.f1.hp > self.f2.hp else 2
                self.announce.text = "TEMPO!"
            Clock.schedule_once(self._finish, 1.8)

    def _finish(self, *args):
        if self.finished:
            return
        self.finished = True
        self._upd.cancel()
        win = self.winner
        result_win = None if win is None else (win == 1)
        self.announce.text = ("VITÓRIA!" if result_win else
                              "DERROTA" if result_win is False else "EMPATE")
        audio.stop_music()
        audio.play_sfx("unlock" if result_win else "ko")
        result = {
            "win": result_win,
            "char_id": self.f1.char_id,
            "ko": self.f1.hp <= 0 or self.f2.hp <= 0,
            "combo_max": self.f1.combo_max,
            "specials": self.specials_landed,
            "p1_hp_frac": self.f1.hp / max(1, self.f1.max_hp),
            "time": round(ROUND_TIME - self.time_left, 1),
        }
        if self.finish_callback:
            self.finish_callback(result)
        if self.parent:
            self.parent.show_result(result)

    # ------------------------------------------------------------ desenho

    def _draw(self):
        w, h = self.width, self.height
        maps.draw_background(self, self.arena, w, h, Clock.time)
        gy = h * 0.16
        scale_h = h * SPRITE_H_FRAC
        for f, spr in ((self.f1, self.spr1), (self.f2, self.spr2)):
            base_map = CLASS_BASE[f.char["cls"]]
            tex, tw, th = get_texture(base_map, f.palette, f.pose(), 1)
            spr.texture = tex
            spr.size = (scale_h * tw / th, scale_h)
            spr.x = f.x - spr.width / 2
            spr.y = gy + f.y
            spr.flip = f.facing < 0
            spr.rotation = 90 if f.ko else 0
            spr.tint = (1, 0.5, 0.5, 1) if f.hurt_time > 0 and not f.ko \
                else (1, 1, 1, 1)
            spr.redraw()
        self.announce.center = (w / 2, h * 0.68)
        self._draw_projectiles()
        self._draw_hud()

    def _draw_projectiles(self):
        self.canvas.after.clear()
        with self.canvas.after:
            gy = self.height * 0.16
            for p in self.projectiles:
                c = p["color"]
                Color(c[0] / 255, c[1] / 255, c[2] / 255)
                Rectangle(pos=(p["x"] - 13, gy + p["y"]), size=(26, 14))
                Color(c[0] / 255, c[1] / 255, c[2] / 255, 0.35)
                Rectangle(pos=(p["x"] - 18, gy + p["y"] - 5), size=(36, 24))

    def _update_projectiles(self, dt):
        for p in list(self.projectiles):
            p["x"] += p["vx"] * dt
            target = self.f2 if p["owner"] is self.f1 else self.f1
            if not target.ko and abs(target.x - p["x"]) < target.half_w \
                    + 14 and p["y"] < target.y + 110:
                real, defended = target.take_damage(
                    p["dmg"], p["kb"], 1 if p["vx"] > 0 else -1)
                if p["owner"] is self.f1 and p["owner"].is_special:
                    self.specials_landed += 1
                self.projectiles.remove(p)
                gy = self.height * 0.16
                self._floater(p["x"], gy + p["y"] + 24,
                              ("%d DEF" % real) if defended
                              else str(int(real)))
                continue
            if p["x"] < -50 or p["x"] > self.width + 50:
                self.projectiles.remove(p)

    def _floater(self, x, y, text):
        lbl = Label(text=text, font_size=dp(15), bold=True,
                    color=(1, 0.9, 0.3, 1), size_hint=(None, None),
                    size=(dp(80), dp(20)))
        lbl.center_x = x
        lbl.top = y
        self.add_widget(lbl)
        self.floaters.append({"lbl": lbl, "life": 0.7})

    def _update_floaters(self, dt):
        for fl in list(self.floaters):
            fl["life"] -= dt
            fl["lbl"].top += 45 * dt
            if fl["life"] <= 0:
                self.remove_widget(fl["lbl"])
                self.floaters.remove(fl)

    def _draw_hud(self):
        w, h = self.width, self.height
        bar_w = w * 0.36
        with self.canvas.after:
            self._bar(dp(16), h - dp(34), bar_w, dp(18), self.f1.hp,
                      self.f1.max_hp, (0.2, 0.85, 0.25))
            self._bar(w - dp(16) - bar_w, h - dp(34), bar_w, dp(18),
                      self.f2.hp, self.f2.max_hp, (0.9, 0.25, 0.2))
            self._bar(dp(16), h - dp(54), bar_w * 0.7, dp(9),
                      self.f1.energy, self.f1.max_energy,
                      (0.25, 0.55, 1.0))
            self._bar(w - dp(16) - bar_w * 0.7, h - dp(54), bar_w * 0.7,
                      dp(9), self.f2.energy, self.f2.max_energy,
                      (1.0, 0.75, 0.2))
        self.hud1.text = self.char1["name"]
        self.hud1.pos = (dp(16), h - dp(30))
        self.hud1.width = bar_w
        self.hud2.text = getattr(self, "p2_label", None) or \
            self.char2["name"]
        self.hud2.pos = (w - dp(16) - bar_w, h - dp(30))
        self.hud2.width = bar_w
        self.timer_label.text = str(int(self.time_left + 0.5))
        self.timer_label.center_x = w / 2
        self.timer_label.top = h - dp(16)
        if self.f1.combo >= 2 and self.f1.combo_timer > 0:
            self.combo_label.text = "COMBO x%d" % self.f1.combo
            self.combo_label.pos = (dp(16), h * 0.6)
        else:
            self.combo_label.text = ""

    def _bar(self, x, y, w, hgt, val, mx, color):
        Color(0.05, 0.05, 0.08, 0.9)
        Rectangle(pos=(x, y), size=(w, hgt))
        frac = 0 if mx <= 0 else max(0.0, min(1.0, val / mx))
        Color(*color)
        Rectangle(pos=(x + 2, y + 2), size=((w - 4) * frac, hgt - 4))

    def layout_controls(self, *args):
        w, h = self.width, self.height
        b = dp(62)
        self.btn_attack.pos = (w - b * 1.15, h * 0.24)
        self.btn_special.pos = (w - b * 2.35, h * 0.12)
        self.btn_jump.pos = (w - b * 2.35, h * 0.38)
        self.btn_dash.pos = (w - b * 3.5, h * 0.24)
        self.btn_block.pos = (w - b * 1.15, h * 0.06)
        self.btn_pause.pos = (w - dp(52), h - dp(52))

    def on_size(self, *args):
        self.layout_controls()

    def close(self):
        if self._upd:
            self._upd.cancel()
        if self._keyboard:
            self._keyboard.release()


class CombatScreen(Screen):
    """Tela de combate + overlays de pausa e resultado."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.view = None
        self.actions = {}

    def setup(self, p1_id, p2_id, arena_id, difficulty, finish_callback,
              boss=False, p2_name=None, actions=None, p1_hp_frac=None):
        self.actions = actions or {}
        self._kwargs = dict(p1_id=p1_id, p2_id=p2_id, arena_id=arena_id,
                            difficulty=difficulty,
                            finish_callback=finish_callback, boss=boss,
                            p2_name=p2_name, actions=self.actions,
                            p1_hp_frac=p1_hp_frac)
        self.clear_widgets()
        if self.view:
            self.view.close()
        self.view = FightView(p1_id, p2_id, arena_id, difficulty,
                              finish_callback, boss=boss, p2_name=p2_name,
                              p1_hp_frac=p1_hp_frac)
        self.add_widget(self.view)
        audio.play_music(self.view.arena["music"])


    def _overlay(self, title, buttons):
        overlay = FloatLayout()
        shade = None

        def upd_shade(inst, size):
            if shade is None:
                return
            shade.pos = (0, 0)
            shade.size = size

        with overlay.canvas:
            Color(0, 0, 0, 0.72)
            shade = Rectangle(pos=(0, 0), size=overlay.size)
        overlay.bind(size=upd_shade)
        lbl = Label(text=title, font_size=dp(40), bold=True,
                    pos_hint={"center_x": 0.5, "center_y": 0.72})
        overlay.add_widget(lbl)
        y = 0.55
        for text, cb in buttons:
            btn = Button(text=text, size_hint=(0.45, 0.09),
                         pos_hint={"center_x": 0.5, "center_y": y},
                         background_normal="", bold=True,
                         background_color=(0.18, 0.16, 0.35, 0.95))
            btn.bind(on_press=lambda inst, f=cb: f())
            overlay.add_widget(btn)
            y -= 0.13
        return overlay

    def show_pause(self, paused):
        if not paused:
            for w in list(self.children):
                if isinstance(w, FloatLayout) and w is not self.view:
                    self.remove_widget(w)
            return
        overlay = self._overlay("PAUSA", [
            ("CONTINUAR", self.toggle_pause),
            ("REINICIAR COMBATE", self._restart),
            ("SAIR PARA O MENU", self._quit),
        ])
        self.add_widget(overlay)

    def toggle_pause(self, *a):
        if self.view:
            self.view.toggle_pause()

    def _restart(self, *a):
        self.setup(**getattr(self, "_kwargs", {}))

    def _quit(self, *a):
        if self.view:
            self.view.close()
        cb = self.actions.get("menu")
        if cb:
            cb()

    def show_result(self, result):
        buttons = []
        if result["win"] is not False and self.actions.get("next"):
            label, cb = self.actions["next"]
            buttons.append((label, cb))
        rematch = self.actions.get("rematch") or ("REVANCHE", self._restart)
        buttons.append((rematch[0], rematch[1]))
        buttons.append(("MENU", self._quit))
        title = ("VITÓRIA!" if result["win"] else
                 "DERROTA" if result["win"] is False else "EMPATE")
        overlay = self._overlay(title, buttons)
        self.add_widget(overlay)
