"""Testes das correções de revisão: save atômico e desbloqueio de skins."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(
    __file__))))
os.environ["MASTERS_DATA_DIR"] = tempfile.mkdtemp(prefix="mof_fixes_")

from audio import audio as audio_mgr
audio_mgr.play_sfx = lambda name: None
audio_mgr.play_music = lambda name: None
audio_mgr.stop_music = lambda: None

import json
import pytest
from game_state import state, reset, save, SAVE_FILE
from characters import char_level_skin_unlock


@pytest.fixture(autouse=True)
def clean_save():
    reset()
    yield


def test_save_atomico_sem_arquivo_temporario():
    save()
    assert os.path.exists(SAVE_FILE)
    assert not os.path.exists(SAVE_FILE + ".tmp")
    with open(SAVE_FILE, "r", encoding="utf-8") as f:
        json.load(f)


def test_skin_lendaria_exige_campanha_completa():
    char_id = "garruk"
    state()["characters"][char_id] = {"level": 15, "xp": 0, "skills": [],
                                      "skins": ["normal"], "skin": "normal",
                                      "wins": 0, "evolution": 0}
    save()
    assert char_level_skin_unlock(char_id)["legendary"][1] is False
    state()["campaign"]["cleared"] = True
    save()
    assert char_level_skin_unlock(char_id)["legendary"][1] is True


def test_skin_lendaria_nao_desbloqueia_so_com_nivel():
    char_id = "garruk"
    state()["characters"][char_id] = {"level": 20, "xp": 0, "skills": [],
                                      "skins": ["normal"], "skin": "normal",
                                      "wins": 0, "evolution": 0}
    state()["campaign"]["cleared"] = False
    save()
    assert char_level_skin_unlock(char_id)["legendary"][1] is False
