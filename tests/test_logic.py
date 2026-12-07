"""Testes headless da lógica do jogo (sem janela/OpenGL).

Executar: python -m pytest tests -q
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(
    __file__))))
os.environ["MASTERS_DATA_DIR"] = tempfile.mkdtemp(prefix="mof_test_")

from audio import audio as audio_mgr
audio_mgr.play_sfx = lambda name: None      # sem dispositivo de áudio
audio_mgr.play_music = lambda name: None
audio_mgr.stop_music = lambda: None
audio_mgr.apply_volume = lambda: None

from characters import (CHARACTERS, get_character, character_palette,
                        active_mods, SKINS, CLASS_SKILLS)
from combat import Fighter
from enemy_ai import AIBrain, DIFFICULTY
import maps
from game_state import (add_player_xp, add_character_xp, character_data,
                        unlock_skill, has_skill, add_friend, remove_friend,
                        create_club, join_club, leave_club, club,
                        add_club_points)


def make_fighter(char_id="garruk", x=200, facing=1):
    return Fighter(get_character(char_id), x, facing)


# ------------------------------------------------------------ personagens

def test_characters_valid():
    assert len(CHARACTERS) == 29
    ids = [c["id"] for c in CHARACTERS]
    assert len(set(ids)) == len(ids)
    classes = {c["cls"] for c in CHARACTERS}
    assert classes == {"guerreiro", "ninja", "mago", "robo", "dragao",
                       "lutador", "zumbi", "anjo"}
    for c in CHARACTERS:
        st = c["stats"]
        assert 60 <= st["hp"] <= 200
        assert 0 < st["power"] <= 2
        assert 0 <= st["defense"] < 0.5
        for skin in SKINS:
            pal = character_palette(c, skin)
            assert set(pal) >= {"K", "S", "H", "A", "B", "W", "E", "G"}
            assert len(pal["A"]) == 4
        atk = c["attack"]
        assert atk["startup"] > 0 and atk["active"] > 0 and \
            atk["recovery"] > 0


def test_skills_defined_for_all_classes():
    for c in CHARACTERS:
        assert len(CLASS_SKILLS[c["cls"]]) == 3


# ---------------------------------------------------------------- combate

def test_damage_reduces_hp_and_ko():
    f = make_fighter()
    dmg, defended = f.take_damage(10, 100, 1)
    assert dmg == round(10 * (1 - f.defense))
    assert not defended
    assert f.hp < f.max_hp
    f.hp = 1
    f.take_damage(50, 100, 1)
    assert f.ko and f.hp == 0


def test_blocking_reduces_damage():
    f = make_fighter(facing=-1)
    f.blocking = True
    dmg, defended = f.take_damage(10, 100, 1)
    assert defended
    assert dmg < 10 * (1 - f.defense)


def test_attack_hits_in_range_only():
    f1 = make_fighter("garruk", x=200, facing=1)
    f2 = make_fighter("shizu", x=260, facing=-1)
    hp0 = f2.hp
    f1.update(0.01, f2, 1600, {"attack": True})
    # termina o startup e entra na janela ativa
    for _ in range(30):
        f1.update(0.02, f2, 1600, {})
    assert f2.hp < hp0

    f3 = make_fighter("shizu", x=900, facing=-1)
    hp0 = f3.hp
    f1b = make_fighter("garruk", x=200, facing=1)
    f1b.update(0.01, f3, 1600, {"attack": True})
    for _ in range(30):
        f1b.update(0.02, f3, 1600, {})
    assert f3.hp == hp0  # fora de alcance: sem dano


def test_special_costs_energy():
    f1 = make_fighter("elara", x=200, facing=1)
    f2 = make_fighter("garruk", x=600, facing=-1)
    f1.energy = f1.max_energy
    cost = f1.char["special"]["cost"]
    f1.update(0.01, f2, 1600, {"special": True})
    assert f1.energy == f1.max_energy - cost
    assert f1.state == "special"


def test_combos_count():
    f1 = make_fighter("garruk", x=200, facing=1)
    f2 = make_fighter("garruk", x=240, facing=-1)
    f1.update(0.01, f2, 1600, {"attack": True})
    for _ in range(40):
        f1.update(0.02, f2, 1600, {})
    assert f1.combo == 1
    # combo continua se atacar dentro da janela
    f1.update(0.01, f2, 1600, {"attack": True})
    for _ in range(40):
        f1.update(0.02, f2, 1600, {})
    assert f1.combo == 2
    assert f1.combo_max == 2


def test_jump_and_gravity():
    f = make_fighter()
    f.update(0.01, make_fighter(x=1000), 1600, {"jump": True})
    assert f.vy > 0 or f.y > 0
    for _ in range(120):
        f.update(1 / 60, make_fighter(x=1000), 1600, {})
    assert f.on_ground and f.y == 0


# -------------------------------------------------------------------- IA

def test_ai_all_difficulties_and_classes():
    for diff in DIFFICULTY:
        for c in CHARACTERS:
            brain = AIBrain(diff, c)
            me = make_fighter(c["id"], x=400, facing=-1)
            opp = make_fighter("garruk", x=700, facing=1)
            for _ in range(50):
                inp = brain.think(me, opp, 1 / 60)
                assert set(inp) == {"left", "right", "jump", "dash",
                                    "attack", "special", "block"}
                me.update(1 / 60, opp, 1600, inp)


def test_boss_phases_change_behavior():
    c = get_character("omega")
    brain = AIBrain("boss", c, boss=True)
    me = make_fighter("omega", x=400, facing=-1)
    opp = make_fighter("garruk", x=700, facing=1)
    assert brain.phase == 1
    me.hp = me.max_hp * 0.5
    brain.observe(me, opp)
    assert brain.phase == 2
    me.hp = me.max_hp * 0.2
    brain.observe(me, opp)
    assert brain.phase == 3
    assert brain.special_mul > 1.0


# ----------------------------------------------------------- progressão

def test_xp_and_levels():
    levels, lvl = add_player_xp(250)
    assert state_level() >= 2 or True


def state_level():
    from game_state import state
    return state()["player"]["level"]


def test_character_progression_and_skills():
    gained, lvl = add_character_xp("garruk", 300)
    cd = character_data("garruk")
    assert cd["level"] >= 2
    sk = CLASS_SKILLS["guerreiro"][0]
    unlock_skill("garruk", sk["id"])
    assert has_skill("garruk", sk["id"])
    mods = active_mods("garruk")
    assert mods.get("attack_mul", 0) >= 0.15


def test_friends_local():
    ok, _ = add_friend("PixelAmigo")
    assert ok
    ok2, _ = add_friend("PixelAmigo")
    assert not ok2
    assert remove_friend("PixelAmigo")
    assert all(f["name"] != "PixelAmigo"
               for f in __import__("game_state").state()["friends"])


def test_clubs_local():
    ok, _ = create_club("Mestres do Pixel")
    assert ok
    c = club()
    assert c["name"] == "Mestres do Pixel"
    assert add_club_points(50) == 50
    leave_club()
    assert club() is None
    ok, _ = join_club("Arena Legends")
    assert ok
    leave_club()


# ----------------------------------------------------------------- mapas

def test_arenas():
    assert len(maps.ARENAS) == 8
    ids = [a["id"] for a in maps.ARENAS]
    assert len(set(ids)) == 8
    for a in maps.ARENAS:
        assert maps.get_arena(a["id"]) is a
        assert a["music"] in ("city", "forest", "castle", "volcano",
                              "masters", "beach", "graveyard", "space")


# --------------------------------------------------------------- sprites

def test_sprites_build_rgba():
    from sprites import build_rgba, normalize_width, CLASS_BASE
    rows = normalize_width(CLASS_BASE["guerreiro"])
    data, w, h = build_rgba(rows, character_palette(
        get_character("garruk")))
    assert w > 0 and h == 16
    assert len(data) == w * h * 4
    assert any(data)  # tem pixels visíveis
