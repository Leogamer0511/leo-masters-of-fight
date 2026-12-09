"""game_state.py - Estado global e persistência (save/load) do jogo.

Todos os dados de progressão do jogador ficam em um único dicionário,
salvo em JSON no diretório de dados do usuário (funciona no PC e no Android).
Nenhum dado online/falso é gerado aqui: tudo é local e real.
"""
import datetime
import json
import os
import random
import time

from kivy.utils import platform


def data_dir():
    """Diretório de dados persistentes (Android usa app storage)."""
    if platform == "android":
        from android.storage import app_storage_path  # noqa
        return app_storage_path()
    base = os.environ.get("MASTERS_DATA_DIR")
    if base:
        return base
    return os.path.join(os.path.expanduser("~"), ".masters_of_fight")


SAVE_FILE = os.path.join(data_dir(), "save.json")

DEFAULT_SAVE = {
    "player": {
        "name": "Lutador",
        "level": 1,
        "xp": 0,
        "points": 0,          # pontos de ranking
        "wins": 0,
        "losses": 0,
        "kos": 0,
        "specials_landed": 0,
        "combos_max": 0,
        "fights": 0,
        "survival_best": 0,
        "boss_rush_cleared": False,
        "tournament_wins": 0,
        "created": time.time(),
    },
    "selected_character": "garruk",
    "characters": {},          # id -> {level, xp, skills:[ids], skins:[ids], skin:"normal"}
    "campaign": {"stage": 0, "cleared": False},
    "settings": {"music_volume": 0.7, "sfx_volume": 0.9, "muted": False,
                 "difficulty": "normal"},
    "friends": [],             # [{name, added_at, challenge_open}]
    "quick_messages": [],      # [{from, text, at}] - somente mensagens predefinidas
    "clubs": {"created": None, "member_of": None,
              "owned_club": None, "missions": {}},
    "daily": {"date": "", "missions": []},
    "club_log": [],
    "unlocks_seen": [],
}

_state = None


def state():
    """Carrega (uma única vez) e retorna o estado do jogo."""
    global _state
    if _state is None:
        _state = load()
    return _state


def load():
    s = json.loads(json.dumps(DEFAULT_SAVE))  # cópia profunda do padrão
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                disk = json.load(f)
            _merge(s, disk)
        except (ValueError, OSError):
            # save corrompido: mantém padrão, sem crash
            pass
    return s


def _merge(base, extra):
    """Mescla dicionários recursivamente mantendo chaves novas do padrão."""
    for k, v in extra.items():
        if k in base and isinstance(base[k], dict) and isinstance(v, dict):
            _merge(base[k], v)
        else:
            base[k] = v


def save():
    os.makedirs(data_dir(), exist_ok=True)
    tmp = SAVE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state(), f, ensure_ascii=False, indent=1)
    os.replace(tmp, SAVE_FILE)


def reset():
    global _state
    _state = json.loads(json.dumps(DEFAULT_SAVE))
    save()


# ---------------------------------------------------------------- progressão

def xp_for_level(level):
    """XP total acumulado necessário para atingir `level`."""
    return int(100 * (level - 1) * (level) / 2)


def add_player_xp(amount):
    """Adiciona XP ao jogador e sobe de nível quando possível.
    Retorna (niveis_ganhos, novo_nivel)."""
    p = state()["player"]
    p["xp"] += int(amount)
    gained = 0
    while p["xp"] >= xp_for_level(p["level"] + 1):
        p["xp"] -= xp_for_level(p["level"] + 1)
        p["level"] += 1
        gained += 1
    save()
    return gained, p["level"]


def add_points(amount):
    p = state()["player"]
    p["points"] = max(0, p["points"] + int(amount))
    save()
    return p["points"]


def character_data(char_id):
    """Garante e retorna a estrutura de progresso de um personagem."""
    chars = state()["characters"]
    if char_id not in chars:
        chars[char_id] = {"level": 1, "xp": 0, "skills": [],
                          "skins": ["normal"], "skin": "normal",
                          "wins": 0, "evolution": 0}
    return chars[char_id]


def add_character_xp(char_id, amount):
    cd = character_data(char_id)
    cd["xp"] += int(amount)
    gained = 0
    while cd["xp"] >= xp_for_level(cd["level"] + 1):
        cd["xp"] -= xp_for_level(cd["level"] + 1)
        cd["level"] += 1
        gained += 1
    save()
    return gained, cd["level"]


def record_fight(win, ko, combo_max, char_id, points_delta=None):
    """Registra a luta. points_delta=None usa o padrão (+25/-10 do ladder);
    modos com vida compartilhada passam valores próprios (ex.: +1 por onda)."""
    p = state()["player"]
    p["fights"] += 1
    if win:
        p["wins"] += 1
        p["points"] += 25 if points_delta is None else points_delta
        character_data(char_id)["wins"] += 1
    else:
        p["losses"] += 1
        p["points"] = max(0, p["points"] -
                          (10 if points_delta is None else 0))
    if ko:
        p["kos"] += 1
    p["combos_max"] = max(p["combos_max"], int(combo_max))
    save()


# ------------------------------------------------------- desbloqueios/skins

# ------------------------------------------------------------ missões diárias

# Pool fixo e transparente: 3 missões por dia escolhidas pela data (sem
# aleatoriedade paga e sem repetição no mesmo dia).
DAILY_POOL = [
    {"key": "wins", "text": "Vença %d lutas", "goal": 2, "xp": 100},
    {"key": "kos", "text": "Conquiste %d KOs", "goal": 3, "xp": 60},
    {"key": "specials", "text": "Acerte %d golpes especiais", "goal": 5,
     "xp": 80},
    {"key": "campaign", "text": "Complete %d fase de campanha", "goal": 1,
     "xp": 120},
    {"key": "survival", "text": "Vença %d onda de Sobrevivência", "goal": 2,
     "xp": 80},
    {"key": "fights", "text": "Lute %d vezes (qualquer modo)", "goal": 3,
     "xp": 50},
]


def today():
    return datetime.date.today().isoformat()


def ensure_daily_missions():
    """Gera as missões do dia (determinístico pela data) e respeita o save."""
    daily = state()["daily"]
    if daily.get("date") == today() and daily.get("missions"):
        return daily["missions"]
    seed = int(today().replace("-", ""))
    picks = random.Random(seed).sample(DAILY_POOL, 3)
    daily["date"] = today()
    daily["missions"] = [{"key": m["key"], "text": m["text"] % m["goal"],
                          "goal": m["goal"], "xp": m["xp"], "progress": 0,
                          "done": False} for m in picks]
    save()
    return daily["missions"]


def daily_progress(key, add=1, char_id=None):
    """Conta progresso de uma missão diária; recompensa fixa ao completar."""
    for m in ensure_daily_missions():
        if m["key"] != key or m["done"]:
            continue
        m["progress"] = min(m["goal"], m["progress"] + add)
        if m["progress"] >= m["goal"]:
            m["done"] = True
            add_player_xp(m["xp"])
            add_character_xp(char_id or state()["selected_character"],
                             int(m["xp"] * 0.6))
    save()


def has_skin(char_id, skin_id):
    return skin_id in character_data(char_id)["skins"]


def unlock_skin(char_id, skin_id):
    cd = character_data(char_id)
    if skin_id not in cd["skins"]:
        cd["skins"].append(skin_id)
        save()
        return True
    return False


def set_skin(char_id, skin_id):
    cd = character_data(char_id)
    if skin_id in cd["skins"]:
        cd["skin"] = skin_id
        save()
        return True
    return False


def has_skill(char_id, skill_id):
    return skill_id in character_data(char_id)["skills"]


def unlock_skill(char_id, skill_id):
    cd = character_data(char_id)
    if skill_id not in cd["skills"]:
        cd["skills"].append(skill_id)
        save()
        return True
    return False


def is_character_unlocked(char_def):
    """Condições de desbloqueio verificadas contra o save real."""
    cond = char_def["unlock"]
    t = cond["type"]
    p = state()["player"]
    if t == "free":
        return True
    if t == "player_level":
        return p["level"] >= cond["value"]
    if t == "wins":
        return p["wins"] >= cond["value"]
    if t == "campaign_stage":
        return state()["campaign"]["stage"] > cond["value"]
    if t == "character_level":
        return character_data(cond["char"])["level"] >= cond["value"]
    return False


def unlock_condition_text(char_def):
    cond = char_def["unlock"]
    t = cond["type"]
    if t == "free":
        return "Disponível"
    if t == "player_level":
        return "Desbloqueia no nível %d do jogador" % cond["value"]
    if t == "wins":
        return "Desbloqueia com %d vitórias" % cond["value"]
    if t == "campaign_stage":
        return "Complete a fase %d da Campanha" % (cond["value"] + 1)
    if t == "character_level":
        return "Eleve %s ao nível %d" % (cond["char"].title(), cond["value"])
    return "???"


# ------------------------------------------------------------- social local

def add_friend(name):
    name = name.strip()[:24]
    if not name:
        return False, "Nome vazio"
    friends = state()["friends"]
    if any(f["name"].lower() == name.lower() for f in friends):
        return False, "Já está na lista"
    friends.append({"name": name, "added_at": time.time(),
                    "challenge_open": False})
    save()
    return True, "Amigo adicionado (modo local)"


def remove_friend(name):
    friends = state()["friends"]
    state()["friends"] = [f for f in friends if f["name"] != name]
    save()
    return True


def add_quick_message(sender, text):
    if text not in QUICK_MESSAGES:
        return False
    state()["quick_messages"].append({"from": sender, "text": text,
                                      "at": time.time()})
    # guarda no máximo 30 mensagens
    state()["quick_messages"] = state()["quick_messages"][-30:]
    save()
    return True


QUICK_MESSAGES = ["Olá!", "Bora lutar!", "Boa luta!", "GG!",
                  "Desafio aceito!"]


# ------------------------------------------------------------------- clubes

def create_club(name):
    clubs = state()["clubs"]
    name = name.strip()[:20]
    if not name:
        return False, "Nome vazio"
    if clubs.get("owned_club") or clubs.get("member_of"):
        return False, "Você já participa de um clube"
    clubs["owned_club"] = {"name": name, "points": 0, "members": [
        {"name": state()["player"]["name"], "role": "Líder", "points": 0}
    ], "founded": time.time()}
    save()
    return True, "Clube criado!"


def join_club(name):
    clubs = state()["clubs"]
    if clubs.get("owned_club") or clubs.get("member_of"):
        return False, "Você já participa de um clube"
    clubs["member_of"] = {"name": name, "points": 0, "role": "Membro",
                          "joined": time.time()}
    save()
    return True, "Você entrou no clube %s (modo local)" % name


def leave_club():
    clubs = state()["clubs"]
    clubs["owned_club"] = None
    clubs["member_of"] = None
    save()


def club():
    clubs = state()["clubs"]
    return clubs.get("owned_club") or clubs.get("member_of")


def add_club_points(amount):
    c = club()
    if not c:
        return 0
    c["points"] += int(amount)
    save()
    return c["points"]


def club_mission_progress(key, add=1):
    m = state()["clubs"].setdefault("missions", {})
    m[key] = m.get(key, 0) + add
    save()
    return m[key]


def club_log(text):
    state()["club_log"].append({"text": text, "at": time.time()})
    state()["club_log"] = state()["club_log"][-50:]
    save()
