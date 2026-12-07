"""Testes das novas classes (Lutador, Zumbi, Anjo) e personagens novos."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(
    __file__))))
os.environ["MASTERS_DATA_DIR"] = tempfile.mkdtemp(prefix="mof_classes_")

from audio import audio as audio_mgr
audio_mgr.play_sfx = lambda name: None
audio_mgr.play_music = lambda name: None
audio_mgr.stop_music = lambda: None

import pytest
from game_state import state, reset, unlock_skill, unlock_condition_text
from characters import (CHARACTERS, get_character, active_mods,
                        char_level_skin_unlock, is_character_unlocked,
                        SKINS, CLASS_SKILLS)
from enemy_ai import PERSONALITY, AIBrain
from combat import Fighter
from sprites import CLASS_BASE

NEW = ["dante", "rocco", "grom", "morgana", "seraph", "lumen"]


@pytest.fixture(autouse=True)
def clean_save():
    reset()
    yield


def ids_of(cls):
    return [c["id"] for c in CHARACTERS if c["cls"] == cls]


def test_six_new_characters_two_per_class():
    assert ids_of("lutador") == ["dante", "rocco"]
    assert ids_of("zumbi") == ["grom", "morgana"]
    assert ids_of("anjo") == ["seraph", "lumen"]
    assert len(CHARACTERS) == 29


def test_every_character_has_personality_sprite_base_and_skills():
    for c in CHARACTERS:
        assert c["cls"] in PERSONALITY, c["id"]
        assert c["cls"] in CLASS_BASE, c["id"]
        assert len(CLASS_SKILLS[c["cls"]]) == 3
        assert unlock_condition_text(c) != "???", c["id"]


def test_sprite_maps_have_consistent_dimensions():
    for cls, rows in CLASS_BASE.items():
        assert len(rows) == 16, cls
        assert all(len(r) == 12 for r in rows), cls


def test_free_and_locked_new_characters():
    assert is_character_unlocked(get_character("dante"))
    assert is_character_unlocked(get_character("grom"))
    assert is_character_unlocked(get_character("seraph"))
    assert not is_character_unlocked(get_character("rocco"))
    state()["player"]["level"] = 3
    assert is_character_unlocked(get_character("rocco"))
    assert not is_character_unlocked(get_character("lumen"))
    state()["campaign"]["stage"] = 4
    assert is_character_unlocked(get_character("lumen"))


def test_active_mods_for_new_classes():
    assert active_mods("dante") == {}
    unlock_skill("dante", "jab")
    assert active_mods("dante") == {"attack_mul": 0.15}
    unlock_skill("grom", "carne")
    unlock_skill("grom", "fome")
    m = active_mods("grom")
    assert m["hp_add"] == 70 and m["power_mul"] == 0.20
    unlock_skill("seraph", "ascensao")
    m = active_mods("seraph")
    assert m["special_mul"] == 0.20 and m["energy_mul"] == 0.15


def test_skin_unlock_table_covers_new_characters():
    for cid in NEW:
        table = char_level_skin_unlock(cid)
        assert set(table) == set(SKINS)
        assert table["normal"][1] is True
        assert table["torneio"][0] == "Vença um Torneio"


def test_new_classes_simulate_fights_without_errors():
    for cid in ("dante", "grom", "seraph"):
        d1, d2 = get_character(cid), get_character("garruk")
        f1 = Fighter(d1, 300, 1, char_id=cid)
        f2 = Fighter(d2, 660, -1)
        b1 = AIBrain("normal", d1)
        b2 = AIBrain("normal", d2)
        arena_w, t = 960, 0.0
        while t < 30 and f1.hp > 0 and f2.hp > 0:
            dt = 1 / 60
            t += dt
            f1.update(dt, f2, arena_w, b1.think(f1, f2, dt))
            f2.update(dt, f1, arena_w, b2.think(f2, f1, dt))
            adx = abs(f2.x - f1.x)
            if adx < 60 and "dash" not in (f1.state, f2.state) \
                    and not f1.ko and not f2.ko:
                push = (60 - adx) / 2
                s = 1 if f2.x >= f1.x else -1
                f1.x = max(40, f1.x - push * s)
                f2.x = max(40, min(arena_w - 40, f2.x + push * s))
        assert f1.hp < f1.max_hp or f2.hp < f2.max_hp, cid
