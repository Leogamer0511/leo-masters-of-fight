"""Teste de integração: luta completa entre duas IAs até o KO."""
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(
    __file__))))
os.environ["MASTERS_DATA_DIR"] = tempfile.mkdtemp(prefix="mof_fight_")

from audio import audio as audio_mgr
audio_mgr.play_sfx = lambda name: None
audio_mgr.play_music = lambda name: None
audio_mgr.stop_music = lambda: None

import pytest
from game_state import reset
from combat import Fighter
from characters import get_character
from enemy_ai import AIBrain


@pytest.fixture(autouse=True)
def clean_save():
    reset()
    yield


def run_fight(c1, d1, c2, d2, max_seconds=60, seed=None):
    # seed opcional: a IA usa aleatoriedade; com seed fixa o resultado da
    # luta é reproduzível e o teste não vira flake
    if seed is not None:
        random.seed(seed)
    f1 = Fighter(get_character(c1), 300, 1, is_player=True)
    f2 = Fighter(get_character(c2), 700, -1)
    b1 = AIBrain(d1, get_character(c1))
    b2 = AIBrain(d2, get_character(c2))
    frames = 0
    while frames < max_seconds * 60:
        dt = 1 / 60
        f1.update(dt, f2, 1600, b1.think(f1, f2, dt))
        f2.update(dt, f1, 1600, b2.think(f2, f1, dt))
        # separação de corpos (mesma regra do FightView)
        if abs(f1.x - f2.x) < 60 and "dash" not in (f1.state, f2.state) \
                and not f1.ko and not f2.ko:
            push = (60 - abs(f1.x - f2.x)) / 2
            s = 1 if f2.x > f1.x else -1
            f1.x = max(40, f1.x - push * s)
            f2.x = max(40, min(1600 - 40, f2.x + push * s))
        frames += 1
        if f1.ko or f2.ko:
            break
    return f1, f2, frames / 60


def test_hard_ai_beats_easy_ai():
    """Melhor de 5: a IA difícil vence a fácil (KO ou HP no tempo) e
    nunca é nocauteada. Melhor de 5 + seeds fixas evita flake por
    aleatoriedade da IA."""
    wins = 0
    for i in range(5):
        f1, f2, secs = run_fight("shizu", "hard", "garruk", "easy", seed=42 + i)
        assert not f1.ko, "IA fácil não deve nocautear a difícil"
        if f2.ko or f1.hp > f2.hp:
            wins += 1
    assert wins >= 3, "IA difícil deve vencer a maioria de 5 lutas"


def test_all_difficulty_pairings_terminate():
    for d1 in ("easy", "normal"):
        f1, f2, secs = run_fight("garruk", d1, "unit7", "normal", seed=7)
        assert f1.ko or f2.ko or f1.hp < f1.max_hp or f2.hp < f2.max_hp
