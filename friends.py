"""friends.py - Sistema social local de amigos.

IMPORTANTE (honestidade de dados): o modo é 100% local. Não há servidor
ainda, portanto não existem status online reais nem partidas remotas.
"Desafiar" cria uma luta local de treino contra o amigo nomeado, controlado
pela IA. A arquitetura online real está em docs/MULTIPLAYER.md.
"""
import time

from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

from audio import audio
from game_state import (state, add_friend, remove_friend,
                        add_quick_message, QUICK_MESSAGES)
from menus import retro_btn, title_label, info_label, ACCENT2


class FriendsScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.layout = BoxLayout(orientation="vertical", padding=dp(16),
                                spacing=dp(8))
        self.add_widget(self.layout)
        self.bind(on_pre_enter=lambda *a: self._rebuild())

    def _rebuild(self):
        rl = self.layout
        rl.clear_widgets()
        rl.add_widget(title_label("AMIGOS (MODO LOCAL)", dp(24)))
        rl.add_widget(info_label(
            "Sem servidor ainda: amigos ficam salvos neste aparelho. "
            "O desafio é uma luta local contra a IA com o nome do amigo.",
            dp(12)))

        row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
        self.ti = TextInput(hint_text="Nome do amigo", multiline=False,
                            font_size=dp(14))
        row.add_widget(self.ti)
        add_btn = retro_btn("ADICIONAR", self._add, height=dp(40),
                            color=ACCENT2, size_hint=(None, 1),
                            width=dp(130), font_size=dp(13))
        row.add_widget(add_btn)
        rl.add_widget(row)

        grid = GridLayout(cols=1, spacing=dp(4), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        for f in state()["friends"]:
            line = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(4))
            lbl = info_label("%s — Offline (modo local) | adicionado %s" %
                             (f["name"],
                              time.strftime("%d/%m", time.localtime(
                                  f["added_at"]))), dp(12))
            lbl.size_hint_x = 0.55
            line.add_widget(lbl)
            ch = retro_btn("CONVITE P/ LUTAR",
                           lambda fn=f["name"]: app().sparring(fn),
                           height=dp(40), color=(0.5, 0.3, 0.1, 0.95),
                           size_hint=(None, 1), width=dp(150),
                           font_size=dp(11))
            line.add_widget(ch)
            rm = retro_btn("REMOVER",
                           lambda fn=f["name"]: self._remove(fn),
                           height=dp(40), color=(0.45, 0.12, 0.12, 0.95),
                           size_hint=(None, 1), width=dp(100),
                           font_size=dp(11))
            line.add_widget(rm)
            grid.add_widget(line)
        if not state()["friends"]:
            grid.add_widget(info_label("Nenhum amigo adicionado ainda.",
                                       dp(13)))
        scroll = ScrollView()
        scroll.add_widget(grid)
        rl.add_widget(scroll)

        # mensagens predefinidas (sem chat aberto)
        rl.add_widget(info_label("Mensagens rápidas (predefinidas e "
                                 "seguras):", dp(13)))
        msg_row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(4))
        for text in QUICK_MESSAGES:
            b = Button(text=text, font_size=dp(11), background_normal="",
                       background_color=(0.15, 0.25, 0.35, 0.95))
            b.bind(on_press=lambda inst, t=text: self._send(t))
            msg_row.add_widget(b)
        rl.add_widget(msg_row)

        self.log = info_label(self._log_text(), dp(12))
        self.log.size_hint_y = None
        self.log.height = dp(70)
        rl.add_widget(self.log)
        rl.add_widget(retro_btn("VOLTAR",
                                lambda: app().open_screen("menu"),
                                height=dp(44)))

    def _log_text(self):
        msgs = state()["quick_messages"]
        if not msgs:
            return "Sem mensagens."
        return " | ".join("%s: %s" % (m["from"], m["text"])
                          for m in msgs[-4:])

    def _add(self, *a):
        ok, msg = add_friend(self.ti.text)
        if ok:
            audio.play_sfx("unlock")
        self._rebuild()

    def _remove(self, name):
        remove_friend(name)
        audio.play_sfx("click")
        self._rebuild()

    def _send(self, text):
        add_quick_message(state()["player"]["name"], text)
        audio.play_sfx("click")
        self.log.text = self._log_text()


def app():
    from kivy.app import App
    return App.get_running_app()
