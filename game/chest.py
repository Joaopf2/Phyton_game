"""Entidade do Baú objetivo (trunk) e gatilho de vitória."""

from __future__ import annotations

from typing import Tuple

from game.physics import FRect
from game.settings import (
    CHEST_INTERACT_H,
    CHEST_INTERACT_W,
    SHAKE_CHEST_AMP,
    SHAKE_CHEST_TIME,
    TILE_SIZE,
)


class Chest:
    """Baú localizado no topo esquerdo da fase — abri-lo conclui o jogo."""

    def __init__(self, tile_pos: Tuple[int, int]) -> None:
        self.tile_pos = tile_pos
        self.px = float(tile_pos[0] * TILE_SIZE)
        self.py = float(tile_pos[1] * TILE_SIZE)

        # Hitbox visual/contato 16×16 e zona de interação levemente expandida (24×20)
        self.hitbox = FRect(self.px, self.py, float(TILE_SIZE), float(TILE_SIZE))
        pad_x = (CHEST_INTERACT_W - TILE_SIZE) * 0.5
        pad_y = CHEST_INTERACT_H - TILE_SIZE
        self.interact_zone = FRect(self.px - pad_x, self.py - pad_y, CHEST_INTERACT_W, CHEST_INTERACT_H)

        self.opened: bool = False
        self.player_near: bool = False
        self._glint_timer: float = 0.4

    def reset(self) -> None:
        self.opened = False
        self.player_near = False
        self._glint_timer = 0.4

    def update(self, dt: float, player, interact_pressed: bool, particles, sound) -> bool:
        """Atualiza brilho e verifica abertura. Retorna True no frame exato em que abrir."""
        if self.opened:
            return False

        # Partícula sutil chamando atenção para o objetivo no topo da fase
        self._glint_timer -= dt
        if self._glint_timer <= 0.0:
            self._glint_timer = 0.75
            if particles is not None:
                particles.emit_chest_glint(self.hitbox.centerx, self.hitbox.top + 2.0)

        self.player_near = player.hitbox.colliderect(self.interact_zone)

        # Abre automaticamente ao encostar no baú ou ao pressionar E/Enter na zona próxima
        if player.hitbox.colliderect(self.hitbox) or (self.player_near and interact_pressed):
            self.open(player, particles, sound)
            return True

        return False

    def open(self, player, particles, sound) -> None:
        if self.opened:
            return
        self.opened = True
        player.trigger_victory()
        if particles is not None:
            particles.emit_victory_fountain(self.hitbox.centerx, self.hitbox.top + 4.0, count=28)
            particles.trigger_shake(SHAKE_CHEST_AMP, SHAKE_CHEST_TIME)
        if sound is not None:
            sound.play("chest_open")
            sound.play("victory")

    def draw(self, surface, assets, offset_x: int = 0, offset_y: int = 0) -> None:
        img = assets.get_trunk(opened=self.opened)
        surface.blit(img, (int(round(self.px)) + offset_x, int(round(self.py)) + offset_y))

