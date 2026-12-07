"""settings.py - Configurações do jogo (persistidas no save.json)."""
from game_state import state, save


def get(key, default=None):
    return state()["settings"].get(key, default)


def set(key, value):
    state()["settings"][key] = value
    save()


def music_volume():
    return float(get("music_volume", 0.7))


def sfx_volume():
    return float(get("sfx_volume", 0.9))


def muted():
    return bool(get("muted", False))


def difficulty():
    return get("difficulty", "normal")


def set_difficulty(d):
    if d in ("easy", "normal", "hard", "boss"):
        set("difficulty", d)
