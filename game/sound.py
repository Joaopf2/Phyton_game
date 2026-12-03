"""Gerenciador seguro de efeitos sonoros retrô 1-bit (.wav em sounds/)."""

from __future__ import annotations

import os
from typing import Dict, Optional


class SoundManager:
    """Carrega e reproduz efeitos sonoros protegendo contra ausência de áudio/dispositivo."""

    def __init__(self, base_dir: Optional[str] = None, pgz_sounds=None) -> None:
        self.base_dir = base_dir or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.sounds_dir = os.path.join(self.base_dir, "sounds")
        self._pgz_sounds = pgz_sounds
        self._cache: Dict[str, object] = {}
        self.muted: bool = False

    def toggle_mute(self) -> bool:
        self.muted = not self.muted
        return self.muted

    def play(self, name: str) -> None:
        if self.muted:
            return

        # 1. Tenta via Pygame Zero `sounds` se disponível
        if self._pgz_sounds is not None:
            try:
                snd = getattr(self._pgz_sounds, name, None)
                if snd is not None:
                    snd.play()
                    return
            except Exception:
                pass

        # 2. Fallback via pygame.mixer.Sound
        try:
            import pygame

            if not pygame.mixer.get_init():
                return

            snd = self._cache.get(name)
            if snd is None:
                path = os.path.join(self.sounds_dir, f"{name}.wav")
                if not os.path.exists(path):
                    return
                snd = pygame.mixer.Sound(path)
                self._cache[name] = snd
            snd.play()
        except Exception:
            # Nunca trava o jogo por falta de dispositivo de áudio
            pass

