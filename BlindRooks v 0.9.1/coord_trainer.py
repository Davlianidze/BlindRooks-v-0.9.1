import asyncio
import random
import chess
import flet as ft


class CoordTrainerMixin:
    BONUS_SEC_COUNTDOWN = 1.5

    def _ensure_coord_state(self):
        if not hasattr(self, "coord_screen_step"):
            self.coord_screen_step = "setup"  # "setup" | "play"
        if not hasattr(self, "coord_task_mode"):
            self.coord_task_mode = "find"  # "find" | "color"
        if not hasattr(self, "coord_game_mode"):
            self.coord_game_mode = "1min"  # "1min" | "survival" | "countdown"
        if not hasattr(self, "coord_target_sq"):
            self.coord_target_sq = chess.E4
        if not hasattr(self, "coord_score"):
            self.coord_score = 0
        if not hasattr(self, "coord_streak"):
            self.coord_streak = 0
        if not hasattr(self, "coord_time_left"):
            self.coord_time_left = 60.0
        if not hasattr(self, "coord_active"):
            self.coord_active = False
        if not hasattr(self, "coord_countdown_running"):
            self.coord_countdown_running = False
        if not hasattr(self, "coord_feedback"):
            self.coord_feedback = ""
        if not hasattr(self, "coord_feedback_color"):
            self.coord_feedback_color = "#10B981"
        if not hasattr(self, "coord_timer_token"):
            self.coord_timer_token = 0
        if not hasattr(self, "coord_timer_label"):
            self.coord_timer_label = None
        if not hasattr(self, "coord_anim_text"):
            self.coord_anim_text = None
        if not hasattr(self, "coord_anim_container"):
            self.coord_anim_container = None
        if not hasattr(self, "coord_anim_layer"):
            self.coord_anim_layer = None

    def _current_coord_record_key(self):
        return f"{self.coord_task_mode}_{self.coord_game_mode}"

    def _current_coord_best(self):
        if not hasattr(self, "coord_records") or not isinstance(self.coord_records, dict):
            return 0
        return self.coord_records.get(self._current_coord_record_key(), 0)

    def _update_coord_record_if_needed(self):
        if not hasattr(self, "coord_records") or not isinstance(self.coord_records, dict):
            self.coord_records = {}
        key = self._current_coord_record_key()
        prev = self.coord_records.get(key, 0)
        if self.coord_score > prev:
            self.coord_records[key] = self.coord_score
            self.save_progress()
            return self.coord_score
        return prev

    def _initial_time_for_mode(self):
        if self.coord_game_mode == "1min":
            return 60.0
        if self.coord_game_mode == "countdown":
            return 10.0
        return 0.0

    def show_coord_trainer_screen(self, e=None):
        self._clear_overlays()
        self._ensure_coord_state()
        self.coord_timer_token += 1
        self.current_screen = "coord_trainer"
        self.coord_screen_step = "setup"
        self.coord_active = False
        self.coord_countdown_running = False
        self.coord_score = 0
        self.coord_streak = 0
        self.coord_time_left = self._initial_time_for_mode()
        self.coord_feedback = ""
        self._pick_new_coord_target()
        self.render_coord_setup_screen()

    def _select_coord_task(self, task_mode: str):
        self._ensure_coord_state()
        self.coord_task_mode = task_mode
        self.render_coord_setup_screen()

    def _select_coord_game_mode(self, game_mode: str):
        self._ensure_coord_state()
        self.coord_game_mode = game_mode
        self.coord_time_left = self._initial_time_for_mode()
        self.render_coord_setup_screen()

    def render_coord_setup_screen(self):
        self.page.controls.clear()
        self.page.scroll = ft.ScrollMode.ADAPTIVE
        theme = self.t()

        top_bar = self._top_screen_header(self.tr("coord_trainer_hub"), self.show_players_menu)

        def _task_btn(mode_key, label_key, icon_name):
            selected = self.coord_task_mode == mode_key
            return ft.Container(
                expand=True,
                bgcolor=theme["accent"] if selected else theme["key_bg"],
                border=ft.Border.all(1.5, theme["accent"] if selected else theme["card"]),
                border_radius=12,
                padding=12,
                on_click=lambda e, m=mode_key: self._select_coord_task(m),
                content=ft.Column(
                    [
                        ft.Icon(
                            icon_name,
                            size=22,
                            color=theme["accent_text"] if selected else theme["accent"],
                        ),
                        ft.Text(
                            self.tr(label_key),
                            size=12,
                            weight=ft.FontWeight.BOLD,
                            color=theme["accent_text"] if selected else theme["text"],
                            text_align=ft.TextAlign.CENTER,
                        ),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=5,
                ),
            )

        task_card = ft.Container(
            bgcolor=theme["card"],
            border=ft.Border.all(1, theme["key_bg"]),
            border_radius=14,
            padding=13,
            content=ft.Column(
                [
                    ft.Text(
                        self.tr("coord_step_task"),
                        size=13,
                        weight=ft.FontWeight.BOLD,
                        color=theme["accent"],
                    ),
                    ft.Row(
                        [
                            _task_btn("find", "coord_task_find", ft.Icons.GRID_ON),
                            _task_btn("color", "coord_task_color", ft.Icons.CONTRAST),
                        ],
                        spacing=10,
                    ),
                ],
                spacing=9,
            ),
        )

        mode_options = [
            (
                "1min",
                self.tr("coord_mode_1min"),
                self.tr("coord_mode_1min_desc"),
                ft.Icons.TIMER,
            ),
            (
                "survival",
                self.tr("coord_mode_survival"),
                self.tr("coord_mode_survival_desc"),
                ft.Icons.FAVORITE_BORDER,
            ),
            (
                "countdown",
                self.tr("coord_mode_countdown"),
                self.tr("coord_mode_countdown_desc", bonus=f"{self.BONUS_SEC_COUNTDOWN:.1f}"),
                ft.Icons.BOLT,
            ),
        ]

        mode_rows = []
        for m_key, m_title, m_desc, m_icon in mode_options:
            active = self.coord_game_mode == m_key
            rec_val = self.coord_records.get(f"{self.coord_task_mode}_{m_key}", 0) if hasattr(self, "coord_records") else 0
            mode_rows.append(
                ft.Container(
                    bgcolor=theme["key_bg"] if not active else theme["card"],
                    border=ft.Border.all(1.5 if active else 1, theme["accent"] if active else theme["key_bg"]),
                    border_radius=12,
                    padding=11,
                    on_click=lambda e, k=m_key: self._select_coord_game_mode(k),
                    content=ft.Row(
                        [
                            ft.Icon(m_icon, color=theme["accent"], size=20),
                            ft.Column(
                                [
                                    ft.Row(
                                        [
                                            ft.Text(
                                                m_title,
                                                size=13,
                                                weight=ft.FontWeight.BOLD,
                                                color=theme["text"],
                                                expand=True,
                                            ),
                                            ft.Text(
                                                f"★ {rec_val}",
                                                size=11,
                                                weight=ft.FontWeight.BOLD,
                                                color=theme["accent"],
                                            ),
                                        ],
                                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    ),
                                    ft.Text(m_desc, size=11, color=theme["subtext"]),
                                ],
                                spacing=2,
                                expand=True,
                            ),
                            ft.Icon(
                                ft.Icons.RADIO_BUTTON_CHECKED if active else ft.Icons.RADIO_BUTTON_UNCHECKED,
                                color=theme["accent"] if active else theme["subtext"],
                                size=19,
                            ),
                        ],
                        spacing=10,
                    ),
                )
            )

        mode_card = ft.Container(
            bgcolor=theme["card"],
            border=ft.Border.all(1, theme["key_bg"]),
            border_radius=14,
            padding=13,
            content=ft.Column(
                [
                    ft.Text(
                        self.tr("coord_step_mode"),
                        size=13,
                        weight=ft.FontWeight.BOLD,
                        color=theme["accent"],
                    ),
                    ft.Column(mode_rows, spacing=8),
                ],
                spacing=9,
            ),
        )

        start_btn = ft.Button(
            height=46,
            bgcolor=theme["accent"],
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.PLAY_ARROW, color=theme["accent_text"], size=20),
                    ft.Text(
                        self.tr("coord_start_round"),
                        size=14,
                        weight=ft.FontWeight.BOLD,
                        color=theme["accent_text"],
                    ),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=6,
            ),
            on_click=self._begin_coord_round_with_countdown,
        )

        self.page.add(ft.Column([top_bar, task_card, mode_card, start_btn], spacing=10))
        self.page.update()

    def _begin_coord_round_with_countdown(self, e=None):
        self._ensure_coord_state()
        if self.coord_countdown_running:
            return
        self._clear_overlays()
        self.coord_timer_token += 1
        token = self.coord_timer_token
        self.coord_screen_step = "play"
        self.coord_countdown_running = True
        self.coord_active = False
        self.coord_score = 0
        self.coord_streak = 0
        self.coord_time_left = self._initial_time_for_mode()
        self.coord_feedback = ""
        self._pick_new_coord_target()
        self.render_coord_trainer_screen(show_countdown=True)

        async def _run_321():
            for digit in ("3", "2", "1"):
                if self.current_screen != "coord_trainer" or self.coord_timer_token != token:
                    return
                if self.coord_anim_text is not None:
                    self.coord_anim_text.value = digit
                if self.coord_anim_layer is not None:
                    self.coord_anim_layer.visible = True
                self.page.update()
                await asyncio.sleep(0.65)

            if self.current_screen != "coord_trainer" or self.coord_timer_token != token:
                return
            if self.coord_anim_layer is not None:
                self.coord_anim_layer.visible = False
            self._clear_overlays()
            self.coord_countdown_running = False
            self.coord_active = True
            self.render_coord_trainer_screen()
            if self.coord_game_mode in ("1min", "countdown"):
                self._launch_coord_countdown_loop(token)

        self.page.run_task(_run_321)

    def _finish_coord_round(self, reason_text):
        self.coord_active = False
        self.coord_countdown_running = False
        self._update_coord_record_if_needed()
        try:
            self.record_daily_activity("coordinates", won=self.coord_score >= 5)
        except Exception:
            pass
        self.coord_feedback = reason_text
        self.coord_feedback_color = "#EF4444"
        if self.sound_enabled:
            try:
                self.sound_engine.play_fx("error")
            except Exception:
                pass
        self.render_coord_trainer_screen()

    def _launch_coord_countdown_loop(self, token):
        async def _tick():
            while (
                self.current_screen == "coord_trainer"
                and self.coord_timer_token == token
                and self.coord_active
            ):
                await asyncio.sleep(0.1)
                if (
                    self.current_screen != "coord_trainer"
                    or self.coord_timer_token != token
                    or not self.coord_active
                ):
                    return
                self.coord_time_left -= 0.1
                if self.coord_time_left <= 0:
                    self.coord_time_left = 0.0
                    self._finish_coord_round(self.tr("result_reason_time"))
                    return
                if self.coord_timer_label is not None:
                    self.coord_timer_label.value = f"⏱ {self.coord_time_left:.1f}s"
                    self.page.update()

        self.page.run_task(_tick)

    def _pick_new_coord_target(self):
        prev = self.coord_target_sq
        self.coord_target_sq = random.choice([s for s in range(64) if s != prev])

    def _evaluate_coord_choice(self, clicked_sq=None, chosen_color=None):
        if not self.coord_active or self.coord_countdown_running:
            return

        target_name = chess.square_name(self.coord_target_sq)
        target_is_light = ((chess.square_rank(self.coord_target_sq) + 1) + chess.square_file(self.coord_target_sq)) % 2 == 1
        target_color_key = "light" if target_is_light else "dark"
        target_color_label = self.tr("light_sq") if target_is_light else self.tr("dark_sq")

        if self.coord_task_mode == "find":
            if clicked_sq is None:
                return
            clicked_name = chess.square_name(clicked_sq)
            is_correct = clicked_sq == self.coord_target_sq
        else:
            if chosen_color is None:
                return
            clicked_name = chosen_color
            is_correct = chosen_color == target_color_key

        if is_correct:
            self.coord_score += 1
            self.coord_streak += 1
            self._update_coord_record_if_needed()

            bonus_str = ""
            if self.coord_game_mode == "countdown":
                self.coord_time_left += self.BONUS_SEC_COUNTDOWN
                bonus_str = f" (+{self.BONUS_SEC_COUNTDOWN:.1f}s)"

            if self.coord_task_mode == "find":
                self.coord_feedback = self.tr("coord_hit_find", sq=clicked_name, bonus=bonus_str)
            else:
                self.coord_feedback = self.tr("coord_hit_color", sq=target_name, color=target_color_label, bonus=bonus_str)
            self.coord_feedback_color = "#10B981"
            if self.sound_enabled:
                try:
                    self.sound_engine.play_fx("move")
                except Exception:
                    pass
            self._pick_new_coord_target()
            self.render_coord_trainer_screen()
        else:
            self.coord_streak = 0
            if hasattr(self, "weakness") and isinstance(self.weakness, dict):
                self.weakness["coordinates"] = self.weakness.get("coordinates", 0) + 1
                self.save_progress()
            if self.sound_enabled:
                try:
                    self.sound_engine.play_fx("error")
                except Exception:
                    pass

            if self.coord_game_mode == "survival":
                reason = self.tr("coord_survival_end", sq=target_name, color=target_color_label)
                self._finish_coord_round(reason)
                return

            if self.coord_task_mode == "find":
                self.coord_feedback = self.tr("coord_miss_find", sq=target_name)
            else:
                self.coord_feedback = self.tr("coord_miss_color", sq=target_name, color=target_color_label)
            self.coord_feedback_color = "#EF4444"
            self._pick_new_coord_target()
            self.render_coord_trainer_screen()

    def render_coord_trainer_screen(self, show_countdown=False):
        self.page.controls.clear()
        self.page.scroll = ft.ScrollMode.ADAPTIVE
        theme = self.t()
        best_val = self._current_coord_best()

        top_bar = self._top_screen_header(
            self.tr("coord_title"),
            self.show_coord_trainer_screen,
            ft.Row(
                [
                    ft.Container(
                        bgcolor=theme["key_bg"],
                        border_radius=8,
                        padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                        content=ft.Text(
                            f"★ {best_val}",
                            size=11,
                            weight=ft.FontWeight.BOLD,
                            color=theme["accent"],
                        ),
                    ),
                    ft.IconButton(
                        icon=ft.Icons.TUNE,
                        icon_color=theme["accent"],
                        icon_size=19,
                        on_click=self.show_coord_trainer_screen,
                    ),
                ],
                spacing=4,
            ),
        )

        target_sq_name = chess.square_name(self.coord_target_sq)
        if not self.coord_active and not self.coord_countdown_running:
            prompt_label = self.tr("coord_restart_hint")
        elif self.coord_task_mode == "find":
            prompt_label = self.tr("find_square", sq=target_sq_name.upper())
        else:
            prompt_label = self.tr("guess_color", sq=target_sq_name.upper())

        if self.coord_game_mode == "survival":
            timer_display = self.tr("coord_survival_badge")
        else:
            timer_display = f"⏱ {self.coord_time_left:.1f}s"

        self.coord_timer_label = ft.Text(
            timer_display,
            size=13,
            weight=ft.FontWeight.BOLD,
            color=theme["accent"],
        )

        self.coord_anim_text = ft.Text("")
        self.coord_anim_container = ft.Container()
        self.coord_anim_layer = ft.Container(visible=show_countdown)
        self._build_countdown_overlay(
            self.coord_anim_text,
            self.coord_anim_container,
            self.coord_anim_layer,
        )

        hud_card = ft.Container(
            bgcolor=theme["card"],
            border=ft.Border.all(1, theme["key_bg"]),
            padding=12,
            border_radius=14,
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Text(
                                f"✔ {self.coord_score}  🔥 {self.coord_streak}",
                                size=13,
                                weight=ft.FontWeight.BOLD,
                                color=theme["text"],
                            ),
                            self.coord_timer_label,
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Text(
                        prompt_label,
                        size=15,
                        weight=ft.FontWeight.BOLD,
                        color=theme["accent"],
                    ),
                    ft.Text(
                        self.coord_feedback or " ",
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=self.coord_feedback_color,
                    ),
                ],
                spacing=5,
            ),
        )

        if self.coord_task_mode == "find":
            rows = [
                [
                    ft.Container(
                        width=34,
                        height=34,
                        bgcolor=theme["board_light"] if ((r + f) % 2 == 1) else theme["board_dark"],
                        on_click=lambda e, s=chess.square(f, r - 1): self._evaluate_coord_choice(clicked_sq=s),
                    )
                    for f in range(8)
                ]
                for r in range(8, 0, -1)
            ]
            body_widget = ft.Row(
                [
                    ft.Container(
                        padding=5,
                        bgcolor=theme["card"],
                        border=ft.Border.all(2, theme["accent"]),
                        border_radius=12,
                        content=ft.Column(
                            [ft.Row(row, spacing=0, alignment=ft.MainAxisAlignment.CENTER) for row in rows],
                            spacing=0,
                        ),
                    )
                ],
                alignment=ft.MainAxisAlignment.CENTER,
            )
        else:
            body_widget = ft.Row(
                [
                    ft.Button(
                        height=54,
                        expand=True,
                        bgcolor=theme["board_light"],
                        content=ft.Text(
                            self.tr("coord_light_btn"),
                            size=14,
                            weight=ft.FontWeight.BOLD,
                            color="#111827",
                        ),
                        on_click=lambda e: self._evaluate_coord_choice(chosen_color="light"),
                    ),
                    ft.Button(
                        height=54,
                        expand=True,
                        bgcolor=theme["board_dark"],
                        content=ft.Text(
                            self.tr("coord_dark_btn"),
                            size=14,
                            weight=ft.FontWeight.BOLD,
                            color="#F9FAFB",
                        ),
                        on_click=lambda e: self._evaluate_coord_choice(chosen_color="dark"),
                    ),
                ],
                spacing=10,
            )

        bottom_actions = []
        if not self.coord_active and not self.coord_countdown_running:
            bottom_actions.append(
                ft.Row(
                    [
                        ft.OutlinedButton(
                            content=ft.Text(
                                self.tr("coord_change_mode_btn"),
                                size=12,
                                weight=ft.FontWeight.BOLD,
                                color=theme["text"],
                            ),
                            expand=True,
                            on_click=self.show_coord_trainer_screen,
                        ),
                        ft.Button(
                            content=ft.Text(
                                self.tr("play_again_btn"),
                                size=12,
                                weight=ft.FontWeight.BOLD,
                                color=theme["accent_text"],
                            ),
                            bgcolor=theme["accent"],
                            expand=True,
                            on_click=self._begin_coord_round_with_countdown,
                        ),
                    ],
                    spacing=8,
                )
            )

        self.page.add(ft.Column([top_bar, hud_card, body_widget, *bottom_actions], spacing=10))
        self.page.update()