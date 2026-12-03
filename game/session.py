"""Controlador de sessão do jogo: estados globais, loop de simulação e estatísticas."""

from __future__ import annotations

from typing import List, Optional

from game.chest import Chest
from game.enemies import (
    Enemy,
    create_ambient_from_level,
    create_enemies_from_level,
    resolve_enemy_collisions,
)
from game.level import Level
from game.particles import ParticleSystem
from game.player import InputState, Player
from game.settings import (
    HITSTOP_HURT,
    MAX_DT,
    SHAKE_HURT_AMP,
    SHAKE_HURT_TIME,
    STATE_GAME_OVER,
    STATE_MENU,
    STATE_PAUSED,
    STATE_PLAYING,
    STATE_VICTORY,
    VICTORY_OVERLAY_DELAY,
)
from game.sound import SoundManager


class GameSession:
    """Gerencia fase, entidades, cronômetro, estados de tela e debug."""

    def __init__(
        self,
        csv_path: Optional[str] = None,
        sound: Optional[SoundManager] = None,
        start_state: str = STATE_MENU,
    ) -> None:
        self.level = Level(csv_path=csv_path)
        self.sound = sound if sound is not None else SoundManager()
        self.particles = ParticleSystem()

        self.player = Player(self.level.spawns.hero)
        self.enemies: List[Enemy] = []
        self.ambient: list = []
        self.chest = Chest(self.level.spawns.chest)

        self.state: str = start_state
        self.elapsed_time: float = 0.0
        self.ui_time: float = 0.0
        self.best_time: Optional[float] = None
        self.is_new_record: bool = False
        self.victory_delay_timer: float = 0.0
        self.victory_overlay_visible: bool = False
        self.debug_mode: bool = False
        self.fps_estimate: float = 60.0

        self.total_enemies: int = 0
        self.enemies_defeated: int = 0

        self.reset_level()

    def reset_level(self) -> None:
        """Reinicia todas as entidades e contadores da fase de forma limpa."""
        self.particles.clear()
        self.player.reset(self.level.spawns.hero)
        self.enemies = create_enemies_from_level(self.level)
        self.ambient = create_ambient_from_level(self.level)
        self.chest = Chest(self.level.spawns.chest)

        self.elapsed_time = 0.0
        self.is_new_record = False
        self.victory_delay_timer = 0.0
        self.victory_overlay_visible = False
        self.total_enemies = len(self.enemies)
        self.enemies_defeated = 0

    def start_game(self) -> None:
        self.reset_level()
        self.state = STATE_PLAYING

    def restart(self) -> None:
        self.reset_level()
        self.state = STATE_PLAYING

    def go_to_menu(self) -> None:
        self.reset_level()
        self.state = STATE_MENU

    def toggle_pause(self) -> None:
        if self.state == STATE_PLAYING:
            self.state = STATE_PAUSED
        elif self.state == STATE_PAUSED:
            self.state = STATE_PLAYING

    def toggle_debug(self) -> None:
        self.debug_mode = not self.debug_mode

    def toggle_mute(self) -> None:
        self.sound.toggle_mute()

    def handle_action_key(self, action: str) -> None:
        """Processa comandos de tela/sistema ('confirm', 'restart', 'pause', 'back', 'mute', 'debug')."""
        if action == "mute":
            self.toggle_mute()
            return
        if action == "debug":
            self.toggle_debug()
            return

        if self.state == STATE_MENU:
            if action == "confirm":
                self.start_game()
        elif self.state == STATE_PLAYING:
            if action in ("pause", "back"):
                self.toggle_pause()
            elif action == "restart":
                self.restart()
        elif self.state == STATE_PAUSED:
            if action in ("pause", "back", "confirm"):
                self.toggle_pause()
            elif action == "restart":
                self.restart()
            elif action == "menu":
                self.go_to_menu()
        elif self.state == STATE_GAME_OVER:
            if action in ("confirm", "restart"):
                self.restart()
            elif action == "back":
                self.go_to_menu()
        elif self.state == STATE_VICTORY:
            if action in ("confirm", "restart"):
                self.restart()
            elif action == "back":
                self.go_to_menu()

    def update(self, dt: float, inp: InputState) -> None:
        if dt > 0.0:
            inst_fps = 1.0 / dt
            self.fps_estimate = self.fps_estimate * 0.9 + inst_fps * 0.1

        dt = min(max(dt, 0.0), MAX_DT)
        self.ui_time += dt

        # Menu: mantém cenário sutilmente vivo ao fundo
        if self.state == STATE_MENU:
            self.level.update(dt)
            for amb in self.ambient:
                amb.update(dt)
            self.particles.update(dt)
            return

        # Pausa e Game Over congelam a simulação
        if self.state in (STATE_PAUSED, STATE_GAME_OVER):
            return

        # Vitória: celebração por 1,0 s antes de abrir o overlay final
        if self.state == STATE_VICTORY:
            self.level.update(dt)
            self.particles.update(dt)
            for amb in self.ambient:
                amb.update(dt)
            self.player.update(dt, InputState(), self.level)
            if not self.victory_overlay_visible:
                self.victory_delay_timer = max(0.0, self.victory_delay_timer - dt)
                if self.victory_delay_timer <= 0.0:
                    self.victory_overlay_visible = True
            return

        # STATE_PLAYING
        self.elapsed_time += dt
        self.level.update(dt)
        self.particles.update(dt)

        # Verifica morte antes do hitstop para não atrasar transição de Game Over
        if not self.player.is_alive:
            self.state = STATE_GAME_OVER
            self.sound.play("gameover")
            return

        # Hitstop congela movimento das entidades por alguns milissegundos
        if self.particles.consume_hitstop(dt):
            return

        for amb in self.ambient:
            amb.update(dt)

        took_hazard_damage = self.player.update(dt, inp, self.level, self.particles, self.sound)
        if took_hazard_damage:
            self.particles.trigger_hitstop(HITSTOP_HURT)
            self.particles.trigger_shake(SHAKE_HURT_AMP, SHAKE_HURT_TIME)
            self.particles.trigger_flash(0.09)

        for enemy in self.enemies:
            enemy.update(dt, self.level, self.player)

        resolve_enemy_collisions(self.enemies)

        for enemy in self.enemies:
            if enemy.alive and enemy.active_collision and self.player.is_alive:
                res = enemy.handle_player_collision(self.player, inp.jump_held, self.particles, self.sound)
                if res == "hurt":
                    self.particles.trigger_flash(0.09)

        self.enemies_defeated = sum(1 for e in self.enemies if e.defeated)

        # Verifica abertura do baú (Vitória)
        if self.player.is_alive and self.chest.update(dt, self.player, inp.interact_pressed, self.particles, self.sound):
            self.state = STATE_VICTORY
            self.victory_delay_timer = VICTORY_OVERLAY_DELAY
            self.victory_overlay_visible = False
            if self.best_time is None or self.elapsed_time < self.best_time:
                self.best_time = self.elapsed_time
                self.is_new_record = True
            return

        # Verifica Game Over
        if not self.player.is_alive:
            self.state = STATE_GAME_OVER
            self.sound.play("gameover")
