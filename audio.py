from __future__ import annotations

import math
import os
import random
import wave
from array import array
from typing import Dict

import pygame

from enums import GameState


class AudioManager:
    def __init__(self, assets_dir: str) -> None:
        self.assets_dir = assets_dir
        self.generated_music_path = os.path.join(self.assets_dir, "backsound.wav")
        self.menu_music_path = os.path.join(self.assets_dir, "Magic Jewelry NES Music 2.mp3")
        self.game_music_candidates = [
            os.path.join(self.assets_dir, "backsound_custom.wav"),
            os.path.join(self.assets_dir, "Magic Jewelry NES Music 3.mp3"),
        ]
        self.current_music_path: str | None = None
        self.sounds: Dict[str, pygame.mixer.Sound] = {}
        self._ensure_assets_dir()
        self._load_sounds()

    def apply_music_for_state(self, state: GameState) -> None:
        desired_path = self._resolve_music_path(state)
        if not desired_path or desired_path == self.current_music_path:
            return
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            pygame.mixer.music.load(desired_path)
            pygame.mixer.music.set_volume(0.35)
            pygame.mixer.music.play(-1)
            self.current_music_path = desired_path
        except pygame.error:
            pass

    def play_sound(self, name: str) -> None:
        sound = self.sounds.get(name)
        if not sound:
            return
        try:
            sound.play()
        except pygame.error:
            pass

    def _ensure_assets_dir(self) -> None:
        os.makedirs(self.assets_dir, exist_ok=True)

    def _resolve_music_path(self, state: GameState) -> str:
        if state in (GameState.MENU, GameState.SETTINGS):
            if os.path.exists(self.menu_music_path):
                return self.menu_music_path
            return self._resolve_game_music_path()
        return self._resolve_game_music_path()

    def _resolve_game_music_path(self) -> str:
        for candidate in self.game_music_candidates:
            if os.path.exists(candidate):
                return candidate
        if not os.path.exists(self.generated_music_path):
            self._generate_music(self.generated_music_path)
        return self.generated_music_path

    def _load_sounds(self) -> None:
        self.sounds = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
        except pygame.error:
            return
        definitions = {
            "score": ("sfx_score.wav", lambda path: self._generate_pluck(path, 660.0, 0.28)),
            "fruit": ("sfx_fruit.wav", lambda path: self._generate_fruit_chime(path)),
            "death": ("sfx_death.wav", lambda path: self._generate_death_fall(path)),
            "ui_back": ("sfx_ui_back.wav", lambda path: self._generate_ui_tone(path, 240.0, 0.18, sweep=-120.0)),
            "ui_tab": ("sfx_ui_tab.wav", self._generate_ui_tab_sound),
            "ui_pause": ("sfx_ui_pause.wav", lambda path: self._generate_ui_tone(path, 360.0, 0.25, sweep=-60.0)),
            "ui_toggle": ("sfx_ui_toggle.wav", self._generate_ui_toggle_sound),
            "wall_through": ("sfx_wall_through.wav", lambda path: self._generate_ui_tone(path, 300.0, 0.2, sweep=200.0)),
        }
        for name, (filename, generator) in definitions.items():
            sfx_path = os.path.join(self.assets_dir, filename)
            if not os.path.exists(sfx_path):
                generator(sfx_path)
            try:
                sound = pygame.mixer.Sound(sfx_path)
                default_volume = 0.55 if name == "score" else 0.7
                if name == "death":
                    default_volume = 0.8
                sound.set_volume(default_volume)
                self.sounds[name] = sound
            except pygame.error:
                continue

    def _generate_music(self, path: str) -> None:
        sample_rate = 44100
        duration = 14.0
        total_samples = int(sample_rate * duration)
        samples = array("h")
        beat = 0.48
        main_melody = [659.0, 659.0, 659.0, 523.0, 659.0, 784.0, 392.0, 523.0, 392.0, 330.0, 440.0, 494.0, 466.0, 440.0, 392.0]
        harmony_pattern = [262.0, 196.0, 247.0, 196.0]
        bass_pattern = [131.0, 147.0, 165.0, 175.0]
        arp_ratios = [1.0, 1.5, 2.0]

        def square_wave(freq: float, t: float) -> float:
            return 1.0 if math.sin(2 * math.pi * freq * t) >= 0 else -1.0

        for index in range(total_samples):
            t = index / sample_rate
            beat_phase = (t % beat) / beat
            melody_note = main_melody[int((t / beat) % len(main_melody))]
            harmony_root = harmony_pattern[int((t / (beat * 2)) % len(harmony_pattern))]
            bass_note = bass_pattern[int((t / (beat * 4)) % len(bass_pattern))]
            arp_ratio = arp_ratios[int((t / (beat / 3)) % len(arp_ratios))]
            arpeggio_note = harmony_root * arp_ratio

            accent = 0.95 - 0.25 * beat_phase
            melody = square_wave(melody_note, t) * accent
            counter = math.sin(2 * math.pi * (melody_note * 0.5) * t + 1.2) * 0.6
            arp = math.sin(2 * math.pi * arpeggio_note * t) * 0.35
            bass = square_wave(bass_note / 2, t) * (0.5 + 0.3 * math.sin(2 * math.pi * 0.25 * t))
            shimmer = math.sin(2 * math.pi * (melody_note * 3) * t) * 0.18
            pad = math.sin(2 * math.pi * harmony_root * t * 0.4) * 0.4

            kick_env = math.exp(-6 * beat_phase)
            kick = math.sin(2 * math.pi * 60 * t) * kick_env * 0.5
            snare_phase = ((t + beat / 2) % beat) / beat
            snare_env = math.exp(-12 * snare_phase)
            snare = math.sin(2 * math.pi * 180 * t) * snare_env * 0.4
            hihat = math.sin(2 * math.pi * 900 * t) * (0.3 if beat_phase < 0.15 else 0.1)

            sample = melody + counter + arp + bass + shimmer + pad + kick + snare + hihat
            sample *= 0.35
            sample = max(-1.0, min(1.0, sample))
            samples.append(int(sample * 30000))

        fade = max(1, int(sample_rate * 0.05))
        for idx in range(fade):
            factor = idx / fade
            samples[idx] = int(samples[idx] * factor)
            samples[-idx - 1] = int(samples[-idx - 1] * factor)

        self._write_wave(path, samples, sample_rate)

    def _generate_pluck(self, path: str, frequency: float, duration: float) -> None:
        sample_rate = 44100
        total_samples = int(sample_rate * duration)
        samples = array("h")
        for index in range(total_samples):
            t = index / sample_rate
            env = math.exp(-6 * t)
            tone = math.sin(2 * math.pi * frequency * t)
            overtone = math.sin(2 * math.pi * frequency * 2 * t) * 0.4
            vibrato = math.sin(2 * math.pi * 5 * t) * 0.03
            sample = (tone + overtone) * env * (1 + vibrato)
            samples.append(int(max(-1.0, min(1.0, sample)) * 30000))
        self._write_wave(path, samples, sample_rate)

    def _generate_fruit_chime(self, path: str) -> None:
        sample_rate = 44100
        duration = 0.45
        total_samples = int(sample_rate * duration)
        samples = array("h")
        base_freq = 520.0
        for index in range(total_samples):
            t = index / sample_rate
            env = math.exp(-5 * t)
            sweep = base_freq * (1 + 0.9 * t)
            tone = math.sin(2 * math.pi * sweep * t)
            twinkle = math.sin(2 * math.pi * (sweep * 1.5) * t)
            sparkle = (random.random() * 2 - 1) * 0.2 * env
            sample = (0.6 * tone + 0.4 * twinkle + sparkle)
            samples.append(int(max(-1.0, min(1.0, sample * env)) * 28000))
        self._write_wave(path, samples, sample_rate)

    def _generate_death_fall(self, path: str) -> None:
        sample_rate = 44100
        duration = 0.9
        total_samples = int(sample_rate * duration)
        samples = array("h")
        for index in range(total_samples):
            t = index / sample_rate
            env = math.exp(-4 * t)
            sweep = 900.0 * (1 - t) + 120.0
            tone = math.sin(2 * math.pi * sweep * t)
            wobble = math.sin(2 * math.pi * sweep * 0.5 * t + math.sin(t * 4))
            chirp = math.sin(2 * math.pi * sweep * 1.5 * t)
            sample = (0.6 * tone + 0.3 * wobble + 0.2 * chirp)
            if index < 200:
                sample *= index / 200
            samples.append(int(max(-1.0, min(1.0, sample * env)) * 30000))
        self._write_wave(path, samples, sample_rate)

    def _generate_ui_tone(self, path: str, frequency: float, duration: float, sweep: float = 0.0) -> None:
        sample_rate = 44100
        total_samples = int(sample_rate * duration)
        samples = array("h")
        for index in range(total_samples):
            t = index / sample_rate
            freq = frequency + sweep * t
            env = math.exp(-4 * t)
            tone = math.sin(2 * math.pi * freq * t)
            overtone = math.sin(2 * math.pi * freq * 2 * t) * 0.35
            click = math.sin(2 * math.pi * freq * 0.5 * t) * 0.25
            sample = (tone + overtone + click) * env
            samples.append(int(max(-1.0, min(1.0, sample)) * 26000))
        self._write_wave(path, samples, sample_rate)

    def _generate_ui_tab_sound(self, path: str) -> None:
        sample_rate = 44100
        duration = 0.3
        total_samples = int(sample_rate * duration)
        samples = array("h")
        base_freq = 480.0
        sweep_span = 260.0
        for index in range(total_samples):
            t = index / sample_rate
            env = math.exp(-4.5 * t)
            freq = base_freq + sweep_span * (t ** 0.65)
            tone = math.sin(2 * math.pi * freq * t)
            harmony = math.sin(2 * math.pi * freq * 1.5 * t + 0.4) * 0.45
            shimmer_env = math.exp(-9.0 * t)
            shimmer = math.sin(2 * math.pi * (freq * 3.1) * t + 1.2) * 0.25 * shimmer_env
            sparkle = (random.random() * 2 - 1) * 0.05 * shimmer_env
            sample = (tone + harmony + shimmer + sparkle) * env
            samples.append(int(max(-1.0, min(1.0, sample)) * 26000))
        self._write_wave(path, samples, sample_rate)

    def _generate_ui_toggle_sound(self, path: str) -> None:
        sample_rate = 44100
        duration = 0.24
        total_samples = int(sample_rate * duration)
        samples = array("h")
        base_freq = 640.0
        downward_sweep = -180.0
        for index in range(total_samples):
            t = index / sample_rate
            env = math.exp(-5.5 * t)
            freq = base_freq + downward_sweep * t + 42.0 * math.sin(2 * math.pi * 6 * t)
            tone = math.sin(2 * math.pi * freq * t)
            chord = math.sin(2 * math.pi * freq * 0.6 * t + 0.2) * 0.4
            blip_env = math.exp(-48.0 * max(0.0, t - 0.05))
            blip = math.sin(2 * math.pi * freq * 2.1 * t) * 0.6 * blip_env
            click = math.sin(2 * math.pi * 1900.0 * t) * math.exp(-32.0 * t) * 0.2
            sample = (tone + chord + blip + click) * env
            samples.append(int(max(-1.0, min(1.0, sample)) * 28000))
        self._write_wave(path, samples, sample_rate)

    def _write_wave(self, path: str, samples: array, sample_rate: int) -> None:
        with wave.open(path, "w") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(samples.tobytes())
