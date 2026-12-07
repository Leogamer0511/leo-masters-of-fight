"""Testes das Missões Diárias: geração pela data, progresso e recompensa."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(
    __file__))))
os.environ["MASTERS_DATA_DIR"] = tempfile.mkdtemp(prefix="mof_daily_")

from audio import audio as audio_mgr
audio_mgr.play_sfx = lambda name: None
audio_mgr.play_music = lambda name: None
audio_mgr.stop_music = lambda: None

import pytest
import game_state
from game_state import (state, reset, ensure_daily_missions, daily_progress,
                        character_data)
from main import MastersOfFightApp


POOL = [
    {"key": "wins", "text": "Vença %d lutas", "goal": 2, "xp": 40},
    {"key": "kos", "text": "Conquiste %d KOs", "goal": 3, "xp": 60},
    {"key": "survival", "text": "Vença %d onda de Sobrevivência", "goal": 2,
     "xp": 80},
]


@pytest.fixture(autouse=True)
def clean_save(monkeypatch):
    reset()
    monkeypatch.setattr(game_state, "DAILY_POOL", POOL)
    yield


def result(win=True, ko=True, specials=1):
    return {"win": win, "char_id": "garruk", "ko": ko, "combo_max": 2,
            "specials": specials, "p1_hp_frac": 0.5, "time": 30.0}


def test_generation_deterministic_same_day():
    a = ensure_daily_missions()
    b = ensure_daily_missions()
    assert len(a) == 3 and [m["key"] for m in a] == [m["key"] for m in b]
    keys = {m["key"] for m in a}
    assert keys == {"wins", "kos", "survival"}
    assert all(m["progress"] == 0 and not m["done"] for m in a)
    assert all(m["text"] and m["goal"] >= 1 and m["xp"] > 0 for m in a)


def test_progress_and_fixed_reward():
    ensure_daily_missions()
    xp_before = state()["player"]["xp"]
    daily_progress("wins", 1, "garruk")
    m = next(m for m in state()["daily"]["missions"] if m["key"] == "wins")
    assert m["progress"] == 1 and not m["done"]
    daily_progress("wins", 1, "garruk")
    assert m["done"] is True and m["progress"] == 2
    assert state()["player"]["xp"] == xp_before + 40
    assert character_data("garruk")["xp"] == int(40 * 0.6)


def test_progress_capped_and_no_double_reward():
    ensure_daily_missions()
    daily_progress("kos", 10, "garruk")
    m = next(m for m in state()["daily"]["missions"] if m["key"] == "kos")
    assert m["done"] is True and m["progress"] == 3
    xp = state()["player"]["xp"]
    daily_progress("kos", 1, "garruk")
    assert state()["player"]["xp"] == xp
    assert m["progress"] == 3


def test_new_day_generates_fresh_missions(monkeypatch):
    ensure_daily_missions()
    daily_progress("wins", 2, "garruk")
    monkeypatch.setattr(game_state, "today", lambda: "2099-01-02")
    fresh = ensure_daily_missions()
    assert state()["daily"]["date"] == "2099-01-02"
    assert all(not m["done"] and m["progress"] == 0 for m in fresh)


def test_fight_hooks_feed_missions():
    app = MastersOfFightApp.__new__(MastersOfFightApp)
    app._start_run_fight = lambda: None
    app.start_survival("city")
    app._on_fight_ended(result(win=True, ko=True, specials=2))
    m = {m["key"]: m for m in state()["daily"]["missions"]}
    assert m["wins"]["progress"] == 1
    assert m["kos"]["progress"] == 1
    assert m["survival"]["progress"] == 1


def test_campaign_hook_feeds_missions(monkeypatch):
    monkeypatch.setattr(game_state, "DAILY_POOL", [
        {"key": "campaign", "text": "Complete %d fase de campanha",
         "goal": 1, "xp": 120},
        {"key": "wins", "text": "Vença %d lutas", "goal": 2, "xp": 100},
        {"key": "kos", "text": "Conquiste %d KOs", "goal": 3, "xp": 60},
    ])
    ensure_daily_missions()
    app = MastersOfFightApp.__new__(MastersOfFightApp)
    app._start_run_fight = lambda: None
    app.combat_setup = lambda *a, **k: None
    app.start_campaign(0)
    app.context = "campaign"
    app._on_fight_ended(result(win=True))
    m = {m["key"]: m for m in state()["daily"]["missions"]}
    assert m["campaign"]["done"] is True
    assert state()["campaign"]["stage"] == 1
