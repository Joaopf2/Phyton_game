"""Retângulo em ponto flutuante (FRect) para física e colisões AABB precisas."""

from __future__ import annotations


class FRect:
    """Retângulo AABB com coordenadas float (independente de pygame.Rect)."""

    __slots__ = ("x", "y", "w", "h")

    def __init__(self, x: float, y: float, w: float, h: float) -> None:
        self.x = float(x)
        self.y = float(y)
        self.w = float(w)
        self.h = float(h)

    @property
    def left(self) -> float:
        return self.x

    @left.setter
    def left(self, value: float) -> None:
        self.x = float(value)

    @property
    def right(self) -> float:
        return self.x + self.w

    @right.setter
    def right(self, value: float) -> None:
        self.x = float(value) - self.w

    @property
    def top(self) -> float:
        return self.y

    @top.setter
    def top(self, value: float) -> None:
        self.y = float(value)

    @property
    def bottom(self) -> float:
        return self.y + self.h

    @bottom.setter
    def bottom(self, value: float) -> None:
        self.y = float(value) - self.h

    @property
    def centerx(self) -> float:
        return self.x + self.w * 0.5

    @centerx.setter
    def centerx(self, value: float) -> None:
        self.x = float(value) - self.w * 0.5

    @property
    def centery(self) -> float:
        return self.y + self.h * 0.5

    @centery.setter
    def centery(self, value: float) -> None:
        self.y = float(value) - self.h * 0.5

    def copy(self) -> FRect:
        return FRect(self.x, self.y, self.w, self.h)

    def colliderect(self, other: FRect) -> bool:
        return (
            self.x < other.x + other.w
            and self.x + self.w > other.x
            and self.y < other.y + other.h
            and self.y + self.h > other.y
        )

    def contains_point(self, px: float, py: float) -> bool:
        return (
            self.x <= px < self.x + self.w
            and self.y <= py < self.y + self.h
        )

    def to_int_tuple(self, ox: int = 0, oy: int = 0) -> tuple[int, int, int, int]:
        return (int(round(self.x)) + ox, int(round(self.y)) + oy, int(round(self.w)), int(round(self.h)))

    def __repr__(self) -> str:
        return f"FRect({self.x:.2f}, {self.y:.2f}, {self.w:.2f}, {self.h:.2f})"

