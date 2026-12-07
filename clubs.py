"""clubs.py - Sistema local de clubes: criar, entrar, sair, cargos,
ranking de clube, desafios e missões.

Honestidade de dados: tudo local. Clubes "rivais" listados são do próprio
aparelho; desafios entre clubes rodam contra IA representando o rival.
"""
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

from audio import audio
from game_state import (state, create_club, join_club, leave_club,
                        club, club_log)
from menus import retro_btn, title_label, info_label, ACCENT2

NPC_CLUBS = ["Fúria Escarlate", "Sombras do Norte", "Arena Legends"]

MISSIONS = [
    ("wins", "Vença 3 lutas valendo pontos para o clube", 3, 100),
    ("specials", "Acerte 10 golpes especiais em lutas de clube", 10, 80),
]


class ClubsScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.layout = BoxLayout(orientation="vertical", padding=dp(16),
                                spacing=dp(8))
        self.add_widget(self.layout)
        self.bind(on_pre_enter=lambda *a: self._rebuild())

    def _rebuild(self):
        rl = self.layout
        rl.clear_widgets()
        rl.add_widget(title_label("CLUBES (MODO LOCAL)", dp(24)))
        rl.add_widget(info_label(
            "Sem servidor ainda: clubes funcionam localmente. Desafios "
            "contra rivais são lutas contra a IA representando o clube.",
            dp(12)))
        c = club()
        if not c:
            self._no_club_ui(rl)
        else:
            self._club_ui(rl, c)
        rl.add_widget(retro_btn("VOLTAR",
                                lambda: app().open_screen("menu"),
                                height=dp(44)))

    # ------------------------------------------------------------ sem clube

    def _no_club_ui(self, rl):
        rl.add_widget(title_label("Criar seu clube", dp(16)))
        row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
        self.ti_create = TextInput(hint_text="Nome do clube",
                                   multiline=False, font_size=dp(14))
        row.add_widget(self.ti_create)
        row.add_widget(retro_btn("CRIAR", self._create, height=dp(40),
                                 size_hint=(None, 1), width=dp(110),
                                 font_size=dp(13)))
        rl.add_widget(row)

        rl.add_widget(title_label("Ou entre em um clube", dp(16)))
        for name in NPC_CLUBS:
            rl.add_widget(retro_btn(
                "ENTRAR: %s (membro local, cargo Iniciante)" % name,
                lambda n=name: self._join(n), height=dp(42),
                color=ACCENT2, font_size=dp(13)))

    def _create(self, *a):
        ok, msg = create_club(self.ti_create.text)
        if ok:
            audio.play_sfx("unlock")
            club_log("Clube criado: %s" % self.ti_create.text.strip())
        self._rebuild()

    def _join(self, name):
        ok, msg = join_club(name)
        if ok:
            audio.play_sfx("unlock")
            club_log("Você entrou no clube %s" % name)
        self._rebuild()

    # -------------------------------------------------------------- com clube

    def _club_ui(self, rl, c):
        owned = state()["clubs"].get("owned_club") is c
        role = "Líder" if owned else c.get("role", "Membro")
        rl.add_widget(title_label("%s — %d pts" % (c["name"], c["points"]),
                                  dp(20)))
        rl.add_widget(info_label("Seu cargo: %s | membros: %d" %
                                 (role, len(c.get("members", [1])) +
                                  (0 if owned else 1)), dp(13)))

        grid = GridLayout(cols=1, spacing=dp(3), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        if owned:
            for m in c["members"]:
                grid.add_widget(Button(
                    text="%s — %s — %d pts" % (m["name"], m["role"],
                                               m["points"]),
                    size_hint=(1, None), height=dp(34), disabled=True,
                    background_normal="", font_size=dp(12)))
        else:
            grid.add_widget(Button(
                text="Você — %s (clube local, sem outros membros reais)"
                % role, size_hint=(1, None), height=dp(34), disabled=True,
                background_normal="", font_size=dp(12)))
        scroll = ScrollView(size_hint_y=None, height=dp(90))
        scroll.add_widget(grid)
        rl.add_widget(scroll)

        # missões do clube
        rl.add_widget(title_label("Missões do clube", dp(16)))
        prog = state()["clubs"].get("missions", {})
        for key, desc, goal, reward in MISSIONS:
            p = min(prog.get(key, 0), goal)
            done = p >= goal
            b = Button(text="%s — %d/%d %s" %
                       (desc, p, goal, "(CONCLUÍDA)" if done else ""),
                       size_hint=(1, None), height=dp(36), disabled=done,
                       background_normal="", font_size=dp(12),
                       background_color=(0.12, 0.3, 0.2, 0.9))
            if done:
                b.disabled = True
            rl.add_widget(b)

        # desafio entre clubes
        rl.add_widget(retro_btn(
            "DESAFIO DE CLUBE: enfrentar rival (IA do clube rival)",
            lambda: app().club_challenge(), height=dp(44),
            color=(0.5, 0.3, 0.1, 0.95), font_size=dp(13)))

        # ranking simples de clubes (local)
        rl.add_widget(title_label("Ranking de clubes (local)", dp(16)))
        entries = [(c["name"], c["points"])] + \
            [(n, p) for n, p in
             [("Fúria Escarlate", 640), ("Sombras do Norte", 510),
              ("Arena Legends", 430)] if n != c["name"]]
        entries.sort(key=lambda e: -e[1])
        for i, (name, pts) in enumerate(entries):
            rl.add_widget(Button(
                text="%d. %s — %d pts%s" % (i + 1, name, pts,
                                            " ← SEU CLUBE"
                                            if name == c["name"] else ""),
                size_hint=(1, None), height=dp(30), disabled=True,
                background_normal="", font_size=dp(12)))

        # histórico
        log = state()["club_log"]
        if log:
            rl.add_widget(info_label(" | ".join(e["text"]
                                                for e in log[-3:]), dp(11)))

        rl.add_widget(retro_btn("SAIR DO CLUBE", self._leave,
                                height=dp(44),
                                color=(0.45, 0.12, 0.12, 0.95)))

    def _leave(self, *a):
        c = club()
        if c:
            club_log("Você saiu do clube %s" % c["name"])
        leave_club()
        audio.play_sfx("click")
        self._rebuild()


def app():
    from kivy.app import App
    return App.get_running_app()
