"""Entidade do herói: física de precisão, colisões AABB, escadas e animações."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

from game.physics import FRect
from game.settings import (
    AIR_ACCEL,
    AIR_DECEL,
    APEX_GRAVITY_MULT,
    APEX_THRESHOLD,
    CLIMB_HORIZONTAL_SPEED,
    CLIMB_SPEED,
    CORNER_CORRECTION,
    COYOTE_TIME,
    DROP_THROUGH_TIME,
    DROP_THROUGH_VY,
    GRAVITY_DOWN,
    GRAVITY_UP,
    GROUND_ACCEL,
    GROUND_DECEL,
    HAZARD_INVULN_TIME,
    HEIGHT,
    HERO_HITBOX_H,
    HERO_HITBOX_W,
    HERO_MAX_HP,
    HERO_SPRITE_OFFSET_X,
    HERO_SPRITE_OFFSET_Y,
    HURT_KNOCKBACK_X,
    HURT_KNOCKBACK_Y,
    HURT_LOCK_TIME,
    INVULN_BLINK_INTERVAL,
    INVULN_TIME,
    JUMP_BUFFER_TIME,
    JUMP_CUT_MULT,
    JUMP_VELOCITY,
    LAND_ANIM_TIME,
    LAND_VY_THRESHOLD,
    LONG_IDLE_TIME,
    MAX_FALL_SPEED,
    MAX_RUN_SPEED,
    STOMP_BOUNCE_HIGH,
    STOMP_BOUNCE_LOW,
    TILE_SIZE,
    TURN_ACCEL,
    WIDTH,
)


@dataclass
class InputState:
    """Snapshot de entradas do jogador em um frame."""

    left: bool = False
    right: bool = False
    up: bool = False
    down: bool = False
    jump_held: bool = False
    jump_pressed: bool = False
    jump_released: bool = False
    interact_pressed: bool = False


class Player:
    """Personagem principal com controles fluidos estilo plataforma de precisão."""

    WALK_CYCLE = ("hero_walk_0", "hero_walk_1", "hero_walk_2", "hero_walk_1")
    CLIMB_CYCLE = ("hero_walk_0", "hero_walk_2")

    def __init__(self, spawn_tile: Tuple[int, int]) -> None:
        self.spawn_tile = spawn_tile
        sx = spawn_tile[0] * TILE_SIZE + HERO_SPRITE_OFFSET_X
        sy = (spawn_tile[1] + 1) * TILE_SIZE - HERO_HITBOX_H
        self.hitbox = FRect(sx, sy, HERO_HITBOX_W, HERO_HITBOX_H)

        self.vx: float = 0.0
        self.vy: float = 0.0
        self.facing: int = 1  # 1 = direita, -1 = esquerda

        self.on_ground: bool = False
        self.prev_bottom: float = self.hitbox.bottom
        self.state: str = "IDLE"

        # Timers de game feel
        self.coyote_timer: float = 0.0
        self.jump_buffer_timer: float = 0.0
        self.drop_through_timer: float = 0.0
        self.land_anim_timer: float = 0.0
        self.idle_timer: float = 0.0
        self.run_particle_timer: float = 0.0

        # Escada
        self.climbing: bool = False
        self.ladder_centerx: Optional[float] = None
        self.climb_anim_timer: float = 0.0
        self.climb_frame_idx: int = 0

        # Combate / Vida
        self.hp: int = HERO_MAX_HP
        self.max_hp: int = HERO_MAX_HP
        self.hurt_timer: float = 0.0
        self.invuln_timer: float = 0.0
        self.last_safe_pos: Tuple[float, float] = (sx, sy)

        # Animação
        self.walk_anim_timer: float = 0.0
        self.walk_frame_idx: int = 0

        # Vitória
        self.victory_mode: bool = False

    def reset(self, spawn_tile: Optional[Tuple[int, int]] = None) -> None:
        if spawn_tile is not None:
            self.spawn_tile = spawn_tile
        sx = self.spawn_tile[0] * TILE_SIZE + HERO_SPRITE_OFFSET_X
        sy = (self.spawn_tile[1] + 1) * TILE_SIZE - HERO_HITBOX_H
        self.hitbox = FRect(sx, sy, HERO_HITBOX_W, HERO_HITBOX_H)
        self.vx = 0.0
        self.vy = 0.0
        self.facing = 1
        self.on_ground = False
        self.prev_bottom = self.hitbox.bottom
        self.state = "IDLE"
        self.coyote_timer = 0.0
        self.jump_buffer_timer = 0.0
        self.drop_through_timer = 0.0
        self.land_anim_timer = 0.0
        self.idle_timer = 0.0
        self.run_particle_timer = 0.0
        self.climbing = False
        self.ladder_centerx = None
        self.climb_anim_timer = 0.0
        self.climb_frame_idx = 0
        self.hp = self.max_hp
        self.hurt_timer = 0.0
        self.invuln_timer = 0.0
        self.last_safe_pos = (sx, sy)
        self.walk_anim_timer = 0.0
        self.walk_frame_idx = 0
        self.victory_mode = False

    @property
    def is_invulnerable(self) -> bool:
        return self.invuln_timer > 0.0

    @property
    def is_alive(self) -> bool:
        return self.hp > 0

    def trigger_victory(self) -> None:
        """Ativa estado comemorativo ao abrir o baú."""
        self.victory_mode = True
        self.climbing = False
        self.vx = 0.0
        self.vy = -210.0
        self.on_ground = False
        self.state = "VICTORY"

    def bounce_on_enemy(self, jump_held: bool) -> None:
        """Quique automático ao pisar em inimigo (stomp ou casco protegido)."""
        self.vy = STOMP_BOUNCE_HIGH if jump_held else STOMP_BOUNCE_LOW
        self.on_ground = False
        self.coyote_timer = 0.0
        self.jump_buffer_timer = 0.0
        self.climbing = False

    def take_damage(
        self,
        source_x: float,
        *,
        is_hazard: bool = False,
        particles=None,
        sound=None,
    ) -> bool:
        """Aplica 1 ponto de dano se não estiver invulnerável. Retorna True se tomou dano."""
        if self.invuln_timer > 0.0 or self.victory_mode or self.hp <= 0:
            return False

        self.hp = max(0, self.hp - 1)
        self.climbing = False
        self.jump_buffer_timer = 0.0
        self.coyote_timer = 0.0

        if particles is not None:
            particles.emit_burst(self.hitbox.centerx, self.hitbox.centery, count=8, speed=95.0)

        if sound is not None:
            sound.play("hurt")

        if is_hazard and self.hp > 0:
            # Reposiciona no último ponto seguro para evitar loop de morte nos espinhos
            self.hitbox.x, self.hitbox.y = self.last_safe_pos
            self.vx = 0.0
            self.vy = 0.0
            self.on_ground = False
            self.hurt_timer = 0.12
            self.invuln_timer = HAZARD_INVULN_TIME
        else:
            push_dir = -1.0 if self.hitbox.centerx < source_x else 1.0
            self.vx = push_dir * HURT_KNOCKBACK_X
            self.vy = HURT_KNOCKBACK_Y
            self.on_ground = False
            self.hurt_timer = HURT_LOCK_TIME
            self.invuln_timer = INVULN_TIME

        self.state = "HURT"
        return True

    def update(self, dt: float, inp: InputState, level, particles=None, sound=None) -> bool:
        """Atualiza física, colisões e animações. Retorna True se sofreu dano ambiental (espinho/queda)."""
        self.prev_bottom = self.hitbox.bottom

        # Atualiza timers gerais
        if self.invuln_timer > 0.0:
            self.invuln_timer = max(0.0, self.invuln_timer - dt)
        if self.hurt_timer > 0.0:
            self.hurt_timer = max(0.0, self.hurt_timer - dt)
        if self.drop_through_timer > 0.0:
            self.drop_through_timer = max(0.0, self.drop_through_timer - dt)
        if self.land_anim_timer > 0.0:
            self.land_anim_timer = max(0.0, self.land_anim_timer - dt)

        # Modo Vitória: apenas deixa o pulinho comemorativo pousar
        if self.victory_mode:
            self._update_victory(dt, level)
            return False

        # Jump buffer
        if inp.jump_pressed:
            self.jump_buffer_timer = JUMP_BUFFER_TIME
        elif self.jump_buffer_timer > 0.0:
            self.jump_buffer_timer = max(0.0, self.jump_buffer_timer - dt)

        # Tenta entrar em escada (se não estiver em knockback)
        if not self.climbing and self.hurt_timer <= 0.0:
            self._try_enter_ladder(inp, level)

        if self.climbing:
            self._update_climbing(dt, inp, level, particles, sound)
        else:
            self._update_normal(dt, inp, level, particles, sound)

        # Verifica lava/espinhos ou queda abaixo da tela
        took_hazard_damage = False
        in_hazard = level.check_hazard_collision(self.hitbox) or self.hitbox.top > HEIGHT
        if in_hazard:
            if self.take_damage(self.hitbox.centerx, is_hazard=True, particles=particles, sound=sound):
                took_hazard_damage = True
            elif self.hp > 0:
                # Mesmo durante i-frames, nunca deixa o herói afundar na lava/fosso: volta ao último bloco seguro
                self.hitbox.x, self.hitbox.y = self.last_safe_pos
                self.vx = 0.0
                self.vy = 0.0
                self.on_ground = False
                self.climbing = False

        # Atualiza posição segura assim que tocar em qualquer bloco físico longe de perigos
        if self.on_ground and not self.climbing:
            self._record_safe_position(level)

        self._update_state_and_animation(dt, particles)
        return took_hazard_damage

    def _update_victory(self, dt: float, level) -> None:
        self.vx = 0.0
        self.vy = min(self.vy + GRAVITY_DOWN * dt, MAX_FALL_SPEED)
        self._move_and_collide_y(dt, level, allow_one_way=True)
        self.state = "VICTORY"

    def _try_enter_ladder(self, inp: InputState, level) -> None:
        ladders = level.get_ladder_collisions(self.hitbox)
        if ladders and inp.up:
            target = min(ladders, key=lambda r: abs(r.centerx - self.hitbox.centerx))
            self.climbing = True
            self.ladder_centerx = target.centerx
            self.vx = 0.0
            self.vy = 0.0
            self.on_ground = False
            self.coyote_timer = 0.0
            return

        if inp.down:
            if ladders and not self.on_ground:
                target = min(ladders, key=lambda r: abs(r.centerx - self.hitbox.centerx))
                self.climbing = True
                self.ladder_centerx = target.centerx
                self.vx = 0.0
                self.vy = 0.0
                self.on_ground = False
                return
            below = level.get_ladder_below(self.hitbox)
            if below is not None:
                self.climbing = True
                self.ladder_centerx = below.centerx
                self.hitbox.centerx = below.centerx
                self.hitbox.y += 3.0  # Desce um pouco para atravessar plataforma one-way se houver
                self.vx = 0.0
                self.vy = 0.0
                self.on_ground = False
                self.drop_through_timer = DROP_THROUGH_TIME

    def _update_climbing(self, dt: float, inp: InputState, level, particles, sound) -> None:
        # Pular sai imediatamente da escada com impulso normal
        if inp.jump_pressed:
            self.climbing = False
            self.ladder_centerx = None
            self.vy = JUMP_VELOCITY
            self.on_ground = False
            self.jump_buffer_timer = 0.0
            self.coyote_timer = 0.0
            if particles is not None:
                particles.emit_dust(self.hitbox.centerx, self.hitbox.bottom, count=5)
            if sound is not None:
                sound.play("jump")
            return

        # Movimento vertical na escada
        v_dir = (-1 if inp.up else 0) + (1 if inp.down else 0)
        h_dir = (-1 if inp.left else 0) + (1 if inp.right else 0)

        self.vy = v_dir * CLIMB_SPEED
        if h_dir != 0:
            self.facing = h_dir
            self.vx = h_dir * CLIMB_HORIZONTAL_SPEED
        else:
            self.vx = 0.0
            # Centraliza suavemente na coluna da escada
            if self.ladder_centerx is not None:
                diff = self.ladder_centerx - self.hitbox.centerx
                self.hitbox.centerx += diff * min(1.0, 12.0 * dt)

        # Move em X contra sólidos
        self._move_and_collide_x(dt, level, conveyor_vx=0.0)

        # Move em Y contra sólidos (ignora one-way enquanto escala!)
        self.hitbox.y += self.vy * dt
        solids = level.get_solid_collisions(self.hitbox)
        for tile in solids:
            if self.vy > 0:
                self.hitbox.bottom = tile.top
                self.vy = 0.0
                self.on_ground = True
                self.climbing = False
                self.ladder_centerx = None
                return
            elif self.vy < 0:
                self.hitbox.top = tile.bottom
                self.vy = 0.0

        # Verifica se ainda está em contato com a escada
        ladders = level.get_ladder_collisions(self.hitbox)
        if not ladders:
            # Se saiu pelo topo subindo, verifica se há plataforma one-way para pisar
            if v_dir < 0:
                probe = FRect(self.hitbox.x, self.hitbox.bottom, self.hitbox.w, 6.0)
                one_ways = level.get_one_way_collisions(probe)
                if one_ways:
                    top_y = min(r.top for r in one_ways)
                    self.hitbox.bottom = top_y
                    self.on_ground = True
                    self.vy = 0.0
                    self.climbing = False
                    self.ladder_centerx = None
                    return
                # Escada isolada sem plataforma acima (ex: (14, 21..22)): mantém apoiado no topo da escada
                below_ladders = level.get_ladder_collisions(probe)
                if below_ladders:
                    top_ladder_y = min(r.top for r in below_ladders)
                    self.hitbox.bottom = top_ladder_y + 2.0
                    self.vy = 0.0
                    return
            self.vy = 0.0
            self.climbing = False
            self.ladder_centerx = None
        else:
            nearest = min(ladders, key=lambda r: abs(r.centerx - self.hitbox.centerx))
            self.ladder_centerx = nearest.centerx

        # Animação de escalada (8 FPS enquanto se move)
        if abs(self.vy) > 1.0:
            self.climb_anim_timer += dt
            if self.climb_anim_timer >= 0.125:
                self.climb_anim_timer -= 0.125
                self.climb_frame_idx = (self.climb_frame_idx + 1) % len(self.CLIMB_CYCLE)

    def _update_normal(self, dt: float, inp: InputState, level, particles, sound) -> None:
        was_on_ground = self.on_ground

        # Coyote time
        if self.on_ground:
            self.coyote_timer = COYOTE_TIME
        elif self.coyote_timer > 0.0:
            self.coyote_timer = max(0.0, self.coyote_timer - dt)

        # Movimento horizontal (travado brevemente durante knockback)
        move_dir = 0
        if self.hurt_timer <= 0.0:
            move_dir = (-1 if inp.left else 0) + (1 if inp.right else 0)
            if move_dir != 0:
                self.facing = move_dir

        if self.hurt_timer <= 0.0:
            if self.on_ground:
                if move_dir != 0:
                    reversing = (self.vx != 0.0) and ((self.vx > 0) != (move_dir > 0))
                    accel = TURN_ACCEL if reversing else GROUND_ACCEL
                    self.vx = self._approach(self.vx, move_dir * MAX_RUN_SPEED, accel * dt)
                else:
                    self.vx = self._approach(self.vx, 0.0, GROUND_DECEL * dt)
            else:
                if move_dir != 0:
                    self.vx = self._approach(self.vx, move_dir * MAX_RUN_SPEED, AIR_ACCEL * dt)
                else:
                    self.vx = self._approach(self.vx, 0.0, AIR_DECEL * dt)
        else:
            # Fricção leve durante knockback
            self.vx = self._approach(self.vx, 0.0, AIR_DECEL * dt)

        # Drop-through em plataforma one-way (Baixo + Pulo)
        if (
            self.hurt_timer <= 0.0
            and inp.down
            and inp.jump_pressed
            and self.on_ground
            and level.is_standing_only_on_one_way(self.hitbox)
        ):
            self.drop_through_timer = DROP_THROUGH_TIME
            self.vy = DROP_THROUGH_VY
            self.on_ground = False
            self.coyote_timer = 0.0
            self.jump_buffer_timer = 0.0
        # Pulo normal (com Coyote Time e Jump Buffer)
        elif self.hurt_timer <= 0.0 and self.jump_buffer_timer > 0.0 and (self.on_ground or self.coyote_timer > 0.0):
            self.vy = JUMP_VELOCITY
            self.on_ground = False
            self.coyote_timer = 0.0
            self.jump_buffer_timer = 0.0
            self.land_anim_timer = 0.0
            if particles is not None:
                particles.emit_dust(self.hitbox.centerx, self.hitbox.bottom, count=5)
            if sound is not None:
                sound.play("jump")

        # Variable Jump Height (pulo curto ao soltar a tecla subindo)
        if inp.jump_released and self.vy < 0.0:
            self.vy *= JUMP_CUT_MULT

        # Gravidade assimétrica + Apex Hang-Time (integração midpoint para altura exata independente de FPS)
        prev_vy = self.vy
        if not self.on_ground and abs(self.vy) < APEX_THRESHOLD:
            gravity = GRAVITY_UP * APEX_GRAVITY_MULT
        elif self.vy < 0.0:
            gravity = GRAVITY_UP
        else:
            gravity = GRAVITY_DOWN

        self.vy = min(self.vy + gravity * dt, MAX_FALL_SPEED)
        dy = 0.5 * (prev_vy + self.vy) * dt

        # Passo 1: Eixo X
        conveyor_vx = level.get_conveyor_push(self.hitbox) if self.on_ground else 0.0
        self._move_and_collide_x(dt, level, conveyor_vx=conveyor_vx)

        # Passo 2: Eixo Y
        pre_land_vy = self.vy
        self._move_and_collide_y(
            dt,
            level,
            allow_one_way=(self.drop_through_timer <= 0.0),
            allow_ladder_top=(not inp.down),
            dy_override=dy,
        )

        # Feedback de aterrissagem
        if not was_on_ground and self.on_ground and pre_land_vy > LAND_VY_THRESHOLD:
            self.land_anim_timer = LAND_ANIM_TIME
            if particles is not None:
                particles.emit_dust(self.hitbox.centerx, self.hitbox.bottom, count=5)
            if sound is not None:
                sound.play("land")

    def _move_and_collide_x(self, dt: float, level, conveyor_vx: float = 0.0) -> None:
        dx = (self.vx + conveyor_vx) * dt
        self.hitbox.x += dx

        # Limites laterais da tela
        if self.hitbox.left < 0.0:
            self.hitbox.left = 0.0
            self.vx = 0.0
        elif self.hitbox.right > WIDTH:
            self.hitbox.right = float(WIDTH)
            self.vx = 0.0

        for tile in level.get_solid_collisions(self.hitbox):
            if dx > 0.0:
                self.hitbox.right = tile.left
                self.vx = 0.0
            elif dx < 0.0:
                self.hitbox.left = tile.right
                self.vx = 0.0

    def _move_and_collide_y(
        self,
        dt: float,
        level,
        *,
        allow_one_way: bool = True,
        allow_ladder_top: bool = True,
        dy_override: Optional[float] = None,
    ) -> None:
        prev_bottom = self.hitbox.bottom
        self.hitbox.y += (self.vy * dt) if dy_override is None else dy_override
        self.on_ground = False

        if self.vy >= 0.0:
            # Sólidos
            solids = level.get_solid_collisions(self.hitbox)
            if solids:
                top_y = min(t.top for t in solids)
                self.hitbox.bottom = top_y
                self.vy = 0.0
                self.on_ground = True

            # Plataformas One-Way
            if allow_one_way:
                for tile in level.get_one_way_collisions(self.hitbox):
                    if prev_bottom <= tile.top + 2.0 and self.hitbox.bottom >= tile.top:
                        self.hitbox.bottom = tile.top
                        self.vy = 0.0
                        self.on_ground = True

            # Topo da escada (tile 61) também apoia os pés quando não está descendo
            if allow_one_way and allow_ladder_top and not self.on_ground:
                for tile in level.ladder_top_rects:
                    if self.hitbox.colliderect(tile) and prev_bottom <= tile.top + 2.0:
                        self.hitbox.bottom = tile.top
                        self.vy = 0.0
                        self.on_ground = True
        else:
            # Subindo: testa apenas sólidos, com Corner Correction de até 4 px
            solids = level.get_solid_collisions(self.hitbox)
            if solids:
                if not self._try_corner_correction(solids, level):
                    bottom_y = max(t.bottom for t in solids)
                    self.hitbox.top = bottom_y
                    self.vy = 0.0

    def _try_corner_correction(self, solids: list[FRect], level) -> bool:
        """Desloca lateralmente em até CORNER_CORRECTION px se apenas a quina da cabeça raspar num bloco."""
        if len(solids) != 1:
            return False
        tile = solids[0]

        # Quina direita da cabeça raspando na borda esquerda do bloco -> empurra para a esquerda
        overlap_left = self.hitbox.right - tile.left
        if 0.0 < overlap_left <= CORNER_CORRECTION:
            candidate = self.hitbox.copy()
            candidate.right = tile.left
            if candidate.left >= 0.0 and not level.get_solid_collisions(candidate):
                self.hitbox.x = candidate.x
                return True

        # Quina esquerda da cabeça raspando na borda direita do bloco -> empurra para a direita
        overlap_right = tile.right - self.hitbox.left
        if 0.0 < overlap_right <= CORNER_CORRECTION:
            candidate = self.hitbox.copy()
            candidate.left = tile.right
            if candidate.right <= WIDTH and not level.get_solid_collisions(candidate):
                self.hitbox.x = candidate.x
                return True

        return False

    def _record_safe_position(self, level) -> None:
        if level.check_hazard_collision(self.hitbox):
            return
        probe_y = self.hitbox.bottom + 2.0
        left_ok = level.has_support_at_point(self.hitbox.left + 1.0, probe_y)
        right_ok = level.has_support_at_point(self.hitbox.right - 1.0, probe_y)
        if left_ok and right_ok and not level.is_hazard_at_point(self.hitbox.centerx, probe_y):
            self.last_safe_pos = (self.hitbox.x, self.hitbox.y)
            return

        # Se tocou apenas na borda de um bloco físico, salva centralizado sobre aquele tile seguro
        for probe_x in (self.hitbox.centerx, self.hitbox.left + 1.0, self.hitbox.right - 1.0):
            if level.has_support_at_point(probe_x, probe_y) and not level.is_hazard_at_point(probe_x, probe_y):
                tx = int(probe_x // TILE_SIZE)
                safe_x = tx * TILE_SIZE + HERO_SPRITE_OFFSET_X
                candidate = FRect(safe_x, self.hitbox.y, self.hitbox.w, self.hitbox.h)
                if not level.get_solid_collisions(candidate) and not level.check_hazard_collision(candidate):
                    self.last_safe_pos = (safe_x, self.hitbox.y)
                    return

    def _update_state_and_animation(self, dt: float, particles) -> None:
        if self.victory_mode:
            self.state = "VICTORY"
            return

        if self.hurt_timer > 0.0:
            self.state = "HURT"
            return

        if self.climbing:
            self.state = "CLIMB"
            self.idle_timer = 0.0
            return

        if not self.on_ground:
            self.state = "JUMP" if self.vy < 0.0 else "FALL"
            self.idle_timer = 0.0
            return

        if self.land_anim_timer > 0.0 and abs(self.vx) < 25.0:
            self.state = "LAND"
            self.idle_timer = 0.0
            return

        if abs(self.vx) >= 8.0:
            self.state = "WALK"
            self.idle_timer = 0.0
            # Ciclo de caminhada a ~11 FPS
            self.walk_anim_timer += dt
            frame_dur = 1.0 / 11.0
            if self.walk_anim_timer >= frame_dur:
                self.walk_anim_timer -= frame_dur
                self.walk_frame_idx = (self.walk_frame_idx + 1) % len(self.WALK_CYCLE)

            # Partícula sutil atrás dos pés a cada 0.15 s
            self.run_particle_timer += dt
            if self.run_particle_timer >= 0.15:
                self.run_particle_timer = 0.0
                if particles is not None:
                    foot_x = self.hitbox.left if self.facing > 0 else self.hitbox.right
                    particles.emit_run_step(foot_x, self.hitbox.bottom - 1.0, -self.facing)
        else:
            self.state = "IDLE"
            self.walk_anim_timer = 0.0
            self.walk_frame_idx = 0
            self.run_particle_timer = 0.0
            self.idle_timer += dt

    def current_sprite_name(self) -> str:
        """Retorna o nome do sprite atual (sem extensão) correspondente ao estado."""
        if self.state == "VICTORY":
            return "hero_jump" if not self.on_ground else "hero"
        if self.state == "HURT":
            return "hero_land"
        if self.state == "CLIMB":
            return self.CLIMB_CYCLE[self.climb_frame_idx]
        if self.state in ("JUMP", "FALL"):
            return "hero_jump"
        if self.state == "LAND" or self.land_anim_timer > 0.0:
            return "hero_land"
        if self.state == "WALK":
            return self.WALK_CYCLE[self.walk_frame_idx]
        # IDLE: após 3s parado exibe pose frontal (hero.png)
        if self.idle_timer >= LONG_IDLE_TIME:
            return "hero"
        return "hero_stop"

    def is_visible(self) -> bool:
        """Controla o piscar visual durante invulnerabilidade."""
        if self.invuln_timer <= 0.0:
            return True
        return int(self.invuln_timer / INVULN_BLINK_INTERVAL) % 2 == 0

    def draw(self, surface, assets, offset_x: int = 0, offset_y: int = 0) -> None:
        if not self.is_visible():
            return
        sprite_name = self.current_sprite_name()
        facing = 1 if sprite_name == "hero" else self.facing
        img = assets.get_hero(sprite_name, facing=facing)
        draw_x = int(round(self.hitbox.x - HERO_SPRITE_OFFSET_X)) + offset_x
        draw_y = int(round(self.hitbox.y - HERO_SPRITE_OFFSET_Y)) + offset_y
        surface.blit(img, (draw_x, draw_y))

    @staticmethod
    def _approach(current: float, target: float, delta: float) -> float:
        if current < target:
            return min(current + delta, target)
        return max(current - delta, target)
