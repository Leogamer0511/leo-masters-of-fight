"""Testes dos modos com vida compartilhada: Sobrevivência e Boss Rush."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(
    __file__))))
os.environ["MASTERS_DATA_DIR"] = tempfile.mkdtemp(prefix="mof_runs_")

from audio import audio as audio_mgr
audio_mgr.play_sfx = lambda name: None
audio_mgr.play_music = lambda name: None
audio_mgr.stop_music = lambda: None

import pytest
from game_state import state, reset
from main import MastersOfFightApp


@pytest.fixture(autouse=True)
def clean_save():
    reset()
    yield


def make_app():
    app = MastersOfFightApp.__new__(MastersOfFightApp)
    app._start_run_fight = lambda: None   # não cria FightView headless
    return app


def win_result(frac=0.4):
    return {"win": True, "char_id": "garruk", "ko": True, "combo_max": 2,
            "specials": 1, "p1_hp_frac": frac, "time": 30.0}


def loss_result(frac=0.0):
    return {"win": False, "char_id": "garruk", "ko": True, "combo_max": 0,
            "specials": 0, "p1_hp_frac": frac, "time": 30.0}


def test_survival_progression():
    app = make_app()
    app.start_survival("city")
    assert app.run["type"] == "survival" and app.run["wave"] == 1

    for i in range(3):
        app._on_fight_ended(win_result(frac=0.3 + i * 0.1))
        app._run_advance()
    assert app.run["wave"] == 4
    assert app.run["waves_cleared"] == 3
    assert app.run["points"] == 3
    assert state()["player"]["points"] == 3
    assert state()["player"]["survival_best"] == 3
    # vida carrega com cura de 20%, com teto de 1.0
    assert abs(app.run["hp_frac"] - min(1.0, 0.5 + 0.2)) < 1e-9


def test_survival_points_cap_and_best():
    app = make_app()
    app.start_survival("masters")
    for i in range(15):
        app._on_fight_ended(win_result(frac=0.9))
        app._run_advance()
    assert app.run["waves_cleared"] == 15
    assert app.run["points"] == 10          # teto de pontos por run
    assert state()["player"]["points"] == 10
    assert state()["player"]["survival_best"] == 15


def test_survival_loss_records_best():
    app = make_app()
    app.start_survival("city")
    app._on_fight_ended(win_result())
    app._run_advance()
    app._on_fight_ended(loss_result())
    assert state()["player"]["survival_best"] == 1
    # recomeçar zera a run
    app._run_restart()
    assert app.run["wave"] == 1 and app.run["hp_frac"] == 1.0 and \
        app.run["waves_cleared"] == 0


def test_boss_rush_completion():
    app = make_app()
    app.start_boss_rush()
    assert app.run["type"] == "boss_rush" and app.run["stage"] == 0
    for stage in range(3):
        app.context = "boss_rush"
        app._on_fight_ended(win_result(frac=0.5))
        if stage < 2:
            app._run_advance()
            assert app.run["stage"] == stage + 1
            assert app.run["hp_frac"] == min(1.0, 0.5 + 0.3)
    assert state()["player"]["boss_rush_cleared"] is True
    # recompensa de 800 XP aplicada (nível sobe)
    assert state()["player"]["level"] > 1


def test_boss_rush_loss_does_not_clear():
    app = make_app()
    app.start_boss_rush()
    app._on_fight_ended(loss_result())
    assert state()["player"]["boss_rush_cleared"] is False
    app._run_restart()
    assert app.run["stage"] == 0 and app.run["hp_frac"] == 1.0
