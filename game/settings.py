"""Constantes de configuração, física, tiles e estados do jogo."""

from __future__ import annotations

# =============================================================================
# Tela e Grade
# =============================================================================
TITLE = "1-Bit Platformer"
WIDTH = 640
HEIGHT = 480
TILE_SIZE = 16
GRID_COLS = WIDTH // TILE_SIZE   # 40
GRID_ROWS = HEIGHT // TILE_SIZE  # 30
TARGET_FPS = 60
MAX_DT = 0.05  # Limite de 50 ms para evitar tunneling

MAP_FILE = "telaprincipal.csv"

# =============================================================================
# Cores 1-Bit e Debug
# =============================================================================
COLOR_BG = (0, 0, 0)
COLOR_FG = (255, 255, 255)
COLOR_DIM = (160, 160, 160)
COLOR_DARK_OVERLAY = (0, 0, 0, 185)

DEBUG_COLOR_HERO = (80, 255, 80)
DEBUG_COLOR_ENEMY = (255, 70, 70)
DEBUG_COLOR_SOLID = (70, 140, 255)
DEBUG_COLOR_ONE_WAY = (255, 230, 70)
DEBUG_COLOR_LADDER = (70, 240, 255)
DEBUG_COLOR_HAZARD = (255, 70, 220)
DEBUG_COLOR_CHEST = (255, 160, 255)

# =============================================================================
# Estados Globais do Jogo
# =============================================================================
STATE_MENU = "MENU"
STATE_PLAYING = "PLAYING"
STATE_PAUSED = "PAUSED"
STATE_GAME_OVER = "GAME_OVER"
STATE_VICTORY = "VICTORY"

# =============================================================================
# Classificação Completa dos 79 Tile IDs de telaprincipal.csv (0-indexed)
# =============================================================================
SOLID_TILES = frozenset({
    69, 103, 118, 131, 138, 216, 227, 228, 229,
    247, 249, 267, 268, 269, 275, 276, 277, 291, 295,
    297, 327, 328, 347, 348, 351, 352, 353, 371, 372,
    373, 378, 391, 392, 393,
})

ONE_WAY_TILES = frozenset({
    44, 45, 46,        # Gôndolas
    63,                # Plataforma suspensa sobre espinhos
    64, 65, 66,        # Plataforma do baú
    180, 181,          # Lateral esquerda
    250, 251, 252,     # Vigas listradas
})

CONVEYOR_TILES = frozenset({
    124, 126,          # Esteira / plataforma estreita em (15..16, 15)
})

# Todas as plataformas atravessáveis por baixo
ALL_ONE_WAY_TILES = ONE_WAY_TILES | CONVEYOR_TILES

LADDER_TOP_TILES = frozenset({61})
LADDER_BODY_TILES = frozenset({81})
LADDER_TILES = LADDER_TOP_TILES | LADDER_BODY_TILES

LAVA_TILES = frozenset({83})       # Lava letal (sem colisão sólida; atravessa e morre)
HAZARD_TILES = frozenset({83, 183})  # Lava (83) e Espinhos letais (183)

# Spawns obrigatórios (removidos do grid visual no carregamento)
SPAWN_HERO_TILE = 300
SPAWN_ENEMY1_TILE = 323
SPAWN_ENEMY2_TILE = 360
SPAWN_CHEST_TILE = 389

SPAWN_TILES = frozenset({
    SPAWN_HERO_TILE,
    SPAWN_ENEMY1_TILE,
    SPAWN_ENEMY2_TILE,
    SPAWN_CHEST_TILE,
})

# Entidades ambientais (removidas do grid visual e instanciadas como decorações animadas)
AMBIENT_SPIDER_TILE = 345
AMBIENT_BIRD_TILE = 383
AMBIENT_CRAB_TILE = 385

AMBIENT_TILES = frozenset({
    AMBIENT_SPIDER_TILE,
    AMBIENT_BIRD_TILE,
    AMBIENT_CRAB_TILE,
})

DECORATION_TILES = frozenset({
    3, 5, 17, 19, 23, 24, 25, 26, 36, 37,
    38, 39, 43, 136, 185, 186, 205, 206, 325, 349,
})

# =============================================================================
# Física do Herói (em pixels e segundos)
# =============================================================================
HERO_HITBOX_W = 10.0
HERO_HITBOX_H = 14.0
HERO_SPRITE_OFFSET_X = 3.0  # (16 - 10) / 2
HERO_SPRITE_OFFSET_Y = 2.0  # 16 - 14 (alinhado na base)

MAX_RUN_SPEED = 140.0
GROUND_ACCEL = 1100.0
GROUND_DECEL = 1400.0
TURN_ACCEL = 1800.0
AIR_ACCEL = 800.0
AIR_DECEL = 350.0

JUMP_VELOCITY = -390.0
GRAVITY_UP = 900.0
GRAVITY_DOWN = 1250.0
APEX_THRESHOLD = 45.0
APEX_GRAVITY_MULT = 0.65
JUMP_CUT_MULT = 0.45
MAX_FALL_SPEED = 420.0

CLIMB_SPEED = 80.0
CLIMB_HORIZONTAL_SPEED = 55.0
COYOTE_TIME = 0.10
JUMP_BUFFER_TIME = 0.12
CORNER_CORRECTION = 4.0
DROP_THROUGH_TIME = 0.15
DROP_THROUGH_VY = 40.0
CONVEYOR_SPEED = 45.0  # Empurra o personagem para frente (+X) sobre a esteira (124/126)

STOMP_BOUNCE_LOW = -260.0
STOMP_BOUNCE_HIGH = -370.0

# Vida, dano e invulnerabilidade
HERO_MAX_HP = 3
HURT_KNOCKBACK_X = 130.0
HURT_KNOCKBACK_Y = -180.0
HURT_LOCK_TIME = 0.20
INVULN_TIME = 1.20
HAZARD_INVULN_TIME = 1.00
INVULN_BLINK_INTERVAL = 0.08
LAND_ANIM_TIME = 0.09
LAND_VY_THRESHOLD = 180.0
LONG_IDLE_TIME = 3.0

# Redução de hitbox para justiça em espinhos
HAZARD_INSET_X = 3.0
HAZARD_INSET_TOP = 4.0

# =============================================================================
# Física e IA dos Inimigos
# =============================================================================
ENEMY_GRAVITY = 1000.0
ENEMY_MAX_FALL_SPEED = 360.0
ENEMY_HITBOX_W = 12.0
ENEMY_HITBOX_H = 12.0
ENEMY_SPRITE_OFFSET_X = 2.0
ENEMY_SPRITE_OFFSET_Y = 4.0

# Enemy 1 — Patrulheiro Saltitante
ENEMY1_SPEED = 48.0
ENEMY1_JUMP_VX = 35.0
ENEMY1_JUMP_VY = -220.0
ENEMY1_STOP_TIME = 0.40
ENEMY1_WINDUP_TIME = 0.25
ENEMY1_LAND_TIME = 0.10
ENEMY1_JUMP_MIN_INTERVAL = 2.2
ENEMY1_JUMP_MAX_INTERVAL = 3.2
ENEMY1_HERO_DETECT_DIST = 72.0

# Enemy 2 — Besouro Blindado
ENEMY2_SPEED = 36.0
ENEMY2_WALK_TIME = 2.5
ENEMY2_STOP_TIME = 0.8
ENEMY2_PROTECTED_TIME = 1.5
ENEMY2_DOWN_TIME = 2.5
ENEMY2_DOWN_BLINK_TIME = 0.6
ENEMY2_DEAD_BOUNCE_VY = -140.0
ENEMY2_SHELL_DETECT_DIST = 44.0

# =============================================================================
# Baú e Vitória
# =============================================================================
CHEST_INTERACT_W = 24.0
CHEST_INTERACT_H = 20.0
VICTORY_OVERLAY_DELAY = 1.0

# =============================================================================
# Juice (Hitstop e Screen Shake)
# =============================================================================
HITSTOP_STOMP = 0.045
HITSTOP_HURT = 0.055
SHAKE_HURT_AMP = 3.0
SHAKE_HURT_TIME = 0.16
SHAKE_STOMP_AMP = 2.0
SHAKE_STOMP_TIME = 0.12
SHAKE_CHEST_AMP = 2.5
SHAKE_CHEST_TIME = 0.18

