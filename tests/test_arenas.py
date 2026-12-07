"""Testes das novas arenas (Praia, Cemitério, Espaço) e da skin Verão."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(
    __file__))))
os.environ["MASTERS_DATA_DIR"] = tempfile.mkdtemp(prefix="mof_arenas_")

from audio import audio as audio_mgr
audio_mgr.play_sfx = lambda name: None
audio_mgr.play_music = lambda name: None
audio_mgr.stop_music = lambda: None

import pytest
from game_state import state, reset
from characters import SKINS, SKIN_NAMES, char_level_skin_unlock
from combat import Fighter
from audio import MUSIC
import maps


NEW_ARENAS = ["beach", "graveyard", "space"]


@pytest.fixture(autouse=True)
def clean_save():
    reset()
    yield


def test_eight_arenas_registered():
    assert len(maps.ARENAS) == 8
    for aid in NEW_ARENAS:
        a = maps.get_arena(aid)
        assert a["id"] == aid
        assert a["name"] and a["desc"]
        assert a["music"] in MUSIC


def test_get_arena_fallback():
    assert maps.get_arena("inexistente")["id"] == "city"


def test_only_space_has_reduced_gravity():
    assert maps.get_arena("space")["gravity_mul"] < 1.0
    for aid in ("city", "forest", "castle", "volcano", "masters",
                "beach", "graveyard"):
        assert maps.get_arena(aid).get("gravity_mul", 1.0) == 1.0


def test_jump_higher_in_low_gravity():
    from characters import get_character
    dummy_input = {"left": False, "right": False, "jump": False,
                   "dash": False, "attack": False, "special": False,
                   "block": False}

    def peak(gm):
        f1 = Fighter(get_character("garruk"), 200, 1, char_id="garruk")
        f2 = Fighter(get_character("garruk"), 660, -1)
        f1.gravity_mul = gm
        f1.vy = 700.0
        f1.on_ground = False
        top = 0.0
        for _ in range(600):
            f1.update(1 / 60, f2, 960, dummy_input)
            top = max(top, f1.y)
            if f1.vy <= 0 and f1.y == 0:
                break
        return top

    low = peak(maps.get_arena("space")["gravity_mul"])
    normal = peak(1.0)
    assert low > normal * 1.5


def test_verao_skin_unlock_flow():
    assert "verao" in SKINS
    assert SKIN_NAMES["verao"] == "Verão"
    table = char_level_skin_unlock("garruk")
    assert table["verao"][1] is False
    state()["player"]["survival_best"] = 5
    assert char_level_skin_unlock("garruk")["verao"][1] is True


def test_verao_palette_generated_for_all_characters():
    from characters import CHARACTERS, character_palette
    for c in CHARACTERS:
        pal = character_palette(c, "verao")
        assert set(pal) >= {"K", "S", "H", "A", "B", "W", "E", "G"}
