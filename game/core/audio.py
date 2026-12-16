"""Audio Manager: SFX retro, Soundboard Manueltrack e tracce .ogg reali da assets/music/."""

from __future__ import annotations

import numpy as np
import pygame

from game.paths import get_override_root, get_resource_root

SAMPLE_RATE = 44100

# Mappatura tracce reali Adventure Pack 1 (.ogg) per ogni contesto di gioco
TRACK_MAP = {
    "explore": "happywalking.ogg",
    "explore_chill": "exploration.ogg",
    "explore_quirky": "dark-happy-world.ogg",
    "explore_climb": "Going Up.ogg",
    "explore_night": "chibi-robot-b.ogg",
    "action": "arcade.ogg",
    "action_hard": "hurry_up_and_run.ogg",
    "final_boss": "fantasy Dragon.ogg",
}


def _to_pygame_sound(mono_wave: np.ndarray, volume: float = 0.36) -> pygame.mixer.Sound:
    clipped = np.clip(mono_wave * volume, -1.0, 1.0)
    pcm = (clipped * 32767.0).astype(np.int16)
    stereo = np.column_stack((pcm, pcm))
    return pygame.sndarray.make_sound(stereo)


class AudioManager:
    """Gestisce SFX, Soundboard e musica reale .ogg da assets/music/ (con override opzionali)."""

    def __init__(self, enabled: bool = True, music_volume: float = 0.5, sfx_volume: float = 0.7) -> None:
        self.enabled = False
        self.music_enabled = True
        self.music_volume = max(0.0, min(1.0, music_volume))
        self.sfx_volume = max(0.0, min(1.0, sfx_volume))
        self.sfx: dict[str, pygame.mixer.Sound] = {}
        self._sfx_base_vols: dict[str, float] = {}
        self._current_track_path: str | None = None
        self._last_track_key: str = "explore"
        self._pending_track_path: str | None = None
        self._fade_state: str = "idle"  # "idle", "out", "in"
        self._fade_timer: float = 0.0
        self._fade_out_dur: float = 0.42
        self._fade_in_dur: float = 0.52

        if not enabled:
            return
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=2, buffer=512)
            pygame.mixer.set_num_channels(16)
            self.enabled = True
            self._build_sfx()
        except pygame.error:
            self.enabled = False

    def _build_sfx(self) -> None:
        override_dir = get_override_root() / "sfx"

        def load_or_gen(name: str, gen_fn, volume: float = 0.36) -> None:
            wav_path = override_dir / f"{name}.wav"
            if wav_path.exists():
                snd = pygame.mixer.Sound(str(wav_path))
            else:
                snd = _to_pygame_sound(gen_fn(), volume=1.0)
            self._sfx_base_vols[name] = volume
            snd.set_volume(volume * self.sfx_volume)
            self.sfx[name] = snd

        load_or_gen("jump", self._gen_jump, 0.30)
        load_or_gen("stomp", self._gen_stomp, 0.38)
        load_or_gen("coin", self._gen_coin, 0.32)
        load_or_gen("parry", self._gen_parry, 0.42)
        load_or_gen("shot", self._gen_shot, 0.22)
        load_or_gen("hit", self._gen_hit, 0.30)
        load_or_gen("dash", self._gen_dash, 0.25)
        load_or_gen("hurt", self._gen_error, 0.36)
        load_or_gen("clear", self._gen_success, 0.42)
        load_or_gen("super", self._gen_big_yahu, 0.42)
        load_or_gen("airhorn", self._gen_airhorn, 0.38)
        load_or_gen("vine_boom", self._gen_vine_boom, 0.48)
        load_or_gen("bruh", self._gen_bruh, 0.38)
        load_or_gen("big_yahu", self._gen_big_yahu, 0.42)

    def set_music_volume(self, vol: float) -> None:
        self.music_volume = max(0.0, min(1.0, vol))
        self.music_enabled = self.music_volume > 0.0
        if not self.enabled:
            return
        try:
            pygame.mixer.music.set_volume(self._effective_music_volume())
        except pygame.error:
            pass

    def _effective_music_volume(self) -> float:
        if not self.music_enabled:
            return 0.0
        if self._fade_state == "out":
            t = max(0.0, min(1.0, 1.0 - (self._fade_timer / max(0.01, self._fade_out_dur))))
            return self.music_volume * t
        if self._fade_state == "in":
            t = max(0.0, min(1.0, self._fade_timer / max(0.01, self._fade_in_dur)))
            return self.music_volume * t
        return self.music_volume

    def update(self, dt: float) -> None:
        """Gestisce le transizioni morbide fade-out -> cambio traccia -> fade-in tra mappa, livelli e boss."""
        if not self.enabled or self._fade_state == "idle":
            return
        self._fade_timer += dt
        if self._fade_state == "out":
            if self._fade_timer >= self._fade_out_dur:
                nxt = self._pending_track_path
                self._pending_track_path = None
                if nxt:
                    self._start_track_immediately(nxt, start_fade_in=True)
                else:
                    self._fade_state = "idle"
                    try:
                        pygame.mixer.music.stop()
                    except pygame.error:
                        pass
            else:
                try:
                    pygame.mixer.music.set_volume(self._effective_music_volume())
                except pygame.error:
                    pass
        elif self._fade_state == "in":
            if self._fade_timer >= self._fade_in_dur:
                self._fade_state = "idle"
                self._fade_timer = 0.0
            try:
                pygame.mixer.music.set_volume(self._effective_music_volume())
            except pygame.error:
                pass

    def set_sfx_volume(self, vol: float) -> None:
        self.sfx_volume = max(0.0, min(1.0, vol))
        if not self.enabled:
            return
        for name, snd in self.sfx.items():
            base = self._sfx_base_vols.get(name, 0.36)
            snd.set_volume(base * self.sfx_volume)

    def play_sfx(self, name: str) -> None:
        if self.enabled and self.sfx_volume > 0.0 and name in self.sfx:
            self.sfx[name].play()

    def play_voice_bleep(self, pitch: float = 1.0) -> None:
        if not self.enabled or self.sfx_volume <= 0.0:
            return
        dur = 0.035
        t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
        freq = 360.0 * max(0.45, min(2.1, pitch))
        wave = np.sin(2 * np.pi * freq * t) * np.sin(np.pi * t / dur)
        _to_pygame_sound(wave, volume=0.14 * self.sfx_volume).play()

    def play_bgm_for_world(self, world_id: int, level_num: int) -> None:
        if level_num == 10:
            if world_id == 14:
                self.play_bgm("final_boss")
            elif world_id >= 8:
                self.play_bgm("action_hard")
            else:
                self.play_bgm("action")
            return
        world_tracks = {
            1: "explore_chill",
            2: "explore_quirky",
            3: "explore_climb",
            4: "explore_chill",
            5: "explore_night",
            6: "explore_chill",
            7: "action",
            8: "explore_quirky",
            9: "explore_night",
            10: "explore_climb",
            11: "explore_chill",
            12: "explore_climb",
            13: "explore_night",
            14: "action_hard",
        }
        self.play_bgm(world_tracks.get(world_id, "explore"))

    def play_bgm(self, track_name: str) -> None:
        self._last_track_key = track_name
        if not self.enabled or not self.music_enabled:
            return

        # 1. Controlla override utente in assets_override/music/
        override_music = get_override_root() / "music"
        if override_music.exists():
            for ext in (".ogg", ".mp3", ".wav"):
                cand = override_music / f"{track_name}{ext}"
                if cand.exists():
                    self._play_music_file(str(cand))
                    return

        # 2. Altrimenti usa i brani .ogg integrati in assets/music/
        bundled_dir = get_resource_root() / "assets" / "music"
        filename = TRACK_MAP.get(track_name, track_name)
        cand = bundled_dir / filename
        if cand.exists():
            self._play_music_file(str(cand))

    def _start_track_immediately(self, path_str: str, start_fade_in: bool = True) -> None:
        try:
            pygame.mixer.music.load(path_str)
            self._current_track_path = path_str
            if start_fade_in:
                self._fade_state = "in"
                self._fade_timer = 0.0
                pygame.mixer.music.set_volume(0.0)
            else:
                self._fade_state = "idle"
                pygame.mixer.music.set_volume(self.music_volume)
            pygame.mixer.music.play(-1)
        except pygame.error:
            self._fade_state = "idle"

    def _play_music_file(self, path_str: str) -> None:
        if self._current_track_path == path_str and self._pending_track_path is None and pygame.mixer.music.get_busy():
            if self._fade_state == "out":
                self._fade_state = "in"
                self._fade_timer = 0.0
            return
        if self._pending_track_path == path_str and self._fade_state == "out":
            return
        if self._current_track_path is not None and pygame.mixer.music.get_busy():
            # Transizione morbida: sfuma fuori la traccia corrente e poi carica la nuova!
            self._pending_track_path = path_str
            if self._fade_state != "out":
                self._fade_state = "out"
                self._fade_timer = 0.0
        else:
            self._start_track_immediately(path_str, start_fade_in=True)

    def toggle_music(self) -> bool:
        self.music_enabled = not self.music_enabled
        if not self.enabled:
            return self.music_enabled
        if not self.music_enabled:
            pygame.mixer.music.stop()
            self._current_track_path = None
        else:
            self.play_bgm(self._last_track_key)
        return self.music_enabled

    @staticmethod
    def _gen_jump() -> np.ndarray:
        dur = 0.13
        t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
        phase = np.cumsum(2 * np.pi * np.linspace(260, 660, t.size) / SAMPLE_RATE)
        return np.sin(phase) * np.exp(-9 * t) * 0.8

    @staticmethod
    def _gen_stomp() -> np.ndarray:
        dur = 0.12
        t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
        phase = np.cumsum(2 * np.pi * np.linspace(400, 140, t.size) / SAMPLE_RATE)
        return np.sin(phase) * np.exp(-12 * t)

    @staticmethod
    def _gen_coin() -> np.ndarray:
        t1 = np.linspace(0, 0.055, int(SAMPLE_RATE * 0.055), endpoint=False)
        t2 = np.linspace(0, 0.14, int(SAMPLE_RATE * 0.14), endpoint=False)
        return np.concatenate([np.sin(2 * np.pi * 987.77 * t1) * np.exp(-6 * t1), np.sin(2 * np.pi * 1318.51 * t2) * np.exp(-9 * t2)])

    @staticmethod
    def _gen_parry() -> np.ndarray:
        dur = 0.15
        t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
        return (np.sin(2 * np.pi * 880 * t) + np.sin(2 * np.pi * 1320 * t)) * 0.5 * np.exp(-10 * t)

    @staticmethod
    def _gen_shot() -> np.ndarray:
        dur = 0.075
        t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
        phase = np.cumsum(2 * np.pi * np.linspace(960, 420, t.size) / SAMPLE_RATE)
        return np.sin(phase) * np.exp(-18 * t) * 0.7

    @staticmethod
    def _gen_hit() -> np.ndarray:
        dur = 0.085
        t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
        noise = np.random.default_rng(7).uniform(-1, 1, t.size)
        return (noise * 0.4 + np.sin(2 * np.pi * 150 * t) * 0.7) * np.exp(-24 * t)

    @staticmethod
    def _gen_dash() -> np.ndarray:
        dur = 0.11
        t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
        noise = np.random.default_rng(42).uniform(-1, 1, t.size)
        return noise * np.sin(np.pi * t / dur) * np.exp(-7 * t) * 0.6

    @staticmethod
    def _gen_success() -> np.ndarray:
        chunks = []
        for idx, f in enumerate([523.25, 659.25, 783.99, 1046.5]):
            dur = 0.08 if idx < 3 else 0.22
            t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
            chunks.append(np.sin(2 * np.pi * f * t) * np.exp(-6 * t))
        return np.concatenate(chunks)

    @staticmethod
    def _gen_error() -> np.ndarray:
        dur = 0.20
        t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
        return np.sign(np.sin(2 * np.pi * np.linspace(220, 120, t.size) * t)) * np.exp(-9 * t) * 0.5

    @staticmethod
    def _gen_airhorn() -> np.ndarray:
        dur = 0.36
        t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
        w = (np.tanh(2.2 * np.sin(2 * np.pi * 466.16 * t)) + np.tanh(2.2 * np.sin(2 * np.pi * 587.33 * t)) + np.tanh(2.0 * np.sin(2 * np.pi * 698.46 * t))) / 3.0
        return w * np.minimum(1.0, t * 40) * np.exp(-3.5 * np.maximum(0.0, t - 0.12))

    @staticmethod
    def _gen_vine_boom() -> np.ndarray:
        dur = 0.45
        t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
        phase = np.cumsum(2 * np.pi * (120 * np.exp(-9 * t) + 36) / SAMPLE_RATE)
        return np.tanh(2.5 * np.sin(phase)) * np.exp(-4.5 * t)

    @staticmethod
    def _gen_bruh() -> np.ndarray:
        dur = 0.28
        t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
        phase = np.cumsum(2 * np.pi * np.linspace(165, 95, t.size) / SAMPLE_RATE)
        return np.tanh(np.sin(phase) + 0.5 * np.sin(phase * 2)) * np.sin(np.pi * t / dur) * 0.65

    @staticmethod
    def _gen_big_yahu() -> np.ndarray:
        dur = 0.45
        t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
        p1 = np.cumsum(2 * np.pi * np.linspace(261.63, 523.25, t.size) / SAMPLE_RATE)
        p2 = np.cumsum(2 * np.pi * np.linspace(329.63, 659.25, t.size) / SAMPLE_RATE)
        return (np.tanh(1.8 * np.sin(p1)) + np.sin(p2)) * 0.5 * np.exp(-3.0 * np.maximum(0.0, t - 0.16))
