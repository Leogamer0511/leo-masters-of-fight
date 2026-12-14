"""Testes de regressão: telas AMIGOS e CLUBES montam sem quebrar.

Elas usam retro_btn(..., width=dp(...)) para botões de largura fixa dentro
de BoxLayout horizontal, então o helper precisa aceitar width.
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(
    __file__))))
os.environ.setdefault("MASTERS_DATA_DIR",
                      tempfile.mkdtemp(prefix="mof_screens_"))
os.environ["KIVY_NO_ARGS"] = "1"

from kivy.config import Config
Config.set("graphics", "window", "mock")

from kivy.metrics import dp
import pytest

from audio import audio as audio_mgr
audio_mgr.play_sfx = lambda name: None
audio_mgr.play_music = lambda name: None
audio_mgr.stop_music = lambda: None

from menus import retro_btn
from game_state import reset, add_friend, create_club
from friends import FriendsScreen
from clubs import ClubsScreen


@pytest.fixture(autouse=True)
def clean_save():
    reset()
    yield


def test_retro_btn_aceita_width():
    btn = retro_btn("TESTE", lambda: None, height=dp(40),
                    size_hint=(None, 1), width=dp(130))
    assert btn.width == dp(130)
    assert tuple(btn.size_hint) == (None, 1)


def test_retro_btn_sem_width_mantem_padrao():
    btn = retro_btn("TESTE", lambda: None)
    assert tuple(btn.size_hint) == (1, None)


def test_tela_amigos_monta_vazia():
    tela = FriendsScreen()
    tela._rebuild()
    assert tela.layout.children


def test_tela_amigos_monta_com_amigo():
    add_friend("Ryu")
    tela = FriendsScreen()
    tela._rebuild()
    assert tela.layout.children


def test_tela_clubes_monta_sem_clube():
    tela = ClubsScreen()
    tela._rebuild()
    assert tela.layout.children


def test_tela_clubes_monta_com_clube():
    create_club("Time Leo")
    tela = ClubsScreen()
    tela._rebuild()
    assert tela.layout.children
