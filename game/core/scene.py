"""Classe base per tutte le scene del gioco."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pygame

if TYPE_CHECKING:
    from game.core.engine import GameEngine


class BaseScene:
    """Interfaccia comune per Title, World, Minigiochi, Boss ed Ending."""

    def __init__(self, engine: GameEngine) -> None:
        self.engine = engine

    def on_enter(self, payload: dict[str, Any] | None = None) -> None:
        """Chiamato quando la scena diventa attiva."""

    def on_exit(self) -> None:
        """Chiamato prima di lasciare la scena."""

    def handle_event(self, event: pygame.event.Event) -> None:
        """Gestisce input tastiera/mouse."""

    def update(self, dt: float) -> None:
        """Aggiorna logica di gioco (dt in secondi)."""

    def render(self, surface: pygame.Surface) -> None:
        """Disegna la scena sul backbuffer 1280x720."""
