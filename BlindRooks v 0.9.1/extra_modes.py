import asyncio
import random
import chess
import flet as ft
from config import PIECE_DATA_URIS


class ExtraModesMixin:
    def _ensure_extra_modes_state(self):
        # Chess960 state
        if not hasattr(self, "c960_preview_sec"):
            self.c960_preview_sec = 10
        if not hasattr(self, "c960_phase"):
            self.c960_phase = "setup"  # "setup" | "play"
        if not hasattr(self, "c960_board"):
            self.c960_board = chess.Board.from_chess960_pos(0)
        if not hasattr(self, "c960_pos_num"):
            self.c960_pos_num = 0
        if not hasattr(self, "c960_visible"):
            self.c960_visible = True
        if not hasattr(self, "c960_peek_left"):
            self.c960_peek_left = 0
        if not hasattr(self, "c960_input"):
            self.c960_input = ""
        if not hasattr(self, "c960_history"):
            self.c960_history = []
        if not hasattr(self, "c960_selected_sq"):
            self.c960_selected_sq = None
        if not hasattr(self, "c960_last_move"):
            self.c960_last_move = None
        if not hasattr(self, "c960_game_over"):
            self.c960_game_over = False
        if not hasattr(self, "c960_msg"):
            self.c960_msg = ""
        if not hasattr(self, "c960_msg_color"):
            self.c960_msg_color = "#10B981"
        if not hasattr(self, "c960_token"):
            self.c960_token = 0

        # Guess the Master state
        if not hasattr(self, "master_game"):
            self.master_game = None
        if not hasattr(self, "master_board"):
            self.master_board = chess.Board()
        if not hasattr(self, "master_revealed_plies"):
            self.master_revealed_plies = 10
        if not hasattr(self, "master_move_labels"):
            self.master_move_labels = []
        if not hasattr(self, "master_choices"):
            self.master_choices = []
        if not hasattr(self, "master_guessed"):
            self.master_guessed = False
        if not hasattr(self, "master_score"):
            self.master_score = 0
        if not hasattr(self, "master_streak"):
            self.master_streak = 0
        if not hasattr(self, "master_msg"):
            self.master_msg = ""
        if not hasattr(self, "master_msg_color"):
            self.master_msg_color = "#10B981"

    # =========================================================================
    # BLIND CHESS960 vs BOT
    # =========================================================================

    def open_c960_mode(self, e=None):
        self._clear_overlays()
        self._ensure_extra_modes_state()
        self.c960_token += 1
        self.current_screen = "c960_mode"
        self.c960_phase = "setup"
        self.c960_game_over = False
        self.c960_selected_sq = None
        self.c960_last_move = None
        self.c960_input = ""
        self.c960_history = []
        self.c960_msg = ""
        self.render_c960_setup()

    def _set_c960_preview_sec(self, sec: int):
        self.c960_preview_sec = sec
        self.render_c960_setup()

    def render_c960_setup(self):
        self.page.controls.clear()
        self.page.scroll = ft.ScrollMode.ADAPTIVE
        theme = self.t()
        top_bar = self._top_screen_header(
            self.tr("c960_title"),
            self.show_new_modes_hub_screen,
        )

        sec_options = [
            (0, self.tr("c960_preview_0")),
            (10, self.tr("c960_preview_sec", sec=10)),
            (15, self.tr("c960_preview_sec", sec=15)),
        ]
        sec_btns = []
        for val, lbl in sec_options:
            active = self.c960_preview_sec == val
            sec_btns.append(
                ft.Container(
                    expand=True,
                    bgcolor=theme["accent"] if active else theme["key_bg"],
                    border=ft.Border.all(1.5, theme["accent"] if active else theme["card"]),
                    border_radius=10,
                    padding=10,
                    on_click=lambda e, s=val: self._set_c960_preview_sec(s),
                    content=ft.Text(
                        lbl,
                        size=11,
                        weight=ft.FontWeight.BOLD,
                        color=theme["accent_text"] if active else theme["text"],
                        text_align=ft.TextAlign.CENTER,
                    ),
                )
            )

        info_card = ft.Container(
            bgcolor=theme["card"],
            border=ft.Border.all(1, theme["key_bg"]),
            border_radius=14,
            padding=13,
            content=ft.Column(
                [
                    ft.Text(
                        self.tr("c960_setup_heading"),
                        size=14,
                        weight=ft.FontWeight.BOLD,
                        color=theme["accent"],
                    ),
                    ft.Text(
                        self.tr("c960_setup_desc"),
                        size=12,
                        color=theme["subtext"],
                    ),
                    ft.Row(sec_btns, spacing=7),
                ],
                spacing=9,
            ),
        )

        start_btn = ft.Button(
            height=46,
            bgcolor=theme["accent"],
            content=ft.Text(
                self.tr("c960_start_btn"),
                size=14,
                weight=ft.FontWeight.BOLD,
                color=theme["accent_text"],
            ),
            on_click=self._start_c960_match,
        )

        self.page.add(ft.Column([top_bar, info_card, start_btn], spacing=10))
        self.page.update()

    def _start_c960_match(self, e=None):
        self._ensure_extra_modes_state()
        self.c960_token += 1
        token = self.c960_token
        self.c960_phase = "play"
        self.c960_pos_num = random.randint(0, 959)
        self.c960_board = chess.Board.from_chess960_pos(self.c960_pos_num)
        self.c960_history = []
        self.c960_input = ""
        self.c960_selected_sq = None
        self.c960_last_move = None
        self.c960_game_over = False

        if self.c960_preview_sec > 0:
            self.c960_visible = True
            self.c960_peek_left = self.c960_preview_sec
            self.c960_msg = self.tr("c960_preview_status", pos=self.c960_pos_num, sec=self.c960_peek_left)
            self.c960_msg_color = self.t()["accent"]
            self.render_c960_mode()

            async def _preview_loop():
                for sec in range(self.c960_preview_sec, 0, -1):
                    if self.current_screen != "c960_mode" or self.c960_token != token or self.c960_game_over:
                        return
                    self.c960_peek_left = sec
                    self.c960_msg = self.tr("c960_preview_status", pos=self.c960_pos_num, sec=sec)
                    self.render_c960_mode()
                    await asyncio.sleep(1.0)
                if self.current_screen != "c960_mode" or self.c960_token != token or self.c960_game_over:
                    return
                self.c960_peek_left = 0
                self.c960_visible = False
                self.c960_msg = self.tr("c960_blind_turn", pos=self.c960_pos_num)
                self.c960_msg_color = "#10B981"
                self.render_c960_mode()

            self.page.run_task(_preview_loop)
        else:
            self.c960_peek_left = 0
            self.c960_visible = False
            self.c960_msg = self.tr("c960_blind_turn", pos=self.c960_pos_num)
            self.c960_msg_color = "#10B981"
            self.render_c960_mode()

    def _toggle_c960_board_visibility(self, e=None):
        self.c960_visible = not self.c960_visible
        self.c960_selected_sq = None
        self.render_c960_mode()

    def _check_c960_end(self) -> bool:
        if not self.c960_board.is_game_over():
            return False
        self.c960_game_over = True
        self.c960_visible = True
        if self.c960_board.is_checkmate():
            player_won = self.c960_board.turn == chess.BLACK
            self.c960_msg = self.tr("c960_win") if player_won else self.tr("c960_loss")
            self.c960_msg_color = "#10B981" if player_won else "#EF4444"
            try:
                self.record_daily_activity("blindfold", won=player_won)
            except Exception:
                pass
        else:
            self.c960_msg = self.tr("c960_draw")
            self.c960_msg_color = "#F59E0B"
        return True

    def _apply_c960_player_move(self, move: chess.Move):
        san = self.c960_board.san(move)
        self.c960_board.push(move)
        self.c960_history.append(san)
        self.c960_last_move = move
        self.c960_selected_sq = None
        self.c960_input = ""
        self.play_move_audio(san, speak=False)

        if self._check_c960_end():
            self.render_c960_mode()
            return

        bot_move = self.bot_engine.choose_move(self.c960_board, "easy")
        if bot_move is not None:
            bot_san = self.c960_board.san(bot_move)
            self.c960_board.push(bot_move)
            self.c960_history.append(bot_san)
            self.c960_last_move = bot_move
            self.play_move_audio(bot_san, speak=True)
            self.c960_msg = self.tr("c960_move_pair", player_move=san, bot_move=bot_san)
            self.c960_msg_color = "#10B981"

        self._check_c960_end()
        self.render_c960_mode()

    def _on_c960_key_press(self, ch: str):
        if not self.c960_game_over and len(self.c960_input) < 8:
            self.c960_input += ch
            self.render_c960_mode()

    def _on_c960_backspace(self, e=None):
        self.c960_input = self.c960_input[:-1]
        self.render_c960_mode()

    def _submit_c960_move(self, e=None):
        if self.c960_game_over or self.c960_board.turn != chess.WHITE:
            return
        raw = self.c960_input.strip()
        if not raw:
            return
        try:
            mv = self._parse_smart_san(self.c960_board, raw)
        except Exception:
            self.c960_input = ""
            if self.sound_enabled:
                self.sound_engine.play_fx("error")
            self.c960_msg = self.tr("bot_invalid", move=raw)
            self.c960_msg_color = "#EF4444"
            self.render_c960_mode()
            return
        self._apply_c960_player_move(mv)

    def _on_c960_square_click(self, sq: int):
        if self.c960_game_over or not self.c960_visible or self.c960_board.turn != chess.WHITE:
            return
        if self.c960_selected_sq is None:
            piece = self.c960_board.piece_at(sq)
            if piece and piece.color == chess.WHITE:
                self.c960_selected_sq = sq
                self.render_c960_mode()
        else:
            if self.c960_selected_sq == sq:
                self.c960_selected_sq = None
                self.render_c960_mode()
                return
            cand = chess.Move(self.c960_selected_sq, sq)
            if cand not in self.c960_board.legal_moves:
                promo = chess.Move(self.c960_selected_sq, sq, promotion=chess.QUEEN)
                if promo in self.c960_board.legal_moves:
                    cand = promo
            if cand in self.c960_board.legal_moves:
                self._apply_c960_player_move(cand)
            else:
                piece = self.c960_board.piece_at(sq)
                self.c960_selected_sq = sq if (piece and piece.color == chess.WHITE) else None
                self.render_c960_mode()

    def render_c960_mode(self):
        self._ensure_extra_modes_state()
        if getattr(self, "c960_phase", "play") == "setup":
            self.render_c960_setup()
            return
        self.page.controls.clear()
        self.page.scroll = ft.ScrollMode.ADAPTIVE
        theme = self.t()

        top_bar = self._top_screen_header(
            f"960 #{self.c960_pos_num}",
            self.show_new_modes_hub_screen,
            ft.Row(
                [
                    ft.IconButton(
                        icon=ft.Icons.VISIBILITY if self.c960_visible else ft.Icons.VISIBILITY_OFF,
                        icon_color=theme["accent"],
                        icon_size=20,
                        on_click=self._toggle_c960_board_visibility,
                    ),
                    ft.IconButton(
                        icon=ft.Icons.REFRESH,
                        icon_color=theme["accent"],
                        icon_size=20,
                        on_click=self.open_c960_mode,
                    ),
                ],
                spacing=0,
            ),
        )

        status_card = ft.Container(
            bgcolor=theme["card"],
            border=ft.Border.all(1, theme["key_bg"]),
            border_radius=12,
            padding=10,
            content=ft.Text(self.c960_msg or " ", size=12, weight=ft.FontWeight.BOLD, color=self.c960_msg_color),
        )

        hl = {self.c960_last_move.from_square, self.c960_last_move.to_square} if self.c960_last_move else set()
        board_rows = []
        for r in range(8, 0, -1):
            row_cells = []
            for f in range(8):
                sq = chess.square(f, r - 1)
                is_light = (r + f) % 2 == 1
                piece = self.c960_board.piece_at(sq) if self.c960_visible else None
                bg = (
                    theme["accent"]
                    if sq == self.c960_selected_sq
                    else (theme["highlight_sq"] if sq in hl else (theme["board_light"] if is_light else theme["board_dark"]))
                )
                row_cells.append(
                    ft.Container(
                        width=32,
                        height=32,
                        bgcolor=bg,
                        alignment=ft.Alignment.CENTER,
                        on_click=lambda e, s=sq: self._on_c960_square_click(s),
                        content=ft.Image(src=self.get_piece_uri(piece), width=26, height=26) if piece else None,
                    )
                )
            board_rows.append(ft.Row(row_cells, spacing=0, alignment=ft.MainAxisAlignment.CENTER))

        board_card = ft.Row(
            [
                ft.Container(
                    padding=4,
                    bgcolor=theme["card"],
                    border=ft.Border.all(2, theme["accent"] if self.c960_visible else theme["key_bg"]),
                    border_radius=12,
                    content=ft.Column(board_rows, spacing=0),
                )
            ],
            alignment=ft.MainAxisAlignment.CENTER,
        )

        hist_text = " ".join(
            f"{i // 2 + 1}.{self.c960_history[i]}" + (f" {self.c960_history[i + 1]}" if i + 1 < len(self.c960_history) else "")
            for i in range(0, len(self.c960_history), 2)
        ) or self.tr("no_moves_yet")

        hist_card = ft.Container(
            bgcolor=theme["card"],
            border=ft.Border.all(1, theme["key_bg"]),
            border_radius=12,
            padding=9,
            content=ft.Text(hist_text, size=11, color=theme["subtext"], max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
        )

        input_bar = ft.Container(
            bgcolor=theme["card"],
            border=ft.Border.all(1.5, theme["accent"]),
            border_radius=12,
            padding=ft.Padding.symmetric(horizontal=12, vertical=7),
            content=ft.Row(
                [
                    ft.Text(
                        self.c960_input or self.tr("select_move"),
                        size=16,
                        weight=ft.FontWeight.BOLD,
                        color=theme["text"] if self.c960_input else theme["subtext"],
                    ),
                    ft.Icon(ft.Icons.KEYBOARD, color=theme["accent"], size=18),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
        )

        kb = self._build_clean_chess_keyboard(
            self._on_c960_key_press,
            self._on_c960_backspace,
            self._submit_c960_move,
        )

        self.page.add(ft.Column([top_bar, status_card, board_card, hist_card, input_bar, kb], spacing=7))
        self.page.update()

    # =========================================================================
    # GUESS THE MASTER
    # =========================================================================

    def _pick_master_round(self):
        pool = [g for g in getattr(self, "games", []) if g.get("player") and len(g.get("moves", [])) >= 6]
        if not pool:
            self.master_game = None
            self.master_board = chess.Board()
            self.master_move_labels = []
            self.master_choices = []
            return

        game = random.choice(pool)
        self.master_game = game
        self.master_board = chess.Board()
        self.master_revealed_plies = min(10, len(game["moves"]))
        self.master_guessed = False
        self.master_msg = ""
        self.master_msg_color = "#10B981"

        self.master_move_labels = []
        for i in range(len(game["moves"])):
            mv = game["moves"][i]
            san = self.master_board.san(mv)
            lbl = f"{i // 2 + 1}.{san}" if i % 2 == 0 else f"{i // 2 + 1}...{san}"
            self.master_move_labels.append((lbl, san))
            self.master_board.push(mv)

        self.master_board = chess.Board()
        for i in range(self.master_revealed_plies):
            self.master_board.push(game["moves"][i])

        correct_master = game["player"]
        other_players = list({g["player"] for g in pool if g["player"] != correct_master})
        fallback_masters = ["Morphy", "Fischer", "Tal", "Kasparov", "Capablanca", "Carlsen"]
        for fm in fallback_masters:
            if fm != correct_master and fm not in other_players:
                other_players.append(fm)
        random.shuffle(other_players)
        choices = [correct_master] + other_players[:3]
        random.shuffle(choices)
        self.master_choices = choices

    def open_guess_master_mode(self, e=None):
        self._clear_overlays()
        self._ensure_extra_modes_state()
        self.current_screen = "guess_master_mode"
        self._pick_master_round()
        self.render_master_mode()

    def _reveal_more_master_moves(self, e=None):
        if not self.master_game:
            return
        max_plies = min(12, len(self.master_game["moves"]))
        if self.master_revealed_plies < max_plies:
            self.master_revealed_plies = min(max_plies, self.master_revealed_plies + 2)
            self.master_board = chess.Board()
            for i in range(self.master_revealed_plies):
                self.master_board.push(self.master_game["moves"][i])
            _, last_san = self.master_move_labels[self.master_revealed_plies - 1]
            self.play_move_audio(last_san, speak=True)
            self.render_master_mode()

    def _submit_master_guess(self, chosen_name: str):
        if not self.master_game or self.master_guessed:
            return
        real_master = self.master_game["player"]
        if chosen_name == real_master:
            self.master_guessed = True
            self.master_score += 1
            self.master_streak += 1
            self.master_msg = self.tr(
                "master_correct",
                master=real_master,
                event=self.master_game.get("event", ""),
            )
            self.master_msg_color = "#10B981"
            if self.sound_enabled:
                try:
                    self.sound_engine.play_fx("victory")
                except Exception:
                    pass
            try:
                self.record_daily_activity("blindfold", won=True)
            except Exception:
                pass
        else:
            self.master_streak = 0
            self.master_msg = self.tr("master_wrong", guess=chosen_name)
            self.master_msg_color = "#EF4444"
            if self.sound_enabled:
                try:
                    self.sound_engine.play_fx("error")
                except Exception:
                    pass
        self.render_master_mode()

    def _continue_master_game_in_blind(self, e=None):
        if not self.master_game:
            return
        self.start_game(self.master_game)

    def render_master_mode(self):
        self._ensure_extra_modes_state()
        self.page.controls.clear()
        self.page.scroll = ft.ScrollMode.ADAPTIVE
        theme = self.t()

        top_bar = self._top_screen_header(
            self.tr("master_mode_title"),
            self.show_new_modes_hub_screen,
            ft.Container(
                bgcolor=theme["key_bg"],
                border_radius=8,
                padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                content=ft.Text(
                    f"★ {self.master_score}  🔥 {self.master_streak}",
                    size=11,
                    weight=ft.FontWeight.BOLD,
                    color=theme["accent"],
                ),
            ),
        )

        if not self.master_game:
            self.page.add(
                ft.Column(
                    [
                        top_bar,
                        ft.Container(
                            bgcolor=theme["card"],
                            padding=16,
                            border_radius=14,
                            content=ft.Text(
                                self.tr("no_pgn_games_msg"),
                                color=theme["subtext"],
                            ),
                        ),
                    ],
                    spacing=10,
                )
            )
            self.page.update()
            return

        shown_str = " ".join(lbl for lbl, _ in self.master_move_labels[: self.master_revealed_plies])
        opening_name = self.master_game.get("opening") or self.tr("general_label")

        moves_card = ft.Container(
            bgcolor=theme["card"],
            border=ft.Border.all(1, theme["key_bg"]),
            border_radius=14,
            padding=13,
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Text(
                                self.tr("master_revealed_label", plies=self.master_revealed_plies),
                                size=13,
                                weight=ft.FontWeight.BOLD,
                                color=theme["accent"],
                                expand=True,
                            ),
                            ft.TextButton(
                                content=ft.Text(
                                    self.tr("plus_two_moves_btn"),
                                    size=11,
                                    weight=ft.FontWeight.BOLD,
                                    color=theme["accent"],
                                ),
                                on_click=self._reveal_more_master_moves,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Text(shown_str, size=14, weight=ft.FontWeight.BOLD, color=theme["text"]),
                    ft.Text(
                        f"{self.tr('opening_single_label')}: {opening_name}",
                        size=11,
                        color=theme["subtext"],
                    ),
                    ft.Text(self.master_msg or " ", size=12, weight=ft.FontWeight.BOLD, color=self.master_msg_color),
                ],
                spacing=6,
            ),
        )

        choice_btns = []
        for idx in range(0, len(self.master_choices), 2):
            pair = self.master_choices[idx : idx + 2]
            row_items = []
            for p_name in pair:
                is_real = self.master_guessed and p_name == self.master_game["player"]
                row_items.append(
                    ft.Button(
                        height=44,
                        expand=True,
                        bgcolor=theme["accent"] if is_real else theme["key_bg"],
                        content=ft.Text(
                            p_name,
                            size=12,
                            weight=ft.FontWeight.BOLD,
                            color=theme["accent_text"] if is_real else theme["text"],
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                        on_click=lambda e, name=p_name: self._submit_master_guess(name),
                    )
                )
            choice_btns.append(ft.Row(row_items, spacing=8))

        choices_card = ft.Container(
            bgcolor=theme["card"],
            border=ft.Border.all(1, theme["key_bg"]),
            border_radius=14,
            padding=13,
            content=ft.Column(
                [
                    ft.Text(
                        self.tr("master_question_label"),
                        size=13,
                        weight=ft.FontWeight.BOLD,
                        color=theme["text"],
                    ),
                    *choice_btns,
                ],
                spacing=8,
            ),
        )

        bottom_row = ft.Row(
            [
                ft.OutlinedButton(
                    content=ft.Text(
                        self.tr("master_play_blind_btn"),
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=theme["text"],
                    ),
                    expand=True,
                    on_click=self._continue_master_game_in_blind,
                ),
                ft.Button(
                    content=ft.Text(
                        self.tr("master_next_btn"),
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=theme["accent_text"],
                    ),
                    bgcolor=theme["accent"],
                    expand=True,
                    on_click=self.open_guess_master_mode,
                ),
            ],
            spacing=8,
        )

        self.page.add(ft.Column([top_bar, moves_card, choices_card, bottom_row], spacing=10))
        self.page.update()