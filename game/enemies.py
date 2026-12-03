"""Inimigos (Enemy1 saltitante, Enemy2 blindado) e entidades ambientais animadas."""

from __future__ import annotations

import math
import random
from typing import List, Optional, Tuple

from game.physics import FRect
from game.settings import (
    ENEMY1_HERO_DETECT_DIST,
    ENEMY1_JUMP_MAX_INTERVAL,
    ENEMY1_JUMP_MIN_INTERVAL,
    ENEMY1_JUMP_VX,
    ENEMY1_JUMP_VY,
    ENEMY1_LAND_TIME,
    ENEMY1_SPEED,
    ENEMY1_STOP_TIME,
    ENEMY1_WINDUP_TIME,
    ENEMY2_DEAD_BOUNCE_VY,
    ENEMY2_DOWN_BLINK_TIME,
    ENEMY2_DOWN_TIME,
    ENEMY2_PROTECTED_TIME,
    ENEMY2_SHELL_DETECT_DIST,
    ENEMY2_SPEED,
    ENEMY2_STOP_TIME,
    ENEMY2_WALK_TIME,
    ENEMY_GRAVITY,
    ENEMY_HITBOX_H,
    ENEMY_HITBOX_W,
    ENEMY_MAX_FALL_SPEED,
    ENEMY_SPRITE_OFFSET_X,
    ENEMY_SPRITE_OFFSET_Y,
    HEIGHT,
    HITSTOP_HURT,
    HITSTOP_STOMP,
    SHAKE_HURT_AMP,
    SHAKE_HURT_TIME,
    SHAKE_STOMP_AMP,
    SHAKE_STOMP_TIME,
    TILE_SIZE,
    WIDTH,
)


class Enemy:
    """Classe base para inimigos com gravidade, colisões AABB e ledge detection."""

    def __init__(self, spawn_tile: Tuple[int, int], facing: int = 1) -> None:
        self.spawn_tile = spawn_tile
        sx = spawn_tile[0] * TILE_SIZE + ENEMY_SPRITE_OFFSET_X
        sy = (spawn_tile[1] + 1) * TILE_SIZE - ENEMY_HITBOX_H
        self.hitbox = FRect(sx, sy, ENEMY_HITBOX_W, ENEMY_HITBOX_H)

        self.vx: float = 0.0
        self.vy: float = 0.0
        self.facing: int = facing
        self.on_ground: bool = False
        self.state: str = "WALK"

        self.alive: bool = True
        self.active_collision: bool = True
        self.defeated: bool = False  # Para estatística de inimigos derrotados
        self.anim_timer: float = 0.0
        self.frame_idx: int = 0

    def _has_ground_ahead(self, level, direction: Optional[int] = None) -> bool:
        d = self.facing if direction is None else direction
        front_x = (self.hitbox.right + 2.0) if d > 0 else (self.hitbox.left - 2.0)
        probe_y = self.hitbox.bottom + 2.0
        if front_x < 0.0 or front_x >= WIDTH:
            return False
        return level.has_support_at_point(front_x, probe_y)

    def _has_obstacle_ahead(self, level, direction: Optional[int] = None) -> bool:
        d = self.facing if direction is None else direction
        front_x = (self.hitbox.right + 2.0) if d > 0 else (self.hitbox.left - 2.0)
        mid_y = self.hitbox.centery
        feet_y = self.hitbox.bottom - 2.0
        if level.is_solid_at_point(front_x, mid_y) or level.is_solid_at_point(front_x, feet_y):
            return True
        if level.is_hazard_at_point(front_x, self.hitbox.bottom + 2.0) or level.is_hazard_at_point(front_x, feet_y):
            return True
        return False

    def _move_and_collide(self, dt: float, level) -> bool:
        """Move com gravidade e colisão AABB. Retorna True se bateu em parede lateral."""
        hit_wall = False
        # Eixo X
        dx = self.vx * dt
        self.hitbox.x += dx
        if self.hitbox.left < 0.0:
            self.hitbox.left = 0.0
            self.vx = 0.0
            hit_wall = True
        elif self.hitbox.right > WIDTH:
            self.hitbox.right = float(WIDTH)
            self.vx = 0.0
            hit_wall = True

        for tile in level.get_solid_collisions(self.hitbox):
            if dx > 0.0:
                self.hitbox.right = tile.left
                self.vx = 0.0
                hit_wall = True
            elif dx < 0.0:
                self.hitbox.left = tile.right
                self.vx = 0.0
                hit_wall = True

        # Eixo Y
        prev_bottom = self.hitbox.bottom
        self.vy = min(self.vy + ENEMY_GRAVITY * dt, ENEMY_MAX_FALL_SPEED)
        self.hitbox.y += self.vy * dt
        self.on_ground = False

        if self.vy >= 0.0:
            solids = level.get_solid_collisions(self.hitbox)
            if solids:
                self.hitbox.bottom = min(t.top for t in solids)
                self.vy = 0.0
                self.on_ground = True
            else:
                for tile in level.get_one_way_collisions(self.hitbox):
                    if prev_bottom <= tile.top + 2.0 and self.hitbox.bottom >= tile.top:
                        self.hitbox.bottom = tile.top
                        self.vy = 0.0
                        self.on_ground = True
        else:
            solids = level.get_solid_collisions(self.hitbox)
            if solids:
                self.hitbox.top = max(t.bottom for t in solids)
                self.vy = 0.0

        return hit_wall

    def update(self, dt: float, level, player) -> None:
        raise NotImplementedError

    def handle_player_collision(self, player, jump_held: bool, particles, sound) -> str:
        """Processa interação com o herói. Retorna 'none', 'stomp', 'bounce' ou 'hurt'."""
        raise NotImplementedError

    def current_sprite_name(self) -> str:
        raise NotImplementedError

    def is_visible(self) -> bool:
        return self.alive

    def draw(self, surface, assets, offset_x: int = 0, offset_y: int = 0) -> None:
        if not self.is_visible():
            return
        img = assets.get_enemy(self.current_sprite_name(), facing=self.facing)
        draw_x = int(round(self.hitbox.x - ENEMY_SPRITE_OFFSET_X)) + offset_x
        draw_y = int(round(self.hitbox.y - ENEMY_SPRITE_OFFSET_Y)) + offset_y
        surface.blit(img, (draw_x, draw_y))


class Enemy1(Enemy):
    """Inimigo 1 — Patrulheiro Saltitante na plataforma central de tijolos."""

    WALK_FRAMES = ("enemy1_walk_0", "enemy1_walk_1")

    def __init__(self, spawn_tile: Tuple[int, int], index: int = 0) -> None:
        # Primeiro patrulheiro começa indo à direita; segundo indo à esquerda
        initial_facing = 1 if index % 2 == 0 else -1
        super().__init__(spawn_tile, facing=initial_facing)
        self._rng = random.Random(101 + index * 37)
        self.state = "WALK"
        self.state_timer: float = 0.0
        # Atraso inicial diferente para os dois inimigos não pularem em sincronia artificial
        self.jump_cooldown: float = self._rng.uniform(1.4, 2.6) + index * 0.65

    def update(self, dt: float, level, player) -> None:
        if not self.alive:
            return

        was_on_ground = self.on_ground

        if self.state == "STOP":
            self.vx = 0.0
            self.state_timer -= dt
            self._move_and_collide(dt, level)
            if self.state_timer <= 0.0:
                self.state = "WALK"

        elif self.state == "WALK":
            self.vx = self.facing * ENEMY1_SPEED
            hit_wall = self._move_and_collide(dt, level)

            # Inverte direção na borda ou parede com breve pausa
            if hit_wall or (self.on_ground and (not self._has_ground_ahead(level) or self._has_obstacle_ahead(level))):
                self.facing *= -1
                self.vx = 0.0
                self.state = "STOP"
                self.state_timer = ENEMY1_STOP_TIME
            else:
                # Verifica gatilho de salto (periódico ou proximidade do herói)
                self.jump_cooldown -= dt
                hero_close = False
                if player is not None and player.is_alive and not player.victory_mode:
                    dx = abs(player.hitbox.centerx - self.hitbox.centerx)
                    dy = abs(player.hitbox.centery - self.hitbox.centery)
                    if dx < ENEMY1_HERO_DETECT_DIST and dy < 32.0 and self.jump_cooldown <= 1.2:
                        hero_close = True

                if self.on_ground and (self.jump_cooldown <= 0.0 or hero_close):
                    # Se perto demais da borda, vira para dentro antes de telegrafar o salto
                    if not self._has_ground_ahead(level):
                        self.facing *= -1
                    self.vx = 0.0
                    self.state = "WINDUP"
                    self.state_timer = ENEMY1_WINDUP_TIME

            # Animação de caminhada (6 FPS)
            self.anim_timer += dt
            if self.anim_timer >= 1.0 / 6.0:
                self.anim_timer -= 1.0 / 6.0
                self.frame_idx = (self.frame_idx + 1) % len(self.WALK_FRAMES)

        elif self.state == "WINDUP":
            self.vx = 0.0
            self.state_timer -= dt
            self._move_and_collide(dt, level)
            if self.state_timer <= 0.0:
                # Garante que o salto não jogue o inimigo fora da plataforma
                probe_x = self.hitbox.centerx + self.facing * 18.0
                can_advance = level.has_support_at_point(probe_x, self.hitbox.bottom + 4.0)
                self.vx = (self.facing * ENEMY1_JUMP_VX) if can_advance else 0.0
                self.vy = ENEMY1_JUMP_VY
                self.on_ground = False
                self.state = "JUMP"

        elif self.state == "JUMP":
            # Evita ultrapassar a borda no ar
            if self.vx != 0.0:
                next_front = (self.hitbox.right + 4.0) if self.vx > 0 else (self.hitbox.left - 4.0)
                if not level.has_support_at_point(next_front, (self.spawn_tile[1] + 1) * TILE_SIZE + 4.0):
                    self.vx = 0.0
            self._move_and_collide(dt, level)
            if not was_on_ground and self.on_ground:
                self.vx = 0.0
                self.state = "LAND"
                self.state_timer = ENEMY1_LAND_TIME
                self.jump_cooldown = self._rng.uniform(ENEMY1_JUMP_MIN_INTERVAL, ENEMY1_JUMP_MAX_INTERVAL)

        elif self.state == "LAND":
            self.vx = 0.0
            self.state_timer -= dt
            self._move_and_collide(dt, level)
            if self.state_timer <= 0.0:
                self.state = "WALK"

    def handle_player_collision(self, player, jump_held: bool, particles, sound) -> str:
        if not self.alive or not self.active_collision:
            return "none"
        if not player.hitbox.colliderect(self.hitbox):
            return "none"

        is_stomp = player.vy > 0.0 and player.prev_bottom <= self.hitbox.top + 6.0
        if is_stomp:
            self.alive = False
            self.active_collision = False
            self.defeated = True
            player.bounce_on_enemy(jump_held)
            if particles is not None:
                particles.emit_burst(self.hitbox.centerx, self.hitbox.centery, count=10, speed=110.0)
                particles.trigger_hitstop(HITSTOP_STOMP)
                particles.trigger_shake(SHAKE_STOMP_AMP, SHAKE_STOMP_TIME)
            if sound is not None:
                sound.play("stomp")
            return "stomp"

        if player.take_damage(self.hitbox.centerx, is_hazard=False, particles=particles, sound=sound):
            if particles is not None:
                particles.trigger_hitstop(HITSTOP_HURT)
                particles.trigger_shake(SHAKE_HURT_AMP, SHAKE_HURT_TIME)
            return "hurt"
        return "none"

    def current_sprite_name(self) -> str:
        if self.state == "STOP":
            return "enemy1_stop_0"
        if self.state in ("WINDUP", "LAND"):
            return "enemy1_jump_1"
        if self.state == "JUMP":
            return "enemy1_jump_0"
        return self.WALK_FRAMES[self.frame_idx]


class Enemy2(Enemy):
    """Inimigo 2 — Besouro Blindado na gôndola direita (combate em 2 etapas + casco)."""

    WALK_FRAMES = ("enemy2_walk_0", "enemy2_walk_1")
    STOP_FRAMES = ("enemy2_stop_0", "enemy2_stop_1")

    def __init__(self, spawn_tile: Tuple[int, int]) -> None:
        super().__init__(spawn_tile, facing=-1)
        self.state = "WALK"
        self.state_timer: float = ENEMY2_WALK_TIME
        self.shell_cooldown: float = 0.0

    def update(self, dt: float, level, player) -> None:
        if not self.alive:
            return

        if self.shell_cooldown > 0.0:
            self.shell_cooldown = max(0.0, self.shell_cooldown - dt)

        # Estado DEAD: cai fora da tela sem colisão
        if self.state == "DEAD":
            self.vy = min(self.vy + ENEMY_GRAVITY * dt, ENEMY_MAX_FALL_SPEED)
            self.hitbox.y += self.vy * dt
            if self.hitbox.top > HEIGHT + TILE_SIZE:
                self.alive = False
            return

        if self.state == "DOWN":
            self.vx = 0.0
            self.state_timer -= dt
            self._move_and_collide(dt, level)
            if self.state_timer <= 0.0:
                # Ao recuperar, entra brevemente em PROTECTED ou volta a patrulhar
                self.state = "WALK"
                self.state_timer = ENEMY2_WALK_TIME
                self.shell_cooldown = 1.6
            return

        if self.state == "PROTECTED":
            self.vx = 0.0
            self.state_timer -= dt
            self._move_and_collide(dt, level)
            if self.state_timer <= 0.0:
                self.state = "WALK"
                self.state_timer = ENEMY2_WALK_TIME
                self.shell_cooldown = 2.4
            return

        # Verifica se o herói está ameaçando diretamente por cima para recolher no casco
        if (
            self.shell_cooldown <= 0.0
            and player is not None
            and player.is_alive
            and not player.victory_mode
            and self.on_ground
        ):
            dx = abs(player.hitbox.centerx - self.hitbox.centerx)
            dy = self.hitbox.top - player.hitbox.bottom
            if dx < ENEMY2_SHELL_DETECT_DIST and 4.0 < dy < 42.0 and player.vy < 0.0:
                self.state = "PROTECTED"
                self.state_timer = ENEMY2_PROTECTED_TIME
                self.vx = 0.0
                return

        if self.state == "STOP":
            self.vx = 0.0
            self.state_timer -= dt
            self._move_and_collide(dt, level)
            self.anim_timer += dt
            if self.anim_timer >= 0.25:  # 4 FPS
                self.anim_timer -= 0.25
                self.frame_idx = (self.frame_idx + 1) % len(self.STOP_FRAMES)
            if self.state_timer <= 0.0:
                self.state = "WALK"
                self.state_timer = ENEMY2_WALK_TIME
                self.anim_timer = 0.0
                self.frame_idx = 0

        elif self.state == "WALK":
            self.vx = self.facing * ENEMY2_SPEED
            hit_wall = self._move_and_collide(dt, level)
            self.state_timer -= dt

            # Respeita rigorosamente as bordas da gôndola (x = 27..33)
            if hit_wall or (self.on_ground and (not self._has_ground_ahead(level) or self._has_obstacle_ahead(level))):
                self.facing *= -1
                self.vx = 0.0
                self.state = "STOP"
                self.state_timer = ENEMY2_STOP_TIME
                self.anim_timer = 0.0
                self.frame_idx = 0
            elif self.state_timer <= 0.0:
                self.vx = 0.0
                self.state = "STOP"
                self.state_timer = ENEMY2_STOP_TIME
                self.anim_timer = 0.0
                self.frame_idx = 0
            else:
                self.anim_timer += dt
                if self.anim_timer >= 0.20:  # 5 FPS
                    self.anim_timer -= 0.20
                    self.frame_idx = (self.frame_idx + 1) % len(self.WALK_FRAMES)

    def handle_player_collision(self, player, jump_held: bool, particles, sound) -> str:
        if not self.alive or not self.active_collision:
            return "none"
        if not player.hitbox.colliderect(self.hitbox):
            return "none"

        is_stomp = player.vy > 0.0 and player.prev_bottom <= self.hitbox.top + 6.0

        # 1. Protegido no casco: pisar rebate com segurança; lateral causa dano
        if self.state == "PROTECTED":
            if is_stomp:
                player.bounce_on_enemy(jump_held)
                if particles is not None:
                    particles.emit_spark(self.hitbox.centerx, self.hitbox.top, count=6)
                    particles.trigger_hitstop(0.03)
                if sound is not None:
                    sound.play("shield_bounce")
                return "bounce"
            if player.take_damage(self.hitbox.centerx, is_hazard=False, particles=particles, sound=sound):
                if particles is not None:
                    particles.trigger_hitstop(HITSTOP_HURT)
                    particles.trigger_shake(SHAKE_HURT_AMP, SHAKE_HURT_TIME)
                return "hurt"
            return "none"

        # 2. Atordoado (DOWN): segundo stomp derrota; não machuca o jogador por contato
        if self.state == "DOWN":
            if is_stomp:
                self.state = "DEAD"
                self.active_collision = False
                self.defeated = True
                self.vx = 0.0
                self.vy = ENEMY2_DEAD_BOUNCE_VY
                player.bounce_on_enemy(jump_held)
                if particles is not None:
                    particles.emit_burst(self.hitbox.centerx, self.hitbox.centery, count=12, speed=115.0)
                    particles.trigger_hitstop(HITSTOP_STOMP)
                    particles.trigger_shake(SHAKE_STOMP_AMP, SHAKE_STOMP_TIME)
                if sound is not None:
                    sound.play("stomp")
                return "stomp"
            return "none"

        # 3. Vulnerável (WALK / STOP): primeiro stomp atordoa (DOWN); lateral causa dano
        if is_stomp:
            self.state = "DOWN"
            self.state_timer = ENEMY2_DOWN_TIME
            self.vx = 0.0
            player.bounce_on_enemy(jump_held)
            if particles is not None:
                particles.emit_burst(self.hitbox.centerx, self.hitbox.top, count=8, speed=85.0)
                particles.trigger_hitstop(HITSTOP_STOMP)
                particles.trigger_shake(SHAKE_STOMP_AMP, SHAKE_STOMP_TIME)
            if sound is not None:
                sound.play("stomp")
            return "stomp"

        if player.take_damage(self.hitbox.centerx, is_hazard=False, particles=particles, sound=sound):
            if particles is not None:
                particles.trigger_hitstop(HITSTOP_HURT)
                particles.trigger_shake(SHAKE_HURT_AMP, SHAKE_HURT_TIME)
            return "hurt"
        return "none"

    def is_visible(self) -> bool:
        if not self.alive:
            return False
        if self.state == "DOWN" and self.state_timer <= ENEMY2_DOWN_BLINK_TIME:
            return int(self.state_timer / 0.08) % 2 == 0
        return True

    def current_sprite_name(self) -> str:
        if self.state == "PROTECTED":
            return "enemy2_protected"
        if self.state == "DOWN":
            return "enemy2_down"
        if self.state == "DEAD":
            return "enemy2_dead"
        if self.state == "STOP":
            return self.STOP_FRAMES[self.frame_idx]
        return self.WALK_FRAMES[self.frame_idx]


# =============================================================================
# Entidades Ambientais Decorativas (vida extra ao cenário 1-bit)
# =============================================================================
class AmbientSpider:
    """Aranha pendurada na teia em (2, 5) com oscilação senoidal vertical."""

    def __init__(self, tile_pos: Tuple[int, int]) -> None:
        self.base_x = float(tile_pos[0] * TILE_SIZE)
        self.base_y = float(tile_pos[1] * TILE_SIZE)
        self.y = self.base_y
        self.t = 0.0

    def update(self, dt: float) -> None:
        self.t += dt
        self.y = self.base_y + math.sin(self.t * 1.6) * 10.0

    def draw(self, surface, assets, offset_x: int = 0, offset_y: int = 0) -> None:
        import pygame

        draw_x = int(round(self.base_x)) + offset_x
        draw_y = int(round(self.y)) + offset_y
        # Desenha fio fino branco da teia até a aranha
        anchor_y = int(round(self.base_y)) + offset_y
        if draw_y > anchor_y:
            pygame.draw.line(surface, (255, 255, 255), (draw_x + 8, anchor_y), (draw_x + 8, draw_y + 4), 1)
        img = assets.get_ambient("spider")
        surface.blit(img, (draw_x, draw_y))


class AmbientBird:
    """Criatura alada na plataforma esquerda (1, 16) batendo asas em voo curto."""

    def __init__(self, tile_pos: Tuple[int, int]) -> None:
        self.base_x = float(tile_pos[0] * TILE_SIZE)
        self.base_y = float(tile_pos[1] * TILE_SIZE)
        self.x = self.base_x
        self.y = self.base_y
        self.facing = 1
        self.t = 0.0

    def update(self, dt: float) -> None:
        self.t += dt
        prev_x = self.x
        self.x = self.base_x + math.sin(self.t * 1.3) * 14.0
        self.y = self.base_y - 4.0 + math.sin(self.t * 2.6) * 4.0
        if self.x > prev_x + 0.01:
            self.facing = 1
        elif self.x < prev_x - 0.01:
            self.facing = -1

    def draw(self, surface, assets, offset_x: int = 0, offset_y: int = 0) -> None:
        frame = "bird_0" if int(self.t * 6.0) % 2 == 0 else "bird_1"
        img = assets.get_ambient(frame, facing=self.facing)
        surface.blit(img, (int(round(self.x)) + offset_x, int(round(self.y)) + offset_y))


class AmbientCrab:
    """Caranguejo/aranha decorativa dentro da tubulação direita (39, 22)."""

    def __init__(self, tile_pos: Tuple[int, int]) -> None:
        self.base_x = float(tile_pos[0] * TILE_SIZE)
        self.base_y = float(tile_pos[1] * TILE_SIZE)
        self.t = 0.0

    def update(self, dt: float) -> None:
        self.t += dt

    def draw(self, surface, assets, offset_x: int = 0, offset_y: int = 0) -> None:
        bob = 1 if math.sin(self.t * 2.2) > 0.5 else 0
        img = assets.get_ambient("crab")
        surface.blit(img, (int(round(self.base_x)) + offset_x, int(round(self.base_y)) + bob + offset_y))


def resolve_enemy_collisions(enemies: List[Enemy]) -> None:
    """Evita sobreposição entre patrulheiros na mesma plataforma, invertendo direções suavemente."""
    n = len(enemies)
    for i in range(n):
        a = enemies[i]
        if not (a.alive and a.active_collision):
            continue
        for j in range(i + 1, n):
            b = enemies[j]
            if not (b.alive and b.active_collision):
                continue
            if not a.hitbox.colliderect(b.hitbox):
                continue

            # Empurra lateralmente para fora da sobreposição
            overlap_left = a.hitbox.right - b.hitbox.left
            overlap_right = b.hitbox.right - a.hitbox.left
            if overlap_left < overlap_right:
                push = overlap_left * 0.5 + 0.5
                a.hitbox.x -= push
                b.hitbox.x += push
                a.facing = -1
                b.facing = 1
            else:
                push = overlap_right * 0.5 + 0.5
                a.hitbox.x += push
                b.hitbox.x -= push
                a.facing = 1
                b.facing = -1

            if isinstance(a, Enemy1) and a.state == "WALK":
                a.vx = 0.0
                a.state = "STOP"
                a.state_timer = ENEMY1_STOP_TIME * 0.6
            if isinstance(b, Enemy1) and b.state == "WALK":
                b.vx = 0.0
                b.state = "STOP"
                b.state_timer = ENEMY1_STOP_TIME * 0.6


def create_enemies_from_level(level) -> List[Enemy]:
    enemies: List[Enemy] = []
    for idx, pos in enumerate(level.spawns.enemy1):
        enemies.append(Enemy1(pos, index=idx))
    for pos in level.spawns.enemy2:
        enemies.append(Enemy2(pos))
    return enemies


def create_ambient_from_level(level) -> list:
    ambient = []
    for pos in level.spawns.ambient_spiders:
        ambient.append(AmbientSpider(pos))
    for pos in level.spawns.ambient_birds:
        ambient.append(AmbientBird(pos))
    for pos in level.spawns.ambient_crabs:
        ambient.append(AmbientCrab(pos))
    return ambient

