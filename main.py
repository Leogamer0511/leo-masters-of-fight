"""main.py - Masters of Fight: ponto de entrada do jogo.

Responsável por: configuração de janela (landscape), tela de carregamento,
gerenciador de telas com transição fade, e o fluxo de partidas (VS, treino
com amigos, desafio de clube e campanha), incluindo recompensas.
"""
import os
import random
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
                        add_club_points, character_data, add_points,
                        unlock_skin, daily_progress)
from characters import get_character, is_character_unlocked
from settings import difficulty
from menus import (MainMenuScreen, ArenaSelectScreen, CharacterSelectScreen,
                   CampaignScreen, RankingScreen, SettingsScreen,
                   TournamentScreen, DailyMissionsScreen, pairs, CAMPAIGN)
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
            "tournament": TournamentScreen, "daily": DailyMissionsScreen,
        }
        for name, cls in screens.items():
            self.sm.add_widget(cls(name=name))
        combat = CombatScreen(name="combat")
        self.sm.add_widget(combat)
        self.campaign_stage = None
        self.tournament = None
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

    def open_arena_select(self, mode="vs"):
        self.sm.get_screen("arena_select").mode = mode
        self.open_screen("arena_select")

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

    # ------------------------------------- modos com vida compartilhada

    RUN_BOSSES = [("mestre_sombra", "forest"),
                  ("grao_mestre", "castle"),
                  ("omega", "masters")]

    def start_survival(self, arena_id):
        """Sobrevivência: ondas infinitas, 20% de vida recuperada por onda."""
        self.context = "survival"
        self.run = {"type": "survival", "wave": 1, "waves_cleared": 0,
                    "arena": arena_id, "hp_frac": 1.0, "points": 0}
        self._start_run_fight()

    def start_boss_rush(self):
        """Boss Rush: os 3 chefões em sequência, 30% de vida entre lutas."""
        self.context = "boss_rush"
        self.run = {"type": "boss_rush", "stage": 0, "hp_frac": 1.0}
        self._start_run_fight()

    def _start_run_fight(self):
        run = self.run
        cid = state()["selected_character"]
        if run["type"] == "survival":
            wave = run["wave"]
            diff = "normal" if wave <= 2 else \
                "hard" if wave <= 4 else "boss"
            opp = self._pick_opponent(get_character(cid))
            actions = {"menu": lambda: self.open_screen("menu"),
                       "rematch": ("RECOMEÇAR", self._run_restart)}
            if wave > 1:
                actions["next"] = ("PRÓXIMA ONDA (%d)" % wave,
                                   self._run_advance)
            self.combat_setup(cid, opp["id"], run["arena"], diff,
                              self._on_fight_ended, boss=(wave > 4),
                              context="survival", actions=actions,
                              p1_hp_frac=run["hp_frac"])
        else:
            stage = run["stage"]
            boss_id, arena = self.RUN_BOSSES[stage]
            actions = {"menu": lambda: self.open_screen("menu"),
                       "rematch": ("RECOMEÇAR", self._run_restart)}
            if stage > 0 and stage < len(self.RUN_BOSSES) - 1:
                actions["next"] = ("PRÓXIMO CHEFÃO", self._run_advance)
            self.combat_setup(cid, boss_id, arena, "boss",
                              self._on_fight_ended, boss=True,
                              context="boss_rush", actions=actions,
                              p1_hp_frac=run["hp_frac"])

    def _run_advance(self):
        """Avança a run usando o resultado da última luta (vida parcial)."""
        result = getattr(self, "last_result", None)
        frac = (result or {}).get("p1_hp_frac", 1.0)
        heal = 0.2 if self.run["type"] == "survival" else 0.3
        if self.run["type"] == "survival":
            self.run["wave"] += 1
            self.run["hp_frac"] = min(1.0, frac + heal)
        else:
            if self.run["stage"] >= len(self.RUN_BOSSES) - 1:
                self.open_screen("menu")   # run concluída
                return
            self.run["stage"] += 1
            self.run["hp_frac"] = min(1.0, frac + heal)
        self._start_run_fight()

    def _run_restart(self):
        """Recomeça a run do zero (após derrota)."""
        if self.run["type"] == "survival":
            self.start_survival(self.run["arena"])
        else:
            self.start_boss_rush()

    # ------------------------------------------------------------- torneio

    def start_tournament(self, size=8):
        """Cria a chave da Copa Masters (8 ou 16 lutadores)."""
        cid = state()["selected_character"]
        from characters import CHARACTERS
        unlocked = [c["id"] for c in CHARACTERS if is_character_unlocked(c)]
        others = [x for x in unlocked if x != cid] or [cid]
        pad = (others * ((size - 1) // len(others) + 1))[:size - 1]
        entrants = [cid] + pad
        random.shuffle(entrants)
        self.tournament = {"size": size, "round": 0, "alive": True,
                           "champion": None, "eliminated_round": None,
                           "bracket": [entrants]}
        self._open_tournament_screen()

    def _open_tournament_screen(self):
        self.sm.get_screen("tournament")._rebuild()
        self.open_screen("tournament")

    def _play_tournament_match(self):
        """Partida real do jogador: dificuldade sobe até a final (chefão)."""
        remaining = len(self.tournament["bracket"][self.tournament["round"]])
        if remaining == 2:
            diff, boss = "boss", True
        elif remaining == 4:
            diff, boss = "hard", False
        else:
            diff, boss = "normal", False
        actions = {"menu": lambda: self.open_screen("menu"),
                   "rematch": ("VOLTAR AO TORNEIO",
                               self._open_tournament_screen)}
        self.combat_setup(state()["selected_character"],
                          self._tournament_opp(), "masters", diff,
                          self._on_fight_ended, boss=boss,
                          context="tournament", actions=actions)

    def _tournament_opp(self):
        cid = state()["selected_character"]
        bracket = self.tournament["bracket"][self.tournament["round"]]
        for a, b in pairs(bracket):
            if cid == a:
                return b
            if cid == b:
                return a
        return bracket[-1]

    def _simulate_match(self, c1, c2):
        """Simula de verdade NPC vs NPC (Fighter + AIBrain, sem interface)."""
        from combat import Fighter, BODY_HALF
        from enemy_ai import AIBrain
        d1, d2 = get_character(c1), get_character(c2)
        f1 = Fighter(d1, 300, 1, char_id=c1)
        f2 = Fighter(d2, 660, -1, char_id=c2)
        b1 = AIBrain("hard", d1)
        b2 = AIBrain("hard", d2)
        arena_w, t = 960, 0.0
        while t < 45 and f1.hp > 0 and f2.hp > 0:
            dt = 1 / 60
            t += dt
            f1.update(dt, f2, arena_w, b1.think(f1, f2, dt))
            f2.update(dt, f1, arena_w, b2.think(f2, f1, dt))
            adx = abs(f2.x - f1.x)
            if adx < BODY_HALF * 2 and "dash" not in (f1.state, f2.state) \
                    and not f1.ko and not f2.ko:
                push = (BODY_HALF * 2 - adx) / 2 + 0.5
                s = 1 if f2.x >= f1.x else -1
                f1.x = max(40, f1.x - push * s)
                f2.x = max(40, min(arena_w - 40, f2.x + push * s))
        if f2.hp <= 0 and (f1.hp > 0 or
                           f1.hp / f1.max_hp >= f2.hp / f2.max_hp):
            return c1
        if f1.hp <= 0:
            return c2
        return c1 if f1.hp / f1.max_hp >= f2.hp / f2.max_hp else c2

    def _advance_tournament(self, player_won):
        """Aplica o resultado do jogador e simula as outras partidas da rodada."""
        t = self.tournament
        bracket = t["bracket"][t["round"]]
        cid = state()["selected_character"]
        winners = []
        for a, b in pairs(bracket):
            if cid in (a, b):
                winners.append(cid if player_won else
                               (b if cid == a else a))
            else:
                winners.append(self._simulate_match(a, b))
        if not player_won:
            t["alive"] = False
            t["eliminated_round"] = t["round"]
        elif len(winners) == 1:
            t["champion"] = winners[0]
        else:
            t["bracket"].append(winners)
            t["round"] += 1

    def _on_tournament_fight_ended(self, result):
        """Recompensas do torneio e avanço da chave."""
        win = result["win"] is True
        char_id = result["char_id"]
        record_fight(win, result["ko"], result["combo_max"], char_id)
        add_player_xp(100 if win else 30)
        add_character_xp(char_id, 70 if win else 20)
        p = state()["player"]
        if result.get("specials"):
            p["specials_landed"] = p.get("specials_landed", 0) + \
                result["specials"]
        if win:
            self._advance_tournament(True)
            if self.tournament["champion"]:
                p["tournament_wins"] = p.get("tournament_wins", 0) + 1
                add_player_xp(500)
                add_character_xp(char_id, 300)
                add_points(50)
                unlock_skin(char_id, "torneio")
        else:
            self._advance_tournament(False)
        save()
        self._open_tournament_screen()

    def start_campaign(self, stage_i):
        stage = CAMPAIGN[stage_i]
        self.campaign_stage = stage_i
        cid = state()["selected_character"]
        self.combat_setup(cid, stage["opp"], stage["arena"],
                          "hard" if not stage["boss"] else "boss",
                          self._on_fight_ended, boss=stage["boss"],
                          context="campaign")

    def combat_setup(self, p1, p2, arena, diff, cb, boss=False,
                     p2_name=None, context="vs", actions=None,
                     p1_hp_frac=None):
        self.context = context
        if actions is None:
            actions = {"menu": lambda: self.open_screen("menu")}
            if context == "campaign":
                actions["next"] = ("PRÓXIMA FASE", self._campaign_next)
        combat = self.sm.get_screen("combat")
        combat.setup(p1, p2, arena, diff, cb, boss=boss, p2_name=p2_name,
                     actions=actions, p1_hp_frac=p1_hp_frac)
        self.open_screen("combat")

    def _campaign_next(self):
        if self.campaign_stage is not None and \
                self.campaign_stage + 1 < len(CAMPAIGN):
            self.start_campaign(self.campaign_stage + 1)
        else:
            self.open_screen("campaign")

    # ---------------------------------------------------------- recompensas

    def _daily_from_result(self, result):
        """Alimenta as missões diárias com o resultado de qualquer modo."""
        char_id = result["char_id"]
        daily_progress("fights", 1, char_id)
        if result["win"] is True:
            daily_progress("wins", 1, char_id)
        if result["ko"]:
            daily_progress("kos", 1, char_id)
        if result.get("specials"):
            daily_progress("specials", result["specials"], char_id)

    def _on_fight_ended(self, result):
        """Aplica XP, pontos, missões e progresso de modos."""
        win = result["win"]
        char_id = result["char_id"]
        self._daily_from_result(result)

        if self.context in ("survival", "boss_rush"):
            self._on_run_fight_ended(result)
            return
        if self.context == "tournament":
            self._on_tournament_fight_ended(result)
            return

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
                daily_progress("campaign", 1, char_id)

        if self.context == "friend" and win is True:
            from game_state import add_quick_message
            add_quick_message("Sistema", "Desafio aceito!")

    def _on_run_fight_ended(self, result):
        """Recompensas de sobrevivência/boss rush (vitórias e recordes)."""
        win = result["win"] is True
        char_id = result["char_id"]
        if self.context == "survival" and win:
            daily_progress("survival", 1, char_id)
        delta = 0
        if self.context == "survival":
            if win:
                self.run["waves_cleared"] += 1
                if self.run["points"] < 10:
                    self.run["points"] += 1
                    delta = 1
        record_fight(win, result["ko"], result["combo_max"], char_id,
                     points_delta=delta)
        add_player_xp(60 if win else 20)
        add_character_xp(char_id, 45 if win else 15)
        p = state()["player"]
        if result.get("specials"):
            p["specials_landed"] = p.get("specials_landed", 0) + \
                result["specials"]
        self.last_result = result
        if self.context == "survival":
            if win:
                p["survival_best"] = max(p.get("survival_best", 0),
                                         self.run["waves_cleared"])
        else:  # boss_rush
            if win and self.run["stage"] == len(self.RUN_BOSSES) - 1:
                p["boss_rush_cleared"] = True
                add_player_xp(800)
                add_character_xp(char_id, 400)
        save()


if __name__ == "__main__":
    os.environ.setdefault("KIVY_NO_ARGS", "1")
    MastersOfFightApp().run()
