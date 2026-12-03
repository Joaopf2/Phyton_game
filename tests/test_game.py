"""Suíte de validação automatizada para mapa, física, combate, baú e fluxo do jogo."""

from __future__ import annotations

import os
import sys
import types
import unittest
import wave

from game.chest import Chest
from game.enemies import Enemy1, Enemy2, resolve_enemy_collisions
from game.level import Level
from game.particles import ParticleSystem
from game.physics import FRect
from game.player import InputState, Player
from game.session import GameSession
from game.settings import (
    AMBIENT_TILES,
    HERO_HITBOX_H,
    HERO_MAX_HP,
    HERO_SPRITE_OFFSET_X,
    SPAWN_TILES,
    STATE_GAME_OVER,
    STATE_MENU,
    STATE_PAUSED,
    STATE_PLAYING,
    STATE_VICTORY,
    TILE_SIZE,
    VICTORY_OVERLAY_DELAY,
)
from game.ui import UIRenderer

DT = 1.0 / 60.0


def step_player(player: Player, level: Level, inp: InputState, steps: int = 1, particles=None):
    for _ in range(steps):
        player.update(DT, inp, level, particles=particles)


class TestLevelAndAssets(unittest.TestCase):
    def test_level_spawns_and_clean_grid(self) -> None:
        level = Level()
        self.assertEqual(level.rows, 30)
        self.assertEqual(level.cols, 40)
        self.assertEqual(level.spawns.hero, (2, 24))
        self.assertEqual(level.spawns.enemy1, [(13, 22), (23, 22)])
        self.assertEqual(level.spawns.enemy2, [(32, 14)])
        self.assertEqual(level.spawns.chest, (8, 9))

        # Nenhum tile de spawn ou ambiental deve sobrar no grid visual
        for row in level.grid:
            for tid in row:
                self.assertNotIn(tid, SPAWN_TILES)
                self.assertNotIn(tid, AMBIENT_TILES)

        # Tile 136 (preenchimento das correntes das gôndolas) NUNCA pode ser sólido
        self.assertFalse(level.is_solid_tile(9, 5))
        self.assertFalse(level.is_solid_tile(30, 14))

    def test_animated_scenario_tiles_registered_and_cycling(self) -> None:
        level = Level()
        by_kind = {}
        for anim in level.animated_tiles:
            by_kind.setdefault(anim.kind, []).append(anim)

        # 3 plantas (36, 37), 2 gramas (38), 20 quadrantes de ventiladores (5 turbinas 2x2),
        # 6 ondas (83), 2 esteiras (124, 126) e 2 plantinhas no cano (17)
        self.assertEqual(len(by_kind["plant"]), 3)
        self.assertEqual(len(by_kind["grass"]), 2)
        self.assertEqual(len(by_kind["fan"]), 20)
        self.assertEqual(len(by_kind["wave"]), 6)
        self.assertEqual(len(by_kind["conveyor"]), 2)
        self.assertEqual(len(by_kind["pipe_plant"]), 2)

        # Ventiladores continuam sólidos; tile 83 agora é lava (sem colisão sólida, apenas perigo)
        self.assertTrue(level.is_solid_tile(36, 0))
        self.assertFalse(level.is_solid_tile(8, 26))
        self.assertTrue(level.is_hazard_tile(8, 26))

        # Todos os 6 tipos trocam de frame conforme o tempo avança
        for kind, items in by_kind.items():
            sample = items[0]
            seen = {sample.current_frame(t * 0.05) for t in range(40)}
            self.assertGreaterEqual(len(seen), 2, f"Tipo animado '{kind}' não alternou frames")

        # Os 4 quadrantes do ventilador superior direito (36..37, 0..1) compartilham a mesma fase
        fan_phases = {
            a.phase for a in by_kind["fan"] if a.tx in (36, 37) and a.ty in (0, 1)
        }
        self.assertEqual(len(fan_phases), 1)

    def test_all_sprites_and_sounds_exist_and_transparent(self) -> None:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        transparent_sprites = [
            "images/hero/hero.png",
            "images/hero/hero_stop.png",
            "images/hero/hero_walk_0.png",
            "images/hero/hero_walk_1.png",
            "images/hero/hero_walk_2.png",
            "images/hero/hero_jump.png",
            "images/hero/hero_land.png",
            "images/enemy/enemy1_stop_0.png",
            "images/enemy/enemy1_walk_0.png",
            "images/enemy/enemy1_walk_1.png",
            "images/enemy/enemy1_jump_0.png",
            "images/enemy/enemy1_jump_1.png",
            "images/enemy/enemy2_stop_0.png",
            "images/enemy/enemy2_stop_1.png",
            "images/enemy/enemy2_walk_0.png",
            "images/enemy/enemy2_walk_1.png",
            "images/enemy/enemy2_protected.png",
            "images/enemy/enemy2_down.png",
            "images/enemy/enemy2_dead.png",
            "images/trunk/trunk.png",
            "images/trunk/trunk_animation_1.png",
            "images/ui/heart_full.png",
            "images/ui/heart_half.png",
            "images/ui/heart_empty.png",
            "images/ambient/spider.png",
            "images/ambient/bird_0.png",
            "images/ambient/bird_1.png",
            "images/ambient/crab.png",
            "images/tiles_anim/plant_0.png",
            "images/tiles_anim/plant_1.png",
            "images/tiles_anim/grass_0.png",
            "images/tiles_anim/grass_1.png",
            "images/tiles_anim/fan_tl_0.png",
            "images/tiles_anim/fan_tl_1.png",
            "images/tiles_anim/fan_tr_0.png",
            "images/tiles_anim/fan_tr_1.png",
            "images/tiles_anim/fan_bl_0.png",
            "images/tiles_anim/fan_bl_1.png",
            "images/tiles_anim/fan_br_0.png",
            "images/tiles_anim/fan_br_1.png",
            "images/tiles_anim/wave_0.png",
            "images/tiles_anim/wave_1.png",
            "images/tiles_anim/conveyor_l_0.png",
            "images/tiles_anim/conveyor_l_1.png",
            "images/tiles_anim/conveyor_l_2.png",
            "images/tiles_anim/conveyor_l_3.png",
            "images/tiles_anim/conveyor_r_0.png",
            "images/tiles_anim/conveyor_r_1.png",
            "images/tiles_anim/conveyor_r_2.png",
            "images/tiles_anim/conveyor_r_3.png",
            "images/tiles_anim/pipe_plant_0.png",
            "images/tiles_anim/pipe_plant_1.png",
        ]
        for rel in transparent_sprites:
            full = os.path.join(base, rel)
            self.assertTrue(os.path.exists(full), f"Sprite ausente: {rel}")
            with open(full, "rb") as f:
                data = f.read()
            color_type = data[25]
            has_alpha = (b"tRNS" in data) or (color_type in (4, 6))
            self.assertTrue(has_alpha, f"Sprite sem transparência: {rel}")

        wavs = [
            "jump.wav",
            "land.wav",
            "stomp.wav",
            "shield_bounce.wav",
            "hurt.wav",
            "chest_open.wav",
            "victory.wav",
            "gameover.wav",
        ]
        for name in wavs:
            full = os.path.join(base, "sounds", name)
            self.assertTrue(os.path.exists(full), f"Som ausente: {name}")
            with wave.open(full, "r") as wf:
                self.assertGreater(wf.getnframes(), 100)


class TestHeroPhysics(unittest.TestCase):
    def setUp(self) -> None:
        self.level = Level()
        self.player = Player(self.level.spawns.hero)
        # Pousa o herói no piso inicial
        step_player(self.player, self.level, InputState(), steps=5)
        self.assertTrue(self.player.on_ground)

    def test_variable_jump_height(self) -> None:
        # Pulo longo (segurando tecla)
        p_long = Player(self.level.spawns.hero)
        step_player(p_long, self.level, InputState(), steps=5)
        start_y = p_long.hitbox.y
        min_y_long = start_y
        p_long.update(DT, InputState(jump_pressed=True, jump_held=True), self.level)
        for _ in range(45):
            p_long.update(DT, InputState(jump_held=True), self.level)
            min_y_long = min(min_y_long, p_long.hitbox.y)
        height_long = start_y - min_y_long

        # Pulo curto (soltando tecla após 4 frames)
        p_short = Player(self.level.spawns.hero)
        step_player(p_short, self.level, InputState(), steps=5)
        min_y_short = start_y
        p_short.update(DT, InputState(jump_pressed=True, jump_held=True), self.level)
        for i in range(45):
            inp = InputState(jump_released=(i == 3))
            p_short.update(DT, inp, self.level)
            min_y_short = min(min_y_short, p_short.hitbox.y)
        height_short = start_y - min_y_short

        # Altura máxima esperada ~84.5 px (> 80 px = 5 tiles); pulo curto bem menor
        self.assertGreater(height_long, 82.0)
        self.assertLess(height_short, height_long * 0.55)

    def test_coyote_time(self) -> None:
        # Coloca o herói na borda direita da base (x=5, y=25 -> borda em x=96)
        self.player.hitbox.x = 6 * TILE_SIZE - 1.0
        self.player.hitbox.bottom = 25 * TILE_SIZE
        step_player(self.player, self.level, InputState(), steps=2)
        self.assertTrue(self.player.on_ground)

        # Anda para fora da borda (fica no ar por ~2-3 frames < 100 ms)
        step_player(self.player, self.level, InputState(right=True), steps=4)
        self.assertFalse(self.player.on_ground)
        self.assertGreater(self.player.coyote_timer, 0.0)

        # Pular ainda no ar dentro do coyote time deve funcionar!
        self.player.update(DT, InputState(right=True, jump_pressed=True, jump_held=True), self.level)
        self.assertLess(self.player.vy, -300.0)

    def test_corner_correction(self) -> None:
        # Bloco sólido em (7, 2) -> x=[112, 128], y=[32, 48] (abaixo do teto em y=0..2, lado direito livre em x=8)
        p = Player((8, 4))
        # Posiciona cabeça logo abaixo de (7, 2) raspando apenas 3 px da borda direita (128)
        p.hitbox.left = 128.0 - 3.0
        p.hitbox.top = 48.0 + 1.0
        p.vy = -240.0
        p.on_ground = False

        p.update(DT, InputState(jump_held=True), self.level)
        # Deve ter sido empurrado para x >= 128 e continuado subindo (vy < 0)!
        self.assertGreaterEqual(p.hitbox.left, 128.0)
        self.assertLess(p.vy, 0.0)

    def test_jump_buffer(self) -> None:
        # Coloca herói 10 px acima do piso caindo
        self.player.hitbox.y -= 10.0
        self.player.on_ground = False
        self.player.vy = 180.0
        self.player.coyote_timer = 0.0

        # Aperta pulo ANTES de tocar o chão
        self.player.update(DT, InputState(jump_pressed=True, jump_held=True), self.level)
        # Avança alguns frames até tocar o chão e disparar o pulo bufferizado
        jumped = False
        for _ in range(10):
            self.player.update(DT, InputState(jump_held=True), self.level)
            if self.player.vy < -300.0:
                jumped = True
                break
        self.assertTrue(jumped)

    def test_one_way_pass_up_land_and_drop_through(self) -> None:
        # Plataforma suspensa sobre espinhos em x=28..30, y=24 (top=384)
        p = Player((29, 25))
        p.hitbox.bottom = 25 * TILE_SIZE + 8.0
        p.vy = -350.0
        p.on_ground = False

        # Subindo atravessa a plataforma one-way sem bater a cabeça
        passed_above = False
        for _ in range(30):
            p.update(DT, InputState(jump_held=True), self.level)
            if p.hitbox.bottom < 24 * TILE_SIZE:
                passed_above = True
                break
        self.assertTrue(passed_above)

        # Caindo pousa em cima de y=24 (bottom == 384)
        for _ in range(45):
            p.update(DT, InputState(), self.level)
            if p.on_ground:
                break
        self.assertTrue(p.on_ground)
        self.assertAlmostEqual(p.hitbox.bottom, 24 * TILE_SIZE, delta=0.5)

        # Baixo + Pulo atravessa para baixo (drop-through)
        p.update(DT, InputState(down=True, jump_pressed=True), self.level)
        self.assertFalse(p.on_ground)
        step_player(p, self.level, InputState(down=True), steps=10)
        self.assertGreater(p.hitbox.bottom, 24 * TILE_SIZE + 4.0)

    def test_ladder_climb_to_chest_platform_and_descend(self) -> None:
        # Escada em (14, 11..12) levando à plataforma do baú em (6..15, 10)
        p = Player((14, 12))
        p.hitbox.bottom = 13 * TILE_SIZE
        # Agarra e sobe a escada
        for _ in range(45):
            p.update(DT, InputState(up=True), self.level)
        # Deve ter chegado na plataforma do baú (y=10 -> bottom = 160)
        self.assertLessEqual(p.hitbox.bottom, 10 * TILE_SIZE + 1.0)
        step_player(p, self.level, InputState(), steps=10)
        self.assertTrue(p.on_ground)
        self.assertAlmostEqual(p.hitbox.bottom, 10 * TILE_SIZE, delta=0.5)

        # Pressionando Baixo em cima da escada deve descer pela escada
        step_player(p, self.level, InputState(down=True), steps=15)
        self.assertTrue(p.climbing)
        self.assertGreater(p.hitbox.bottom, 10 * TILE_SIZE + 4.0)

    def test_freestanding_ladder_clamps_top_cleanly(self) -> None:
        # Escada isolada em (14, 21..22) sobre o bloco de tijolos (sem plataforma acima)
        p = Player((14, 22))
        p.hitbox.bottom = 23 * TILE_SIZE
        step_player(p, self.level, InputState(up=True), steps=40)
        self.assertTrue(p.climbing)
        self.assertAlmostEqual(p.hitbox.bottom, 21 * TILE_SIZE + 2.0, delta=2.5)

    def test_conveyor_pushes_player_forward(self) -> None:
        # Esteira em (15..16, 15): herói parado sobre ela deve ser empurrado para frente (+X)
        p = Player((15, 14))
        p.hitbox.bottom = 15 * TILE_SIZE
        step_player(p, self.level, InputState(), steps=2)
        self.assertTrue(p.on_ground)
        start_x = p.hitbox.x
        step_player(p, self.level, InputState(), steps=15)  # 0.25 s
        # 45 px/s * 0.25 s ≈ 11.25 px para a direita
        self.assertGreater(p.hitbox.x - start_x, 8.0)

    def test_critical_jumps_from_context_table(self) -> None:
        """Valida empiricamente os 7 saltos críticos de context.md §4.3."""

        def can_reach(start_tile, target_x_range, target_y_top, direction, release_after=None):
            p = Player(start_tile)
            p.hitbox.bottom = (start_tile[1] + 1) * TILE_SIZE
            step_player(p, self.level, InputState(), steps=3)
            # Corrida curta de embalo (ou parado se 0)
            inp_move = InputState(right=(direction > 0), left=(direction < 0))
            step_player(p, self.level, inp_move, steps=8)
            # Pulo segurando direção e pulo
            inp_jump_start = InputState(
                right=(direction > 0), left=(direction < 0), jump_pressed=True, jump_held=True
            )
            p.update(DT, inp_jump_start, self.level)
            for frame in range(65):
                released = release_after is not None and frame == release_after
                held = release_after is None or frame < release_after
                inp_air = InputState(
                    right=(direction > 0),
                    left=(direction < 0),
                    jump_held=held,
                    jump_released=released,
                )
                p.update(DT, inp_air, self.level)
                if (
                    p.on_ground
                    and abs(p.hitbox.bottom - target_y_top) <= 1.0
                    and target_x_range[0] <= p.hitbox.centerx <= target_x_range[1]
                ):
                    return True
            return False

        # 1. Base inicial (3, 24) pulando sobre a lava (6..11, 26) -> Tijolos (12..24, y=23)
        self.assertTrue(can_reach((4, 24), (12 * 16, 25 * 16), 23 * 16, +1))
        # 2. Tijolos (23, 22) -> Suspensa (28..30, y=24) (pulo curto controlado)
        self.assertTrue(can_reach((23, 22), (28 * 16, 31 * 16), 24 * 16, +1, release_after=5))
        # 3. Tijolos (24, 22) -> Viga direita (28..32, y=19)
        self.assertTrue(can_reach((23, 22), (28 * 16, 33 * 16), 19 * 16, +1))
        # 4. Grama (34, 23) -> Viga direita (28..32, y=19)
        self.assertTrue(can_reach((34, 23), (28 * 16, 33 * 16), 19 * 16, -1))
        # 5. Suspensa (29, 23) -> Viga direita (28..32, y=19)
        self.assertTrue(can_reach((29, 23), (28 * 16, 33 * 16), 19 * 16, 0))
        # 6. Viga (21..25, 17) -> Esteira (15..16, y=15)
        self.assertTrue(can_reach((23, 16), (15 * 16, 17 * 16), 15 * 16, -1))
        # 7. Esteira (15, 14) -> Plataforma do Baú (6..15, y=10)
        self.assertTrue(can_reach((15, 14), (6 * 16, 16 * 16), 10 * 16, -1))


class TestEnemiesHazardsAndVictory(unittest.TestCase):
    def test_enemy1_ledge_detection_and_stomp(self) -> None:
        level = Level()
        particles = ParticleSystem(seed=1)
        player = Player(level.spawns.hero)
        enemies = [Enemy1(pos, index=i) for i, pos in enumerate(level.spawns.enemy1)]

        # Simula 12 segundos: nenhum Enemy1 pode cair da plataforma central (x=12..24, y=23)
        states_seen = set()
        for _ in range(12 * 60):
            for e in enemies:
                e.update(DT, level, player)
                states_seen.add(e.state)
                self.assertGreaterEqual(e.hitbox.left, 12 * TILE_SIZE - 2.0)
                self.assertLessEqual(e.hitbox.right, 25 * TILE_SIZE + 2.0)
                self.assertLessEqual(e.hitbox.bottom, 23 * TILE_SIZE + 2.0)

        self.assertIn("WALK", states_seen)
        self.assertIn("WINDUP", states_seen)
        self.assertIn("JUMP", states_seen)

        # Stomp derrota Enemy1 e faz herói quicar
        target = enemies[0]
        player.hitbox.centerx = target.hitbox.centerx
        player.prev_bottom = target.hitbox.top - 2.0
        player.hitbox.bottom = target.hitbox.top + 3.0
        player.vy = 180.0
        res = target.handle_player_collision(player, jump_held=True, particles=particles, sound=None)
        self.assertEqual(res, "stomp")
        self.assertFalse(target.alive)
        self.assertTrue(target.defeated)
        self.assertLess(player.vy, -300.0)

    def test_enemy2_ledge_detection_and_two_stage_combat(self) -> None:
        level = Level()
        particles = ParticleSystem(seed=2)
        player = Player(level.spawns.hero)
        e2 = Enemy2(level.spawns.enemy2[0])

        # Simula 12 segundos: Enemy2 não pode cair da gôndola direita (x=27..33, y=15)
        for _ in range(12 * 60):
            e2.update(DT, level, player)
            self.assertGreaterEqual(e2.hitbox.left, 27 * TILE_SIZE - 2.0)
            self.assertLessEqual(e2.hitbox.right, 34 * TILE_SIZE + 2.0)
            self.assertLessEqual(e2.hitbox.bottom, 15 * TILE_SIZE + 2.0)

        # 1. Testar casco PROTECTED: stomp rebate com segurança sem dar dano
        e2.state = "PROTECTED"
        e2.state_timer = 1.5
        hp_before = player.hp
        player.hitbox.centerx = e2.hitbox.centerx
        player.prev_bottom = e2.hitbox.top - 2.0
        player.hitbox.bottom = e2.hitbox.top + 3.0
        player.vy = 160.0
        res = e2.handle_player_collision(player, jump_held=False, particles=particles, sound=None)
        self.assertEqual(res, "bounce")
        self.assertEqual(player.hp, hp_before)
        self.assertTrue(e2.alive)

        # 2. Vulnerável (WALK): 1º stomp coloca em DOWN
        e2.state = "WALK"
        player.prev_bottom = e2.hitbox.top - 2.0
        player.hitbox.bottom = e2.hitbox.top + 3.0
        player.vy = 160.0
        res1 = e2.handle_player_collision(player, jump_held=False, particles=particles, sound=None)
        self.assertEqual(res1, "stomp")
        self.assertEqual(e2.state, "DOWN")
        self.assertTrue(e2.alive)
        self.assertFalse(e2.defeated)

        # 3. Atordoado (DOWN): 2º stomp coloca em DEAD (cai fora da tela sem colisão)
        player.prev_bottom = e2.hitbox.top - 2.0
        player.hitbox.bottom = e2.hitbox.top + 3.0
        player.vy = 160.0
        res2 = e2.handle_player_collision(player, jump_held=True, particles=particles, sound=None)
        self.assertEqual(res2, "stomp")
        self.assertEqual(e2.state, "DEAD")
        self.assertFalse(e2.active_collision)
        self.assertTrue(e2.defeated)

    def test_spikes_damage_safe_respawn_and_game_over(self) -> None:
        session = GameSession(start_state=STATE_PLAYING)
        # Registra posição segura no piso inicial
        for _ in range(5):
            session.update(DT, InputState())
        safe_x, safe_y = session.player.last_safe_pos

        # Move o herói para os espinhos em (28, 26)
        session.player.hitbox.x = 28 * TILE_SIZE + 2.0
        session.player.hitbox.y = 26 * TILE_SIZE + 4.0
        session.update(DT, InputState())

        self.assertEqual(session.player.hp, HERO_MAX_HP - 1)
        # Reposicionado no último ponto seguro e invulnerável
        self.assertAlmostEqual(session.player.hitbox.x, safe_x, delta=1.0)
        self.assertAlmostEqual(session.player.hitbox.y, safe_y, delta=1.0)
        self.assertTrue(session.player.is_invulnerable)

        # Reduz HP para 0 -> Game Over
        session.player.invuln_timer = 0.0
        session.player.take_damage(0.0, is_hazard=False)
        session.player.invuln_timer = 0.0
        session.player.take_damage(0.0, is_hazard=False)
        session.update(DT, InputState())
        self.assertEqual(session.state, STATE_GAME_OVER)

        # Reiniciar volta para PLAYING com HP cheio
        session.handle_action_key("restart")
        self.assertEqual(session.state, STATE_PLAYING)
        self.assertEqual(session.player.hp, HERO_MAX_HP)

    def test_chest_victory_flow_and_screen_transitions(self) -> None:
        session = GameSession(start_state=STATE_MENU)
        self.assertEqual(session.state, STATE_MENU)

        # Confirmar no menu inicia o jogo
        session.handle_action_key("confirm")
        self.assertEqual(session.state, STATE_PLAYING)

        # Pausar e despausar
        session.handle_action_key("pause")
        self.assertEqual(session.state, STATE_PAUSED)
        session.handle_action_key("pause")
        self.assertEqual(session.state, STATE_PLAYING)

        # Leva o herói até o baú em (8, 9)
        session.player.hitbox.centerx = session.chest.hitbox.centerx
        session.player.hitbox.bottom = session.chest.hitbox.bottom
        session.update(DT, InputState())

        self.assertTrue(session.chest.opened)
        self.assertEqual(session.state, STATE_VICTORY)
        self.assertFalse(session.victory_overlay_visible)
        self.assertGreaterEqual(len(session.particles.particles), 25)

        # Após VICTORY_OVERLAY_DELAY (1.0 s), overlay fica visível
        steps = int(VICTORY_OVERLAY_DELAY / DT) + 5
        for _ in range(steps):
            session.update(DT, InputState())
        self.assertTrue(session.victory_overlay_visible)

        # Jogar novamente reseta baú e herói, mas preserva best_time da sessão
        self.assertIsNotNone(session.best_time)
        self.assertTrue(session.is_new_record)
        saved_best = session.best_time
        session.handle_action_key("restart")
        self.assertEqual(session.state, STATE_PLAYING)
        self.assertFalse(session.chest.opened)
        self.assertEqual(session.best_time, saved_best)

    def test_enemy_to_enemy_separation(self) -> None:
        e1 = Enemy1((16, 22), index=0)
        e2 = Enemy1((16, 22), index=1)
        e2.hitbox.x = e1.hitbox.x + 4.0  # Sobrepõe intencionalmente
        resolve_enemy_collisions([e1, e2])
        self.assertFalse(e1.hitbox.colliderect(e2.hitbox))
        self.assertEqual(e1.facing, -1)
        self.assertEqual(e2.facing, 1)

    def test_lava_has_no_solid_physics_kills_and_respawns_on_last_block(self) -> None:
        session = GameSession(start_state=STATE_PLAYING)
        p = session.player

        # 1. Pousa e caminha até o bloco (4, 25) na base inicial (último bloco físico tocado)
        for _ in range(15):
            session.update(DT, InputState(right=True))
        self.assertTrue(p.on_ground)
        saved_x, saved_y = p.last_safe_pos

        # 2. Continua andando para cair na lava (x=6..11, y=26) sem pular
        hp_before = p.hp
        fell_into_lava = False
        for _ in range(60):
            session.update(DT, InputState(right=True))
            if p.hp < hp_before:
                fell_into_lava = True
                break

        self.assertTrue(fell_into_lava, "Herói deveria sofrer dano ao cair na lava (83)")
        self.assertEqual(p.hp, hp_before - 1)
        # Voltou exatamente para o último bloco físico tocado antes da lava: tile (5, 25) -> x=83.0, bottom=400
        self.assertAlmostEqual(p.hitbox.x, 5 * TILE_SIZE + HERO_SPRITE_OFFSET_X, delta=1.0)
        self.assertAlmostEqual(p.hitbox.y, saved_y, delta=1.0)

        # 3. Move para o bloco central de tijolos (14, 23), toca nele e depois cai na lava com i-frames
        p.hitbox.x = 14 * TILE_SIZE + 3.0
        p.hitbox.bottom = 23 * TILE_SIZE
        for _ in range(10):
            session.update(DT, InputState())
        self.assertTrue(p.on_ground)
        brick_safe_x, brick_safe_y = p.last_safe_pos
        self.assertAlmostEqual(brick_safe_y + p.hitbox.h, 23 * TILE_SIZE, delta=1.0)

        # Mesmo ainda invulnerável, tocar na lava devolve ao último bloco físico (tijolos), nunca afunda
        p.invuln_timer = 0.8
        p.hitbox.x = 8 * TILE_SIZE + 2.0
        p.hitbox.y = 26 * TILE_SIZE + 4.0
        session.update(DT, InputState())
        self.assertAlmostEqual(p.hitbox.x, brick_safe_x, delta=1.0)
        self.assertAlmostEqual(p.hitbox.y, brick_safe_y, delta=1.0)

    def test_full_end_to_end_playthrough_from_spawn_to_chest(self) -> None:
        """Simula um percurso completo do spawn (2, 24) até abrir o baú (8, 9) usando apenas inputs de jogador."""
        session = GameSession(start_state=STATE_PLAYING)
        # Remove inimigos apenas para tornar o script determinístico (o combate já tem testes próprios)
        session.enemies.clear()
        p = session.player

        def run_until(cond, make_inp, max_steps=180):
            for step in range(max_steps):
                session.update(DT, make_inp(step))
                if cond():
                    return True
            return False

        # 1. Pousa e corre para a direita até a borda da base inicial (x ~ 5.5) antes da lava
        self.assertTrue(
            run_until(
                lambda: p.hitbox.centerx >= 5.3 * TILE_SIZE and p.on_ground,
                lambda _: InputState(right=True),
                max_steps=80,
            ),
            f"Falhou ao alcançar borda da base inicial: pos=({p.hitbox.centerx/16:.2f}, {p.hitbox.bottom/16:.2f})",
        )

        # 2. Pula sobre o fosso de lava (6..11, 26) direto para o bloco central de tijolos (y=23)
        self.assertTrue(
            run_until(
                lambda: p.on_ground and abs(p.hitbox.bottom - 23 * TILE_SIZE) < 1.0 and p.hitbox.centerx >= 12.2 * TILE_SIZE,
                lambda s: InputState(right=True, jump_pressed=(s == 0), jump_held=True),
                max_steps=90,
            ),
            f"Falhou ao saltar sobre a lava para os tijolos: pos=({p.hitbox.centerx/16:.2f}, {p.hitbox.bottom/16:.2f})",
        )

        # 3. Corre até a borda direita dos tijolos (x ~ 24.0)
        self.assertTrue(
            run_until(
                lambda: p.hitbox.centerx >= 23.8 * TILE_SIZE and p.on_ground,
                lambda _: InputState(right=True),
                max_steps=160,
            ),
            f"Falhou ao cruzar tijolos: pos=({p.hitbox.centerx/16:.2f}, {p.hitbox.bottom/16:.2f})",
        )

        # 4. Pula dos tijolos (24, 23) diretamente para a viga direita (28..32, y=19)
        self.assertTrue(
            run_until(
                lambda: p.on_ground and abs(p.hitbox.bottom - 19 * TILE_SIZE) < 1.0,
                lambda s: InputState(right=True, jump_pressed=(s == 0), jump_held=True),
                max_steps=90,
            ),
            f"Falhou ao alcançar viga direita y=19: pos=({p.hitbox.centerx/16:.2f}, {p.hitbox.bottom/16:.2f})",
        )

        # 5. Anda até a borda esquerda da viga direita (x ~ 28.5) e pula para a viga intermediária (21..25, y=17)
        self.assertTrue(
            run_until(
                lambda: p.hitbox.centerx <= 28.6 * TILE_SIZE and p.on_ground,
                lambda _: InputState(left=True),
                max_steps=60,
            ),
            f"Falhou ao alinhar viga direita: pos=({p.hitbox.centerx/16:.2f}, {p.hitbox.bottom/16:.2f})",
        )
        self.assertTrue(
            run_until(
                lambda: p.on_ground and abs(p.hitbox.bottom - 17 * TILE_SIZE) < 1.0 and p.hitbox.centerx <= 25.5 * TILE_SIZE,
                lambda s: InputState(left=True, jump_pressed=(s == 0), jump_held=True),
                max_steps=90,
            ),
            f"Falhou ao alcançar viga intermediária y=17: pos=({p.hitbox.centerx/16:.2f}, {p.hitbox.bottom/16:.2f})",
        )

        # 6. Alinha na viga intermediária (21..25, 17) e pula para a esteira (15..16, y=15)
        self.assertTrue(
            run_until(
                lambda: 22.8 * TILE_SIZE <= p.hitbox.centerx <= 23.8 * TILE_SIZE and p.on_ground and abs(p.vx) < 20.0,
                lambda _: InputState(right=(p.hitbox.centerx < 23.2 * TILE_SIZE), left=(p.hitbox.centerx > 23.5 * TILE_SIZE)),
                max_steps=80,
            ),
            f"Falhou ao alinhar viga intermediária: pos=({p.hitbox.centerx/16:.2f}, {p.hitbox.bottom/16:.2f})",
        )
        self.assertTrue(
            run_until(
                lambda: p.on_ground and abs(p.hitbox.bottom - 15 * TILE_SIZE) < 1.0 and p.hitbox.centerx <= 17.2 * TILE_SIZE,
                lambda s: InputState(left=True, jump_pressed=(s == 0), jump_held=True),
                max_steps=90,
            ),
            f"Falhou ao alcançar esteira y=15: pos=({p.hitbox.centerx/16:.2f}, {p.hitbox.bottom/16:.2f})",
        )

        # 7. Da esteira (15..16, 15), pula para a plataforma do baú (6..15, y=10)
        self.assertTrue(
            run_until(
                lambda: p.on_ground and abs(p.hitbox.bottom - 10 * TILE_SIZE) < 1.0,
                lambda s: InputState(left=True, jump_pressed=(s == 0), jump_held=True),
                max_steps=90,
            ),
            f"Falhou ao alcançar plataforma do baú y=10: pos=({p.hitbox.centerx/16:.2f}, {p.hitbox.bottom/16:.2f})",
        )

        # 8. Caminha para a esquerda até abrir o baú em (8, 9) e vencer o jogo!
        self.assertTrue(
            run_until(
                lambda: session.state == STATE_VICTORY,
                lambda _: InputState(left=True),
                max_steps=120,
            ),
            f"Falhou ao abrir o baú: pos=({p.hitbox.centerx/16:.2f}, {p.hitbox.bottom/16:.2f}), state={session.state}",
        )
        self.assertTrue(session.chest.opened)
        self.assertTrue(session.is_new_record)
        self.assertEqual(session.player.hp, HERO_MAX_HP)


class TestMockedRenderSmoke(unittest.TestCase):
    """Smoke test do UIRenderer em todos os estados + Debug usando mock leve de pygame."""

    def test_ui_render_all_states_with_mock_pygame(self) -> None:
        class FakeRect:
            def __init__(self, x, y, w, h):
                self.x, self.y, self.w, self.h = x, y, w, h

        class FakeSurface:
            def __init__(self, size, flags=0):
                self.size = size
                self.flags = flags

            def fill(self, color):
                pass

            def blit(self, surf, pos):
                pass

            def get_width(self):
                return self.size[0]

            def get_height(self):
                return self.size[1]

            def copy(self):
                return FakeSurface(self.size, self.flags)

            def convert(self):
                return self

            def convert_alpha(self):
                return self

            def set_colorkey(self, c):
                pass

            def get_flags(self):
                return self.flags

            def get_colorkey(self):
                return (0, 0, 0)

            def get_bitsize(self):
                return 32

            def get_masks(self):
                return (0, 0, 0, 255)

        class FakeFontObj:
            def render(self, text, aa, color):
                return FakeSurface((len(text) * 7, 12))

        fake_pg = types.ModuleType("pygame")
        fake_pg.SRCALPHA = 1
        fake_pg.Rect = FakeRect
        fake_pg.Surface = FakeSurface
        fake_pg.draw = types.SimpleNamespace(rect=lambda *a, **k: None, line=lambda *a, **k: None)
        fake_pg.font = types.SimpleNamespace(get_init=lambda: True, init=lambda: None, SysFont=lambda *a, **k: FakeFontObj())
        fake_pg.display = types.SimpleNamespace(get_surface=lambda: FakeSurface((640, 480)))
        fake_pg.image = types.SimpleNamespace(load=lambda path: FakeSurface((16, 16), flags=1))
        fake_pg.transform = types.SimpleNamespace(
            flip=lambda surf, fx, fy: surf,
            scale=lambda surf, size: FakeSurface(size),
        )
        fake_pg.mixer = types.SimpleNamespace(get_init=lambda: False)

        prev_pg = sys.modules.get("pygame")
        sys.modules["pygame"] = fake_pg
        try:
            from game.assets import AssetManager

            assets = AssetManager()
            ui = UIRenderer()
            surf = FakeSurface((640, 480))
            session = GameSession(start_state=STATE_MENU)

            for state in (STATE_MENU, STATE_PLAYING, STATE_PAUSED, STATE_GAME_OVER, STATE_VICTORY):
                session.state = state
                session.victory_overlay_visible = (state == STATE_VICTORY)
                session.debug_mode = True
                ui.draw(surf, session, assets)

            # Também valida importação e callbacks de intro.py sob mock de pgzrun
            fake_pgzrun = types.ModuleType("pgzrun")
            fake_pgzrun.go = lambda: None
            sys.modules["pgzrun"] = fake_pgzrun
            sys.modules.pop("intro", None)
            try:
                import intro

                intro.keys = types.SimpleNamespace(
                    SPACE="space", Z="z", K="k", UP="up", W="w",
                    RETURN="return", KP_ENTER="kp_enter", ESCAPE="esc",
                    P="p", R="r", E="e", M="m", Q="q", F1="f1",
                )
                intro.keyboard = types.SimpleNamespace(
                    left=False, right=True, up=False, down=False,
                    a=False, d=False, w=False, s=False,
                    space=False, z=False, k=False,
                )
                intro.screen = types.SimpleNamespace(surface=surf)

                # Menu -> Enter -> Playing -> Jump -> Pause -> Debug -> Mute -> Draw
                intro.on_key_down(intro.keys.RETURN)
                self.assertEqual(intro.session.state, STATE_PLAYING)
                intro.on_key_down(intro.keys.SPACE)
                intro.update(DT)
                intro.on_key_up(intro.keys.SPACE)
                intro.update(DT)
                intro.on_key_down(intro.keys.F1)
                self.assertTrue(intro.session.debug_mode)
                intro.on_key_down(intro.keys.M)
                self.assertTrue(intro.sound_manager.muted)
                intro.draw()
                intro.on_key_down(intro.keys.P)
                self.assertEqual(intro.session.state, STATE_PAUSED)
                intro.draw()
            finally:
                sys.modules.pop("pgzrun", None)
                sys.modules.pop("intro", None)
        finally:
            if prev_pg is None:
                sys.modules.pop("pygame", None)
            else:
                sys.modules["pygame"] = prev_pg


if __name__ == "__main__":
    unittest.main()
