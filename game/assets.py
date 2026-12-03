"""Gerenciador de sprites com cache de superfícies, transparência e espelhamento."""

from __future__ import annotations

import os
from typing import Dict, Optional, Tuple


class AssetManager:
    """Carrega imagens PNG via pygame com cache, fallback de colorkey e flip horizontal."""

    def __init__(self, base_dir: Optional[str] = None) -> None:
        self.base_dir = base_dir or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self._cache: Dict[Tuple[str, bool, bool], object] = {}

    def _resolve_path(self, rel_path: str) -> str:
        if os.path.isabs(rel_path):
            return rel_path
        return os.path.join(self.base_dir, rel_path)

    def get_image(
        self,
        rel_path: str,
        *,
        flip_x: bool = False,
        colorkey_black: bool = False,
    ):
        """Retorna uma pygame.Surface em cache (com opção de flip horizontal)."""
        key = (rel_path, flip_x, colorkey_black)
        cached = self._cache.get(key)
        if cached is not None:
            return cached

        import pygame

        base_key = (rel_path, False, colorkey_black)
        base_surface = self._cache.get(base_key)
        if base_surface is None:
            full_path = self._resolve_path(rel_path)
            if not os.path.exists(full_path):
                # Placeholder seguro 16x16 caso algum arquivo falte
                surf = pygame.Surface((16, 16), pygame.SRCALPHA)
                surf.fill((255, 0, 255, 180))
                base_surface = surf
            else:
                raw = pygame.image.load(full_path)
                has_display = pygame.display.get_surface() is not None
                has_transparency = (
                    bool(raw.get_flags() & pygame.SRCALPHA)
                    or raw.get_colorkey() is not None
                    or (raw.get_bitsize() == 32 and raw.get_masks()[3] != 0)
                )
                use_colorkey = colorkey_black or (
                    not has_transparency and not rel_path.startswith("images/tiles/")
                )
                if use_colorkey:
                    surf = raw.convert() if has_display else raw.copy()
                    surf.set_colorkey((0, 0, 0))
                    base_surface = surf
                else:
                    base_surface = raw.convert_alpha() if has_display else raw.copy()

            self._cache[base_key] = base_surface

        if flip_x:
            flipped = pygame.transform.flip(base_surface, True, False)
            self._cache[key] = flipped
            return flipped

        return base_surface

    def get_tile(self, tile_id: int):
        """Carrega um tile do cenário (`images/tiles/tile_XXXX.png`)."""
        return self.get_image(f"images/tiles/tile_{tile_id:04d}.png", flip_x=False)

    def get_hero(self, name: str, facing: int = 1):
        """Carrega um sprite do herói (`hero`, `hero_stop`, `hero_walk_0`, etc.)."""
        return self.get_image(f"images/hero/{name}.png", flip_x=(facing < 0))

    def get_enemy(self, name: str, facing: int = 1):
        """Carrega um sprite de inimigo (`enemy1_*` ou `enemy2_*`)."""
        return self.get_image(f"images/enemy/{name}.png", flip_x=(facing < 0))

    def get_trunk(self, opened: bool = False):
        """Carrega o sprite do baú fechado ou aberto."""
        filename = "trunk_animation_1.png" if opened else "trunk.png"
        return self.get_image(f"images/trunk/{filename}", flip_x=False)

    def get_ui(self, name: str):
        """Carrega ícones de interface (`heart_full`, `heart_half`, `heart_empty`)."""
        return self.get_image(f"images/ui/{name}.png", flip_x=False)

    def get_ambient(self, name: str, facing: int = 1):
        """Carrega sprites de entidades ambientais (`spider`, `web`, `bird_0`, `bird_1`, `crab`)."""
        return self.get_image(f"images/ambient/{name}.png", flip_x=(facing < 0))

    def get_anim_tile(self, name: str, shift_x: int = 0):
        """Carrega sprite transparente de tile animado (`images/tiles_anim/`), com wrap horizontal opcional."""
        rel_path = f"images/tiles_anim/{name}.png"
        base = self.get_image(rel_path, flip_x=False)
        if shift_x == 0:
            return base

        w = base.get_width()
        h = base.get_height()
        s = shift_x % w if w > 0 else 0
        if s == 0:
            return base

        cache_key = (f"{rel_path}#shift={s}", False, False)
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        import pygame

        shifted = pygame.Surface((w, h), pygame.SRCALPHA)
        shifted.blit(base, (s, 0))
        shifted.blit(base, (s - w, 0))
        self._cache[cache_key] = shifted
        return shifted

    def clear(self) -> None:
        self._cache.clear()
