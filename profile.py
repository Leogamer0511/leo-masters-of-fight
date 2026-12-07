"""profile.py - Perfil do jogador: nível, XP, estatísticas, personagens,
evolução e desbloqueio de habilidades.
"""
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

from audio import audio
from characters import CHARACTERS, skills_of, has_skill
from game_state import (state, save, character_data,
                        unlock_skill, is_character_unlocked,
                        unlock_condition_text, xp_for_level)
from menus import retro_btn, title_label, info_label, ACCENT, ACCENT2

EVOLUTION_COST = 500  # XP do personagem por estágio


class ProfileScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.layout = BoxLayout(orientation="vertical", padding=dp(16),
                                spacing=dp(8))
        self.add_widget(self.layout)
        self.bind(on_pre_enter=lambda *a: self._rebuild())

    def _rebuild(self):
        rl = self.layout
        rl.clear_widgets()
        p = state()["player"]
        rl.add_widget(title_label("PERFIL", dp(26)))

        name_row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        name_row.add_widget(info_label("Nome:", dp(15)))
        ti = TextInput(text=p["name"], multiline=False, font_size=dp(14),
                       size_hint_x=0.6)
        ti.bind(on_text_validate=lambda inst: self._set_name(inst.text))
        ti.bind(focus=lambda inst, f: None if f else
                self._set_name(inst.text))
        name_row.add_widget(ti)
        rl.add_widget(name_row)

        xp_next = xp_for_level(p["level"] + 1)
        rl.add_widget(info_label(
            "Nível %d — XP %d/%d — Divisão: ver Ranking" %
            (p["level"], p["xp"], xp_next), dp(14)))
        rl.add_widget(info_label(
            "Vitórias %d | Derrotas %d | KOs %d | Lutas %d | "
            "Maior combo %d | Especiais acertados %d" %
            (p["wins"], p["losses"], p["kos"], p["fights"], p["combos_max"],
             p["specials_landed"]), dp(13)))
        titles = ["Caçador de Chefões"] if \
            p.get("boss_rush_cleared") else []
        if p.get("tournament_wins", 0) >= 1:
            titles.append("Campeão da Copa (x%d)" % p["tournament_wins"])
        rl.add_widget(info_label(
            "Sobrevivência — melhor onda: %d | Torneios vencidos: %d%s" %
            (p.get("survival_best", 0), p.get("tournament_wins", 0),
             "  |  Títulos: " + ", ".join(titles) if titles else ""),
            dp(13)))

        rl.add_widget(title_label("SEUS PERSONAGENS", dp(18)))
        grid = GridLayout(cols=1, spacing=dp(4), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        for c in CHARACTERS:
            cd = character_data(c["id"])
            unlocked = is_character_unlocked(c)
            line = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(6))
            status = "Nv%d XP%d  Evo%d" % (cd["level"], cd["xp"],
                                           cd["evolution"])
            if not unlocked:
                btn = Button(text="🔒 %s — %s" % (c["name"],
                                                  unlock_condition_text(c)),
                             size_hint=(1, None), height=dp(52),
                             disabled=True, background_normal="",
                             font_size=dp(12))
                line.add_widget(btn)
            else:
                lbl = info_label("%s (%s) — %s" % (c["name"],
                                                   c["cls"].title(),
                                                   status), dp(12))
                lbl.size_hint_x = 0.6
                line.add_widget(lbl)
                evo_cost = EVOLUTION_COST
                evo_btn = Button(
                    text="EVOLUIR (+5%% stats) — %d XP" % evo_cost,
                    font_size=dp(10), background_normal="",
                    background_color=ACCENT)
                can_evo = cd["level"] >= (cd["evolution"] + 1) * 5 and \
                    cd["xp"] >= evo_cost and cd["evolution"] < 3
                if can_evo:
                    evo_btn.bind(on_press=lambda inst, cid=c["id"]:
                                 self._evolve(cid))
                else:
                    evo_btn.disabled = True
                line.add_widget(evo_btn)

                pending = [s for s in skills_of(c)
                           if not has_skill(c["id"], s["id"]) and
                           cd["level"] >= s["level"]]
                if pending:
                    sk = pending[0]
                    sk_btn = Button(text="SKILL: %s" % sk["name"],
                                    font_size=dp(10), background_normal="",
                                    background_color=ACCENT2)
                    sk_btn.bind(on_press=lambda inst, cid=c["id"],
                                s2=sk: self._take_skill(cid, s2))
                    line.add_widget(sk_btn)
            grid.add_widget(line)
        scroll = ScrollView()
        scroll.add_widget(grid)
        rl.add_widget(scroll)
        rl.add_widget(retro_btn("VOLTAR",
                                lambda: app().open_screen("menu"),
                                height=dp(44)))

    def _set_name(self, text):
        state()["player"]["name"] = (text or "Lutador").strip()[:20]
        save()

    def _evolve(self, char_id):
        cd = character_data(char_id)
        if cd["xp"] >= EVOLUTION_COST and cd["evolution"] < 3 and \
                cd["level"] >= (cd["evolution"] + 1) * 5:
            cd["xp"] -= EVOLUTION_COST
            cd["evolution"] += 1
            save()
            audio.play_sfx("unlock")
            self._rebuild()

    def _take_skill(self, char_id, skill):
        if unlock_skill(char_id, skill["id"]):
            audio.play_sfx("unlock")
            self._rebuild()


def app():
    from kivy.app import App
    return App.get_running_app()
