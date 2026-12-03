"""Renderização completa: ordem obrigatória de camadas, HUD 1-bit, telas e Debug (F1)."""

from __future__ import annotations

from typing import Dict

from game.settings import (
    COLOR_BG,
    COLOR_DIM,
    COLOR_FG,
    DEBUG_COLOR_CHEST,
    DEBUG_COLOR_ENEMY,
    DEBUG_COLOR_HAZARD,
    DEBUG_COLOR_HERO,
    DEBUG_COLOR_LADDER,
    DEBUG_COLOR_ONE_WAY,
    DEBUG_COLOR_SOLID,
    HEIGHT,
    STATE_GAME_OVER,
    STATE_MENU,
    STATE_PAUSED,
    STATE_PLAYING,
    STATE_VICTORY,
    WIDTH,
)


def format_time(seconds: float, centiseconds: bool = False) -> str:
    mins = int(seconds) // 60
    secs = int(seconds) % 60
    if centiseconds:
        cs = int((seconds - int(seconds)) * 100)
        return f"{mins:02d}:{secs:02d}.{cs:02d}"
    tenths = int((seconds - int(seconds)) * 10)
    return f"{mins:02d}:{secs:02d}.{tenths:1d}"


class UIRenderer:
    """Desenha o mundo na ordem correta de camadas, HUD minimalista 1-bit, menus e debug."""

    def __init__(self) -> None:
        self._fonts: Dict[tuple[int, bool], object] = {}

    def _font(self, size: int, bold: bool = True):
        key = (size, bold)
        f = self._fonts.get(key)
        if f is None:
            import pygame

            if not pygame.font.get_init():
                pygame.font.init()
            f = pygame.font.SysFont("monospace", size, bold=bold)
            self._fonts[key] = f
        return f

    def _draw_text(
        self,
        surface,
        text: str,
        x: int,
        y: int,
        size: int = 12,
        color=COLOR_FG,
        *,
        center_x: bool = False,
        right_align: bool = False,
        bold: bool = True,
    ) -> None:
        font = self._font(size, bold=bold)
        rendered = font.render(text, False, color)
        rx = x
        if center_x:
            rx = x - rendered.get_width() // 2
        elif right_align:
            rx = x - rendered.get_width()
        surface.blit(rendered, (rx, y))

    def _draw_panel(self, surface, x: int, y: int, w: int, h: int) -> None:
        import pygame

        rect = pygame.Rect(x, y, w, h)
        pygame.draw.rect(surface, COLOR_BG, rect)
        pygame.draw.rect(surface, COLOR_FG, rect, 2)
        inner = pygame.Rect(x + 4, y + 4, w - 8, h - 8)
        pygame.draw.rect(surface, COLOR_DIM, inner, 1)

    def _draw_dim_overlay(self, surface, alpha: int = 180) -> None:
        import pygame

        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, alpha))
        surface.blit(overlay, (0, 0))

    def draw(self, surface, session, assets) -> None:
        """Renderiza todas as camadas na ordem obrigatória de context.md §2.2."""
        ox, oy = session.particles.get_shake_offset()

        # 1. Fundo preto
        surface.fill(COLOR_BG)

        # 2. Tiles do cenário (sólidos, plataformas, escadas, decorações)
        session.level.draw(surface, assets, ox, oy)

        # 2.5 Entidades ambientais (aranha, criatura alada, caranguejo)
        for amb in session.ambient:
            amb.draw(surface, assets, ox, oy)

        # 3. Baú objetivo
        session.chest.draw(surface, assets, ox, oy)

        # Indicador discreto [E] quando próximo do baú ainda fechado
        if session.state == STATE_PLAYING and session.chest.player_near and not session.chest.opened:
            self._draw_text(
                surface,
                "[E]",
                int(session.chest.hitbox.centerx) + ox,
                int(session.chest.hitbox.top) - 14 + oy,
                size=11,
                center_x=True,
            )

        # 4. Inimigos
        for enemy in session.enemies:
            enemy.draw(surface, assets, ox, oy)

        # 5. Herói
        session.player.draw(surface, assets, ox, oy)

        # 6. Partículas
        session.particles.draw(surface, ox, oy)

        # 6.5 Flash sutil de impacto 1-bit (borda branca rápida ao sofrer dano)
        if session.particles.flash_timer > 0.0 and session.particles.flash_duration > 0.0:
            import pygame

            alpha = int(95 * (session.particles.flash_timer / session.particles.flash_duration))
            flash_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            flash_surf.fill((255, 255, 255, alpha))
            surface.blit(flash_surf, (0, 0))

        # 7. HUD (sempre visível em PLAYING, PAUSED, VICTORY)
        if session.state != STATE_MENU:
            self._draw_hud(surface, session, assets)

        # 8. Overlay de Debug (F1)
        if session.debug_mode:
            self._draw_debug(surface, session, ox, oy)

        # 9. Telas / Overlays de Estado
        if session.state == STATE_MENU:
            self._draw_menu(surface, session, assets)
        elif session.state == STATE_PAUSED:
            self._draw_paused(surface)
        elif session.state == STATE_GAME_OVER:
            self._draw_game_over(surface, session)
        elif session.state == STATE_VICTORY and session.victory_overlay_visible:
            self._draw_victory(surface, session)

    def _draw_hud(self, surface, session, assets) -> None:
        import pygame

        # Faixas limpas discretas sobre a linha do teto (y = 0..16), deixando os 4 ventiladores (x=36..39) livres
        pygame.draw.rect(surface, COLOR_BG, pygame.Rect(4, 0, 62, 16))
        pygame.draw.rect(surface, COLOR_BG, pygame.Rect(WIDTH // 2 - 42, 0, 84, 16))
        pygame.draw.rect(surface, COLOR_BG, pygame.Rect(466, 0, 108, 16))

        # Canto superior esquerdo: Corações de vida
        for i in range(session.player.max_hp):
            icon_name = "heart_full" if i < session.player.hp else "heart_empty"
            heart = assets.get_ui(icon_name)
            surface.blit(heart, (8 + i * 18, 0))

        # Centro superior: Cronômetro (00:00.0)
        self._draw_text(
            surface,
            format_time(session.elapsed_time, centiseconds=False),
            WIDTH // 2,
            2,
            size=12,
            center_x=True,
        )

        # Topo direito (sobre o teto sólido, antes dos ventiladores): Inimigos derrotados + indicador de som
        mute_tag = "M:OFF" if session.sound.muted else "M:ON"
        right_text = f"K:{session.enemies_defeated}/{session.total_enemies} {mute_tag}"
        self._draw_text(surface, right_text, 570, 2, size=11, right_align=True)

    def _draw_menu(self, surface, session, assets) -> None:
        self._draw_dim_overlay(surface, alpha=165)
        self._draw_panel(surface, 100, 82, 440, 312)

        # Sprite frontal do herói e do baú como destaque 1-bit
        hero_img = assets.get_hero("hero", facing=1)
        trunk_img = assets.get_trunk(opened=False)
        import pygame

        hero_big = pygame.transform.scale(hero_img, (32, 32))
        trunk_big = pygame.transform.scale(trunk_img, (32, 32))
        surface.blit(hero_big, (WIDTH // 2 - 52, 104))
        surface.blit(trunk_big, (WIDTH // 2 + 20, 104))

        self._draw_text(surface, "1-BIT PLATFORMER", WIDTH // 2, 148, size=24, center_x=True)
        self._draw_text(
            surface,
            "Alcance o bau no topo esquerdo da fase!",
            WIDTH // 2,
            180,
            size=12,
            color=COLOR_DIM,
            center_x=True,
        )

        # Controles resumidos
        controls = [
            "MOVER: SETAS ou A/D   |   PULAR: ESPACO / W / Z / K",
            "ESCADAS: CIMA / BAIXO  |  DESCER PLATAFORMA: BAIXO + PULO",
            "INTERAGIR: E / ENTER   |  PAUSAR: ESC / P   |  REINICIAR: R",
            "MUDO: M                |  DEBUG HITBOXES: F1",
        ]
        cy = 214
        for line in controls:
            self._draw_text(surface, line, WIDTH // 2, cy, size=11, color=COLOR_FG, center_x=True, bold=False)
            cy += 20

        if session.best_time is not None:
            self._draw_text(
                surface,
                f"MELHOR TEMPO: {format_time(session.best_time, centiseconds=True)}",
                WIDTH // 2,
                302,
                size=11,
                color=COLOR_DIM,
                center_x=True,
            )

        # Prompt piscante clássico 1-bit
        if int(session.ui_time * 2.2) % 2 == 0:
            self._draw_text(
                surface,
                "> PRESSIONE ENTER OU ESPACO <",
                WIDTH // 2,
                336,
                size=15,
                color=COLOR_FG,
                center_x=True,
            )

    def _draw_paused(self, surface) -> None:
        self._draw_dim_overlay(surface, alpha=175)
        self._draw_panel(surface, 170, 150, 300, 176)

        self._draw_text(surface, "PAUSADO", WIDTH // 2, 174, size=22, center_x=True)
        self._draw_text(surface, "[ESC / P / ENTER] CONTINUAR", WIDTH // 2, 222, size=12, center_x=True)
        self._draw_text(surface, "[R] REINICIAR FASE", WIDTH // 2, 248, size=12, center_x=True)
        self._draw_text(surface, "[M] ALTERNAR AUDIO", WIDTH // 2, 274, size=12, color=COLOR_DIM, center_x=True)
        self._draw_text(surface, "[Q] VOLTAR AO MENU", WIDTH // 2, 296, size=12, color=COLOR_DIM, center_x=True)

    def _draw_game_over(self, surface, session) -> None:
        self._draw_dim_overlay(surface, alpha=190)
        self._draw_panel(surface, 150, 146, 340, 188)

        self._draw_text(surface, "GAME OVER", WIDTH // 2, 170, size=24, center_x=True)
        self._draw_text(
            surface,
            f"Tempo: {format_time(session.elapsed_time, centiseconds=True)}   Inimigos: {session.enemies_defeated}/{session.total_enemies}",
            WIDTH // 2,
            214,
            size=12,
            color=COLOR_DIM,
            center_x=True,
        )
        self._draw_text(surface, "[ENTER / R] TENTAR NOVAMENTE", WIDTH // 2, 258, size=13, center_x=True)
        self._draw_text(surface, "[ESC] MENU PRINCIPAL", WIDTH // 2, 286, size=12, color=COLOR_DIM, center_x=True)

    def _draw_victory(self, surface, session) -> None:
        self._draw_dim_overlay(surface, alpha=180)
        self._draw_panel(surface, 110, 118, 420, 240)

        self._draw_text(surface, "TESOURO ENCONTRADO!", WIDTH // 2, 138, size=20, center_x=True)
        subtitle = "VOCE VENCEU! * NOVO RECORDE *" if session.is_new_record else "VOCE VENCEU!"
        self._draw_text(surface, subtitle, WIDTH // 2, 166, size=14, center_x=True)

        stats = [
            f"Tempo Total: {format_time(session.elapsed_time, centiseconds=True)}",
            f"Melhor Tempo: {format_time(session.best_time or session.elapsed_time, centiseconds=True)}",
            f"Inimigos Derrotados: {session.enemies_defeated} / {session.total_enemies}",
            f"Coracoes Restantes: {session.player.hp} / {session.player.max_hp}",
        ]
        sy = 198
        for line in stats:
            self._draw_text(surface, line, WIDTH // 2, sy, size=12, color=COLOR_DIM, center_x=True)
            sy += 20

        self._draw_text(surface, "[ENTER / R] JOGAR NOVAMENTE", WIDTH // 2, 298, size=13, center_x=True)
        self._draw_text(surface, "[ESC] MENU PRINCIPAL", WIDTH // 2, 324, size=12, color=COLOR_DIM, center_x=True)

    def _draw_debug(self, surface, session, ox: int, oy: int) -> None:
        import pygame

        # Sólidos (Azul)
        for r in session.level.solid_rects:
            pygame.draw.rect(surface, DEBUG_COLOR_SOLID, pygame.Rect(*r.to_int_tuple(ox, oy)), 1)

        # One-Way e Esteira (Amarelo)
        for r in session.level.one_way_rects:
            pygame.draw.rect(surface, DEBUG_COLOR_ONE_WAY, pygame.Rect(*r.to_int_tuple(ox, oy)), 1)

        # Escadas (Ciano)
        for r in session.level.ladder_rects:
            pygame.draw.rect(surface, DEBUG_COLOR_LADDER, pygame.Rect(*r.to_int_tuple(ox, oy)), 1)

        # Espinhos (Magenta)
        for r in session.level.hazard_rects:
            pygame.draw.rect(surface, DEBUG_COLOR_HAZARD, pygame.Rect(*r.to_int_tuple(ox, oy)), 1)

        # Baú (Magenta claro)
        pygame.draw.rect(surface, DEBUG_COLOR_CHEST, pygame.Rect(*session.chest.hitbox.to_int_tuple(ox, oy)), 1)
        pygame.draw.rect(surface, DEBUG_COLOR_CHEST, pygame.Rect(*session.chest.interact_zone.to_int_tuple(ox, oy)), 1)

        # Inimigos (Vermelho)
        for enemy in session.enemies:
            if enemy.alive:
                pygame.draw.rect(surface, DEBUG_COLOR_ENEMY, pygame.Rect(*enemy.hitbox.to_int_tuple(ox, oy)), 1)

        # Herói (Verde)
        p = session.player
        pygame.draw.rect(surface, DEBUG_COLOR_HERO, pygame.Rect(*p.hitbox.to_int_tuple(ox, oy)), 1)

        # Telemetria compacta logo abaixo do HUD
        pygame.draw.rect(surface, (0, 0, 0), pygame.Rect(4, 18, WIDTH - 8, 16))
        info = (
            f"FPS:{session.fps_estimate:4.1f} "
            f"POS:({p.hitbox.x:5.1f},{p.hitbox.y:5.1f}) "
            f"VEL:({p.vx:6.1f},{p.vy:6.1f}) "
            f"ST:{p.state:<7s} "
            f"GND:{int(p.on_ground)} "
            f"COY:{p.coyote_timer:.2f} "
            f"BUF:{p.jump_buffer_timer:.2f}"
        )
        self._draw_text(surface, info, 8, 20, size=10, color=DEBUG_COLOR_HERO, bold=False)

