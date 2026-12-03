"""Ponto de entrada Pygame Zero (compatível com `./run_safe.sh` / `pgzrun intro.py`)."""

from __future__ import annotations

import pgzrun

from game.assets import AssetManager
from game.player import InputState
from game.session import GameSession
from game.settings import HEIGHT, STATE_MENU, STATE_PLAYING, TITLE, WIDTH
from game.sound import SoundManager
from game.ui import UIRenderer

# Configurações obrigatórias do Pygame Zero
TITLE = TITLE
WIDTH = WIDTH
HEIGHT = HEIGHT

# Instâncias globais do jogo
assets = AssetManager()
sound_manager = SoundManager(pgz_sounds=globals().get("sounds"))
session = GameSession(sound=sound_manager, start_state=STATE_MENU)
ui = UIRenderer()

# Flags de borda (edge-trigger) capturadas entre frames por on_key_down / on_key_up
_jump_pressed_edge = False
_jump_released_edge = False
_interact_pressed_edge = False


def _is_jump_key(key) -> bool:
    return key in (keys.SPACE, keys.Z, keys.K, keys.UP, keys.W)


def _is_pure_jump_key(key) -> bool:
    return key in (keys.SPACE, keys.Z, keys.K)


def _is_up_key(key) -> bool:
    return key in (keys.UP, keys.W)


def _read_input_state() -> InputState:
    global _jump_pressed_edge, _jump_released_edge, _interact_pressed_edge

    inp = InputState(
        left=bool(keyboard.left or keyboard.a),
        right=bool(keyboard.right or keyboard.d),
        up=bool(keyboard.up or keyboard.w),
        down=bool(keyboard.down or keyboard.s),
        jump_held=bool(keyboard.space or keyboard.z or keyboard.k or keyboard.up or keyboard.w),
        jump_pressed=_jump_pressed_edge,
        jump_released=_jump_released_edge,
        interact_pressed=_interact_pressed_edge,
    )
    _jump_pressed_edge = False
    _jump_released_edge = False
    _interact_pressed_edge = False
    return inp


def _is_enter_key(key) -> bool:
    kp_enter = getattr(keys, "KP_ENTER", None)
    return key == keys.RETURN or (kp_enter is not None and key == kp_enter)


def on_key_down(key) -> None:
    global _jump_pressed_edge, _interact_pressed_edge

    # Atalhos globais (sempre ativos)
    if key == keys.F1:
        session.handle_action_key("debug")
        return
    if key == keys.M:
        session.handle_action_key("mute")
        return

    # Navegação de telas quando não estiver jogando
    if session.state != STATE_PLAYING:
        if _is_enter_key(key) or key == keys.SPACE:
            session.handle_action_key("confirm")
        elif key == keys.R:
            session.handle_action_key("restart")
        elif key == keys.P:
            session.handle_action_key("pause")
        elif key == keys.ESCAPE:
            session.handle_action_key("back")
        elif key == keys.Q:
            session.handle_action_key("menu")
        return

    # Estado PLAYING
    if key in (keys.ESCAPE, keys.P):
        session.handle_action_key("pause")
        return
    if key == keys.R:
        session.handle_action_key("restart")
        return

    if key == keys.E or _is_enter_key(key):
        _interact_pressed_edge = True

    if _is_pure_jump_key(key):
        _jump_pressed_edge = True
    elif _is_up_key(key):
        # Evita pular acidentalmente ao apertar Cima/W para agarrar ou subir uma escada
        on_ladder = session.player.climbing or bool(session.level.get_ladder_collisions(session.player.hitbox))
        if not on_ladder:
            _jump_pressed_edge = True


def on_key_up(key) -> None:
    global _jump_released_edge
    if session.state == STATE_PLAYING and _is_jump_key(key):
        # Só corta o pulo se nenhuma outra tecla de pulo continuar pressionada
        still_held = bool(keyboard.space or keyboard.z or keyboard.k or keyboard.up or keyboard.w)
        if not still_held:
            _jump_released_edge = True


def update(dt: float) -> None:
    # Vincula o loader `sounds` do Pygame Zero assim que estiver disponível no módulo
    if sound_manager._pgz_sounds is None and "sounds" in globals():
        sound_manager._pgz_sounds = globals()["sounds"]

    inp = _read_input_state()
    session.update(dt, inp)


def draw() -> None:
    ui.draw(screen.surface, session, assets)


pgzrun.go()
