"""Entry point di Manuel D'Amelia: Salva Sardina a Predappio (2D Mario/Cuphead)."""

from __future__ import annotations

import argparse
import os
import sys

if sys.platform == "win32":
    try:
        import ctypes

        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def main() -> None:
    parser = argparse.ArgumentParser(description="Manuel D'Amelia 2D Mario/Cuphead Edition")
    parser.add_argument("--scene", default="title", help="Scena iniziale (title, intro, world_map, level, ending)")
    parser.add_argument("--world", type=int, default=1, help="Mondo iniziale (1..14)")
    parser.add_argument("--level", type=int, default=1, help="Livello iniziale (1..3)")
    parser.add_argument("--headless-shot", default="", help="Salva uno screenshot headless ed esce")
    args = parser.parse_args()

    if args.headless_shot:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

    from game.core.engine import GameEngine

    engine = GameEngine(headless=bool(args.headless_shot))
    payload = None
    if args.scene == "level":
        payload = {"world_id": args.world, "level_num": args.level}
    elif args.scene == "world_map":
        payload = {"world_id": args.world, "level_num": args.level}

    if args.headless_shot:
        import pygame

        engine.switch_scene(args.scene, payload, instant=True)
        for _ in range(12):
            engine.current_scene.update(1 / 60)
            engine.vfx.update(1 / 60)
        engine.render_frame()
        pygame.image.save(engine.screen, args.headless_shot)
        pygame.quit()
        return

    engine.run(initial_scene=args.scene, initial_payload=payload)


if __name__ == "__main__":
    main()
