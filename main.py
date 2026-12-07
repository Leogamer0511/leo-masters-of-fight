"""main.py - Masters of Fight: ponto de entrada do jogo.

Responsável por: configuração de janela (landscape), tela de carregamento,
gerenciador de telas com transição fade, e o fluxo de partidas (VS, treino
com amigos, desafio de clube e campanha), incluindo recompensas.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kivy.config import Config

Config.set("graphics", "orientation", "landscape")
Config.set("graphics", "resizable", "1")

from kivy.app import App
from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.progressbar import ProgressBar
from kivy.uix.screenmanager import ScreenManager, FadeTransition

from audio import audio
from combat import CombatScreen
from game_state import (state, save, record_fight, add_player_xp,
                        add_character_xp, club_mission_progress,
                        add_club_points, character_data)
from characters import get_character, is_character_unlocked
from settings import difficulty
from menus import (MainMenuScreen, ArenaSelectScreen, CharacterSelectScreen,
                   CampaignScreen, RankingScreen, SettingsScreen, CAMPAIGN)
from profile import ProfileScreen
from friends import FriendsScreen
from clubs import ClubsScreen


class LoadingScreen(BoxLayout):
    """Tela de carregamento: gera áudio na primeira execução com barra."""

    def __init__(self, on_done, **kw):
        super().__init__(orientation="vertical", padding=dp(40),
                         spacing=dp(16), **kw)
        with self.canvas:
            Color(0.07, 0.07, 0.12)
            self._bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=lambda i, p: setattr(self._bg, "pos", p),
                  size=lambda i, s: setattr(self._bg, "size", s))

        self.add_widget(Label(text="MASTERS OF FIGHT", font_size=dp(40),
                              bold=True, color=(1, 0.9, 0.3, 1),
                              size_hint_y=None, height=dp(60)))
        self.add_widget(Label(text="Carregando arena dos mestres...",
                              font_size=dp(16)))
        self.bar = ProgressBar(max=100, value=0, size_hint_y=None,
                               height=dp(18))
        self.add_widget(self.bar)
        self.status = Label(text="", font_size=dp(13))
        self.add_widget(self.status)

        from audio import MUSIC, SFX, _write_wav, MUSIC_DIR, SFX_DIR
        self.steps = []
        for name, fn in list(MUSIC.items()) + list(SFX.items()):
            directory = MUSIC_DIR if name in MUSIC else SFX_DIR
            path = os.path.join(directory, "%s.wav" % name)
            if not os.path.exists(path):
                self.steps.append(("Gerando %s.wav" % name,
                                   lambda f=fn, p=path: _write_wav(p, f())))
        self.steps.append(("Pronto!", on_done))
        self._i = 0
        Clock.schedule_interval(self._step, 0.02)

    def _step(self, dt):
        if self._i >= len(self.steps):
            return False
        label, fn = self.steps[self._i]
        self.status.text = label
        fn()
        self._i += 1
        self.bar.value = 100 * self._i / len(self.steps)
        return self._i < len(self.steps)


class MastersOfFightApp(App):
    title = "Masters of Fight"

    def build(self):
        try:
            from kivy.core.window import Window
            Window.size = (960, 540)
        except Exception:
            pass  # sem janela (testes headless)
        self.sm = ScreenManager(transition=FadeTransition(duration=0.25))

        self.loading = LoadingScreen(self._finish_loading)
        from kivy.uix.screenmanager import Screen
        s = Screen(name="loading")
        s.add_widget(self.loading)
        self.sm.add_widget(s)
        self.sm.current = "loading"

        # registra todas as telas
        screens = {
            "menu": MainMenuScreen, "arena_select": ArenaSelectScreen,
            "char_select": CharacterSelectScreen,
            "campaign": CampaignScreen, "ranking": RankingScreen,
            "settings": SettingsScreen, "profile": ProfileScreen,
            "friends": FriendsScreen, "clubs": ClubsScreen,
        }
        for name, cls in screens.items():
            self.sm.add_widget(cls(name=name))
        combat = CombatScreen(name="combat")
        self.sm.add_widget(combat)
        self.campaign_stage = None
        return self.sm

    def _finish_loading(self):
        audio.init()
        Clock.schedule_once(lambda *a: self.open_screen("menu"), 0.3)

    # ------------------------------------------------------------ navegação

    def open_screen(self, name):
        self.sm.current = name

    def open_char_select(self, mode="menu"):
        self.sm.get_screen("char_select").mode = mode
        self.open_screen("char_select")

    # ------------------------------------------------------------- partidas

    def start_vs(self, char_id, arena_id):
        """Luta rápida contra a IA (dificuldade das configurações)."""
        c = get_character(char_id)
        opp = self._pick_opponent(c)
        self.combat_setup(char_id, opp["id"], arena_id, difficulty(),
                          self._on_fight_ended, boss=False)

    def _pick_opponent(self, player_char):
        """Escolhe um oponente desbloqueado (classe distinta se possível)."""
        from characters import CHARACTERS
        unlocked = [c for c in CHARACTERS if is_character_unlocked(c)]
        different = [c for c in unlocked if c["cls"] != player_char["cls"]]
        pool = different or unlocked
        return pool[len(state()["player"]["fights"]) % len(pool)]

    def sparring(self, friend_name):
        """Desafio local para amigo (IA controla o oponente nomeado)."""
        cid = state()["selected_character"]
        opp = self._pick_opponent(get_character(cid))
        self.combat_setup(cid, opp["id"], "masters", "normal",
                          self._on_fight_ended, boss=False,
                          p2_name=friend_name, context="friend")

    def club_challenge(self):
        """Desafio entre clubes: vale pontos de clube (luta local vs IA)."""
        cid = state()["selected_character"]
        opp = self._pick_opponent(get_character(cid))
        self.combat_setup(cid, opp["id"], "city", "hard",
                          self._on_fight_ended, boss=False,
                          context="club")

    def start_campaign(self, stage_i):
        stage = CAMPAIGN[stage_i]
        self.campaign_stage = stage_i
        cid = state()["selected_character"]
        self.combat_setup(cid, stage["opp"], stage["arena"],
                          "hard" if not stage["boss"] else "boss",
                          self._on_fight_ended, boss=stage["boss"],
                          context="campaign")

    def combat_setup(self, p1, p2, arena, diff, cb, boss=False,
                     p2_name=None, context="vs"):
        self.context = context
        actions = {"menu": lambda: self.open_screen("menu")}
        if context == "campaign":
            actions["next"] = ("PRÓXIMA FASE", self._campaign_next)
        combat = self.sm.get_screen("combat")
        combat.setup(p1, p2, arena, diff, cb, boss=boss, p2_name=p2_name,
                     actions=actions)
        self.open_screen("combat")

    def _campaign_next(self):
        if self.campaign_stage is not None and \
                self.campaign_stage + 1 < len(CAMPAIGN):
            self.start_campaign(self.campaign_stage + 1)
        else:
            self.open_screen("campaign")

    # ---------------------------------------------------------- recompensas

    def _on_fight_ended(self, result):
        """Aplica XP, pontos, missões e progresso de campanha."""
        win = result["win"]
        char_id = result["char_id"]
        record_fight(win is True, result["ko"], result["combo_max"],
                     char_id)
        if win is True:
            base_xp = 80
            if self.context == "campaign":
                base_xp = CAMPAIGN[self.campaign_stage]["xp"]
            elif self.context == "club":
                base_xp = 100
            add_player_xp(base_xp)
            add_character_xp(char_id, int(base_xp * 0.7))
            char_data = character_data(char_id)
            char_data["xp"] += 0
        elif win is False:
            add_player_xp(25)
            add_character_xp(char_id, 15)
        if result.get("specials"):
            p = state()["player"]
            p["specials_landed"] = p.get("specials_landed", 0) + \
                result["specials"]
            save()

        if self.context == "club" and win is True:
            add_club_points(50)
            club_mission_progress("wins")
            club_mission_progress("specials", result.get("specials", 0))

        if self.context == "campaign" and win is True and \
                self.campaign_stage is not None:
            camp = state()["campaign"]
            if camp["stage"] == self.campaign_stage:
                camp["stage"] += 1
                if camp["stage"] >= len(CAMPAIGN):
                    camp["cleared"] = True
                save()

        if self.context == "friend" and win is True:
            from game_state import add_quick_message
            add_quick_message("Sistema", "Desafio aceito!")


if __name__ == "__main__":
    os.environ.setdefault("KIVY_NO_ARGS", "1")
    MastersOfFightApp().run()
