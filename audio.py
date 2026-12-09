"""audio.py - Áudio do jogo: síntese procedural de músicas e efeitos (WAV)
+ gerenciador de reprodução com controle de volume e mudo.

As trilhas são geradas na primeira execução (chiptune 8-bit via stdlib `wave`)
e gravadas no diretório de dados do usuário (persistente entre execuções,
importante para o .exe do Windows, que extrai para pasta temporária) —
sem dependências externas.
"""
import math
import os
import random
import struct
import wave

from kivy.logger import Logger
from kivy.core.audio import SoundLoader

from settings import music_volume, sfx_volume, muted
from game_state import data_dir

SR = 22050  # taxa de amostragem

# WAVs gerados vão para a pasta de dados do usuário (persistente):
# no PC fica em ~/.masters_of_fight; no Android, no app storage
MUSIC_DIR = os.path.join(data_dir(), "music")
SFX_DIR = os.path.join(data_dir(), "sfx")

# --------------------------------------------------------------- síntese

def _square(freq, dur, vol=0.5):
    """Onda quadrada (timbre clássico 8-bit)."""
    n = int(SR * dur)
    out = []
    for i in range(n):
        v = 1.0 if (math.sin(2 * math.pi * freq * i / SR) >= 0) else -1.0
        # envelope simples para evitar estalos
        env = min(1.0, i / (SR * 0.005), (n - i) / (SR * 0.01))
        out.append(v * vol * max(0.0, env))
    return out


def _triangle(freq, dur, vol=0.5):
    n = int(SR * dur)
    out = []
    for i in range(n):
        ph = (freq * i / SR) % 1.0
        v = 4 * abs(ph - 0.5) - 1
        env = min(1.0, i / (SR * 0.005), (n - i) / (SR * 0.01))
        out.append(v * vol * max(0.0, env))
    return out


def _noise(dur, vol=0.5, decay=True):
    rng = random.Random(7)  # RNG local: não altera a aleatoriedade do jogo
    n = int(SR * dur)
    out = []
    for i in range(n):
        v = rng.uniform(-1, 1)
        if decay:
            v *= (1 - i / n)
        out.append(v * vol)
    return out


def _mix(*tracks):
    n = max(len(t) for t in tracks)
    out = [0.0] * n
    for t in tracks:
        for i, s in enumerate(t):
            out[i] += s
    peak = max(1.0, max(abs(s) for s in out))
    return [s / peak for s in out]


def _concat(*tracks):
    out = []
    for t in tracks:
        out.extend(t)
    return out


NOTE = {"C": 261.63, "C#": 277.18, "D": 293.66, "D#": 311.13, "E": 329.63,
        "F": 349.23, "F#": 369.99, "G": 392.00, "G#": 415.30, "A": 440.00,
        "A#": 466.16, "B": 493.88}


def _freq(name, octave):
    return NOTE[name] * (2 ** (octave - 4))


def _melody(seq, wave_fn=_square, vol=0.32, beat=0.14):
    """seq: lista de (nota|None, oitava, duração_em_beats)."""
    out = []
    for note, octv, beats in seq:
        dur = beat * beats
        if note is None:
            out.extend([0.0] * int(SR * dur))
        else:
            out.extend(wave_fn(_freq(note, octv), dur, vol))
    return out


def _bass(seq, vol=0.4, beat=0.14):
    out = []
    for note, octv, beats in seq:
        dur = beat * beats
        if note is None:
            out.extend([0.0] * int(SR * dur))
        else:
            out.extend(_triangle(_freq(note, octv) / 2, dur, vol))
    return out


# ------------------------------------------------------------ composições

def song_menu():
    melody = _melody([
        ("E", 5, 1), ("G", 5, 1), ("A", 5, 2), ("G", 5, 1), ("E", 5, 1),
        ("D", 5, 2), ("E", 5, 1), ("C", 5, 1), ("D", 5, 2), (None, 0, 1),
        ("E", 5, 1), ("G", 5, 1), ("B", 5, 2), ("A", 5, 1), ("G", 5, 1),
        ("E", 5, 2), ("D", 5, 1), ("C", 5, 1), ("D", 5, 2), (None, 0, 2),
    ])
    bass = _bass([
        ("C", 3, 2), ("C", 3, 2), ("G", 2, 2), ("G", 2, 2),
        ("A", 2, 2), ("A", 2, 2), ("F", 2, 2), ("G", 2, 2),
        ("C", 3, 2), ("C", 3, 2), ("E", 3, 2), ("E", 3, 2),
        ("A", 2, 2), ("F", 2, 2), ("G", 2, 2), ("G", 2, 2),
    ])
    return _mix(melody, bass)


def song_arena(scale_root, tempo=0.13, dark=False):
    """Trilha de combate gerada a partir da escala da arena."""
    roots = ["C", "D", "E", "F", "G", "A", "B"]
    i = roots.index(scale_root)
    minor = [0, 2, 3, 5, 7, 8, 10]
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    def deg(d, o=4):
        return names[(i + minor[d % 7] + 12 * (d // 7)) % 12], o + \
            (i + minor[d % 7]) // 12
    melody = _melody([
        (*deg(0, 5), 1), (*deg(2, 5), 1), (*deg(4, 5), 1), (*deg(3, 5), 1),
        (*deg(2, 5), 2), (*deg(0, 5), 1), (*deg(4, 5), 3),
        (*deg(5, 5), 1), (*deg(4, 5), 1), (*deg(3, 5), 2), (*deg(1, 5), 2),
        (*deg(0, 5), 4),
    ], vol=0.3, beat=tempo)
    pattern = [0, 0, 3, 3, 4, 4, 3, 2] if not dark else [0, 1, 0, 3, 0, 4, 3, 2]
    bass = _bass([(*deg(d, 3), 2) for d in pattern], beat=tempo)
    hits = []
    total = int(SR * tempo * 16)
    for k in range(0, total, int(SR * tempo * 2)):
        hits.append([0.0] * k)
        hits.append(_noise(0.05, 0.25))
    return _mix(melody, bass, _concat(*hits)[:total])


def song_victory():
    melody = _melody([
        ("C", 5, 1), ("E", 5, 1), ("G", 5, 1), ("C", 6, 2),
        ("G", 5, 1), ("C", 6, 3),
    ], vol=0.4)
    bass = _bass([("C", 3, 2), ("F", 2, 2), ("G", 2, 2), ("C", 3, 2)])
    return _mix(melody, bass)


def song_defeat():
    return _mix(_melody([
        ("E", 4, 2), ("D", 4, 2), ("C", 4, 2), (None, 0, 1), ("B", 3, 4),
    ], vol=0.4), _bass([("C", 2, 4), ("G", 1, 4)]))


def song_credits():
    return song_menu()

# ------------------------------------------------------------------- sfx

def sfx_hit():
    return _mix(_noise(0.09, 0.8), _square(140, 0.09, 0.5))


def sfx_heavy():
    return _mix(_noise(0.16, 0.9), _square(90, 0.16, 0.6))


def sfx_special():
    a = _square(440, 0.1, 0.4)
    b = _square(660, 0.1, 0.4)
    c = _square(880, 0.14, 0.4)
    return _concat(a, b, c)


def sfx_jump():
    out = []
    n = int(SR * 0.15)
    for i in range(n):
        f = 250 + 500 * i / n
        v = 1.0 if (math.sin(2 * math.pi * f * i / SR) >= 0) else -1.0
        out.append(v * 0.35 * (1 - i / n))
    return out


def sfx_block():
    return _mix(_noise(0.06, 0.5), _square(700, 0.06, 0.35))


def sfx_dash():
    return _noise(0.12, 0.35)


def sfx_ko():
    out = []
    n = int(SR * 0.6)
    for i in range(n):
        f = 300 * (1 - i / n) + 40
        v = 1.0 if (math.sin(2 * math.pi * f * i / SR) >= 0) else -1.0
        out.append(v * 0.5 * (1 - i / n))
    return _mix(out, _noise(0.5, 0.4))


def sfx_click():
    return _square(880, 0.05, 0.3)


def sfx_unlock():
    return _concat(_square(523, 0.09, 0.35), _square(659, 0.09, 0.35),
                   _square(784, 0.09, 0.35), _square(1047, 0.18, 0.35))


def sfx_projectile():
    out = []
    n = int(SR * 0.2)
    for i in range(n):
        f = 900 - 500 * i / n
        v = 1.0 if (math.sin(2 * math.pi * f * i / SR) >= 0) else -1.0
        out.append(v * 0.3 * (1 - i / n))
    return out


def sfx_count():
    return _square(440, 0.12, 0.4)

# ------------------------------------------------------------ gravação WAV

def _write_wav(path, samples):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        frames = b"".join(
            struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32000))
            for s in samples)
        w.writeframes(frames)


MUSIC = {
    "menu": song_menu,
    "city": lambda: song_arena("C", 0.13),
    "forest": lambda: song_arena("D", 0.15),
    "castle": lambda: song_arena("A", 0.15, dark=True),
    "volcano": lambda: song_arena("E", 0.11, dark=True),
    "masters": lambda: song_arena("G", 0.12),
    "beach": lambda: song_arena("F", 0.15),
    "graveyard": lambda: song_arena("B", 0.10, dark=True),
    "space": lambda: song_arena("C", 0.09, dark=True),
    "victory": song_victory,
    "defeat": song_defeat,
}

SFX = {
    "hit": sfx_hit, "heavy": sfx_heavy, "special": sfx_special,
    "jump": sfx_jump, "block": sfx_block, "dash": sfx_dash,
    "ko": sfx_ko, "click": sfx_click, "unlock": sfx_unlock,
    "projectile": sfx_projectile, "count": sfx_count,
}


def ensure_audio_assets(force=False):
    """Gera os WAVs na primeira execução (rápido, ~2s no total)."""
    for name, fn in MUSIC.items():
        path = os.path.join(MUSIC_DIR, "%s.wav" % name)
        if force or not os.path.exists(path):
            _write_wav(path, fn())
    for name, fn in SFX.items():
        path = os.path.join(SFX_DIR, "%s.wav" % name)
        if force or not os.path.exists(path):
            _write_wav(path, fn())


# --------------------------------------------------------- gerenciador

class AudioManager:
    """Reproduz música em loop e efeitos, respeitando volume e mudo."""

    def __init__(self):
        self._music = {}
        self._sfx = {}
        self._current = None
        self._ready = False

    def init(self):
        if self._ready:
            return
        try:
            ensure_audio_assets()
            self._ready = True
        except Exception as e:
            Logger.error("Audio: falha ao gerar assets: %s" % e)
            self._ready = True  # não trava o jogo sem som

    def _load_music(self, name):
        if name not in self._music:
            path = os.path.join(MUSIC_DIR, "%s.wav" % name)
            self._music[name] = SoundLoader.load(path)
        return self._music.get(name)

    def play_music(self, name):
        self.init()
        if muted():
            return
        if self._current == name:
            return
        self.stop_music()
        snd = self._load_music(name)
        if snd:
            snd.loop = True
            snd.volume = music_volume()
            snd.play()
            self._current = name

    def stop_music(self):
        if self._current:
            snd = self._music.get(self._current)
            if snd:
                snd.stop()
        self._current = None

    def play_music_if_unmuted(self, name):
        """Chamar depois de desmutar para retomar a trilha atual."""
        self.play_music(name)

    def apply_volume(self):
        snd = self._music.get(self._current)
        if snd:
            snd.volume = 0 if muted() else music_volume()

    def play_sfx(self, name):
        self.init()
        if muted():
            return
        if name not in self._sfx:
            path = os.path.join(SFX_DIR, "%s.wav" % name)
            snd = SoundLoader.load(path)
            if snd is None:
                return
            self._sfx[name] = snd
        snd = self._sfx[name]
        snd.volume = sfx_volume()
        if snd.state == "play":
            snd.stop()
        snd.play()


audio = AudioManager()
