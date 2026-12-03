"""Carregamento do mapa CSV, extração de spawns e consultas de colisão."""

from __future__ import annotations

import csv
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from game.physics import FRect
from game.settings import (
    ALL_ONE_WAY_TILES,
    AMBIENT_BIRD_TILE,
    AMBIENT_CRAB_TILE,
    AMBIENT_SPIDER_TILE,
    AMBIENT_TILES,
    CONVEYOR_SPEED,
    CONVEYOR_TILES,
    GRID_COLS,
    GRID_ROWS,
    HAZARD_INSET_TOP,
    HAZARD_INSET_X,
    HAZARD_TILES,
    HEIGHT,
    LADDER_TILES,
    LADDER_TOP_TILES,
    LAVA_TILES,
    MAP_FILE,
    SOLID_TILES,
    SPAWN_CHEST_TILE,
    SPAWN_ENEMY1_TILE,
    SPAWN_ENEMY2_TILE,
    SPAWN_HERO_TILE,
    SPAWN_TILES,
    TILE_SIZE,
    WIDTH,
)


@dataclass
class AnimatedTile:
    """Tile de cenário com múltiplos frames transparentes (plantas, grama, ventiladores, superfície)."""

    tx: int
    ty: int
    kind: str
    frames: Tuple[Tuple[str, int], ...]
    fps: float
    phase: float = 0.0

    def current_frame(self, anim_time: float) -> Tuple[str, int]:
        idx = int(anim_time * self.fps + self.phase) % len(self.frames)
        return self.frames[idx]


WAVE_ANIM_FRAMES: Tuple[Tuple[str, int], ...] = (
    ("wave_0", 0),
    ("wave_1", 2),
    ("wave_0", 4),
    ("wave_1", 6),
    ("wave_0", 8),
    ("wave_1", 10),
    ("wave_0", 12),
    ("wave_1", 14),
)

CONVEYOR_L_FRAMES: Tuple[Tuple[str, int], ...] = (
    ("conveyor_l_0", 0),
    ("conveyor_l_1", 0),
    ("conveyor_l_2", 0),
    ("conveyor_l_3", 0),
)

CONVEYOR_R_FRAMES: Tuple[Tuple[str, int], ...] = (
    ("conveyor_r_0", 0),
    ("conveyor_r_1", 0),
    ("conveyor_r_2", 0),
    ("conveyor_r_3", 0),
)

FAN_TILE_MAP: Dict[int, Tuple[Tuple[Tuple[str, int], ...], int, int]] = {
    327: ((("fan_tl_0", 0), ("fan_tl_1", 0)), 0, 0),
    328: ((("fan_tr_0", 0), ("fan_tr_1", 0)), -1, 0),
    347: ((("fan_bl_0", 0), ("fan_bl_1", 0)), 0, -1),
    348: ((("fan_br_0", 0), ("fan_br_1", 0)), -1, -1),
}


@dataclass
class LevelSpawns:
    hero: Tuple[int, int] = (2, 24)
    enemy1: List[Tuple[int, int]] = field(default_factory=list)
    enemy2: List[Tuple[int, int]] = field(default_factory=list)
    chest: Tuple[int, int] = (8, 9)
    ambient_spiders: List[Tuple[int, int]] = field(default_factory=list)
    ambient_birds: List[Tuple[int, int]] = field(default_factory=list)
    ambient_crabs: List[Tuple[int, int]] = field(default_factory=list)


class Level:
    """Representa a fase carregada do CSV e fornece consultas rápidas de colisão."""

    def __init__(self, csv_path: Optional[str] = None) -> None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.csv_path = csv_path or os.path.join(base_dir, MAP_FILE)

        self.grid: List[List[int]] = []
        self.rows: int = GRID_ROWS
        self.cols: int = GRID_COLS
        self.spawns = LevelSpawns()

        self.solid_rects: List[FRect] = []
        self.one_way_rects: List[FRect] = []
        self.conveyor_rects: List[FRect] = []
        self.ladder_rects: List[FRect] = []
        self.ladder_top_rects: List[FRect] = []
        self.hazard_rects: List[FRect] = []

        self._solid_coords: set[Tuple[int, int]] = set()
        self._one_way_coords: set[Tuple[int, int]] = set()
        self._ladder_coords: set[Tuple[int, int]] = set()
        self._hazard_coords: set[Tuple[int, int]] = set()
        self._conveyor_coords: set[Tuple[int, int]] = set()

        self.animated_tiles: List[AnimatedTile] = []
        self._animated_coords: set[Tuple[int, int]] = set()
        self.anim_time: float = 0.0

        self._cached_surface = None
        self.load()

    def load(self) -> None:
        """Lê o CSV, extrai spawns/ambientais e classifica todos os tiles."""
        self.grid = []
        self.spawns = LevelSpawns()
        self.solid_rects.clear()
        self.one_way_rects.clear()
        self.conveyor_rects.clear()
        self.ladder_rects.clear()
        self.ladder_top_rects.clear()
        self.hazard_rects.clear()
        self._solid_coords.clear()
        self._one_way_coords.clear()
        self._ladder_coords.clear()
        self._hazard_coords.clear()
        self._conveyor_coords.clear()
        self.animated_tiles.clear()
        self._animated_coords.clear()
        self.anim_time = 0.0
        self._cached_surface = None

        with open(self.csv_path, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            for row in reader:
                if not row:
                    continue
                self.grid.append([int(cell) if cell.strip() != "" else -1 for cell in row])

        self.rows = len(self.grid)
        self.cols = len(self.grid[0]) if self.rows > 0 else 0

        for ty, row in enumerate(self.grid):
            for tx, tile_id in enumerate(row):
                if tile_id == -1:
                    continue

                # 1. Spawns obrigatórios (extrai e limpa do grid visual)
                if tile_id in SPAWN_TILES:
                    if tile_id == SPAWN_HERO_TILE:
                        self.spawns.hero = (tx, ty)
                    elif tile_id == SPAWN_ENEMY1_TILE:
                        self.spawns.enemy1.append((tx, ty))
                    elif tile_id == SPAWN_ENEMY2_TILE:
                        self.spawns.enemy2.append((tx, ty))
                    elif tile_id == SPAWN_CHEST_TILE:
                        self.spawns.chest = (tx, ty)
                    self.grid[ty][tx] = -1
                    continue

                # 2. Entidades ambientais (extrai e limpa do grid visual)
                if tile_id in AMBIENT_TILES:
                    if tile_id == AMBIENT_SPIDER_TILE:
                        self.spawns.ambient_spiders.append((tx, ty))
                    elif tile_id == AMBIENT_BIRD_TILE:
                        self.spawns.ambient_birds.append((tx, ty))
                    elif tile_id == AMBIENT_CRAB_TILE:
                        self.spawns.ambient_crabs.append((tx, ty))
                    self.grid[ty][tx] = -1
                    continue

                px = tx * TILE_SIZE
                py = ty * TILE_SIZE
                tile_rect = FRect(px, py, TILE_SIZE, TILE_SIZE)

                # 3. Classificação de colisões
                if tile_id in SOLID_TILES:
                    self.solid_rects.append(tile_rect)
                    self._solid_coords.add((tx, ty))
                elif tile_id in ALL_ONE_WAY_TILES:
                    self.one_way_rects.append(tile_rect)
                    self._one_way_coords.add((tx, ty))
                    if tile_id in CONVEYOR_TILES:
                        self.conveyor_rects.append(tile_rect)
                        self._conveyor_coords.add((tx, ty))
                elif tile_id in LADDER_TILES:
                    self.ladder_rects.append(tile_rect)
                    self._ladder_coords.add((tx, ty))
                    if tile_id in LADDER_TOP_TILES:
                        self.ladder_top_rects.append(tile_rect)
                elif tile_id in HAZARD_TILES:
                    if tile_id in LAVA_TILES:
                        # Lava sem colisão sólida: hitbox cobre toda a largura a partir da superfície
                        hazard_rect = FRect(px, py + 3.0, TILE_SIZE, TILE_SIZE - 3.0)
                    else:
                        # Espinhos: hitbox reduzida nas bordas para justiça (3 px laterais, 4 px topo)
                        hazard_rect = FRect(
                            px + HAZARD_INSET_X,
                            py + HAZARD_INSET_TOP,
                            TILE_SIZE - 2 * HAZARD_INSET_X,
                            TILE_SIZE - HAZARD_INSET_TOP,
                        )
                    self.hazard_rects.append(hazard_rect)
                    self._hazard_coords.add((tx, ty))

                # 4. Registro de tiles animados (vegetação, ventiladores 2×2 e superfície ondulada)
                self._register_animated_tile(tx, ty, tile_id)

    def _register_animated_tile(self, tx: int, ty: int, tile_id: int) -> None:
        if tile_id == 36:
            self.animated_tiles.append(
                AnimatedTile(tx, ty, "plant", (("plant_0", 0), ("plant_1", 0)), fps=2.2, phase=tx * 0.35)
            )
            self._animated_coords.add((tx, ty))
        elif tile_id == 37:
            self.animated_tiles.append(
                AnimatedTile(tx, ty, "plant", (("plant_1", 0), ("plant_0", 0)), fps=2.2, phase=tx * 0.35)
            )
            self._animated_coords.add((tx, ty))
        elif tile_id == 38:
            self.animated_tiles.append(
                AnimatedTile(tx, ty, "grass", (("grass_0", 0), ("grass_1", 0)), fps=2.4, phase=tx * 0.45)
            )
            self._animated_coords.add((tx, ty))
        elif tile_id in FAN_TILE_MAP:
            frames, dx, dy = FAN_TILE_MAP[tile_id]
            anchor_x = tx + dx
            anchor_y = ty + dy
            # Os 4 quadrantes de cada ventilador 2×2 giram juntos; ventiladores vizinhos ficam defasados
            group_phase = float(((anchor_x // 2) + (anchor_y // 2)) % 2)
            self.animated_tiles.append(
                AnimatedTile(tx, ty, "fan", frames, fps=10.0, phase=group_phase)
            )
            self._animated_coords.add((tx, ty))
        elif tile_id == 83:
            self.animated_tiles.append(
                AnimatedTile(tx, ty, "wave", WAVE_ANIM_FRAMES, fps=10.0, phase=0.0)
            )
            self._animated_coords.add((tx, ty))
        elif tile_id == 124:
            self.animated_tiles.append(
                AnimatedTile(tx, ty, "conveyor", CONVEYOR_L_FRAMES, fps=12.0, phase=0.0)
            )
            self._animated_coords.add((tx, ty))
        elif tile_id == 126:
            self.animated_tiles.append(
                AnimatedTile(tx, ty, "conveyor", CONVEYOR_R_FRAMES, fps=12.0, phase=0.0)
            )
            self._animated_coords.add((tx, ty))
        elif tile_id == 17:
            self.animated_tiles.append(
                AnimatedTile(tx, ty, "pipe_plant", (("pipe_plant_0", 0), ("pipe_plant_1", 0)), fps=3.2, phase=tx * 0.5)
            )
            self._animated_coords.add((tx, ty))

    def update(self, dt: float) -> None:
        """Avança o relógio das animações de cenário."""
        self.anim_time += dt

    def tile_at(self, tx: int, ty: int) -> int:
        if 0 <= ty < self.rows and 0 <= tx < self.cols:
            return self.grid[ty][tx]
        return -1

    def is_solid_tile(self, tx: int, ty: int) -> bool:
        return (tx, ty) in self._solid_coords

    def is_one_way_tile(self, tx: int, ty: int) -> bool:
        return (tx, ty) in self._one_way_coords

    def is_ladder_tile(self, tx: int, ty: int) -> bool:
        return (tx, ty) in self._ladder_coords

    def is_hazard_tile(self, tx: int, ty: int) -> bool:
        return (tx, ty) in self._hazard_coords

    def _tile_bounds_for_rect(self, rect: FRect, pad: int = 0) -> Tuple[int, int, int, int]:
        tx0 = max(0, int(rect.left // TILE_SIZE) - pad)
        tx1 = min(self.cols - 1, int((rect.right - 0.001) // TILE_SIZE) + pad)
        ty0 = max(0, int(rect.top // TILE_SIZE) - pad)
        ty1 = min(self.rows - 1, int((rect.bottom - 0.001) // TILE_SIZE) + pad)
        return tx0, tx1, ty0, ty1

    def get_solid_collisions(self, rect: FRect) -> List[FRect]:
        hits: List[FRect] = []
        tx0, tx1, ty0, ty1 = self._tile_bounds_for_rect(rect)
        for ty in range(ty0, ty1 + 1):
            for tx in range(tx0, tx1 + 1):
                if (tx, ty) in self._solid_coords:
                    tile_rect = FRect(tx * TILE_SIZE, ty * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                    if rect.colliderect(tile_rect):
                        hits.append(tile_rect)
        return hits

    def get_one_way_collisions(self, rect: FRect) -> List[FRect]:
        hits: List[FRect] = []
        tx0, tx1, ty0, ty1 = self._tile_bounds_for_rect(rect)
        for ty in range(ty0, ty1 + 1):
            for tx in range(tx0, tx1 + 1):
                if (tx, ty) in self._one_way_coords:
                    tile_rect = FRect(tx * TILE_SIZE, ty * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                    if rect.colliderect(tile_rect):
                        hits.append(tile_rect)
        return hits

    def get_ladder_collisions(self, rect: FRect) -> List[FRect]:
        hits: List[FRect] = []
        tx0, tx1, ty0, ty1 = self._tile_bounds_for_rect(rect)
        for ty in range(ty0, ty1 + 1):
            for tx in range(tx0, tx1 + 1):
                if (tx, ty) in self._ladder_coords:
                    tile_rect = FRect(tx * TILE_SIZE, ty * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                    if rect.colliderect(tile_rect):
                        hits.append(tile_rect)
        return hits

    def get_ladder_below(self, rect: FRect) -> Optional[FRect]:
        """Verifica se há um tile de escada imediatamente abaixo dos pés do retângulo."""
        probe = FRect(rect.left + 2.0, rect.bottom, max(2.0, rect.w - 4.0), 4.0)
        ladders = self.get_ladder_collisions(probe)
        if ladders:
            return min(ladders, key=lambda r: abs(r.centerx - rect.centerx))
        # Também suporta estar numa plataforma one-way 1 tile acima da escada (ex: topo do baú em y=10 acima de (14, 11))
        probe_deep = FRect(rect.left + 2.0, rect.bottom + TILE_SIZE * 0.5, max(2.0, rect.w - 4.0), TILE_SIZE * 0.6)
        ladders_deep = self.get_ladder_collisions(probe_deep)
        if ladders_deep:
            # Só permite descer se estiver sobre uma plataforma one-way (não sólido!)
            tile_below_y = int(rect.bottom // TILE_SIZE)
            tile_cx = int(rect.centerx // TILE_SIZE)
            if (tile_cx, tile_below_y) in self._one_way_coords:
                return min(ladders_deep, key=lambda r: abs(r.centerx - rect.centerx))
        return None

    def check_hazard_collision(self, rect: FRect) -> bool:
        for hazard in self.hazard_rects:
            if rect.colliderect(hazard):
                return True
        return False

    def has_support_at_point(self, px: float, py: float) -> bool:
        """Retorna True se o ponto (px, py) cair sobre um tile sólido ou one-way (usado por ledge detection)."""
        tx = int(px // TILE_SIZE)
        ty = int(py // TILE_SIZE)
        return (tx, ty) in self._solid_coords or (tx, ty) in self._one_way_coords

    def is_solid_at_point(self, px: float, py: float) -> bool:
        tx = int(px // TILE_SIZE)
        ty = int(py // TILE_SIZE)
        if tx < 0 or tx >= self.cols:
            return True
        return (tx, ty) in self._solid_coords

    def is_hazard_at_point(self, px: float, py: float) -> bool:
        tx = int(px // TILE_SIZE)
        ty = int(py // TILE_SIZE)
        return (tx, ty) in self._hazard_coords

    def get_conveyor_push(self, rect: FRect) -> float:
        """Retorna velocidade horizontal da esteira se os pés estiverem sobre tiles 124/126."""
        if CONVEYOR_SPEED == 0.0:
            return 0.0
        ty = int((rect.bottom + 1.0) // TILE_SIZE)
        tx0 = max(0, int(rect.left // TILE_SIZE))
        tx1 = min(self.cols - 1, int((rect.right - 0.001) // TILE_SIZE))
        for tx in range(tx0, tx1 + 1):
            if (tx, ty) in self._conveyor_coords:
                return CONVEYOR_SPEED
        return 0.0

    def is_standing_only_on_one_way(self, rect: FRect) -> bool:
        """Retorna True se o apoio sob os pés for exclusivamente one-way (permite drop-through)."""
        feet_y = int((rect.bottom + 1.0) // TILE_SIZE)
        tx0 = max(0, int(rect.left // TILE_SIZE))
        tx1 = min(self.cols - 1, int((rect.right - 0.001) // TILE_SIZE))
        has_one_way = False
        for tx in range(tx0, tx1 + 1):
            if (tx, feet_y) in self._solid_coords:
                return False
            if (tx, feet_y) in self._one_way_coords:
                has_one_way = True
        return has_one_way

    def _build_surface(self, assets) -> object:
        """Pré-renderiza os tiles estáticos da fase em uma única pygame.Surface 640×480."""
        import pygame

        surf = pygame.Surface((WIDTH, HEIGHT))
        surf.fill((0, 0, 0))
        for ty, row in enumerate(self.grid):
            for tx, tile_id in enumerate(row):
                if tile_id != -1 and (tx, ty) not in self._animated_coords:
                    tile_img = assets.get_tile(tile_id)
                    surf.blit(tile_img, (tx * TILE_SIZE, ty * TILE_SIZE))
        self._cached_surface = surf
        return surf

    def draw(self, surface, assets, offset_x: int = 0, offset_y: int = 0) -> None:
        if self._cached_surface is None:
            self._build_surface(assets)
        surface.blit(self._cached_surface, (offset_x, offset_y))

        for anim in self.animated_tiles:
            sprite_name, shift_x = anim.current_frame(self.anim_time)
            img = assets.get_anim_tile(sprite_name, shift_x=shift_x)
            surface.blit(img, (anim.tx * TILE_SIZE + offset_x, anim.ty * TILE_SIZE + offset_y))

