"""Testes do modo Torneio (Copa Masters): chave, simulação e recompensas."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(
    __file__))))
os.environ["MASTERS_DATA_DIR"] = tempfile.mkdtemp(prefix="mof_tourney_")

from audio import audio as audio_mgr
audio_mgr.play_sfx = lambda name: None
audio_mgr.play_music = lambda name: None
audio_mgr.stop_music = lambda: None

import pytest
from game_state import state, reset, has_skin
from main import MastersOfFightApp
from menus import pairs


@pytest.fixture(autouse=True)
def clean_save():
    reset()
    yield


def make_app():
    app = MastersOfFightApp.__new__(MastersOfFightApp)
    app.tournament = None
    app.context = "tournament"
    app.combat_setup = lambda *a, **k: None   # não cria FightView headless
    app._open_tournament_screen = lambda: None
    return app


def result(win, frac=0.5):
    return {"win": win, "char_id": "garruk", "ko": win, "combo_max": 3,
            "specials": 1, "p1_hp_frac": frac, "time": 40.0}


def test_bracket_8_has_four_matches():
    app = make_app()
    app.start_tournament(8)
    t = app.tournament
    assert t["size"] == 8 and t["alive"] is True
    assert len(t["bracket"][0]) == 8
    assert len(pairs(t["bracket"][0])) == 4
    assert "garruk" in t["bracket"][0]
    assert all(t["bracket"][0].count(x) >= 1 for x in t["bracket"][0])


def test_bracket_16_and_player_pair():
    app = make_app()
    app.start_tournament(16)
    t = app.tournament
    assert len(t["bracket"][0]) == 16
    assert len(pairs(t["bracket"][0])) == 8
    a, b = next(p for p in pairs(t["bracket"][0]) if "garruk" in p)
    assert app._tournament_opp() in (a, b)


def test_simulate_match_returns_entrant():
    app = make_app()
    winner = app._simulate_match("garruk", "unit7")
    assert winner in ("garruk", "unit7")
    winner2 = app._simulate_match("unit7", "garruk")
    assert winner2 in ("garruk", "unit7")


def test_full_tournament_win_gives_title_and_skin():
    app = make_app()
    app.start_tournament(8)
    for expected_rounds in (2, 3, 3):
        app._on_fight_ended(result(True))
        assert len(app.tournament["bracket"]) == expected_rounds
    assert app.tournament["champion"] == "garruk"
    p = state()["player"]
    assert p["tournament_wins"] == 1
    assert p["points"] == 125          # 3 vitórias (25 cada) + 50 do título
    assert has_skin("garruk", "torneio")
    assert p["level"] > 1


def test_tournament_loss_eliminates_without_reward():
    app = make_app()
    app.start_tournament(8)
    app._on_fight_ended(result(False))
    t = app.tournament
    assert t["alive"] is False and t["champion"] is None
    assert t["eliminated_round"] == 0
    p = state()["player"]
    assert p["tournament_wins"] == 0
    assert p["points"] == 0
    assert not has_skin("garruk", "torneio")


def test_skin_unlock_condition_follows_tournament_wins():
    from characters import char_level_skin_unlock
    app = make_app()
    assert char_level_skin_unlock("garruk")["torneio"][1] is False
    app.start_tournament(8)
    for _ in range(3):                 # oitavas, quartas e final
        app._on_fight_ended(result(True))
    assert app.tournament["champion"] == "garruk"
    assert char_level_skin_unlock("garruk")["torneio"][1] is True
