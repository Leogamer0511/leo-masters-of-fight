"""menus.py - Telas de menu: principal, personagem, arena, campanha,
ranking e configurações (com opções de áudio).
"""
from kivy.metrics import dp
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.slider import Slider
from kivy.uix.switch import Switch
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image
from kivy.uix.modalview import ModalView

from audio import audio
from characters import (CHARACTERS, get_character, character_palette,
                        skills_of, char_level_skin_unlock, SKINS, SKIN_NAMES)
from game_state import (state, save, character_data,
                        is_character_unlocked, unlock_condition_text,
                        unlock_skill, has_skill, set_skin,
                        ensure_daily_missions)
import maps
from sprites import get_texture, CLASS_BASE

ACCENT = (0.35, 0.25, 0.65, 0.95)
ACCENT2 = (0.15, 0.45, 0.55, 0.95)
BG = (0.07, 0.07, 0.12, 1)

DIFF_LABELS = {"easy": "FÁCIL", "normal": "NORMAL", "hard": "DIFÍCIL",
               "boss": "CHEFÃO"}


def retro_btn(text, cb, height=None, width=None, color=ACCENT,
              size_hint=(1, None), font_size=None):
    height = dp(52) if height is None else height
    font_size = dp(18) if font_size is None else font_size
    btn = Button(text=text, size_hint=size_hint, height=height,
                 background_normal="", bold=True, font_size=font_size,
                 background_color=color)
    if width is not None:
        btn.width = width
    btn.bind(on_press=lambda *a: (audio.play_sfx("click"), cb()))
    return btn


def title_label(text, size=None):
    size = dp(30) if size is None else size
    lbl = Label(text=text, font_size=size, bold=True, color=(1, 0.9, 0.3, 1))
    lbl.bind(size=lambda i, s: setattr(i, "text_size", (s[0], None)))
    return lbl


def info_label(text, size=None):
    size = dp(14) if size is None else size
    lbl = Label(text=text, font_size=size, color=(0.85, 0.85, 0.9, 1),
                halign="left")
    lbl.bind(size=lambda i, s: setattr(i, "text_size", s))
    return lbl


def app():
    from kivy.app import App
    return App.get_running_app()


def sprite_image(char_def, skin="normal", height=None):
    height = dp(120) if height is None else height
    tex, tw, th = get_texture(CLASS_BASE[char_def["cls"]],
                              character_palette(char_def, skin), "idle", 1)
    img = Image(texture=tex, size_hint=(None, None),
                size=(height * tw / th, height), allow_stretch=True)
    img.mag_filter = "nearest"
    return img


# =========================================================== MENU PRINCIPAL

class MainMenuScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        layout = BoxLayout(orientation="vertical", padding=dp(24),
                           spacing=dp(8))
        with layout.canvas:
            from kivy.graphics import Color, Rectangle
            Color(*BG)
            self._bg = Rectangle(pos=layout.pos, size=layout.size)
        layout.bind(pos=lambda i, p: setattr(self._bg, "pos", p),
                    size=lambda i, s: setattr(self._bg, "size", s))

        layout.add_widget(title_label("MASTERS OF FIGHT", dp(44)))
        layout.add_widget(info_label("O torneio dos grandes mestres",
                                     dp(14)))

        grid = GridLayout(cols=2, spacing=dp(8), size_hint_y=None,
                          padding=(0, dp(10)))
        grid.bind(minimum_height=grid.setter("height"))

        items = [
            ("LUTAR", lambda: app().open_screen("arena_select")),
            ("CAMINHO DOS MESTRES", lambda: app().open_screen("campaign")),
            ("TORNEIO", lambda: app().open_screen("tournament")),
            ("MISSÕES DIÁRIAS", lambda: app().open_screen("daily")),
            ("SOBREVIVÊNCIA",
             lambda: app().open_arena_select("survival")),
            ("SELECIONAR PERSONAGEM", self._go_char_select),
            ("PERFIL", lambda: app().open_screen("profile")),
            ("AMIGOS", lambda: app().open_screen("friends")),
            ("CLUBES", lambda: app().open_screen("clubs")),
            ("RANKING", lambda: app().open_screen("ranking")),
            ("CONFIGURAÇÕES", lambda: app().open_screen("settings")),
            ("OPÇÕES DE ÁUDIO", lambda: app().open_screen("settings")),
        ]
        for text, cb in items:
            grid.add_widget(retro_btn(text, cb, color=ACCENT))

        # Boss Rush: desbloqueia ao completar a Campanha
        self._grid = grid
        self._boss_rush_locked_btn = None
        if self._boss_rush_unlocked():
            grid.add_widget(self._boss_rush_button())
        else:
            self._boss_rush_locked_btn = Button(
                text="BOSS RUSH 🔒 (complete a Campanha)",
                size_hint=(1, None), height=dp(52),
                disabled=True, background_normal="",
                bold=True, font_size=dp(14))
            grid.add_widget(self._boss_rush_locked_btn)

        layout.add_widget(grid)
        self.char_line = info_label("", dp(13))
        layout.add_widget(self.char_line)
        self.add_widget(layout)
        self.bind(on_pre_enter=lambda *a: self._refresh())

    def _boss_rush_unlocked(self):
        return state()["player"].get("boss_rush_cleared") or \
            state()["campaign"].get("cleared")

    def _boss_rush_button(self):
        return retro_btn("BOSS RUSH", lambda: app().start_boss_rush(),
                         color=(0.6, 0.2, 0.2, 0.95))

    def _refresh(self):
        audio.play_music("menu")
        s = state()
        cid = s["selected_character"]
        try:
            c = get_character(cid)
            cd = character_data(cid)
            self.char_line.text = (
                "Lutador: %s (%s)  |  Nível %d  |  Skin: %s" %
                (c["name"], c["cls"].title(), cd["level"],
                 SKIN_NAMES[cd["skin"]]))
        except KeyError:
            self.char_line.text = "Lutador não encontrado"
        if self._boss_rush_unlocked() and \
                self._boss_rush_locked_btn is not None and \
                self._boss_rush_locked_btn.parent:
            self._grid.remove_widget(self._boss_rush_locked_btn)
            self._grid.add_widget(self._boss_rush_button())
            self._boss_rush_locked_btn = None

    def _go_char_select(self):
        app().open_char_select(mode="menu")


# ========================================================= SELEÇÃO DE ARENA

class ArenaSelectScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.mode = "vs"
        layout = BoxLayout(orientation="vertical", padding=dp(20),
                           spacing=dp(10))
        self.title = title_label("ESCOLHA A ARENA", dp(28))
        layout.add_widget(self.title)
        grid = GridLayout(cols=1, spacing=dp(8), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        for a in maps.ARENAS:
            btn = retro_btn("%s — %s" % (a["name"], a["desc"]),
                            lambda aa=a: self._pick(aa), height=dp(56),
                            color=ACCENT2)
            grid.add_widget(btn)
        scroll = ScrollView()
        scroll.add_widget(grid)
        layout.add_widget(scroll)
        layout.add_widget(retro_btn("VOLTAR",
                                    lambda: app().open_screen("menu"),
                                    height=dp(44)))
        self.add_widget(layout)
        self.bind(on_pre_enter=lambda *a: self._refresh_mode())

    def _refresh_mode(self):
        self.title.text = "ESCOLHA A ARENA — SOBREVIVÊNCIA" \
            if self.mode == "survival" else "ESCOLHA A ARENA"

    def _pick(self, arena):
        if self.mode == "survival":
            app().start_survival(arena["id"])
            return
        cid = state()["selected_character"]
        app().start_vs(cid, arena["id"])


# ==================================================== SELEÇÃO DE PERSONAGEM

class CharacterSelectScreen(Screen):
    """Grade com todos os personagens, skins, stats e habilidades."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.mode = "menu"
        self.selected = None
        self.root_layout = BoxLayout(orientation="vertical", padding=dp(16),
                                     spacing=dp(8))
        self.add_widget(self.root_layout)
        self.bind(on_pre_enter=lambda *a: self._rebuild())

    def _rebuild(self):
        rl = self.root_layout
        rl.clear_widgets()
        header = BoxLayout(size_hint_y=None, height=dp(40))
        header.add_widget(title_label(
            "SELECIONAR PERSONAGEM", dp(24)))
        rl.add_widget(header)

        body = BoxLayout(spacing=dp(10))
        # grade de personagens
        grid = GridLayout(cols=4, spacing=dp(6), size_hint=(0.62, 1),
                          size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        for c in CHARACTERS:
            unlocked = is_character_unlocked(c)
            cd = character_data(c["id"])
            label = "%s\n%s Nv%d" % (c["name"], c["cls"][:4].upper(),
                                     cd["level"]) if unlocked else \
                "%s\n🔒 %s" % (c["name"],
                               unlock_condition_text(c)[:18])
            btn = Button(text=label, size_hint_y=None, height=dp(64),
                         font_size=dp(11), bold=True, background_normal="",
                         background_color=(0.12, 0.35, 0.2, 0.9)
                         if unlocked else (0.2, 0.2, 0.2, 0.9))
            btn.bind(on_press=lambda inst, cc=c, u=unlocked:
                     self._select(cc, u))
            grid.add_widget(btn)
        scroll = ScrollView()
        scroll.add_widget(grid)
        body.add_widget(scroll)

        # painel de detalhes
        self.detail = BoxLayout(orientation="vertical", spacing=dp(6),
                                size_hint=(0.38, 1))
        body.add_widget(self.detail)
        rl.add_widget(body)
        rl.add_widget(retro_btn("VOLTAR", lambda: app().open_screen("menu"),
                                height=dp(44)))
        if self.selected:
            self._show_detail(self.selected)
        else:
            first = next(c for c in CHARACTERS if is_character_unlocked(c))
            self._select(first, True)

    def _select(self, char_def, unlocked):
        self.selected = char_def
        self.unlocked = unlocked
        self._show_detail(char_def)

    def _show_detail(self, c):
        d = self.detail
        d.clear_widgets()
        unlocked = is_character_unlocked(c)
        cd = character_data(c["id"])
        d.add_widget(title_label(c["name"], dp(22)))
        d.add_widget(info_label("%s — %s" % (c["cls"].title(), c["title"]),
                                dp(13)))
        d.add_widget(sprite_image(c, cd["skin"], dp(90)))
        st = c["stats"]
        d.add_widget(info_label(
            "VIDA %d | VEL %d | FOR %.2f | DEF %.0f%% | EN %d" %
            (st["hp"], st["speed"], st["power"], st["defense"] * 100,
             st["energy"]), dp(12)))
        d.add_widget(info_label("Especial: %s (dano %d, energia %d)" %
                                (c["special"]["name"],
                                 c["special"]["damage"],
                                 c["special"]["cost"]), dp(12)))
        if not unlocked:
            d.add_widget(info_label("🔒 " + unlock_condition_text(c),
                                    dp(13)))
            d.add_widget(retro_btn("VOLTAR",
                                   lambda: app().open_screen("menu"),
                                   height=dp(44)))
            return

        # skins
        skins_ui = char_level_skin_unlock(c["id"])
        row = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(4))
        for s in SKINS:
            avail, ok = skins_ui[s]
            text = SKIN_NAMES[s] if ok else "%s 🔒" % SKIN_NAMES[s]
            b = Button(text=text, font_size=dp(10), background_normal="",
                       background_color=(0.3, 0.25, 0.6, 0.9)
                       if cd["skin"] == s else (0.15, 0.15, 0.25, 0.9))
            if ok and cd["skin"] != s:
                b.bind(on_press=lambda inst, ss=s: self._change_skin(c, ss))
            row.add_widget(b)
        d.add_widget(row)

        # habilidades
        for sk in skills_of(c):
            has = has_skill(c["id"], sk["id"])
            prefix = "✔ " if has else "🔒 Nv%d — " % sk["level"]
            d.add_widget(info_label("%s%s: %s" % (prefix, sk["name"],
                                                  sk["desc"]), dp(11)))
            if not has and cd["level"] >= sk["level"]:
                d.add_widget(retro_btn(
                    "DESBLOQUEAR %s" % sk["name"],
                    lambda s2=sk, cid=c["id"]: self._unlock_skill(cid, s2),
                    height=dp(34), color=(0.1, 0.4, 0.35, 0.95)))

        d.add_widget(retro_btn("ESCOLHER %s" % c["name"].upper(),
                               lambda cc=c: self._confirm(cc),
                               height=dp(48)))

    def _change_skin(self, c, skin):
        cd = character_data(c["id"])
        if set_skin(c["id"], skin):
            cd["skin"] = skin
            audio.play_sfx("unlock")
            self._show_detail(c)

    def _unlock_skill(self, char_id, skill):
        if unlock_skill(char_id, skill["id"]):
            audio.play_sfx("unlock")
            self._rebuild()
            self._show_detail(get_character(char_id))

    def _confirm(self, c):
        state()["selected_character"] = c["id"]
        save()
        if self.mode == "campaign":
            app().open_screen("campaign")
        else:
            app().open_screen("arena_select")


# ============================================================== CAMPANHA

CAMPAIGN = [
    {"opp": "garruk", "arena": "city", "boss": False, "xp": 120,
     "dialog": [("Garruk", "Então você é o novato que todo mundo comenta."),
                ("Você", "Vim pelo título de Mestre. Sem atalhos."),
                ("Garruk", "Prove no ringue. Cidade Neon, agora!")]},
    {"opp": "mestre_sombra", "arena": "forest", "boss": True, "xp": 180,
     "dialog": [("Mestre Sombra", "Shizu te ensinou a aparecer... eu ensino a desaparecer."),
                ("Você", "Sombras não vencem a luz."),
                ("Mestre Sombra", "A floresta vai esconder seus ossos.")]},
    {"opp": "hakuro", "arena": "forest", "boss": False, "xp": 150,
     "dialog": [("Hakuro", "Derrotar o Mestre Sombra chamou atenção."),
                ("Você", "A próxima é a sua.")]} ,
    {"opp": "titan9", "arena": "castle", "boss": True, "xp": 220,
     "dialog": [("Titan-9", "OBJETIVO: ELIMINAR INTRUSO."),
                ("Você", "Ferrugem também quebra."),
                ("Titan-9", "BLINDAGEM: 100%. ERRO: SEU.")]},
    {"opp": "grao_mestre", "arena": "castle", "boss": True, "xp": 300,
     "dialog": [("Grão-Mestre Otto", "Vinte anos invicto neste castelo."),
                ("Você", "Todo reinado chega ao fim."),
                ("Grão-Mestre Otto", "Mostre-me o punho de um Mestre!")]},
    {"opp": "vexis", "arena": "volcano", "boss": False, "xp": 260,
     "dialog": [("Vexis", "O abismo sussurrou seu nome, desafiate."),
                ("Você", "Então o abismo vai se calar.")]},
    {"opp": "noxarion", "arena": "volcano", "boss": True, "xp": 380,
     "dialog": [("Noxarion", "Nenhum mortal alcançou o eclipse."),
                ("Você", "Hoje o sol nasce mais cedo."),
                ("Noxarion", "VOE OU ARDA.")]},
    {"opp": "omega", "arena": "masters", "boss": True, "xp": 600,
     "dialog": [("OMEGA", "ARENA MASTERS. PROTOCOLO FINAL."),
                ("Você", "Aqui termina a caminhada dos mestres."),
                ("OMEGA", "VOCÊ É A ÚLTIMA VARIÁVEL. EXCLUINDO."),
                ("Locutor", "TRÊS FASES. SEM MISERICÓRDIA. LUTEM!")]},
]


class CampaignScreen(Screen):
    """CAMINHO DOS MESTRES: fases, diálogos e recompensas."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.layout = BoxLayout(orientation="vertical", padding=dp(20),
                                spacing=dp(8))
        self.add_widget(self.layout)
        self.bind(on_pre_enter=lambda *a: self._rebuild())

    def _rebuild(self):
        rl = self.layout
        rl.clear_widgets()
        camp = state()["campaign"]
        rl.add_widget(title_label("CAMINHO DOS MESTRES", dp(26)))
        rl.add_widget(info_label(
            "Fase atual: %d de %d — vença para avançar e receber XP." %
            (camp["stage"] + 1, len(CAMPAIGN)), dp(13)))
        grid = GridLayout(cols=1, spacing=dp(6), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        for i, stage in enumerate(CAMPAIGN):
            c = get_character(stage["opp"])
            done = i < camp["stage"]
            current = i == camp["stage"]
            label = "%s — %s%s" % (
                c["name"], c["title"],
                "  (CONCLUÍDA)" if done else
                ("  (BOSS)" if stage["boss"] and current else ""))
            if current:
                btn = retro_btn("▶ %s" % label,
                                lambda si=i: self._dialog(si),
                                color=(0.15, 0.5, 0.3, 0.95))
            else:
                btn = Button(text=label, size_hint=(1, None), height=dp(44),
                             disabled=True, background_normal="",
                             font_size=dp(13))
            grid.add_widget(btn)
        scroll = ScrollView()
        scroll.add_widget(grid)
        rl.add_widget(scroll)
        rl.add_widget(retro_btn("TROCAR PERSONAGEM",
                                lambda: app().open_char_select("campaign"),
                                height=dp(44), color=ACCENT2))
        rl.add_widget(retro_btn("VOLTAR",
                                lambda: app().open_screen("menu"),
                                height=dp(44)))

    def _dialog(self, stage_i):
        stage = CAMPAIGN[stage_i]
        rl = self.layout
        rl.clear_widgets()
        rl.add_widget(title_label("ANTES DA LUTA", dp(24)))
        for speaker, text in stage["dialog"]:
            rl.add_widget(info_label("%s: “%s”" % (speaker, text), dp(14)))
        rl.add_widget(retro_btn("LUTAR!",
                                lambda: app().start_campaign(stage_i),
                                color=(0.6, 0.2, 0.2, 0.95)))
        rl.add_widget(retro_btn("VOLTAR",
                                lambda: self._rebuild(), height=dp(44)))


# ========================================================= MISSÕES DIÁRIAS

class DailyMissionsScreen(Screen):
    """3 missões por dia geradas pela data, com recompensa fixa de XP."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.layout = BoxLayout(orientation="vertical", padding=dp(20),
                                spacing=dp(8))
        self.add_widget(self.layout)
        self.bind(on_pre_enter=lambda *a: self._rebuild())

    def _rebuild(self):
        rl = self.layout
        rl.clear_widgets()
        missions = ensure_daily_missions()
        rl.add_widget(title_label("MISSÕES DIÁRIAS", dp(26)))
        rl.add_widget(info_label(
            "Novas missões todo dia. Recompensa fixa de XP ao completar "
            "— nada de sorteio.", dp(13)))
        done_count = sum(1 for m in missions if m["done"])
        rl.add_widget(info_label("Concluídas hoje: %d de %d" %
                                 (done_count, len(missions)), dp(13)))
        for m in missions:
            if m["done"]:
                label = "✔ %s — CONCLUÍDA (+%d XP)" % (m["text"], m["xp"])
                btn = Button(text=label, size_hint=(1, None), height=dp(48),
                             disabled=True, background_normal="",
                             font_size=dp(13), bold=True)
            else:
                label = "%s — progresso %d/%d (+%d XP)" % \
                    (m["text"], m["progress"], m["goal"], m["xp"])
                btn = Button(text=label, size_hint=(1, None), height=dp(48),
                             disabled=True, background_normal="",
                             font_size=dp(13))
            rl.add_widget(btn)
        rl.add_widget(retro_btn("VOLTAR",
                                lambda: app().open_screen("menu"),
                                height=dp(44)))


# ================================================================ TORNEIO

def pairs(bracket):
    """Divide a rodada da chave em partidas (a, b)."""
    return [(bracket[i], bracket[i + 1])
            for i in range(0, len(bracket) - 1, 2)]


class TournamentScreen(Screen):
    """COPA MASTERS: chave de eliminação com 8 ou 16 lutadores."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.layout = BoxLayout(orientation="vertical", padding=dp(20),
                                spacing=dp(8))
        self.add_widget(self.layout)
        self.bind(on_pre_enter=lambda *a: self._rebuild())

    def _round_name(self, matches):
        return {1: "FINAL", 2: "SEMIFINAL", 4: "QUARTAS DE FINAL",
                8: "OITAVAS DE FINAL"}.get(matches, "RODADA")

    def _rebuild(self):
        rl = self.layout
        rl.clear_widgets()
        t = app().tournament
        rl.add_widget(title_label("COPA MASTERS", dp(26)))
        if t is None:
            rl.add_widget(info_label(
                "Chave de eliminação direta. Perdeu, está fora!\n"
                "Dificuldade sobe a cada rodada: NORMAL, DIFÍCIL e CHEFÃO "
                "na final.\nRecompensa do título: 500 XP + 50 pontos + skin "
                "Torneio para o lutador usado.", dp(13)))
            self._new_buttons(rl)
        else:
            self._build_bracket(rl, t)
        rl.add_widget(retro_btn("VOLTAR",
                                lambda: app().open_screen("menu"),
                                height=dp(44)))

    def _new_buttons(self, rl):
        grid = GridLayout(cols=2, spacing=dp(8), size_hint_y=None,
                          height=dp(52))
        grid.add_widget(retro_btn("TORNEIO 8",
                                  lambda: app().start_tournament(8),
                                  color=(0.6, 0.2, 0.2, 0.95)))
        grid.add_widget(retro_btn("TORNEIO 16",
                                  lambda: app().start_tournament(16),
                                  color=(0.6, 0.2, 0.2, 0.95)))
        rl.add_widget(grid)

    def _build_bracket(self, rl, t):
        cid = state()["selected_character"]
        if t["champion"]:
            champ = get_character(t["champion"])["name"]
            rl.add_widget(info_label(
                "★ CAMPEÃO DA COPA: %s! Título conquistado: 500 XP, "
                "50 pontos e skin Torneio." % champ, dp(14)))
        elif not t["alive"]:
            name = self._round_name(
                len(t["bracket"][t["eliminated_round"]]) // 2)
            rl.add_widget(info_label(
                "Você foi eliminado na %s. Crie um novo torneio!" % name,
                dp(14)))
        scroll = ScrollView()
        grid = GridLayout(cols=1, spacing=dp(4), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        for r, bracket in enumerate(t["bracket"]):
            grid.add_widget(info_label(
                self._round_name(len(bracket) // 2), dp(13)))
            for i, (a, b) in enumerate(pairs(bracket)):
                na, nb = get_character(a)["name"], get_character(b)["name"]
                winner = None
                if r + 1 < len(t["bracket"]):
                    winner = t["bracket"][r + 1][i]
                elif t["champion"]:
                    winner = t["champion"]
                if winner:
                    wn = get_character(winner)["name"]
                    grid.add_widget(Button(
                        text="%s vs %s — Vencedor: %s" % (na, nb, wn),
                        size_hint=(1, None), height=dp(40), disabled=True,
                        background_normal="", font_size=dp(13)))
                elif cid in (a, b) and t["alive"]:
                    grid.add_widget(retro_btn(
                        "▶ %s vs %s — JOGAR" % (na, nb),
                        lambda: app()._play_tournament_match(),
                        height=dp(44), color=(0.15, 0.5, 0.3, 0.95)))
                else:
                    grid.add_widget(Button(
                        text="%s vs %s (aguardando)" % (na, nb),
                        size_hint=(1, None), height=dp(40), disabled=True,
                        background_normal="", font_size=dp(13)))
        scroll.add_widget(grid)
        rl.add_widget(scroll)
        if t["champion"] or not t["alive"]:
            self._new_buttons(rl)
        elif t["alive"]:
            rl.add_widget(retro_btn(
                "ABANDONAR TORNEIO",
                lambda: self._abandon(), height=dp(44),
                color=(0.6, 0.2, 0.2, 0.95)))

    def _abandon(self):
        app().tournament = None
        self._rebuild()


# ================================================================ RANKING

DIVISIONS = [
    ("Bronze", 0), ("Prata", 200), ("Ouro", 450), ("Platina", 750),
    ("Diamante", 1100), ("Mestre", 1500), ("Lenda", 2000),
]

LADDER_NPCS = [
    ("ShadowKingBR", 2350), ("Otto_eterno", 2100), ("Noctis", 1850),
    ("PixelDrago", 1600), ("FuriaSC", 1400), ("Mestre_Kanji", 1200),
    ("LuaNeon", 950), ("TitaBR", 700), ("Novato99", 300), ("PunchGirl", 120),
]


def division_of(points):
    div = DIVISIONS[0][0]
    for name, pts in DIVISIONS:
        if points >= pts:
            div = name
    return div


class RankingScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.layout = BoxLayout(orientation="vertical", padding=dp(20),
                                spacing=dp(8))
        self.add_widget(self.layout)
        self.bind(on_pre_enter=lambda *a: self._rebuild())

    def _rebuild(self):
        rl = self.layout
        rl.clear_widgets()
        rl.add_widget(title_label("RANKING", dp(26)))
        p = state()["player"]
        rl.add_widget(info_label(
            "Você: %d pontos — Divisão %s (%d vitórias / %d derrotas)" %
            (p["points"], division_of(p["points"]), p["wins"], p["losses"]),
            dp(14)))
        rows = [(p["name"], p["points"], True)] + \
            [(n, pts, False) for n, pts in LADDER_NPCS]
        rows.sort(key=lambda r: -r[1])
        grid = GridLayout(cols=1, spacing=dp(4), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        for i, (name, pts, me) in enumerate(rows):
            grid.add_widget(Button(
                text="%2d. %s — %d pts [%s]%s" %
                (i + 1, name, pts, division_of(pts),
                 "  ← VOCÊ" if me else ""),
                size_hint=(1, None), height=dp(36), disabled=True,
                background_normal="", font_size=dp(12),
                background_color=(0.2, 0.3, 0.2, 0.8) if me else
                (0.1, 0.1, 0.16, 0.8)))
        scroll = ScrollView()
        scroll.add_widget(grid)
        rl.add_widget(scroll)
        rl.add_widget(info_label(
            "Divisões: " + " → ".join(d[0] for d in DIVISIONS) +
            "  (escada local; sincronizada quando o modo online existir)",
            dp(11)))
        rl.add_widget(retro_btn("VOLTAR",
                                lambda: app().open_screen("menu"),
                                height=dp(44)))


# ========================================================== CONFIGURAÇÕES

class SettingsScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        layout = BoxLayout(orientation="vertical", padding=dp(20),
                           spacing=dp(10))
        layout.add_widget(title_label("CONFIGURAÇÕES", dp(26)))

        layout.add_widget(info_label("Opções de áudio", dp(16)))
        row_m = BoxLayout(size_hint_y=None, height=dp(36))
        row_m.add_widget(info_label("Volume da música", dp(14)))
        self.sl_music = Slider(min=0, max=1, value=0.7)
        self.sl_music.bind(value=self._set_music)
        row_m.add_widget(self.sl_music)
        layout.add_widget(row_m)

        row_s = BoxLayout(size_hint_y=None, height=dp(36))
        row_s.add_widget(info_label("Volume dos efeitos", dp(14)))
        self.sl_sfx = Slider(min=0, max=1, value=0.9)
        self.sl_sfx.bind(value=self._set_sfx)
        row_s.add_widget(self.sl_sfx)
        layout.add_widget(row_s)

        row_mute = BoxLayout(size_hint_y=None, height=dp(36))
        row_mute.add_widget(info_label("Silenciar tudo", dp(14)))
        self.sw_mute = Switch()
        self.sw_mute.bind(active=self._set_mute)
        row_mute.add_widget(self.sw_mute)
        layout.add_widget(row_mute)

        layout.add_widget(info_label("Dificuldade padrão da IA", dp(16)))
        row_d = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        self.diff_buttons = {}
        for key, label in DIFF_LABELS.items():
            b = Button(text=label, font_size=dp(12), bold=True,
                       background_normal="")
            b.bind(on_press=lambda inst, k=key: self._set_diff(k))
            self.diff_buttons[key] = b
            row_d.add_widget(b)
        layout.add_widget(row_d)

        layout.add_widget(retro_btn("APAGAR SAVE (reiniciar progresso)",
                                    self._reset_save, height=dp(44),
                                    color=(0.5, 0.15, 0.15, 0.95)))
        layout.add_widget(retro_btn("VOLTAR",
                                    lambda: app().open_screen("menu"),
                                    height=dp(44)))
        self.add_widget(layout)
        self.bind(on_pre_enter=lambda *a: self._refresh())

    def _refresh(self):
        from settings import music_volume, sfx_volume, muted, difficulty
        self.sl_music.value = music_volume()
        self.sl_sfx.value = sfx_volume()
        self.sw_mute.active = muted()
        for k, b in self.diff_buttons.items():
            b.background_color = (0.3, 0.25, 0.6, 0.95) if \
                k == difficulty() else (0.15, 0.15, 0.25, 0.9)

    def _set_music(self, inst, val):
        from settings import set
        set("music_volume", float(val))
        audio.apply_volume()

    def _set_sfx(self, inst, val):
        from settings import set
        set("sfx_volume", float(val))

    def _set_mute(self, inst, val):
        from settings import set
        set("muted", bool(val))
        audio.apply_volume()
        if not val:
            audio.play_music("menu")

    def _set_diff(self, key):
        from settings import set_difficulty
        set_difficulty(key)
        self._refresh()

    def _reset_save(self, *a):
        box = BoxLayout(orientation="vertical", padding=dp(16),
                        spacing=dp(10))
        box.add_widget(info_label(
            "Apagar TODO o progresso (nível, pontos, personagens, "
            "clubes)?\nEsta ação não pode ser desfeita.", dp(14)))
        row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        modal = ModalView(size_hint=(0.7, 0.4), auto_dismiss=False)
        row.add_widget(retro_btn("CANCELAR", modal.dismiss,
                                 height=dp(44), color=ACCENT2))
        row.add_widget(retro_btn("APAGAR", lambda: self._do_reset(modal),
                                 height=dp(44),
                                 color=(0.5, 0.15, 0.15, 0.95)))
        box.add_widget(row)
        modal.add_widget(box)
        modal.open()

    def _do_reset(self, modal):
        from game_state import reset
        reset()
        modal.dismiss()
        self._refresh()
