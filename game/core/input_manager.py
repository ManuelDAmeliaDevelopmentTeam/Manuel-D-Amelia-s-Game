"""Gestione input unificato per Tastiera, Mouse e Gamepad (100% navigabile anche da controller)."""

from __future__ import annotations

from dataclasses import dataclass

import pygame


@dataclass
class InputSnapshot:
    move_x: float = 0.0
    move_y: float = 0.0
    jump_held: bool = False
    jump_pressed: bool = False
    shoot_held: bool = False
    dash_pressed: bool = False
    super_pressed: bool = False
    confirm_pressed: bool = False
    cancel_pressed: bool = False
    pause_pressed: bool = False
    tab_pressed: bool = False
    save_pressed: bool = False
    nav_up: bool = False
    nav_down: bool = False
    nav_left: bool = False
    nav_right: bool = False
    mouse_aim_active: bool = False
    mouse_pos: tuple[int, int] = (640, 360)
    soundboard_slot: int | None = None


class InputManager:
    """Astrae Tastiera, Mouse e Controller Pygame con navigazione UI debounced per stick/D-pad."""

    def __init__(self) -> None:
        self.joysticks: list[pygame.joystick.Joystick] = []
        self._init_joysticks()
        self.last_mouse_time = -10.0
        self.elapsed = 0.0
        self.snap = InputSnapshot()

        self._pending_jump = False
        self._pending_dash = False
        self._pending_super = False
        self._pending_confirm = False
        self._pending_cancel = False
        self._pending_pause = False
        self._pending_tab = False
        self._pending_save = False
        self._pending_nav_u = False
        self._pending_nav_d = False
        self._pending_nav_l = False
        self._pending_nav_r = False
        self._pending_sb: int | None = None
        self._sb_cycle_idx = 0

        # Stick navigation repeat state
        self._stick_dir_x = 0
        self._stick_dir_y = 0
        self._stick_rep_x = 0.0
        self._stick_rep_y = 0.0

    def _init_joysticks(self) -> None:
        try:
            pygame.joystick.init()
            self.joysticks = []
            for i in range(pygame.joystick.get_count()):
                js = pygame.joystick.Joystick(i)
                self.joysticks.append(js)
        except pygame.error:
            self.joysticks = []

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type in (pygame.JOYDEVICEADDED, pygame.JOYDEVICEREMOVED):
            self._init_joysticks()
            return

        if event.type == pygame.MOUSEMOTION:
            self.last_mouse_time = self.elapsed
        elif event.type == pygame.MOUSEBUTTONDOWN:
            self.last_mouse_time = self.elapsed
            if event.button == 1:
                self._pending_confirm = True
            elif event.button == 3:
                self._pending_dash = True
                self._pending_cancel = True
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_SPACE, pygame.K_w, pygame.K_UP):
                self._pending_jump = True
            if event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_k):
                self._pending_dash = True
            if event.key in (pygame.K_l, pygame.K_q):
                self._pending_super = True
            if event.key in (pygame.K_RETURN, pygame.K_e, pygame.K_SPACE):
                self._pending_confirm = True
            if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                self._pending_cancel = True
            if event.key == pygame.K_ESCAPE:
                self._pending_pause = True
            if event.key == pygame.K_TAB:
                self._pending_tab = True
            if event.key == pygame.K_F5:
                self._pending_save = True
            if event.key in (pygame.K_UP, pygame.K_w):
                self._pending_nav_u = True
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self._pending_nav_d = True
            if event.key in (pygame.K_LEFT, pygame.K_a):
                self._pending_nav_l = True
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                self._pending_nav_r = True

            sb_map = {pygame.K_1: 1, pygame.K_2: 2, pygame.K_3: 3, pygame.K_4: 4}
            if event.key in sb_map:
                self._pending_sb = sb_map[event.key]

        elif event.type == pygame.JOYHATMOTION:
            hx, hy = event.value
            if hx == -1:
                self._pending_nav_l = True
            elif hx == 1:
                self._pending_nav_r = True
            if hy == 1:
                self._pending_nav_u = True
            elif hy == -1:
                self._pending_nav_d = True

        elif event.type == pygame.JOYBUTTONDOWN:
            # Xbox/Generic standard: 0=A, 1=B, 2=X, 3=Y, 4=LB, 5=RB, 6=Back/Select, 7=Start
            if event.button == 0:
                self._pending_jump = True
                self._pending_confirm = True
            elif event.button == 1:
                self._pending_dash = True
                self._pending_cancel = True
            elif event.button == 2:
                self._pending_save = True
            elif event.button == 3:
                self._pending_super = True
                self._pending_tab = True
            elif event.button == 4:
                # LB cycles Manueltrack's soundboard (1..4)!
                self._sb_cycle_idx = (self._sb_cycle_idx % 4) + 1
                self._pending_sb = self._sb_cycle_idx
            elif event.button == 5:
                self._pending_dash = True
            elif event.button in (6, 7):
                self._pending_pause = True

    def update(self, dt: float) -> InputSnapshot:
        self.elapsed += dt
        keys = pygame.key.get_pressed()
        mouse_btns = pygame.mouse.get_pressed(3)
        mouse_pos = pygame.mouse.get_pos()

        mx = (1.0 if keys[pygame.K_d] or keys[pygame.K_RIGHT] else 0.0) - (
            1.0 if keys[pygame.K_a] or keys[pygame.K_LEFT] else 0.0
        )
        my = (1.0 if keys[pygame.K_s] or keys[pygame.K_DOWN] else 0.0) - (
            1.0 if keys[pygame.K_w] or keys[pygame.K_UP] else 0.0
        )

        jump_held = bool(keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP])
        shoot_held = bool(keys[pygame.K_j] or keys[pygame.K_z] or mouse_btns[0])

        stick_x_raw = 0.0
        stick_y_raw = 0.0
        for js in self.joysticks:
            try:
                if js.get_numaxes() >= 2:
                    ax = js.get_axis(0)
                    ay = js.get_axis(1)
                    if abs(ax) > 0.25:
                        mx = ax
                        stick_x_raw = ax
                    if abs(ay) > 0.25:
                        my = ay
                        stick_y_raw = ay
                if js.get_numhats() > 0:
                    hx, hy = js.get_hat(0)
                    if hx != 0:
                        mx = float(hx)
                    if hy != 0:
                        my = float(-hy)
                if js.get_numbuttons() > 0 and js.get_button(0):
                    jump_held = True
                if js.get_numbuttons() > 2 and js.get_button(2):
                    shoot_held = True
                if js.get_numaxes() >= 6 and js.get_axis(5) > 0.35:
                    shoot_held = True
            except pygame.error:
                pass

        # Debounced analog stick UI navigation
        sx_dir = 1 if stick_x_raw > 0.55 else (-1 if stick_x_raw < -0.55 else 0)
        sy_dir = 1 if stick_y_raw > 0.55 else (-1 if stick_y_raw < -0.55 else 0)

        if sx_dir != 0:
            if sx_dir != self._stick_dir_x:
                self._stick_dir_x = sx_dir
                self._stick_rep_x = 0.32
                if sx_dir > 0:
                    self._pending_nav_r = True
                else:
                    self._pending_nav_l = True
            else:
                self._stick_rep_x -= dt
                if self._stick_rep_x <= 0:
                    self._stick_rep_x = 0.14
                    if sx_dir > 0:
                        self._pending_nav_r = True
                    else:
                        self._pending_nav_l = True
        else:
            self._stick_dir_x = 0

        if sy_dir != 0:
            if sy_dir != self._stick_dir_y:
                self._stick_dir_y = sy_dir
                self._stick_rep_y = 0.32
                if sy_dir > 0:
                    self._pending_nav_d = True
                else:
                    self._pending_nav_u = True
            else:
                self._stick_rep_y -= dt
                if self._stick_rep_y <= 0:
                    self._stick_rep_y = 0.14
                    if sy_dir > 0:
                        self._pending_nav_d = True
                    else:
                        self._pending_nav_u = True
        else:
            self._stick_dir_y = 0

        self.snap = InputSnapshot(
            move_x=max(-1.0, min(1.0, mx)),
            move_y=max(-1.0, min(1.0, my)),
            jump_held=jump_held,
            jump_pressed=self._pending_jump,
            shoot_held=shoot_held,
            dash_pressed=self._pending_dash,
            super_pressed=self._pending_super,
            confirm_pressed=self._pending_confirm,
            cancel_pressed=self._pending_cancel,
            pause_pressed=self._pending_pause,
            tab_pressed=self._pending_tab,
            save_pressed=self._pending_save,
            nav_up=self._pending_nav_u,
            nav_down=self._pending_nav_d,
            nav_left=self._pending_nav_l,
            nav_right=self._pending_nav_r,
            mouse_aim_active=(self.elapsed - self.last_mouse_time) < 2.0 or mouse_btns[0],
            mouse_pos=mouse_pos,
            soundboard_slot=self._pending_sb,
        )

        self.clear_triggers()
        return self.snap

    def clear_triggers(self) -> None:
        self._pending_jump = False
        self._pending_dash = False
        self._pending_super = False
        self._pending_confirm = False
        self._pending_cancel = False
        self._pending_pause = False
        self._pending_tab = False
        self._pending_save = False
        self._pending_nav_u = False
        self._pending_nav_d = False
        self._pending_nav_l = False
        self._pending_nav_r = False
        self._pending_sb = None
